# M17 — Инструменты сочинения

Веха [плана DAW](../README.md#milestones). **Этап:** D3 · **Метка приёмки:** `M17` · **Оценка:** 4–8 нед. · **Зависит от:** [M14](M14-midi-piano-roll.md) · **Детализация:** черновик

## Что умеет приложение

Piano roll получает аккорды, strum, арпеджиатор и humanize. Появляется палитра команд Ctrl+K.

**Сценарий демо** на установленной сборке:
1. Вписать аккорды штампом в тональности (лад — из M14).
2. Сделать strum аккорда и humanize с фиксированным seed.
3. Поставить арпеджиатор на синт.
4. Найти любое действие через Ctrl+K.

## Входит

- Инструменты piano roll и арпеджиатор ([§10.4](../architecture/frontend-input-ai.md#s10-4)).
- Палитра команд ([§10.8](../architecture/frontend-input-ai.md#s10-8)).

## Не входит

- Эффекты DF1 — [M22](M22-df1-filters-presets.md), [M23](M23-df1-delay-reverb.md).
- Сторонние плагины — [M19](M19-plugin-scanner-safe-mode.md)–[M21](M21-vst3-instruments.md).

## Требования

FR-12 — [требования](../requirements.md#r3).

## Контракты

[§10.4](../architecture/frontend-input-ai.md#s10-4), [§10.8](../architecture/frontend-input-ai.md#s10-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M17$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Humanize с фиксированным seed воспроизводим.
- Арпеджиатор на блоке 128: offset событий совпадает с эталоном.
