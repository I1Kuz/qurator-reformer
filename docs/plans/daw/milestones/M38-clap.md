# M38 — Производственный CLAP

Веха [плана DAW](../README.md#milestones). **Этап:** DCL · **Метка приёмки:** `M38` · **Оценка:** 5–9 нед. · **После:** M24 · **Статус:** не начата

## Что умеет приложение

Сторонние CLAP-плагины наравне с VST3: сканер, state, пресеты, GUI, note expressions и `param_mod`, multi-out, sidechain.

**Сценарий демо** на установленной сборке:
1. Просканировать CLAP-плагины.
2. Поставить CLAP-синт с note expressions и модуляцией параметра.

## Входит

- CLAP-хост на `clap` SDK ([§9a](../architecture/plugins.md#s9a)).

## Требования

FR-26a — [требования](../requirements.md#r3).

## Контракты

[§9a](../architecture/plugins.md#s9a), [§9a.3](../architecture/plugins.md#s9a-3).

## Задачи

Пошаговый план с днями пишется в начале вехи по образцу [§15.1](../stages.md#s15-1).

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M38$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Критерии D4 для CLAP: lifecycle, stopped flush, dynamic latency, смена шин, resize, восстановление state, offset 37; скан зависающего и многоклассового bundle; падение → safe mode.
- Один тестовый DSP в оболочках VST3 и CLAP: residual ≤ −100 dBFS.
- `param_mod` и note expression доходят до тестового плагина с точностью до сэмпла (trace [§9a.3](../architecture/plugins.md#s9a-3)).
- Interop smoke со сторонними CLAP.
