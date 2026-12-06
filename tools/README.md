# tools

Вспомогательные скрипты рабочей области. Не публикуются в PyPI и не входят ни в одну
интеграцию: это инструменты разработки.

## publish.py

Публикует компонент рабочей области в его собственный репозиторий GitHub.

```bash
python tools/publish.py list
python tools/publish.py ha-mtdx62 --message "Add the live check checklist" --dry-run
python tools/publish.py ha-mtdx62 --message "Add the live check checklist"
```

Что делает:

1. находит компоненты сам: `integrations/<domain>` → `ha-<domain>`, `libraries/<name>` → `<name>`;
2. клонирует репозиторий в `.scratch/repos/<repo>` или обновляет его через `--ff-only`;
3. приводит рабочее дерево клона к содержимому папки рабочей области;
4. делает обычный коммит и отправляет его в `main`.

Опубликованная история не переписывается: ни `--force`, ни пересоздания коммитов. Если в клоне
есть коммит, который не уехал (например, тогда не было токена), следующий запуск его отправит, а
не сообщит «нечего публиковать».

Токен берётся из `GITHUB_TOKEN` или `GH_TOKEN` и не попадает в командную строку: git получает его
через переменные окружения `GIT_CONFIG_*`. Владелец репозитория — `GITHUB_OWNER`, по умолчанию
`sergeyastakhov`; автор коммита — `GIT_AUTHOR_NAME` и `GIT_AUTHOR_EMAIL`.

## flow_schema.py

Показывает форму шага так, как её читает фронтенд Home Assistant: `default`, современные опции
селектора и устаревший список, из которого фронтенд берёт первое значение.

```bash
python tools/flow_schema.py custom_components.eletechsup.config_flow:_user_schema
python tools/flow_schema.py custom_components.eletechsup.config_flow:_user_schema --json
```

Запускается в окружении с Home Assistant. Правило: `conventions/config-flow-defaults`.

## release.py

Проверяет релиз до создания тега: версия совпадает с манифестом, файл заметок на тег есть, отчёт
живой проверки есть (или релиз — pre-release), тег ещё не занят. Печатает команды владельцу и сам
их не выполняет.

```bash
python tools/release.py check integrations/eletechsup
python tools/release.py check integrations/eletechsup --print-commands
python tools/release.py check integrations/eletechsup --pre-release
```

Правила: `conventions/marketplace-packaging`, `conventions/live-verification`.

## check_marketplace.py

Локальная часть проверок каталога: ключи и порядок манифеста, паритет переводов и правила ключей,
размеры брендовых изображений, статусы `quality_scale.yaml`.

```bash
python tools/check_marketplace.py integrations/eletechsup
```

Нужен `PyYAML` (файл качества — YAML); размеры PNG читаются из заголовка, `Pillow` не нужен.
Правила: `conventions/marketplace-packaging`, `conventions/localization`,
`conventions/development-tools`.

## live_check.py

Создаёт скелет отчёта живой проверки из разделов `docs/live-check.md`; существующий отчёт не
перезаписывает.

```bash
python tools/live_check.py new integrations/eletechsup --version 0.1.3
```

Правило: `conventions/live-verification`.

## check_text.py

Проверяет, что текстовые файлы в UTF-8 без BOM и с LF, не содержат `U+FFFD`, а временные файлы не
попали в индекс. Файл, который перестал быть UTF-8, называется, а не пропускается; двоичные файлы
по расширению и по нулевому байту не проверяются.

```bash
python tools/check_text.py                 # что git сохранит (индекс)
python tools/check_text.py --staged        # то же, явно для pre-commit
python tools/check_text.py --working-tree  # отслеживаемые файлы на диске, включая несохранённое
python tools/check_text.py --paths .       # обход каталога
```

В режиме `--working-tree` CRLF не считается проблемой: checkout может материализовать его, а git
хранит LF благодаря `.gitattributes`; индекс и CI проверяют настоящий текст. BOM, не-UTF-8 и `U+FFFD`
ловятся в обоих режимах.

В репозитории интеграции лежит копия в `scripts/check_text.py`: у него нет доступа к `tools/`
рабочей области, а проверка нужна там, где меняются файлы. Правило:
`conventions/workspace-file-safety`.

## text_edit.py

Безопасные правки текста вместо конвейера оболочки: строгий UTF-8, LF, атомарная запись, проверка
числа совпадений. Без `--write` — только план.

```bash
python tools/text_edit.py replace docs/file.md "старое" "новое" --write
python tools/text_edit.py replace tasks.md "- [ ]" "- [x]" --all --write
python tools/text_edit.py toggle-tasks openspec/changes/x/tasks.md --write
python tools/text_edit.py normalize docs/file.md --write
python tools/text_edit.py verify docs/file.md
python tools/text_edit.py recover docs/file.md --from cp1251 --write
```

BOM и CRLF по умолчанию считаются ошибкой; `normalize` явно переписывает файл в UTF-8 с LF, а
`--normalize` у `replace`/`toggle-tasks` разрешает вход с BOM/CRLF. `recover` отменяет round trip,
который оставляет PowerShell после чтения UTF-8 как cp1251.

Файл `.check-text-ignore` в корне репозитория перечисляет пути, которые сохраняют исходную
кодировку (например, вендорские исходники); `check_text.py` сообщает, сколько файлов пропущено.

## install_hooks.py

Ставит `.git/hooks/pre-commit`, который запускает `check_text.py --staged` (или
`scripts/check_text.py` в репозитории компонента). Чужой hook не перезаписывается без `--force`.

```bash
python tools/install_hooks.py
python tools/install_hooks.py --force
```

## winshim/

Заглушки `fcntl`, `resource` и плагин, отключающий сокет-запрет, — без них тестовый харнесс Home
Assistant не загружается на Windows. Как запускать — `tools/winshim/README.md`; правило —
`conventions/test-platform-matrix`.

## tests/

Тесты инструментов: чистые функции, без сети и без Home Assistant.

```bash
python -m pytest tools/tests -q
```

## Что здесь не лежит

Релизы (теги, заметки, публикация на PyPI) выполняют workflow в репозиториях компонентов:
`.github/workflows/publish.yml` библиотеки и `.github/workflows/ci.yml` интеграции. Локальные
черновики держите в `.scratch/`, в репозиторий рабочей области они не попадают.
