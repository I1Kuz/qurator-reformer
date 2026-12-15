# M14 — MIDI и piano roll

Веха [плана DAW](../README.md#milestones). **Этап:** D3 · **Метка приёмки:** `M14` · **Оценка:** 5–8 нед. · **Зависит от:** [M05](M05-clip-editor.md), [spike B4](../spikes/b4-plugin-probes.md) · **Детализация:** черновик

## Что умеет приложение

MIDI-треки, piano roll с нотами, velocity, CC и expression, квантизация, простой встроенный синт. Мелодия набирается мышью и играется с MIDI-клавиатуры в реальном времени (запись — M24).

**Сценарий демо** на установленной сборке:
1. Создать MIDI-трек с простым синтом.
2. Нарисовать мелодию в piano roll, поправить velocity и CC.
3. Включить лад: ноты привязываются к тональности. Квантизовать.
4. Играть на MIDI-клавиатуре: звук без заметной задержки.

## Входит

- Мост событий по итогам B4 ([§9a.3](../architecture/plugins.md#s9a-3)); заморозка ABI событий при прохождении B4 ([§0](../stages.md#s0)).
- Схема `protocol/events/v1` и JS-reader (№25, из [M02](M02-edits-survive-crash.md) по [стратегической оценке 2026-12-15](../decisions.md#strategy-2026-12-15)): native fixture читается JS и наоборот, отрицательные vectors отвергнуты.
- MIDI-треки и ноты с ID ([§7.1](../architecture/project-model.md#s7-1)).
- Piano roll, CC, expression, квантизация.
- Простой синт.
- Подсветка лада и привязка нот к тональности ([§10.4](../architecture/frontend-input-ai.md#s10-4)).

## Не входит

- Сэмплер и SMF — M15.
- Паттерны — M16.
- MIDI-ноты в DAWproject — [M11](M11-stems-dawproject.md) (R2, после этой вехи).

## Требования

FR-01 (MIDI-треки), FR-10, FR-12 (лад), FR-14, NFR-07, NFR-13 (ноты) — [требования](../requirements.md#r3).

## Контракты

[§7.1](../architecture/project-model.md#s7-1), [§7.2](../architecture/project-model.md#s7-2), [§9a.3](../architecture/plugins.md#s9a-3), [§14](../architecture/bench-and-ci.md#s14).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M14$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Две ноты одной высоты и канала завершаются независимо по ID.
- Offset 0, 37, 127 при блоке 128.
- `protocol/events/v1` заморожена вместе с B4 ([§0](../stages.md#s0) «Порядок заморозки схем»); при открытом B4 ABI событий не замораживается.
- MIDI→DAC: 100 импульсов с общим внешним отсчётом ([§14](../architecture/bench-and-ci.md#s14)), p95 ≤ 10 мс на заявленном стенде или публикуется достигнутое.
