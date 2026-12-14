# M38 — Connect: задания на устройстве и помощь браузеру

Веха [плана DAW](../README.md#milestones). **Этап:** DN · **Релиз:** Connect · **Метка приёмки:** `M38` · **Оценка:** 4–7 нед. · **Зависит от:** [M37](M37-connect-media-audio.md) · **Детализация:** черновик

## Что умеет приложение

Задания (ИИ, freeze) выполняются на выбранном устройстве; ПК помогает браузеру freeze-ом; защита от сна. Сборка вехи — выпуск **режима Connect**.

**Сценарий демо** на установленной сборке:
1. Запустить разделение на ПК с ноутбука и закрыть все клиенты: результат появится на ноутбуке.

## Входит

- Помощь браузеру, удалённые задания, питание ([§12b.6](../architecture/server-and-connect.md#s12b-6), [§12b.8](../architecture/server-and-connect.md#s12b-8)).
- Release gate Connect.

## Не входит

- Совместное редактирование — [исследование D8](../spikes/d8-collaboration.md).

## Требования

FR-73 — [требования](../requirements.md#r3).

## Контракты

[§12b.6](../architecture/server-and-connect.md#s12b-6), [§12b.8](../architecture/server-and-connect.md#s12b-8), [§12b.9](../architecture/server-and-connect.md#s12b-9).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M38$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Все клиенты закрыты → задание завершается, результат виден на другом устройстве.
- Вехи M34–M38 приняты.
