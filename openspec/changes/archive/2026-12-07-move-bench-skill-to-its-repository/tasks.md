# Tasks

## 1. Рабочая область

- [x] 1.1 Убрать `.agents/skills/lab-bench` из индекса git (`git rm -r --cached`) и перечислить
      каталог в `.gitignore` рядом с `integrations/*` и `libraries/*`.
- [x] 1.2 Заменить папку клоном `https://github.com/sergeyastakhov/lab-bench-skill.git`
      (ветка `main`, tracking `origin/main`).
- [x] 1.3 Сохранить локальные артефакты прогонов (`.scratch/` навыка) при замене папки — они в
      репозиторий навыка не входят.

## 2. Инструменты

- [x] 2.1 `tools/publish.py`: убрать поиск навыков по `publish.json` и `--init`, вернуть инструмент
      к компонентам; оставить исправления `.git`/`.scratch` в зеркалировании, ASCII-локаль для git и
      отказ коммитить пустой после нормализации переводов строк набор.
- [x] 2.2 Тесты инструмента: убрать тесты маркера навыка, прогнать остальные.
- [x] 2.3 `tools/README.md`: вернуть описание публикации без навыков.

## 3. Документы

- [x] 3.1 `AGENTS.md`: правило «навык живёт клоном своего репозитория», исключение из требования
      change для правок навыка, пометка в дереве рабочего пространства.
- [x] 3.2 `README.md`: навык — клон отдельного репозитория, команда подключения в другой рабочей
      области.

## 4. Репозиторий навыка

- [x] 4.1 Удалить маркер `publish.json` и проверку маркера из `scripts/test_skill_bundle.py`.
- [x] 4.2 Прогнать в клоне `ruff format --check`, `ruff check` и офлайн-тесты.
- [x] 4.3 Закоммитить и отправить изменение в `main` репозитория `lab-bench-skill`.

## 5. Проверка

- [x] 5.1 `openspec validate move-bench-skill-to-its-repository --strict`.
- [x] 5.2 `openspec validate --specs`, `pytest tools/tests`, `python -m compileall -q tools`,
      `python tools/check_text.py`.
- [x] 5.3 Убедиться, что `git status` рабочей области не показывает файлов навыка, а клон чист и
      отслеживает `origin/main`.
