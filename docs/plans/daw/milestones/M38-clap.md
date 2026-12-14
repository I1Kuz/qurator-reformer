# M38 — Производственный CLAP

Веха [плана DAW](../README.md#milestones). **Этап:** DCL · **Метка приёмки:** `M38` · **Оценка:** 5–9 нед. · **Зависит от:** [M18](M18-vst3-instruments.md), [spike B4](../spikes/b4-plugin-probes.md) · **Детализация:** черновик

## Что умеет приложение

Сторонние CLAP-плагины наравне с VST3: сканер, state, пресеты, GUI, note expressions и `param_mod`, multi-out, sidechain.

**Сценарий демо** на установленной сборке:
1. Просканировать CLAP-плагины.
2. Поставить CLAP-синт с note expressions и модуляцией параметра.

## Входит

- CLAP-хост на `clap` SDK ([§9a](../architecture/plugins.md#s9a)).

## Не входит

- Сторонние плагины в браузере — не цель ([§1](../README.md#s1)).

## Требования

FR-26a — [требования](../requirements.md#r3).

## Контракты

[§9a](../architecture/plugins.md#s9a), [§9a.3](../architecture/plugins.md#s9a-3).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M03](M03-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M38$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Критерии D4 для CLAP: lifecycle, stopped flush, dynamic latency, смена шин, resize, восстановление state, offset 37; скан зависающего и многоклассового bundle; падение → safe mode.
- Один тестовый DSP в оболочках VST3 и CLAP: residual ≤ −100 dBFS.
- `param_mod` и note expression доходят до тестового плагина с точностью до сэмпла (trace [§9a.3](../architecture/plugins.md#s9a-3)).
- Interop smoke со сторонними CLAP.
