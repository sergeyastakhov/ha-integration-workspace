# Tasks

- [x] 1.1 Добавить требование «Минимальная версия Home Assistant равна проверенной» в
  `openspec/specs/conventions/dependency-and-test-stack/spec.md`
  [spec:conventions/dependency-and-test-stack#Минимальная версия Home Assistant равна проверенной]
- [x] 1.2 `AGENTS.md` (раздел 6): заменить частный пересказ смысла `homeassistant` ссылкой на
  требование, оставив в разделе только значение для этого проекта
  [infra]
- [x] 1.3 `integrations/eletechsup`, изменение `add-eletechsup-10ioaxx`: заменить пересказ правила в
  `design.md` §17 ссылкой на `conventions/dependency-and-test-stack`, оставив конкретные значения
  (2026.10.4, пин 0.13.375) и задачу 1.7 [infra]
- [x] 1.4 `integrations/mtdx62`: открыть в его корне изменение `align-minimum-ha-with-test-stack` и
  довести правило до кода — поднять `hacs.json` с 2026.10.0 до 2026.10.4, привести
  `openspec/config.yaml`, добавить проверку `hacs.json` против установленного Home Assistant, назвать
  влияние на канал обновлений в заметках релиза [infra]
