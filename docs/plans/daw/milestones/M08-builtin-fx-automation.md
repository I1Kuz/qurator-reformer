# M08 — Встроенные эффекты и автоматизация

Веха [плана DAW](../README.md#milestones). **Этап:** D2 · **Метка приёмки:** `M08` · **Оценка:** 5–9 нед. · **Зависит от:** [M07](M07-buses-sends-pdc.md) · **Детализация:** черновик

## Что умеет приложение

На треки и шины ставятся встроенные эффекты волны 0 — порт мастеринга 1.x: параметрический EQ, компрессор с sidechain, де-эссер, сатуратор, стерео-имиджер, true-peak лимитер, gain/pan. Параметры автоматизируются с точностью до сэмпла. На master — метры LUFS и True Peak.

**Сценарий демо** на установленной сборке:
1. Поставить EQ и компрессор на вокал.
2. Сделать sidechain: бочка давит бас; услышать, сохранить, экспортировать.
3. Нарисовать автоматизацию громкости и частоты EQ.
4. Свести на master с лимитером по метрам LUFS и TP.

## Входит

- Ядро `bsr_dsp_core` и его контракт ([§9a.6](../architecture/plugins.md#s9a-6)).
- Эффекты волны 0 ([§9b.2](../architecture/builtin-dsp.md#s9b-2)) с карточками и фикстурами ([§9b.1](../architecture/builtin-dsp.md#s9b-1)).
- Sidechain, автоматизация, метры.

## Не входит

- Эффекты волны 1 — M14, M15, M21, M22.

## Требования

FR-20 (sidechain), FR-21, FR-22 (волна 0), FR-25 (метры), NFR-24 — [требования](../requirements.md#r3).

## Контракты

[§9.1](../architecture/realtime-and-render.md#s9-1), [§9a.6](../architecture/plugins.md#s9a-6), [§9b.1](../architecture/builtin-dsp.md#s9b-1), [§9b.2](../architecture/builtin-dsp.md#s9b-2), [§9b.3](../architecture/builtin-dsp.md#s9b-3).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M03](M03-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M08$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Линейный DSP: residual ≤ −90 dBFS; нелинейный — опубликованные допуски; loudness ≤ 0,4 LU; overshoot ≤ 0,1 dBTP.
- PDC-фикстура с sidechain: ±1 frame.
- Импульс автоматизации на заданном frame.
- Сценарий sidechain «создать → услышать → сохранить → экспортировать».
