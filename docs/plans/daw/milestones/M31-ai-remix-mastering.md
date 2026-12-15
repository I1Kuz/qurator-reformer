# M31 — Мастеринг по стемам, Auto-Suggest и офлайн-stretch

Веха [плана DAW](../README.md#milestones). **Этап:** D6 · **Метка приёмки:** `M31` · **Оценка:** 4–8 нед. · **Зависит от:** [M06](M06-ai-timeline-export.md), [M10](M10-builtin-fx-automation.md) · **Детализация:** черновик

## Что умеет приложение

Stem-aware мастеринг, Auto-Suggest, офлайн-stretch с warp-маркерами. Ремикс-набор и определение темпа и тональности — в [M52](M52-remix-kit.md) (R1, [стратегическая оценка 2026-12-15](../decisions.md#strategy-2026-12-15)).

**Сценарий демо** на установленной сборке:
1. Применить мастеринг по стемам и сравнить с Auto-Suggest.
2. Поставить warp-маркеры и растянуть клип офлайн.

## Входит

- ИИ-задания в проекте ([§10.3](../architecture/frontend-input-ai.md#s10-3)).
- Офлайн time-stretch ([§9b.5](../architecture/builtin-dsp.md#s9b-5)).

## Не входит

- Сервер — [M33](M33-server-sessions.md).
- Браузерный плеер — [M35](M35-browser-player-preview.md).

## Требования

FR-25 (мастеринг по стемам), FR-29, FR-52 (мастеринг, Auto-Suggest) — [требования](../requirements.md#r3).

## Контракты

[§9b.5](../architecture/builtin-dsp.md#s9b-5), [§10.3](../architecture/frontend-input-ai.md#s10-3).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M31$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Повторный ответ worker с тем же job ID → один комплект.
- Отмена, перемещение источника, смена source range, нехватка места, перезапуск → ожидаемые статусы ([§10.3](../architecture/frontend-input-ai.md#s10-3)).
- Undo импорта одной операцией.
