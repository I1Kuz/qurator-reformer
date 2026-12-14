# M27 — ИИ-ремикс и мастеринг по стемам

Веха [плана DAW](../README.md#milestones). **Этап:** D6 · **Метка приёмки:** `M27` · **Оценка:** 4–8 нед. · **Зависит от:** [M06](M06-ai-timeline-export.md), [M09](M09-builtin-fx-automation.md) · **Детализация:** черновик

## Что умеет приложение

ИИ-ремикс, stem-aware мастеринг, Auto-Suggest, определение темпа и тональности в tempo map, офлайн-stretch с warp-маркерами.

**Сценарий демо** на установленной сборке:
1. Определить темп песни и получить tempo map.
2. Сделать ремикс из стемов.
3. Применить мастеринг по стемам и сравнить с Auto-Suggest.
4. Поставить warp-маркеры и растянуть клип офлайн.

## Входит

- ИИ-задания в проекте ([§10.3](../architecture/frontend-input-ai.md#s10-3)).
- Офлайн time-stretch ([§9b.5](../architecture/builtin-dsp.md#s9b-5)).

## Не входит

- Сервер — [M28](M28-server-sessions.md).
- Браузерный плеер — [M30](M30-browser-player-preview.md).

## Требования

FR-25 (мастеринг по стемам), FR-29, FR-52 — [требования](../requirements.md#r3).

## Контракты

[§9b.5](../architecture/builtin-dsp.md#s9b-5), [§10.3](../architecture/frontend-input-ai.md#s10-3).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M27$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Повторный ответ worker с тем же job ID → один комплект.
- Отмена, перемещение источника, смена source range, нехватка места, перезапуск → ожидаемые статусы ([§10.3](../architecture/frontend-input-ai.md#s10-3)).
- Undo импорта одной операцией.
