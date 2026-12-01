## ADDED Requirements

### Requirement: Согласованность стека проверяется тестом

Каждый репозиторий интеграции SHALL содержать `tests/test_stack.py`, который падает, если минимальная
версия Home Assistant в `hacs.json` отличается от установленной, пин
`pytest-homeassistant-custom-component` в `requirements_test.txt` — от установленного харнесса, а пин
библиотеки протокола — от `requirements` в `manifest.json`.

#### Scenario: Подняли минимальную версию

- **WHEN** `hacs.json` обновлён, а тестовый харнесс остался прежним
- **THEN** тест падает и называет расходящуюся пару

#### Scenario: Обновили библиотеку протокола

- **WHEN** версия библиотеки в манифесте и в `requirements_test.txt` разошлась
- **THEN** тест падает до запуска остальных тестов
