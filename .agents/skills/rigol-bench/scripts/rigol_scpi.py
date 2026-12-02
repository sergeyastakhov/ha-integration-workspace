"""SCPI driver for the Rigol DP832 supply and DL3031A electronic load.

Standard library only: both instruments expose a raw TCP socket (port 5555) and
speak SCPI over it. The module is synchronous on purpose — lab scripts and
``pytest`` fixtures are synchronous, and an asyncio wrapper would add nothing.
From Home Assistant, call these methods through ``hass.async_add_executor_job``.

Behaviour that was verified on the bench (see ``references/transport-and-quirks.md``):

* writes never produce a response — never read after a write;
* an out-of-range DP832 setpoint is ignored *silently* (old value stays, error
  queue stays empty), so the driver validates ranges itself and reads back;
* a query the instrument does not understand produces no response at all, so a
  timeout is the only symptom; the transport reconnects and retries once;
* two queries sent in one TCP packet come back joined with ``;``.
"""

from __future__ import annotations

import contextlib
import logging
import socket
import threading
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Self

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "Dl3031A",
    "Dp832",
    "InstrumentError",
    "Measurement",
    "RigolDevice",
    "ScpiError",
    "ScpiTimeout",
    "ScpiTransport",
]


class ScpiError(RuntimeError):
    """Base class for everything that can go wrong on the SCPI link."""


class ScpiTimeout(ScpiError):
    """No answer arrived in time.

    Either the query is not implemented by this firmware, or the instrument was
    busy. The transport drops the socket, because a late answer would otherwise
    be read as the reply to the next query.
    """


class InstrumentError(ScpiError):
    """The instrument answered, but reported a problem (range, protection, ...)."""


@dataclass(frozen=True)
class Measurement:
    """One simultaneous reading of voltage, current and power."""

    voltage: float
    current: float
    power: float


# --------------------------------------------------------------------------- #
# transport
# --------------------------------------------------------------------------- #
class ScpiTransport:
    """Thread-safe, reconnecting SCPI socket.

    One transport owns one TCP connection. The instruments tolerate several
    connections, but answers then interleave unpredictably, so the bench rule is
    one connection per instrument per process.
    """

    def __init__(self, host: str, port: int = 5555, timeout: float = 3.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._lock = threading.RLock()

    # -- lifecycle ---------------------------------------------------------
    def open(self) -> None:
        with self._lock:
            if self._sock is not None:
                return
            sock = socket.create_connection(
                (self.host, self.port), timeout=self.timeout
            )
            sock.settimeout(self.timeout)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self._sock = sock

    def close(self) -> None:
        with self._lock:
            if self._sock is not None:
                with contextlib.suppress(OSError):
                    self._sock.close()
                self._sock = None

    def __enter__(self) -> Self:
        self.open()
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- raw I/O -----------------------------------------------------------
    def write(self, command: str) -> None:
        payload = command.encode("ascii") + b"\n"
        with self._lock:
            self.open()
            assert self._sock is not None
            try:
                self._sock.sendall(payload)
            except OSError as exc:
                self.close()
                raise ScpiError(f"write failed: {command!r}: {exc}") from exc

    def read_line(self, timeout: float | None = None) -> str:
        with self._lock:
            self.open()
            assert self._sock is not None
            previous = self._sock.gettimeout()
            effective = timeout if timeout is not None else previous
            if timeout is not None:
                self._sock.settimeout(timeout)
            buf = b""
            try:
                while not buf.endswith(b"\n"):
                    chunk = self._sock.recv(4096)
                    if not chunk:
                        self.close()
                        raise ScpiError("connection closed by instrument")
                    buf += chunk
            except TimeoutError as exc:
                self.close()
                raise ScpiTimeout(f"no reply within {effective}s") from exc
            except OSError as exc:
                self.close()
                raise ScpiError(f"read failed: {exc}") from exc
            finally:
                if self._sock is not None:
                    self._sock.settimeout(previous)
            return buf.decode("ascii", "replace").strip()

    def query(
        self, command: str, timeout: float | None = None, retries: int = 1
    ) -> str:
        """Send a query and read one line.

        One retry is the default because the instruments occasionally stall for
        tens of milliseconds; a reconnect is cheap and keeps long runs alive.
        """
        attempt = 0
        while True:
            try:
                with self._lock:
                    self.write(command)
                    answer = self.read_line(timeout)
                if not answer:
                    # The DP832 answers an empty line for some unknown queries
                    # instead of staying silent; both mean "not supported".
                    raise ScpiTimeout(f"empty answer to {command!r}")
                return answer
            except ScpiTimeout:
                if attempt >= retries:
                    raise
                attempt += 1
                _LOGGER.debug("retrying query after timeout: %s", command)

    # -- typed helpers -----------------------------------------------------
    def query_float(self, command: str) -> float:
        raw = self.query(command)
        try:
            return float(raw)
        except ValueError as exc:
            raise InstrumentError(
                f"expected a number from {command!r}, got {raw!r}"
            ) from exc

    def query_int(self, command: str) -> int:
        return round(self.query_float(command))

    def query_bool(self, command: str) -> bool:
        answer = self.query(command).upper()
        if answer in {"ON", "1", "YES"}:
            return True
        if answer in {"OFF", "0", "NO"}:
            return False
        raise InstrumentError(f"expected ON/OFF from {command!r}, got {answer!r}")


# --------------------------------------------------------------------------- #
# common device behaviour
# --------------------------------------------------------------------------- #
class RigolDevice:
    """Identity, status registers and state save/recall shared by both devices."""

    #: Substring that must appear in ``*IDN?`` for the driver to accept the link.
    model_marker: str = ""

    def __init__(
        self,
        host: str,
        port: int = 5555,
        timeout: float = 3.0,
        *,
        verify_model: bool = True,
    ) -> None:
        self.transport = ScpiTransport(host, port, timeout)
        self.model = ""
        self.serial = ""
        self.firmware = ""
        self.options: tuple[str, ...] = ()
        if verify_model:
            self.identify()

    # -- lifecycle ---------------------------------------------------------
    def close(self) -> None:
        self.transport.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- identity ----------------------------------------------------------
    def identify(self) -> str:
        raw = self.transport.query("*IDN?")
        parts = [part.strip() for part in raw.split(",")]
        if len(parts) < 3:
            raise InstrumentError(f"unexpected *IDN? reply: {raw!r}")
        self.model = parts[1]
        self.serial = parts[2]
        self.firmware = parts[3] if len(parts) > 3 else ""
        if self.model_marker and self.model_marker.lower() not in self.model.lower():
            raise InstrumentError(
                f"{self.transport.host} reports {self.model!r}; "
                f"this driver expects a {self.model_marker} instrument"
            )
        try:
            self.options = tuple(
                opt.strip()
                for opt in self.transport.query("*OPT?").split(",")
                if opt.strip()
            )
        except ScpiError:
            self.options = ()
        return self.idn

    @property
    def idn(self) -> str:
        return f"{self.model} sn {self.serial} fw {self.firmware}"

    # -- housekeeping ------------------------------------------------------
    def write(self, command: str) -> None:
        self.transport.write(command)

    def query(self, command: str, timeout: float | None = None) -> str:
        return self.transport.query(command, timeout=timeout)

    def opc(self, timeout: float = 15.0) -> None:
        """Block until the instrument finished all pending operations."""
        self.transport.query("*OPC?", timeout=timeout)

    def clear_status(self) -> None:
        self.write("*CLS")

    def errors(self) -> list[tuple[int, str]]:
        """Drain the SCPI error queue, oldest first (empty list means clean)."""
        found: list[tuple[int, str]] = []
        for _ in range(32):
            raw = self.query(":SYSTem:ERRor?")
            try:
                code_text, message = raw.split(",", 1)
                code = int(code_text)
            except ValueError as exc:
                raise InstrumentError(f"unexpected error-queue reply: {raw!r}") from exc
            if code == 0:
                break
            found.append((code, message.strip().strip('"')))
        return found

    def raise_on_error(self, context: str = "") -> None:
        found = self.errors()
        if found:
            detail = "; ".join(f"{code} {message}" for code, message in found)
            raise InstrumentError(f"{context or 'command'} failed: {detail}")

    def reset(self) -> None:
        self.write("*RST")
        self.opc()

    def save_state(self, slot: int) -> None:
        self.write(f"*SAV {slot}")

    def recall_state(self, slot: int) -> None:
        self.write(f"*RCL {slot}")
        self.opc()


# --------------------------------------------------------------------------- #
# DP832
# --------------------------------------------------------------------------- #
class Dp832(RigolDevice):
    """Rigol DP832: three isolated channels, 30 V/3 A, 30 V/3 A, 5 V/3 A."""

    model_marker = "DP8"

    CHANNELS: ClassVar[dict[int, tuple[float, float]]] = {
        1: (30.0, 3.0),
        2: (30.0, 3.0),
        3: (5.0, 3.0),
    }
    VOLTAGE_RESOLUTION = 0.001
    CURRENT_RESOLUTION = 0.001

    # -- helpers -----------------------------------------------------------
    @classmethod
    def limits(cls, channel: int) -> tuple[float, float]:
        """(max volts, max amps) of a channel."""
        try:
            return cls.CHANNELS[channel]
        except KeyError as exc:
            raise ValueError(f"DP832 has channels 1..3, got {channel}") from exc

    @staticmethod
    def _ch(channel: int) -> str:
        return f"CH{channel}"

    # -- setpoints ---------------------------------------------------------
    def set_voltage(self, channel: int, volts: float, *, clamp: bool = False) -> float:
        """Set the channel voltage and return what the instrument holds.

        Out-of-range values are refused locally: the DP832 would otherwise
        ignore them without any error, leaving the old setpoint in place.
        """
        limit, _ = self.limits(channel)
        if not 0.0 <= volts <= limit:
            if not clamp:
                raise ValueError(f"CH{channel} voltage {volts} V outside 0..{limit} V")
            volts = min(max(volts, 0.0), limit)
        self.write(f":SOURce{channel}:VOLTage {volts:.4f}")
        actual = self._read_back(f":SOURce{channel}:VOLTage?")
        if abs(actual - volts) > max(self.VOLTAGE_RESOLUTION, volts * 1e-4):
            raise InstrumentError(f"CH{channel} voltage asked {volts}, holds {actual}")
        return actual

    def set_current(self, channel: int, amps: float, *, clamp: bool = False) -> float:
        limit = self.limits(channel)[1]
        if not 0.0 <= amps <= limit:
            if not clamp:
                raise ValueError(f"CH{channel} current {amps} A outside 0..{limit} A")
            amps = min(max(amps, 0.0), limit)
        self.write(f":SOURce{channel}:CURRent {amps:.4f}")
        actual = self._read_back(f":SOURce{channel}:CURRent?")
        if abs(actual - amps) > max(self.CURRENT_RESOLUTION, amps * 1e-4):
            raise InstrumentError(f"CH{channel} current asked {amps}, holds {actual}")
        return actual

    def apply(self, channel: int, volts: float, amps: float) -> tuple[float, float]:
        """Set voltage and current in one command (``:APPLy``), then read them back."""
        v_limit, i_limit = self.limits(channel)
        if not 0.0 <= volts <= v_limit:
            raise ValueError(f"CH{channel} voltage {volts} V outside 0..{v_limit} V")
        if not 0.0 <= amps <= i_limit:
            raise ValueError(f"CH{channel} current {amps} A outside 0..{i_limit} A")
        self.write(f":APPLy {self._ch(channel)},{volts:.4f},{amps:.4f}")
        return (self.voltage(channel), self.current(channel))

    def _read_back(self, query: str) -> float:
        return self.transport.query_float(query)

    def voltage(self, channel: int) -> float:
        return self.transport.query_float(f":SOURce{channel}:VOLTage?")

    def current(self, channel: int) -> float:
        return self.transport.query_float(f":SOURce{channel}:CURRent?")

    def setpoint(self, channel: int) -> tuple[float, float]:
        return (self.voltage(channel), self.current(channel))

    # -- output ------------------------------------------------------------
    def output(self, channel: int, on: bool) -> None:
        self.write(f":OUTPut {self._ch(channel)},{'ON' if on else 'OFF'}")

    def output_state(self, channel: int) -> bool:
        return self.transport.query_bool(f":OUTPut:STATe? {self._ch(channel)}")

    def outputs_off(self) -> None:
        """Turn every channel off — call this in ``finally`` of any test."""
        for channel in self.CHANNELS:
            self.output(channel, False)

    def mode(self, channel: int) -> str:
        """``CV`` or ``CC``: the loop that currently regulates the output."""
        return self.query(f":OUTPut:MODE? {self._ch(channel)}").upper()

    # -- protection --------------------------------------------------------
    def set_ovp(self, channel: int, volts: float, *, enable: bool = True) -> None:
        limit, _ = self.limits(channel)
        if not 0.0 < volts <= limit * 1.1:
            raise ValueError(
                f"CH{channel} OVP {volts} V outside 0..{limit * 1.1:.2f} V"
            )
        self.write(f":OUTPut:OVP:VALue {self._ch(channel)},{volts:.4f}")
        self.write(f":OUTPut:OVP:STATe {self._ch(channel)},{'ON' if enable else 'OFF'}")

    def ovp_level(self, channel: int) -> float:
        return self.transport.query_float(f":OUTPut:OVP:VALue? {self._ch(channel)}")

    def set_ocp(self, channel: int, amps: float, *, enable: bool = True) -> None:
        limit = self.limits(channel)[1]
        if not 0.0 < amps <= limit * 1.1:
            raise ValueError(f"CH{channel} OCP {amps} A outside 0..{limit * 1.1:.2f} A")
        self.write(f":OUTPut:OCP:VALue {self._ch(channel)},{amps:.4f}")
        self.write(f":OUTPut:OCP:STATe {self._ch(channel)},{'ON' if enable else 'OFF'}")

    def ocp_level(self, channel: int) -> float:
        return self.transport.query_float(f":OUTPut:OCP:VALue? {self._ch(channel)}")

    def ovp_enabled(self, channel: int) -> bool:
        return self.transport.query_bool(f":OUTPut:OVP:STATe? {self._ch(channel)}")

    def ocp_enabled(self, channel: int) -> bool:
        return self.transport.query_bool(f":OUTPut:OCP:STATe? {self._ch(channel)}")

    def protection_tripped(self, channel: int) -> tuple[bool, bool]:
        """(ovp, ocp) latched flags of the channel."""
        ch = self._ch(channel)
        ovp = self.query(f":OUTPut:OVP:QUES? {ch}").upper() == "YES"
        ocp = self.query(f":OUTPut:OCP:QUES? {ch}").upper() == "YES"
        return (ovp, ocp)

    def clear_protection(self, channel: int) -> None:
        ch = self._ch(channel)
        self.write(f":OUTPut:OVP:CLEAR {ch}")
        self.write(f":OUTPut:OCP:CLEAR {ch}")

    # -- measurement -------------------------------------------------------
    def measure(self, channel: int) -> Measurement:
        raw = self.query(f":MEASure:ALL? {self._ch(channel)}")
        parts = [float(part) for part in raw.replace(",", " ").split()]
        if len(parts) < 3:
            raise InstrumentError(f"unexpected :MEASure:ALL? reply: {raw!r}")
        return Measurement(*parts[:3])

    def measure_voltage(self, channel: int) -> float:
        return self.transport.query_float(f":MEASure:VOLTage? {self._ch(channel)}")

    def measure_current(self, channel: int) -> float:
        return self.transport.query_float(f":MEASure:CURRent? {self._ch(channel)}")

    # -- sense -------------------------------------------------------------
    def sense(self, channel: int, on: bool) -> None:
        self.write(f":OUTPut:SENSe {self._ch(channel)},{'ON' if on else 'OFF'}")

    # -- safety ------------------------------------------------------------
    @contextlib.contextmanager
    def outputs_disabled(self) -> Iterator[Dp832]:
        """Guarantee that all outputs are off when the block exits."""
        try:
            yield self
        finally:
            with contextlib.suppress(ScpiError):
                self.outputs_off()


# --------------------------------------------------------------------------- #
# DL3031A
# --------------------------------------------------------------------------- #
class Dl3031A(RigolDevice):
    """Rigol DL3031A electronic load: 150 V, 60 A, 350 W, one channel."""

    model_marker = "DL3"

    MODES: ClassVar[dict[str, str]] = {
        "CC": "CURRent",
        "CV": "VOLTage",
        "CR": "RESistance",
        "CW": "POWEr",
    }
    MAX_VOLTAGE = 150.0
    MAX_CURRENT = 60.0
    MAX_POWER = 350.0

    @classmethod
    def _prefix(cls, mode: str) -> str:
        try:
            return cls.MODES[mode]
        except KeyError as exc:
            raise ValueError(
                f"mode must be one of {sorted(cls.MODES)}, got {mode!r}"
            ) from exc

    # -- input -------------------------------------------------------------
    def input(self, on: bool) -> None:
        self.write(f":INPut {'ON' if on else 'OFF'}")

    def input_state(self) -> bool:
        return self.transport.query_bool(":INPut?")

    # -- mode --------------------------------------------------------------
    def mode(self) -> str:
        raw = self.query(":SOURce:FUNCtion?").strip().upper()
        for short, long in self.MODES.items():
            if raw.startswith(long.upper()):
                return short
        return raw

    def function_mode(self) -> str:
        """What currently drives the input: ``FIX``, ``LIST``, ``WAV``, ``BATT``, ``OCP``, ``OPP``.

        ``WAV`` means the front panel sits on the waveform screen and the input
        follows the waveform, not the static setpoints. The query keeps
        answering ``WAV`` even after ``:SOUR:FUNC:MODE FIX`` until the operator
        leaves that screen, so treat a non-``FIX`` answer as a warning.
        """
        return self.query(":SOURce:FUNCtion:MODE?").strip().upper()

    def ensure_fixed_mode(self) -> str:
        """Ask for fixed regulation and report what the instrument says."""
        self.write(":SOURce:FUNCtion:MODE FIXed")
        return self.function_mode()

    def set_mode(self, mode: str) -> None:
        """Switch CC/CV/CR/CW. Range changes on this firmware need the input off."""
        key = mode.upper()
        if key not in self.MODES:
            raise ValueError(f"mode must be one of {sorted(self.MODES)}, got {mode!r}")
        self.write(f":SOURce:FUNCtion {self.MODES[key]}")
        actual = self.mode()
        if actual != key:
            raise InstrumentError(f"asked for mode {key}, instrument reports {actual}")

    # -- levels ------------------------------------------------------------
    def set_level(
        self, value: float, mode: str | None = None, *, clamp: bool = False
    ) -> float:
        key = (mode or self.mode()).upper()
        self._prefix(key)
        ceiling = {
            "CC": self.MAX_CURRENT,
            "CV": self.MAX_VOLTAGE,
            "CR": 15000.0,
            "CW": self.MAX_POWER,
        }[key]
        if not 0.0 <= value <= ceiling:
            if not clamp:
                raise ValueError(f"{key} level {value} outside 0..{ceiling}")
            value = min(max(value, 0.0), ceiling)
        self.write(f":SOURce:{self._prefix(key)}:LEVel {value:.4f}")
        self.raise_on_error(f"{key} level {value}")
        return self.level(key)

    def level(self, mode: str | None = None) -> float:
        key = (mode or self.mode()).upper()
        return self.transport.query_float(f":SOURce:{self._prefix(key)}:LEVel?")

    # -- measurement -------------------------------------------------------
    def measure(self) -> Measurement:
        volts = self.transport.query_float(":MEASure:VOLTage?")
        amps = self.transport.query_float(":MEASure:CURRent?")
        watts = self.transport.query_float(":MEASure:POWEr?")
        return Measurement(voltage=volts, current=amps, power=watts)

    def measure_voltage(self) -> float:
        return self.transport.query_float(":MEASure:VOLTage?")

    def measure_current(self) -> float:
        return self.transport.query_float(":MEASure:CURRent?")

    def measure_power(self) -> float:
        return self.transport.query_float(":MEASure:POWEr?")

    # -- limits and protections -------------------------------------------
    # The DL3000 has no separate "protection level" command: in every static
    # mode the voltage/current limits (VLIM/ILIM) are what the hardware trips
    # on, and a trip switches the input off. The OCP/OPP test modes of the
    # front panel are documented, but the manufacturer states they do not work
    # over the remote interface.
    def set_limits(
        self, volts: float, amps: float, mode: str | None = None
    ) -> tuple[float, float]:
        """Set the mode's voltage and current limits (the real trip points)."""
        key = (mode or self.mode()).upper()
        if not 0.0 <= volts <= 155.0:
            raise ValueError(f"voltage limit {volts} V outside 0..155 V")
        if not 0.0 <= amps <= 70.0:
            raise ValueError(f"current limit {amps} A outside 0..70 A")
        prefix = self._prefix(key)
        self.write(f":SOURce:{prefix}:VLIM {volts:.4f}")
        self.write(f":SOURce:{prefix}:ILIM {amps:.4f}")
        return self.limits(key)

    def limits(self, mode: str | None = None) -> tuple[float, float]:
        prefix = self._prefix((mode or self.mode()).upper())
        volts = self.transport.query_float(f":SOURce:{prefix}:VLIM?")
        amps = self.transport.query_float(f":SOURce:{prefix}:ILIM?")
        return (volts, amps)

    def set_von(self, volts: float, mode: str | None = None) -> float:
        """Start voltage (CC only): below it the load draws no current at all."""
        key = (mode or self.mode()).upper()
        if key != "CC":
            raise ValueError(
                f"Von exists only in CC mode on this firmware, not in {key}"
            )
        if not 0.0 <= volts <= 150.0:
            raise ValueError(f"Von {volts} V outside 0..150 V")
        self.write(f":SOURce:CURRent:VON {volts:.4f}")
        return self.von("CC")

    def von(self, mode: str | None = None) -> float:
        key = (mode or self.mode()).upper()
        if key != "CC":
            raise ValueError(
                f"Von exists only in CC mode on this firmware, not in {key}"
            )
        return self.transport.query_float(":SOURce:CURRent:VON?")

    def questionable(self) -> int:
        """Condition register; bit ``8192`` means protection shutdown."""
        return self.transport.query_int(":STATus:QUEStionable:CONDition?")

    def events(self) -> int:
        """Event register (reading clears the latched bits)."""
        return self.transport.query_int(":STATus:QUEStionable:EVENt?")

    # -- safety ------------------------------------------------------------
    @contextlib.contextmanager
    def input_disabled(self) -> Iterator[Dl3031A]:
        """Guarantee that the input is off when the block exits."""
        try:
            yield self
        finally:
            with contextlib.suppress(ScpiError):
                self.input(False)


# --------------------------------------------------------------------------- #
# bench helpers
# --------------------------------------------------------------------------- #
@dataclass
class SweepPoint:
    """One row of a supply sweep."""

    setpoint: float
    measured: Measurement
    timestamp: float = field(default_factory=time.time)


def sweep_supply(
    psu: Dp832,
    channel: int,
    voltages: Sequence[float],
    *,
    settle: float = 0.3,
    output_on: bool = True,
) -> list[SweepPoint]:
    """Step the supply through ``voltages`` and record what the channel reports.

    The caller is responsible for the load condition (an electronic load, a
    resistor, or the device under test). Every step waits ``settle`` seconds
    before the reading, which is enough for the DP832 metering to follow.
    """
    rows: list[SweepPoint] = []
    with psu.outputs_disabled():
        for volts in voltages:
            psu.set_voltage(channel, volts)
            psu.output(channel, True)
            time.sleep(settle)
            rows.append(SweepPoint(setpoint=volts, measured=psu.measure(channel)))
            psu.output(channel, False)
    return rows
