# M21 — Дубли и comping

Веха [плана DAW](../README.md#milestones). **Этап:** D5 · **Релиз:** R3 · **Метка приёмки:** `M21` · **Оценка:** 4–7 нед. · **Зависит от:** [M19](M19-vst3-instruments.md), [M20](M20-recording.md) · **Детализация:** черновик

## Что умеет приложение

Запись дублями по лупу и comping лучших кусков. Сборка вехи — публичный релиз **R3**: сторонние VST3 и запись.

**Сценарий демо** на установленной сборке:
1. Записать 5 дублей по лупу.
2. Собрать из них один comp.
3. Undo comping одной операцией.

## Входит

- Лупинг-тейки, comping (Tracktion — по [§9b.8](../architecture/builtin-dsp.md#s9b-8)).
- Release gate R3.

## Не входит

- Оставшиеся эффекты DF1 — [M22](M22-df1-dynamics-distortion.md), [M23](M23-df1-modulation-rhythm.md).
- Модуляция — [M24](M24-modulation.md).

## Требования

FR-40 (дубли, comping) — [требования](../requirements.md#r3).

## Контракты

[§9b.8](../architecture/builtin-dsp.md#s9b-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M21$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Границы take совпадают с диапазоном.
- Вехи M17–M21 приняты на установленной сборке R3.
