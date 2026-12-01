---
name: ha-i18n
description: Тексты для пользователя — strings.json, translations/en.json и ru.json, ключи сущностей, issue, ошибок; правила hassfest и кеш переводов. Использовать при любом новом тексте, который увидит пользователь.
---

# Тексты и переводы

## Когда применять

Новая сущность, ошибка, ремонт, поле мастера или правка существующего текста.

## Порядок

1. Источник — `strings.json`; `translations/en.json` и `ru.json` обязаны содержать тот же набор ключей.
2. Ключи — слаги `[a-z0-9-_]+`; проверка локально: `tools/check_marketplace.py` и тест на слаги.
3. Имена сущностей — `translation_key` и подстановка канала; состояния перечислений — `state.<значение>`,
   где значение тоже слаг.
4. Issue: `title` обязателен, тело — либо `description`, либо `fix_flow`, но не оба.
5. Ошибки — `exceptions.<ключ>` и `config.error.<ключ>`; подстановки `{name}` одинаковы во всех файлах.
6. Проверка: `scripts/check_translations.py` (паритет ключей и подстановок) плюс
   `tools/check_marketplace.py` (правила hassfest).

## Грабли

- Значение enum в верхнем регистре (`N`, `E`, `O`) перевести нельзя: hassfest требует слаг — делайте
  значения слагами (`none`, `odd`, `even`).
- `description` и `fix_flow` у одного issue — красный hassfest «two or more values in the same group of
  exclusion 'fixable'».
- Home Assistant держит переводы в браузере: после обновления пользовательской интеграции виден старый
  текст или ключ вместо текста — нужна жёсткая перезагрузка страницы.
- Подстановка, добавленная в один файл и забытая в другом, ломает отображение; проверяется паритетом.

## Ссылки

- `conventions/localization`, `docs/ha-behaviour.md`, `tools/check_marketplace.py`.
