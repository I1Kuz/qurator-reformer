# M25 — Дубли, comping, темы и доступность

Веха [плана DAW](../README.md#milestones). **Этап:** D5 · **Релиз:** R3 · **Метка приёмки:** `M25` · **Оценка:** 5–8 нед. · **Зависит от:** [M21](M21-vst3-instruments.md), [M24](M24-recording.md) · **Детализация:** черновик

## Что умеет приложение

Запись дублями по лупу и comping лучших кусков. Темы, масштаб 75–200 % и полная работа с клавиатуры. Сборка вехи — публичный релиз **R3**: запись, дубли, comping, темы и доступность.

**Сценарий демо** на установленной сборке:
1. Записать 5 дублей по лупу.
2. Собрать из них один comp.
3. Undo comping одной операцией.
4. Переключить тему и масштаб 150 %; пройти все экраны только с клавиатуры.

## Входит

- Лупинг-тейки, comping (Tracktion — по [§9b.8](../architecture/builtin-dsp.md#s9b-8)).
- Темы и масштаб ([§10.7](../architecture/frontend-input-ai.md#s10-7)), доступность ([§10.8](../architecture/frontend-input-ai.md#s10-8)).
- Release gate R3.

## Не входит

- Оставшиеся эффекты DF1 — [M26](M26-df1-dynamics-distortion.md), [M27](M27-df1-modulation-rhythm.md).
- Модуляция — [M28](M28-modulation.md).

## Требования

FR-80, FR-81, FR-40 (дубли, comping) — [требования](../requirements.md#r3).

## Контракты

[§9b.8](../architecture/builtin-dsp.md#s9b-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M25$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Границы take совпадают с диапазоном.
- Приёмка тем и масштаба по [§10.7](../architecture/frontend-input-ai.md#s10-7); все экраны DAW проходятся с клавиатуры без мыши; axe-core без ошибок уровня critical.
- Вехи M24–M25 приняты на установленной сборке R3.
