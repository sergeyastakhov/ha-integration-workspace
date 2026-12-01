## Зачем

Первая интеграция показала, где правила существуют только в голове агента и в тексте `AGENTS.md`, а
инструменты отсутствуют. Три релиза ушли на поле, которое фронтенд заполнял сам; hassfest дважды
краснел из-за правил, которые можно было проверить локально; четыре раза файлы получали CRLF; путь к
порту утёк в диагностику; карточка каталога не показывала версию и иконку, потому что не было релиза.
Каждый случай — не «ошибка внимания», а отсутствующая проверка или отсутствующий факт.

Изменение добавляет то, чего не хватало: баззу проверенных фактов о Home Assistant, три новых правила,
четыре дополнения к действующим, четыре инструмента в `tools/` и пятнадцать умений `ha-*`, которые
описывают работу с первого дня интеграции.

## Что меняется

- **Новые правила:** `conventions/config-flow-defaults` (умолчание поля — обещание спецификации),
  `conventions/ha-behaviour-facts` (проверенный факт с источником), `conventions/development-tools`
  (мастер, релиз и каталог проверяются инструментами).
- **Дополнения:** `marketplace-packaging` (каталог живёт релизами), `dependency-and-test-stack`
  (тест согласованности стека), `test-platform-matrix` (Windows-шим в `tools/winshim/`),
  `workspace-file-safety` (проверка кодировки и окончаний строк в CI), `live-verification` (снимки
  экрана и раздел «Стенд»).
- **Инструменты:** `tools/flow_schema.py`, `tools/release.py`, `tools/check_marketplace.py`,
  `tools/live_check.py`, `tools/check_text.py`, `tools/winshim/`, тесты к ним.
- **База фактов:** `docs/ha-behaviour.md`.
- **Умения:** пятнадцать `ha-*` в `.agents/skills/`.

## Влияние

Код интеграций не меняется, кроме одного шага CI: репозиторий интеграции запускает
`tools/check_text.py`. Правила действуют на все будущие интеграции; частные формулировки из
`AGENTS.md` при этом не размножаются, а ссылаются на `conventions/`.

Обратная несовместимость отсутствует: прежние правила остаются, новые добавляются.

## Затронутые спецификации

- `conventions/config-flow-defaults` — новое правило (ADDED).
- `conventions/ha-behaviour-facts` — новое правило (ADDED).
- `conventions/development-tools` — новое правило (ADDED).
- `conventions/marketplace-packaging` — ADDED требование про каталог и релизы.
- `conventions/dependency-and-test-stack` — ADDED требование про тест согласованности стека.
- `conventions/test-platform-matrix` — ADDED требование про Windows-шим.
- `conventions/workspace-file-safety` — ADDED требование про проверку кодировки.
- `conventions/live-verification` — ADDED требования про снимки экрана и стенд.
