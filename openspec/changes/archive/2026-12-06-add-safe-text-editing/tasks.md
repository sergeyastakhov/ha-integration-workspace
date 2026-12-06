# Tasks

## 1. Инструмент

- [x] 1.1 `tools/text_edit.py`: `replace`, `toggle-tasks`, `verify`, `recover`; UTF-8 strict,
      атомарная запись, dry-run по умолчанию, проверка числа совпадений.
- [x] 1.2 `tools/check_text.py`: сообщать о не-UTF-8 и `U+FFFD`; режимы `--working-tree` и
      `--staged`; сохранить `--paths`.
- [x] 1.3 `tools/install_hooks.py`: идемпотентная установка pre-commit hook, `--force` для замены.
- [x] 1.4 `tools/README.md`: команды и правила.

## 2. Тесты

- [x] 2.1 Кириллица: замена и чекбоксы не меняют кодировку.
- [x] 2.2 BOM, CRLF, не-UTF-8, `U+FFFD` — `verify` и `check_text` падают и называют файл.
- [x] 2.3 Неверное число совпадений, dry-run, `recover` из cp1251.

## 3. Внедрение

- [x] 3.1 Установить hook в рабочей области и проверить `check_text.py --staged` на BOM-файле;
      запуск sh-hook внутри песочницы недоступен (`couldn't create signal pipe`), на живой машине
      hook ставится тем же скриптом.
- [x] 3.2 Проверить `python -m pytest tools/tests -q` и `python tools/check_text.py`.
