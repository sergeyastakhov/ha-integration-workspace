# HomeAssistantDev

[![ci](https://github.com/sergeyastakhov/ha-integration-workspace/actions/workflows/ci.yml/badge.svg)](https://github.com/sergeyastakhov/ha-integration-workspace/actions/workflows/ci.yml)

Рабочая область для разработки интеграций устройств для
[Home Assistant](https://www.home-assistant.io/) и библиотек протоколов к ним.

Здесь живут **правила и сквозные требования**, по которым делается любая интеграция. Код самих
интеграций и библиотек разрабатывается в этой же папке, но публикуется в отдельных репозиториях —
по одному на компонент, как требует Marketplace.

- Правила проекта: [`AGENTS.md`](AGENTS.md) — обязательны для людей и агентов.
- Сквозные требования: [`openspec/specs/conventions/`](openspec/specs/conventions/) — 12
  возможностей, от владения соединением до порядка выпуска.

## Из чего состоит работа

| Часть | Где | Репозиторий |
|---|---|---|
| Правила и общие требования | `AGENTS.md`, `openspec/specs/conventions/` | этот |
| Инструменты разработки | `tools/` | этот |
| Интеграция `mtdx62` | `integrations/mtdx62/` | [`ha-mtdx62`](https://github.com/sergeyastakhov/ha-mtdx62) |
| Библиотека MTDx62 | `libraries/mtdx62-modbus-library/` | [`mtdx62-modbus-library`](https://github.com/sergeyastakhov/mtdx62-modbus-library) |
| Интеграция `eletechsup` | `integrations/eletechsup/` | [`ha-eletechsup`](https://github.com/sergeyastakhov/ha-eletechsup) |
| Библиотека Eletechsup | `libraries/eletechsup-modbus-library/` | [`eletechsup-modbus-library`](https://github.com/sergeyastakhov/eletechsup-modbus-library) |
| Умение `lab-bench` | `.agents/skills/lab-bench/` | [`lab-bench-skill`](https://github.com/sergeyastakhov/lab-bench-skill) |

Папки `integrations/` и `libraries/` в этот репозиторий не входят: они перечислены в `.gitignore`,
а их содержимое живёт в собственных репозиториях. Скрипт
[`tools/publish.py`](tools/publish.py) переносит папку рабочей области в её репозиторий.

## Лабораторный стенд

Для задач, где нужно управлять питанием испытуемого устройства, в рабочей области есть умение
[`lab-bench`](.agents/skills/lab-bench/SKILL.md): SCPI-драйверы, справочники команд и рецепты
для источников питания DP800/DP800A, электронных нагрузок DL3000 и осциллографов MSO5000 (на
стенде DP832, DL3031A и MSO5074) — развёртки напряжения, поведение на ограничении тока,
ступенчатая нагрузка, калибровка и поверка сенсоров, длительные прогоны. К интеграциям Home
Assistant это умение отношения не имеет.

Умение живёт отдельным репозиторием
[`lab-bench-skill`](https://github.com/sergeyastakhov/lab-bench-skill): `.agents/skills/lab-bench/` —
это его клон, и в этот репозиторий он не входит (как `integrations/` и `libraries/`). Правка
драйвера или справочника — обычный коммит и `git push` в клоне, обновление —
`git -C .agents/skills/lab-bench pull --ff-only`. Change в OpenSpec для навыка не нужен.

Подключение в другой рабочей области — одна команда: корень репозитория совпадает с корнем навыка,
поэтому `SKILL.md` оказывается прямо в `.agents/skills/lab-bench/`, а `scripts/`, `references/`,
`config/` и `docs/` — рядом.

```powershell
git clone https://github.com/sergeyastakhov/lab-bench-skill.git .agents/skills/lab-bench
```

Требования к раскладке навыка — `conventions/skill-packaging`.

## Как начать новую интеграцию

1. Прочитайте [`AGENTS.md`](AGENTS.md) — процесс, технические правила, путь к Core.
2. Проверьте, что домен свободен: его нет в `homeassistant/components/` Core и в каталоге
   Marketplace. Одна интеграция обслуживает несколько моделей одного производителя или протокола;
   новая интеграция нужна при другом протоколе или другой экосистеме.
3. Проверьте, какие сквозные требования уже покрывают ваш случай — особенно
   [`modbus-setup`](openspec/specs/conventions/modbus-setup/spec.md) и
   [`modbus-transport`](openspec/specs/conventions/modbus-transport/spec.md). Не переписывайте их
   у себя: в спецификации интеграции остаётся только специфика устройства.
4. Если правило нужно новое и оно пригодится другим интеграциям, поднимите его в
   `openspec/specs/conventions/` отдельным изменением. Частную формулировку из `AGENTS.md` при
   этом удалите.
5. Создайте `integrations/<domain>/` со своим корнем `openspec/`: три обязательные темы —
   подключение, сущности, диагностика. Затем протокол в отдельную библиотеку
   `libraries/<name>-library/`, а в интеграции останется связка с Home Assistant.
6. Перед выпуском пройдите проверку на живом Home Assistant по
   [`live-verification`](openspec/specs/conventions/live-verification/spec.md): список проверок
   лежит в `docs/live-check.md` интеграции, а отчёты — в `docs/live-checks/`.

## Как доработать существующую

Папка компонента уже лежит в рабочей области, поэтому работа идёт как обычно: изменение в его
корне OpenSpec, код, тесты, `quality_scale.yaml`. Каждый компонент — собственный клон своего
репозитория, так что коммит и отправка делаются в его папке:

```bash
cd integrations/eletechsup        # или libraries/eletechsup-modbus-library
git status
git commit -am "Explain a port held by a YAML setup (add-...)"
git push origin main
```

Скрипт `tools/publish.py` остаётся для первичного переноса папки, у которой ещё нет клона:

```bash
python tools/publish.py list
python tools/publish.py ha-mtdx62 --message "Explain a port held by a YAML setup"
```

Релиз (тег, заметки, PyPI) выполняют workflow в репозитории компонента; перед тегом интеграции
стоит прогнать `python tools/release.py check integrations/<domain>`.

## Требования и изменения

Три корня OpenSpec, три уровня требований:

- `openspec/` — сквозные требования, общие для всех интеграций и библиотек;
- `integrations/<domain>/openspec/` — требования конкретной интеграции;
- `libraries/<name>/openspec/` — контракт конкретной библиотеки.

Команды выполняются в каталоге нужного корня: CLI берёт ближайший `openspec/`.

```bash
openspec list --specs
openspec validate --specs
openspec new change "add-something"
openspec validate "add-something" --strict
openspec archive "add-something" --yes
```

Правило, найденное на одном устройстве, живёт сначала в корне интеграции, а когда становится ясно,
что оно общее, — поднимается в `openspec/specs/conventions/` и из локальных правил удаляется.
Именно так появились `modbus-setup`, `config-flow-errors` и `live-verification`.

## Лицензия

MIT, см. [`LICENSE`](LICENSE). Код интеграций и библиотек лицензируется в их репозиториях.
