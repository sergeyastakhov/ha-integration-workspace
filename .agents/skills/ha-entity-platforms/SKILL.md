---
name: ha-entity-platforms
description: Платформы сущностей — sensor, binary_sensor, switch, number, select, button и другие, их device_class, единицы, категории и состояние по умолчанию. Использовать при добавлении сущности или споре о её типе.
---

# Платформы сущностей

## Когда применять

Новая сущность, смена платформы, выбор `device_class`/`state_class`/единиц, сущность «не того типа».

## Порядок

1. Начинать с вопроса «что это за величина»: состояние, измерение, настройка или действие. Ответ задаёт
   платформу быстрее, чем список доступных платформ.
2. Описания — `EntityDescription` с `value_fn`, одна таблица на платформу; не копировать классы.
3. `device_class` брать из `homeassistant.components.<platform>.const`, а не из `homeassistant.const`:
   `SwitchDeviceClass` живёт в `components.switch.const`.
4. Единицы — `UnitOfTime`, `UnitOfDuration` из `homeassistant.const`; в `native_*` — родные единицы
   устройства, в `suggested_*` — привычные пользователю.
5. Категория: настройка — `EntityCategory.CONFIG`, служебное — `DIAGNOSTIC`, обычное состояние — без
   категории.
6. Редко нужное — `entity_registry_enabled_default=False`; параметр, который нужен единицам, не должен
   засорять интерфейс.
7. Перевод имени — `translation_key` из `strings.json`, иконка — `icons.json`.

## Грабли

- Сухой контакт — не `device_class`: `binary_sensor` без класса честнее, чем `door` или `motion`.
- Enum-сенсор: `device_class: enum` требует `options`, а значения enum в верхнем регистре перевести
  нельзя — значения делаются слагами.
- `native_step`/`native_max` числа: шаг берётся из профиля семейства, а не из головы.
- Если значение неизвестно, отдавайте `None` (сенсор покажет «неизвестно»), а не подставленное из
  записи.

## Ссылки

- `conventions/entity-identity`, `conventions/localization`, `conventions/diagnostics`.
