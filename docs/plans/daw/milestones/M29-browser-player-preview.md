# M29 — Браузерный плеер: preview и транспорт

Веха [плана DAW](../README.md#milestones). **Этап:** DW · **Метка приёмки:** `M29` · **Оценка:** 5–9 нед. · **После:** M28; spike DW · **Статус:** не начата

## Что умеет приложение

Проект на сервере слышно в браузере: preview-сегменты Opus и lossless, кеш OPFS, часы проекта и планировщик клипов. Гейн и структура проекта пока на подготовленном PCM.

**Сценарий демо** на установленной сборке:
1. Открыть проект в Chrome и нажать Play.
2. Seek в 100 случайных точек: без щелчков и повторов.
3. Открыть проект 96 кГц при звуковой карте 44,1 кГц.

## Входит

- Задачи [§15.2](../stages.md#s15-2) W1–W10 ([§12a.1](../architecture/wasm-player.md#s12a-1)–[§12a.5](../architecture/wasm-player.md#s12a-5)).

## Требования

FR-70 (прослушивание), NFR-23 — [требования](../requirements.md#r3).

## Контракты

[§12a](../architecture/wasm-player.md#s12a), [§12a.4](../architecture/wasm-player.md#s12a-4), [§12a.5](../architecture/wasm-player.md#s12a-5), [§15.2](../stages.md#s15-2).

## Задачи

Задачи [§15.2](../stages.md#s15-2) W1–W10.

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M29$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B7 и B8 пройдены ([§0](../stages.md#s0)).
- Lossless: 0 потерянных и 0 повторённых frames; Opus — по [§12a.5](../architecture/wasm-player.md#s12a-5).
