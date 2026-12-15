# M30 — Freeze и bounce

Веха [плана DAW](../README.md#milestones). **Этап:** D6 · **Метка приёмки:** `M30` · **Оценка:** 5–9 нед. · **Зависит от:** [M10](M10-builtin-fx-automation.md), [M21](M21-vst3-instruments.md) · **Детализация:** черновик

## Что умеет приложение

Freeze и bounce трека, render-to-new-clip. Замороженный трек играет без исходных плагинов и разгружает CPU.

**Сценарий демо** на установленной сборке:
1. Заморозить трек с тяжёлым плагином: CPU падает, звук тот же.
2. Открыть проект на машине без этого плагина: замороженный трек играет.
3. Разморозить: state и маршрутизация на месте.

## Входит

- `FreezeManifestV1`, `render_key`, многовыходные границы ([§7.5](../architecture/project-model.md#s7-5)).
- Черновик `FreezeManifestV1` с vectors (`status: draft`) и фикстура `integration96`: проект с tempo, sidechain и двумя output ports вместе с native-эталоном PCM (№27, из [M01](M01-device-and-checks.md) по [стратегической оценке 2026-12-15](../decisions.md#strategy-2026-12-15)).
- Render-to-new-clip.

## Не входит

- Мастеринг по стемам и Auto-Suggest — [M31](M31-ai-remix-mastering.md).
- Freeze в браузере — [M37](M37-browser-freeze-report.md).

## Требования

FR-28, NFR-25 — [требования](../requirements.md#r3).

## Контракты

[§7.5](../architecture/project-model.md#s7-5).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M30$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Freeze → unfreeze восстанавливает state и маршрутизацию.
- Freeze-артефакт открывается без исходных плагинов.
- B6 (native, тест `b6_native`): main 440 Гц и aux 880 Гц в разных returns и pre-fader sidechain сохраняются после подмены ([§0](../stages.md#s0)).
