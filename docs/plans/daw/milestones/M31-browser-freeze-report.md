# M31 — Freeze в браузере и отчёт по браузерам

Веха [плана DAW](../README.md#milestones). **Этап:** DW · **Метка приёмки:** `M31` · **Оценка:** 4–7 нед. · **После:** M30 · **Статус:** не начата

## Что умеет приложение

Треки с desktop-only плагинами играют в браузере через freeze; UI показывает неслышимые дорожки и `needs_freeze`. Плеер проверен в Chrome, Edge, Firefox.

**Сценарий демо** на установленной сборке:
1. Открыть проект с замороженным VST3-треком: он звучит.
2. Изменить трек: UI показывает `needs_freeze`.
3. Играть 32 трека 10 минут в трёх браузерах.

## Входит

- Задачи [§15.2](../stages.md#s15-2) W17–W21 ([§12a.6](../architecture/wasm-player.md#s12a-6), [§12a.7](../architecture/wasm-player.md#s12a-7), [§12a.8](../architecture/wasm-player.md#s12a-8)).

## Требования

FR-70, NFR-23 — [требования](../requirements.md#r3).

## Контракты

[§12a.6](../architecture/wasm-player.md#s12a-6), [§12a.7](../architecture/wasm-player.md#s12a-7), [§12a.8](../architecture/wasm-player.md#s12a-8), [§15.2](../stages.md#s15-2).

## Задачи

Задачи [§15.2](../stages.md#s15-2) W17–W21.

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M31$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B6 (JS, тест `b6_js`, W17).
- 32 stereo × 5 мин: 0 недостающих frames за 10 мин на основном ПК в Chrome, Edge, Firefox по внешней записи.
- Первый звук ≤ 2 с из кеша и ≤ 5 с из сети 25 Мбит/с.
- Устаревший freeze → `needs_freeze`.
