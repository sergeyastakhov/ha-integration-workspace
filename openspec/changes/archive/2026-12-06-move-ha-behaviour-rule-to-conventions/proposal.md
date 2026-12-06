# Proposal

## Why

Правило «изменение сверяется с записанными фактами» попало в корень `openspec/specs/`, а не в
`specs/conventions/`, потому что дельта была написана без префикса `conventions/`. Корневые
capability для сквозных правил не используются: действующая конвенция `conventions/ha-behaviour-facts`
осталась без нового требования.

## What Changes

- Перенести требование «Изменение сверяется с записанными фактами» в
  `conventions/ha-behaviour-facts`.
- Удалить корневую capability `ha-behaviour-facts` (она содержала только это требование).

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `ha-behaviour-facts`: правило проверки фактов добавляется в действующую конвенцию.

## Impact

Только требования; код не меняется.
