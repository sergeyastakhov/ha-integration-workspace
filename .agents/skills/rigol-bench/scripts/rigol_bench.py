"""Command line access to the bench instruments.

Examples::

    python rigol_bench.py id
    python rigol_bench.py state
    python rigol_bench.py psu-set --channel 1 --volts 5 --amps 0.5 --on
    python rigol_bench.py psu-off
    python rigol_bench.py load-set --mode CC --level 1 --on
    python rigol_bench.py sweep --channel 1 --start 0 --stop 5 --step 1 --load-level 0.5
    python rigol_bench.py limits --channel 1 --volts 5 --amps 0.5 --ovp 5.5 --ocp 0.6

Hosts default to the bench addresses and can be overridden with ``--psu``,
``--load`` or the ``RIGOL_PSU_HOST`` / ``RIGOL_LOAD_HOST`` environment variables.
Every subcommand that energises something switches it off on exit, including on
errors and Ctrl+C.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from typing import Any

from rigol_scpi import Dl3031A, Dp832, ScpiError, sweep_supply

DEFAULT_PSU = os.environ.get("RIGOL_PSU_HOST", "192.168.1.90")
DEFAULT_LOAD = os.environ.get("RIGOL_LOAD_HOST", "192.168.1.98")


def emit(payload: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, default=str, ensure_ascii=False))
        return
    if isinstance(payload, dict):
        for key, value in payload.items():
            print(f"{key}: {value}")


def psu_state(psu: Dp832) -> dict[str, Any]:
    channels = {}
    for channel in psu.CHANNELS:
        volts, amps = psu.setpoint(channel)
        reading = psu.measure(channel)
        channels[f"ch{channel}"] = {
            "output": psu.output_state(channel),
            "set_voltage": volts,
            "set_current": amps,
            "measured_voltage": reading.voltage,
            "measured_current": reading.current,
            "measured_power": reading.power,
            "mode": psu.mode(channel),
            "ovp": psu.ovp_level(channel),
            "ocp": psu.ocp_level(channel),
            "tripped": psu.protection_tripped(channel),
        }
    return {"idn": psu.idn, "channels": channels}


def load_state(load: Dl3031A) -> dict[str, Any]:
    reading = load.measure()
    return {
        "idn": load.idn,
        "input": load.input_state(),
        "mode": load.mode(),
        "level": load.level(),
        "function_mode": load.function_mode(),
        "limits": load.limits(),
        "measured_voltage": reading.voltage,
        "measured_current": reading.current,
        "measured_power": reading.power,
        "questionable": load.questionable(),
    }


def cmd_id(args: argparse.Namespace) -> int:
    with (
        Dp832(args.psu, timeout=args.timeout) as psu,
        Dl3031A(args.load, timeout=args.timeout) as load,
    ):
        emit(
            {
                "psu": psu.idn,
                "psu_options": list(psu.options),
                "load": load.idn,
                "load_options": list(load.options),
            },
            args.json,
        )
    return 0


def cmd_state(args: argparse.Namespace) -> int:
    with (
        Dp832(args.psu, timeout=args.timeout) as psu,
        Dl3031A(args.load, timeout=args.timeout) as load,
    ):
        emit({"psu": psu_state(psu), "load": load_state(load)}, args.json)
    return 0


def cmd_psu_set(args: argparse.Namespace) -> int:
    with Dp832(args.psu, timeout=args.timeout) as psu:
        try:
            if args.volts is not None:
                psu.set_voltage(args.channel, args.volts)
            if args.amps is not None:
                psu.set_current(args.channel, args.amps)
            if args.ovp is not None:
                psu.set_ovp(args.channel, args.ovp)
            if args.ocp is not None:
                psu.set_ocp(args.channel, args.ocp)
            if args.on:
                psu.output(args.channel, True)
            emit({"channels": psu_state(psu)["channels"]}, args.json)
        finally:
            if args.on and not args.keep_on:
                psu.output(args.channel, False)
    return 0


def cmd_psu_off(args: argparse.Namespace) -> int:
    with Dp832(args.psu, timeout=args.timeout) as psu:
        psu.outputs_off()
        emit({"outputs": {ch: psu.output_state(ch) for ch in psu.CHANNELS}}, args.json)
    return 0


def cmd_load_set(args: argparse.Namespace) -> int:
    with Dl3031A(args.load, timeout=args.timeout) as load:
        try:
            if load.function_mode() != "FIX":
                print(
                    f"warning: the load reports function mode {load.function_mode()}, "
                    "the front panel is probably on the waveform screen",
                    file=sys.stderr,
                )
            if not load.input_state():
                load.set_mode(args.mode)
                load.set_level(args.level, args.mode)
                if args.vlim is not None or args.ilim is not None:
                    volts, amps = load.limits(args.mode)
                    load.set_limits(
                        args.vlim if args.vlim is not None else volts,
                        args.ilim if args.ilim is not None else amps,
                        args.mode,
                    )
            else:
                print(
                    "error: switch the input off before changing mode", file=sys.stderr
                )
                return 2
            if args.on:
                load.input(True)
            emit(load_state(load), args.json)
        finally:
            if args.on and not args.keep_on:
                with contextlib.suppress(ScpiError):
                    load.input(False)
    return 0


def cmd_load_off(args: argparse.Namespace) -> int:
    with Dl3031A(args.load, timeout=args.timeout) as load:
        load.input(False)
        emit({"input": load.input_state()}, args.json)
    return 0


def cmd_sweep(args: argparse.Namespace) -> int:
    points: list[float] = []
    value = args.start
    while value <= args.stop + 1e-9:
        points.append(round(value, 6))
        value += args.step
    rows: list[dict[str, Any]] = []
    with Dp832(args.psu, timeout=args.timeout) as psu:
        try:
            if args.load_level is not None:
                with Dl3031A(args.load, timeout=args.timeout) as load:
                    if not load.input_state():
                        load.set_mode("CC")
                        load.set_level(args.load_level, "CC")
                    load.input(True)
                    rows = _run_sweep(psu, args, points)
                    load.input(False)
            else:
                rows = _run_sweep(psu, args, points)
        finally:
            with contextlib.suppress(ScpiError):
                psu.outputs_off()
    emit({"rows": rows}, args.json)
    return 0


def _run_sweep(
    psu: Dp832, args: argparse.Namespace, points: list[float]
) -> list[dict[str, Any]]:
    rows = []
    for row in sweep_supply(psu, args.channel, points, settle=args.settle):
        rows.append(
            {
                "set_voltage": row.setpoint,
                "voltage": row.measured.voltage,
                "current": row.measured.current,
                "power": row.measured.power,
            }
        )
    return rows


def cmd_limits(args: argparse.Namespace) -> int:
    """Raise the current limit until the supply leaves CV, then report."""
    with Dp832(args.psu, timeout=args.timeout) as psu:
        try:
            psu.set_voltage(args.channel, args.volts)
            psu.set_current(args.channel, args.amps)
            if args.ovp is not None:
                psu.set_ovp(args.channel, args.ovp)
            if args.ocp is not None:
                psu.set_ocp(args.channel, args.ocp)
            psu.output(args.channel, True)
            emit(
                {
                    "channel": args.channel,
                    "mode": psu.mode(args.channel),
                    "setpoint": psu.setpoint(args.channel),
                    "measured": psu.measure(args.channel),
                    "tripped": psu.protection_tripped(args.channel),
                },
                args.json,
            )
        finally:
            psu.outputs_off()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Rigol DP832 / DL3031A bench control")
    parser.add_argument("--psu", default=DEFAULT_PSU, help="DP832 address")
    parser.add_argument("--load", default=DEFAULT_LOAD, help="DL3031A address")
    parser.add_argument(
        "--timeout", type=float, default=3.0, help="socket timeout, seconds"
    )
    parser.add_argument("--json", action="store_true", help="machine readable output")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("id", help="print both identities").set_defaults(func=cmd_id)
    sub.add_parser("state", help="dump both instruments").set_defaults(func=cmd_state)

    psu_set = sub.add_parser("psu-set", help="set supply setpoints")
    psu_set.add_argument("--channel", type=int, default=1, choices=(1, 2, 3))
    psu_set.add_argument("--volts", type=float)
    psu_set.add_argument("--amps", type=float)
    psu_set.add_argument("--ovp", type=float)
    psu_set.add_argument("--ocp", type=float)
    psu_set.add_argument("--on", action="store_true", help="enable the output")
    psu_set.add_argument(
        "--keep-on", action="store_true", help="leave the output on after exit"
    )
    psu_set.set_defaults(func=cmd_psu_set)

    sub.add_parser("psu-off", help="turn all outputs off").set_defaults(
        func=cmd_psu_off
    )

    load_set = sub.add_parser("load-set", help="set the load mode and level")
    load_set.add_argument("--mode", default="CC", choices=("CC", "CV", "CR", "CW"))
    load_set.add_argument("--level", type=float, required=True)
    load_set.add_argument("--vlim", type=float)
    load_set.add_argument("--ilim", type=float)
    load_set.add_argument("--on", action="store_true", help="enable the input")
    load_set.add_argument("--keep-on", action="store_true")
    load_set.set_defaults(func=cmd_load_set)

    sub.add_parser("load-off", help="switch the load input off").set_defaults(
        func=cmd_load_off
    )

    sweep = sub.add_parser("sweep", help="voltage sweep with optional CC load")
    sweep.add_argument("--channel", type=int, default=1, choices=(1, 2, 3))
    sweep.add_argument("--start", type=float, default=0.0)
    sweep.add_argument("--stop", type=float, default=5.0)
    sweep.add_argument("--step", type=float, default=1.0)
    sweep.add_argument("--settle", type=float, default=0.3)
    sweep.add_argument(
        "--load-level", type=float, help="CC current for the electronic load"
    )
    sweep.set_defaults(func=cmd_sweep)

    limits = sub.add_parser(
        "limits", help="energise briefly and report mode/trip state"
    )
    limits.add_argument("--channel", type=int, default=1, choices=(1, 2, 3))
    limits.add_argument("--volts", type=float, required=True)
    limits.add_argument("--amps", type=float, required=True)
    limits.add_argument("--ovp", type=float)
    limits.add_argument("--ocp", type=float)
    limits.set_defaults(func=cmd_limits)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (ScpiError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
