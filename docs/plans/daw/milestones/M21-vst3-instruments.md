# M21 — VST3-инструменты, MIDI-FX, multi-out, sidechain

Веха [плана DAW](../README.md#milestones). **Этап:** D4 · **Метка приёмки:** `M21` · **Оценка:** 5–9 нед. · **Зависит от:** [M10](M10-builtin-fx-automation.md), [M14](M14-midi-piano-roll.md), [M20](M20-vst3-state-latency.md) · **Детализация:** черновик

## Что умеет приложение

Сторонние VST3-инструменты на MIDI-треках, MIDI-эффекты, многовыходные инструменты с разводкой по трекам, sidechain во внешние плагины.

**Сценарий демо** на установленной сборке:
1. Поставить сторонний VST3-синт на MIDI-трек и сыграть.
2. Развести многовыходной драм-инструмент по отдельным трекам.
3. Подать sidechain во внешний компрессор.
4. Поставить MIDI-эффект перед синтом.

## Входит

- Инструменты, MIDI-FX, multi-out, sidechain, смена шин ([§9a.3](../architecture/plugins.md#s9a-3), [§9a.9](../architecture/plugins.md#s9a-9)).
- Interop smoke со сторонними плагинами.

## Не входит

- Запись — [M24](M24-recording.md).
- Производственный CLAP — [M45](M45-clap.md).

## Требования

FR-26 (инструменты, multi-out, sidechain) — [требования](../requirements.md#r3).

## Контракты

[§9a.3](../architecture/plugins.md#s9a-3), [§9a.9](../architecture/plugins.md#s9a-9).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M21$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Multi-out 440/880 Гц.
- Sidechain и multi-out внешних VST3.
- Смена шин.
- Сторонние плагины — interop smoke.
