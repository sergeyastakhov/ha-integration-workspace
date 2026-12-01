## 1. Правила

- [x] 1.1 `conventions/config-flow-defaults`: умолчание поля — обещание спецификации, утверждение о
  поле проверяется на фронтенде
  [spec:conventions/config-flow-defaults#Умолчание поля описано в спецификации]
- [x] 1.2 `conventions/ha-behaviour-facts`: проверенный факт с источником в `docs/ha-behaviour.md`
  [spec:conventions/ha-behaviour-facts#Проверенный факт о Home Assistant записывается]
- [x] 1.3 `conventions/development-tools`: мастер, релиз, каталог и отчёт проверяются инструментами
  [spec:conventions/development-tools#Мастер осматривается инструментом]
- [x] 1.4 `conventions/marketplace-packaging`: каталог живёт релизами [infra]
- [x] 1.5 `conventions/dependency-and-test-stack`: тест согласованности стека [infra]
- [x] 1.6 `conventions/test-platform-matrix`: Windows-шим в `tools/winshim/` [infra]
- [x] 1.7 `conventions/workspace-file-safety`: проверка кодировки и временных файлов в CI [infra]
- [x] 1.8 `conventions/live-verification`: снимки экрана и раздел «Стенд» [infra]

## 2. Инструменты

- [x] 2.1 `tools/flow_schema.py`: поля шага так, как их читает фронтенд
  [spec:conventions/development-tools#Мастер осматривается инструментом]
- [x] 2.2 `tools/release.py`: версия, заметки, отчёт, свободный тег, команды владельцу
  [spec:conventions/development-tools#Релиз проверяется инструментом]
- [x] 2.3 `tools/check_marketplace.py`: манифест, переводы, бренды, файл качества
  [spec:conventions/development-tools#Каталог проверяется локально]
- [x] 2.4 `tools/live_check.py`: скелет отчёта из чек-листа, без перезаписи
  [spec:conventions/development-tools#Отчёт живой проверки создаётся из чек-листа]
- [x] 2.5 `tools/check_text.py`: BOM, CRLF, временные файлы в индексе
  [spec:conventions/workspace-file-safety#Кодировка и окончания строк проверяются в CI]
- [x] 2.6 `tools/winshim/`: заглушки `fcntl`, `resource` и отключение сокет-плагина с README
  [spec:conventions/test-platform-matrix#Windows-шим лежит в рабочей области]
- [x] 2.7 Тесты инструментов: `tools/tests/test_tools.py`, без сети и Home Assistant [infra]

## 3. База фактов и умения

- [x] 3.1 `docs/ha-behaviour.md`: факты с источником, датой и следствием
  [spec:conventions/ha-behaviour-facts#Проверенный факт о Home Assistant записывается]
- [x] 3.2 Пятнадцать умений `.agents/skills/ha-*/SKILL.md` из раздела 10 `AGENTS.md` [infra]
- [x] 3.3 `AGENTS.md`: ссылки на новые правила и на умения, частные формулировки не размножаются [infra]
- [x] 3.4 `README.md` и `tools/README.md`: что появилось и как этим пользоваться [infra]

## 4. Проверки

- [x] 4.1 CI рабочей области: тесты инструментов и `check_text.py` [infra]
- [x] 4.2 CI репозитория интеграции: копия `check_text.py` в `scripts/` и шаг в workflow [infra]
- [x] 4.3 `openspec validate --strict`, `pytest tools/tests`, `python tools/check_text.py` [infra]
