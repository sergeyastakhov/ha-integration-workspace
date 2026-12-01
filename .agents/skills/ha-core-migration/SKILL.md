---
name: ha-core-migration
description: Перенос интеграции из Marketplace в Home Assistant Core — чек-лист «Does it belong in core», разбиение на маленькие PR, бренды, переводы, документация. Использовать, когда интеграция созрела для заявки в Core.
---

# Перенос в Core

## Когда применять

Интеграция стабильна, покрыта тестами, tier Silver и выше, есть запрос на включение в Core.

## Порядок

1. Проверить «Does it belong in core»: устройство продаётся, а не один экземпляр; протокол
   поддерживается; интеграция не дублирует существующую.
2. Пройти Development checklist Core: лицензия, `codeowners`, бренды, документация на
   home-assistant.io, тесты в стиле `tests/components/<domain>`.
3. Первый PR — маленький: config flow и базовые сущности, без диагностики и ремонтов. Дальше —
   отдельными PR.
4. Перенос: `brand/` → `home-assistant/brands` (`core_integrations/<domain>/`), переводы — только
   `strings.json` (Lokalise), из манифеста убрать `version` и `issue_tracker`, зависимости — в
   `package_constraints.txt`/`requirements_all.txt`.
5. После открытия PR не переписывать запушенные коммиты: правки — новыми коммитами.

## Грабли

- Кастомная интеграция пишется «под Core» с первого дня, иначе перенос — переписывание: см.
  `quality_scale.yaml`, `strings.json`, отсутствие `hass.data`, `entry.runtime_data`.
- Диагностика и ремонты в Core включаются не сразу: их правила Gold, но PR их не ждёт.
- `documentation` и `issue_tracker` в манифесте Core не нужны — их место занимает документация на сайте.

## Ссылки

- `conventions/marketplace-packaging`, `conventions/quality-scale-audit` (правила),
  `ha-quality-scale-audit`.
