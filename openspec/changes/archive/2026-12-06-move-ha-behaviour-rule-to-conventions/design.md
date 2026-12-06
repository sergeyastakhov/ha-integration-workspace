# Design

## Context

См. `proposal.md` — Why. Префикс пути дельты задаёт capability: `specs/ha-behaviour-facts` создал
корневую спецификацию, а `specs/conventions/ha-behaviour-facts` дополняет действующую конвенцию.

## Decisions

### Перенос, а не копия

Корневая спецификация содержала единственное требование. Оно переносится в конвенцию, корневая
capability удаляется через `retire_capabilities`; двух источников истины не остаётся.

## Risks / Trade-offs

- **[Правило снова окажется не там]** → путь дельты начинается с `conventions/`; проверяется
  `openspec validate --specs` и наличием файла в `openspec/specs/conventions/`.
