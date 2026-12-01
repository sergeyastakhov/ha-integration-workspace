---
name: ha-integration-scaffold
description: Скелет репозитория интеграции — manifest, hacs.json, workflows, quality_scale, README, лицензия. Использовать при создании новой интеграции или приведении существующей к правилам Marketplace.
---

# Скелет репозитория интеграции

## Когда применять

Новая интеграция, перенос компонента в отдельный репозиторий, подготовка к первому релизу.

## Состав

```
custom_components/<domain>/{__init__,config_flow,const,coordinator,entity,diagnostics}.py
custom_components/<domain>/{manifest.json,hacs.json,strings.json,icons.json,quality_scale.yaml}
custom_components/<domain>/translations/{en,ru}.json
custom_components/<domain>/brand/{icon,icon@2x,logo,logo@2x}.png
tests/  docs/{live-check.md,live-checks/,releases/}  README.md  LICENSE  pyproject.toml
.github/workflows/{ci,hassfest,hacs}.yml
```

## Порядок

1. Проверить домен: его нет в `homeassistant/components/` и в каталоге Marketplace
   (`conventions/marketplace-packaging`).
2. `manifest.json`: обязательные ключи, точные пины, `version` SemVer, `quality_scale`, `loggers` с
   именем библиотеки и бэкенда (`tools/check_marketplace.py` проверяет).
3. `hacs.json`: имя и минимальная версия Home Assistant — ровно та, что проверена
   (`conventions/dependency-and-test-stack`).
4. CI: hassfest, HACS action, ruff, mypy strict, pytest с покрытием, импорт библиотеки из корня
   репозитория, `tools/check_text.py`.
5. `quality_scale.yaml` — по фактическому состоянию правил, каждый `exempt` с причиной.
6. README: описание, модели, установка через Marketplace, параметры настройки, обновление данных,
   известные ограничения, устранение неполадок, удаление.

## Грабли

- HACS требует `categories` в манифесте, иначе красный action; набор берётся из списка Home Assistant.
- Бренд-изображения: иконка 256×256 и 512×512, логотип с короткой стороной 128–256 (и 256–512 у `@2x`).
- `hassfest` не проверяет `quality_scale.yaml` кастомных интеграций — нужен свой тест.
- Пустой `homeassistant` в `hacs.json` не мешает установке, но обещает непроверенное.

## Ссылки

- `conventions/marketplace-packaging`, `conventions/dependency-and-test-stack`,
  `conventions/repository-checklist`, `conventions/test-platform-matrix`.
