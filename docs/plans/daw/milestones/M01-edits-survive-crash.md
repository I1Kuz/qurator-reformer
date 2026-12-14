# M01 — Правки переживают падение движка

Веха [плана DAW](../README.md#milestones). **Этап:** D0 · **Метка приёмки:** `M01` · **Оценка:** 5–8 нед. · **После:** M00 · **Статус:** не начата

## Что умеет приложение

То же приложение, но каждая подтверждённая правка микшера фиксируется в журнале. Если во время работы убить `bsr-engine` или host, движок перезапускается, восстанавливает проект до последней подтверждённой ревизии и продолжает играть. Ни одна подтверждённая правка не теряется и не дублируется; undo работает и после перезапуска.

**Сценарий демо** на установленной сборке:
1. Открыть Mixer на новом движке, сделать 20 правок (gain, solo, mute).
2. Убить процесс `bsr-engine` из диспетчера задач.
3. Не позже чем через 5 с движок снова играет, все 20 правок на месте.
4. Убить host во время правки и перезапустить приложение: состояние совпадает с последней подтверждённой правкой.
5. Undo и redo после перезапуска работают.

## Входит

- Журнал SQLite, receipts, checkpoint, `restore_to_head` ([§6.4](../architecture/protocol.md#s6-4), [§6.4.1](../architecture/protocol.md#s6-4-1)).
- Матрица отказов B2 и случаи задачи №24.
- Схема событий `protocol/events/v1` и JS-reader ([§9a.3](../architecture/plugins.md#s9a-3)).
- Система проверок Python ([§8.2](../architecture/build-and-checks.md#s8-2)).
- Замер бюджетов протокола в CI ([§6.5](../architecture/protocol.md#s6-5)).
- Локальные логи JSONL и minidump ([§14.1](../architecture/bench-and-ci.md#s14-1)).

## Не входит

- Перевод остальных экранов — M02.

## Требования

FR-03 (undo переживает рестарт), NFR-01, NFR-02, NFR-06, NFR-21 — [требования](../requirements.md#r3).

## Контракты

[§6.4](../architecture/protocol.md#s6-4), [§6.4.1](../architecture/protocol.md#s6-4-1), [§6.5](../architecture/protocol.md#s6-5), [§6.6](../architecture/protocol.md#s6-6), [§7.4](../architecture/project-model.md#s7-4), [§8.2](../architecture/build-and-checks.md#s8-2), [§9a.3](../architecture/plugins.md#s9a-3), [§14.1](../architecture/bench-and-ci.md#s14-1).

## Задачи

Задачи [§15.1](../stages.md#s15-1) № 10, 11, 12, 24, 25.

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M01$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B2: 100 повторов на каждую точку матрицы, 0 потерь и 0 дубликатов подтверждённых правок ([§0](../stages.md#s0)).
- Восстановление ≤ 5 с p95 ([§6.6](../architecture/protocol.md#s6-6)).
- Бюджеты [§6.5](../architecture/protocol.md#s6-5) выполнены или опубликован замер `[ЗАМЕР D0]`.
- Намеренные нарушения ловятся: `time.sleep` в `async def`, забытый `await`, `sqlite3` вне журнала, путь с `..`, новый `# type: ignore` ([§8.2](../architecture/build-and-checks.md#s8-2)).
