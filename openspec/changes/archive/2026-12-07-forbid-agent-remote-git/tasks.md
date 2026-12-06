# Tasks

## 1. Правила

- [x] 1.1 `conventions/human-actions`: запрет агенту на `git push`, `git fetch` и `git ls-remote`
      независимо от доступности учётных данных; сценарии «коммит готов к отправке» и «нужно
      состояние удалённой ветки».
- [x] 1.2 `AGENTS.md` §9: то же правило в списке правил работы агента, со ссылкой на
      `conventions/human-actions`.

## 2. Проверка

- [x] 2.1 `openspec validate forbid-agent-remote-git --strict`.
- [x] 2.2 `openspec validate --specs` и `python tools/check_text.py`.
