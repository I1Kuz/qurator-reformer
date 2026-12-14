# M24 — MIDI-контроллеры

Веха [плана DAW](../README.md#milestones). **Этап:** DC · **Релиз:** R4 · **Метка приёмки:** `M24` · **Оценка:** 4–7 нед. · **Зависит от:** [M11](M11-sampler-midi-learn.md), [M17](M17-vst3-state-latency.md), [M21](M21-df1-dynamics-distortion.md), [M22](M22-df1-modulation-rhythm.md), [M23](M23-modulation.md) · **Детализация:** черновик

## Что умеет приложение

Mackie Control, два профиля устройств, обратная связь на контроллер, макросы и плагин в фокусе. Сборка вехи — **R4, полный первый релиз**.

**Сценарий демо** на установленной сборке:
1. Подключить MCU-контроллер: фейдеры, pan, mute/solo/arm, банки и транспорт работают.
2. Двинуть фейдер: одна запись undo.
3. Отключить и подключить контроллер без перезапуска.

## Входит

- Mackie Control, профили по SysEx Identity, обратная связь ([§10.5](../architecture/frontend-input-ai.md#s10-5)).
- Release gate R4.

## Не входит

- Freeze, сервер, браузер — после R4 ([M25](M25-freeze-bounce.md) и дальше).
- Live-режим — [M44](M44-live-scenes.md).

## Требования

FR-43 — [требования](../requirements.md#r3).

## Контракты

[§10.5](../architecture/frontend-input-ai.md#s10-5).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M03](M03-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M24$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- MCU: 8 фейдеров, pan, mute/solo/arm, банки, транспорт, текст дисплея на стенде.
- Движение фейдера — одна запись undo.
- Отключение и подключение устройства без перезапуска; профили распознаются по SysEx Identity.
- Вехи M21–M24 приняты на установленной сборке R4.
