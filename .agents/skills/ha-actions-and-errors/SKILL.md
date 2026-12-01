---
name: ha-actions-and-errors
description: Сервисы (actions) и ошибки, видимые пользователю — регистрация, схемы, ServiceValidationError и HomeAssistantError с переводами. Использовать, когда интеграция получает действия или когда текст ошибки показывается невнятно.
---

# Действия и ошибки

## Когда применять

Появился сервис, пользователю нужен выбор канала или значения из действия, ошибка устройства уходит в
лог вместо интерфейса.

## Порядок

1. Actions регистрируются в `async_setup`, а не в `async_setup_entry`: они существуют без записей.
2. Схема входа — `voluptuous`/`probatio`, `services.yaml` с `fields` и `target`, иконки — в `icons.json`.
3. Ошибки: пользовательский ввод — `ServiceValidationError`, отказ устройства — `HomeAssistantError`.
   Оба с `translation_domain` и `translation_key`, подстановки — именованные, `str(err)` в placeholder
   не передаётся.
4. Чувствительное действие (сброс, запись параметров связи) — `async_register_admin_service`.
5. Ответ — `SupportsResponse.OPTIONAL`, если действие возвращает данные.
6. Ключи ошибок в `strings.json` → `exceptions.<key>`, затем `translations/*.json`.

## Грабли

- `translation_domain` по умолчанию — домен интеграции; при переезде в Core ключи едут вместе со
  строками, поэтому имена ключей не должны повторять английский текст.
- Ошибка в действии не должна оставлять интеграцию в неопределённом состоянии: сначала запись, потом
  опрос-подтверждение, при отказе — исключение с тем, что просили и что получили.
- Пустой `services.yaml` без `fields` ломает UI выбора цели: цель описывается `target`.

## Ссылки

- `conventions/localization`, `conventions/config-flow-errors`.
