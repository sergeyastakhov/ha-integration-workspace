# Proposal

## Why

Правка текста через PowerShell уже несколько раз портила кириллицу: `Get-Content`/`Set-Content`
перекодировали UTF-8 как cp1251, массовая замена чекбоксов в `tasks.md` и перезапись
`test_temperature.py` испортили файлы целиком. Правило в `workspace-file-safety` это запрещало, но
не было безопасного инструмента для массовых правок, а `tools/check_text.py` не замечал файл, который
перестал быть UTF-8, и проверял только индекс git.

## What Changes

- Добавить `tools/text_edit.py`: атомарные правки UTF-8 без BOM с проверкой числа совпадений,
  массовое снятие чекбоксов OpenSpec, проверка кодировки и восстановление после cp1251.
- Исправить `tools/check_text.py`: сообщать о не-UTF-8 и `U+FFFD`, уметь проверять рабочий каталог и
  staged-содержимое, а не только индекс по умолчанию.
- Добавить `tools/install_hooks.py` и локальный pre-commit hook, чтобы проверка срабатывала до
  коммита, а не только в CI.
- Уточнить `conventions/workspace-file-safety`: назвать запрещённые команды оболочки, требовать
  проверку сразу после записи и массовую правку только через инструмент.
- Тесты инструмента: кириллица, BOM, CRLF, не-UTF-8, неверное число совпадений, dry-run.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `workspace-file-safety`: безопасная правка, немедленная проверка и локальный hook.

## Impact

- `tools/text_edit.py`, `tools/check_text.py`, `tools/install_hooks.py`, `tools/tests/`.
- `tools/README.md`, `.git/hooks/pre-commit` (устанавливается локально, в репозиторий не входит).
- `openspec/specs/conventions/workspace-file-safety/spec.md`.
