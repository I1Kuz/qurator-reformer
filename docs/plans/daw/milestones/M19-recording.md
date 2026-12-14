# M19 — Запись

Веха [плана DAW](../README.md#milestones). **Этап:** D5 · **Метка приёмки:** `M19` · **Оценка:** 4–7 нед. · **Зависит от:** [M07](M07-buses-sends-pdc.md), [M10](M10-midi-piano-roll.md) · **Детализация:** черновик

## Что умеет приложение

Запись аудио и MIDI с count-in и punch, ASIO и WASAPI, смена устройства на лету, калибровка задержки записи.

**Сценарий демо** на установленной сборке:
1. Выбрать ASIO-драйвер Scarlett, записать гитару с count-in.
2. Перезаписать кусок через punch in/out.
3. Записать MIDI с клавиатуры.
4. Выдернуть интерфейс во время записи: записанная часть сохранена.

## Входит

- Запись аудио и MIDI, punch, count-in.
- ASIO, WASAPI, смена устройства ([§10.1](../architecture/frontend-input-ai.md#s10-1)).
- Калибровка RTL для пары вход/выход ([§3](../architecture/engine-and-layers.md#s3)).

## Не входит

- Дубли и comping — [M20](M20-takes-comping.md).
- Live-режим — [M44](M44-live-scenes.md), [M45](M45-live-recording.md).

## Требования

FR-40 (запись, punch, count-in), FR-41, NFR-08 — [требования](../requirements.md#r3).

## Контракты

[§3](../architecture/engine-and-layers.md#s3), [§10.1](../architecture/frontend-input-ai.md#s10-1), [§14](../architecture/bench-and-ci.md#s14).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M03](M03-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M19$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Audio RTL: цифровая петля, 100 импульсов, ±1 frame после компенсации; физическая петля line out → line in измеряется отдельно, калибровка хранится для пары вход/выход.
- Punch совпадает с диапазоном.
- Потеря устройства и заполнение диска сохраняют доступную часть take, файл перечитывается.
- 20 смен устройства без зависания.
