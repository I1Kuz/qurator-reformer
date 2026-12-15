# M29 — MIDI-контроллеры

Веха [плана DAW](../README.md#milestones). **Этап:** DC · **Релиз:** R4 · **Метка приёмки:** `M29` · **Оценка:** 4–7 нед. · **Зависит от:** [M15](M15-sampler-midi-learn.md), [M20](M20-vst3-state-latency.md), [M26](M26-df1-dynamics-distortion.md), [M27](M27-df1-modulation-rhythm.md), [M28](M28-modulation.md) · **Детализация:** черновик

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

- Freeze, сервер, браузер — после R4 ([M30](M30-freeze-bounce.md) и дальше).
- Запись в слот и в аранжировку — [M51](M51-live-recording.md).

## Требования

FR-43 — [требования](../requirements.md#r3).

## Контракты

[§10.5](../architecture/frontend-input-ai.md#s10-5).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M29$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- MCU: 8 фейдеров, pan, mute/solo/arm, банки, транспорт, текст дисплея на стенде.
- Движение фейдера — одна запись undo.
- Отключение и подключение устройства без перезапуска; профили распознаются по SysEx Identity.
- Вехи M26–M29 приняты на установленной сборке R4.
