# M03 — Всё приложение на React

Веха [плана DAW](../README.md#milestones). **Этап:** D0 · **Метка приёмки:** `M03` · **Оценка:** 3–6 нед. · **Зависит от:** [M02](M02-edits-survive-crash.md), [spike B4](../spikes/b4-plugin-probes.md) · **Детализация:** задачи расписаны

## Что умеет приложение

Все экраны — Model Hub, задания, Addons, Mixer — на React через WS-протокол. Новый движок включён по умолчанию, прежний vanilla-UI и numpy-микшер удалены. Model Hub и задания работают и без `bsr-engine`. Lab и Bench удалены ([решение владельца 2026-12-15](../decisions.md#owner-2026-12-15)). Это первая сборка, которую можно выдать пользователям 1.x как обновление.

**Сценарий демо** на установленной сборке:
1. Установить поверх 1.x: настройки и модели на месте.
2. Скачать модель в Model Hub и разорвать соединение посередине: после reconnect очередь и загрузка актуальны.
3. Запустить разделение в очереди заданий и отменить его.
4. Убрать `bsr-engine.exe`: Model Hub и задания работают, Mixer сообщает, что движка нет.
5. Получить уведомление о новой версии и обновиться по кнопке.

## Входит

- Адаптеры local dialog / upload ([§10.1](../architecture/frontend-input-ai.md#s10-1)).
- Перевод Model Hub, заданий и Addons; удаление Lab и Bench.
- Доверенный reconnect.
- Программный save/open минимального A/B-проекта ([§11.1](../architecture/reuse-and-migration.md#s11-1)); миграция A/B-проектов 1.x снята.
- Полная система проверок фронтенда ([§10.9](../architecture/frontend-input-ai.md#s10-9)).
- Packaging, CI manifest вех, release gate ([§8](../architecture/build-and-checks.md#s8)).
- Обновление по уведомлению и кнопке; каналы stable, beta, nightly.

## Не входит

- Таймлайн — M04.

## Требования

FR-08, FR-51, NFR-14, NFR-18, NFR-20 — [требования](../requirements.md#r3).

## Контракты

[§0](../stages.md#s0), [§6.3.1](../architecture/protocol.md#s6-3-1), [§7.5](../architecture/project-model.md#s7-5), [§8](../architecture/build-and-checks.md#s8), [§10.1](../architecture/frontend-input-ai.md#s10-1), [§10.9](../architecture/frontend-input-ai.md#s10-9), [§11.1](../architecture/reuse-and-migration.md#s11-1).

<a id="tasks"></a>

## Задачи

Имена файлов и тестов — предлагаемые. Номера сквозные по D0; задача из другой вехи помечена в «После» своей вехой. Тесты несут метку вехи, железные — ещё `hardware`.

| № | Дни | После | Артефакт | Готово, когда |
|---|---:|---|---|---|
| 15 | 2 | 14 (M00) | адаптеры local dialog / upload | импорт каждым путём, отмена, неверный hash, reconnect посередине; путь хоста по сети не передаётся |
| 16 | 2 | 14 (M00), 15 | перевод Model Hub и заданий | после reconnect через `host.sync` актуальные queue/download без Edit |
| 17 | 2 | 14 (M00), 15 | перевод Addons, удаление Lab и Bench | Addons: выбор источника, отмена, результат, отказ по роли, отсутствие движка; Lab и Bench удалены вместе с их API |
| 26 | 1 | 14 (M00) | доверенный reconnect | новый bootstrap выдаётся только native-вызовом приложения; loopback-страница его не получает |
| 23 | 2 | 12 (M02), 16–22 (18 — M00; 19–21 — spike B4; 22 — M01), 24–27 (24, 25 — M02; 27 — M01) | packaging/CI manifest, D0 release gate | установленная сборка проходит именованные тесты и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; опубликованы размер, времена восстановления и незакрытые capabilities |

Итого 9 рабочих дней задач; остальное в оценке вехи — интеграция, проверки и исправления.

Задача №23 ждёт и результатов [spike B4](../spikes/b4-plugin-probes.md).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M03$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B3 пройден; вместе с B2 и B5 — новый backend по умолчанию ([§0](../stages.md#s0)).
- B4 закрыт или явно оставлен открытым по итогам spike B4; при открытом B4 ABI событий не замораживается.
- Схемы заморожены по [§0](../stages.md#s0) «Порядок заморозки схем».
- `pnpm check:full` зелёный в CI; намеренные `any`, `.skip`, правка скриншота, новая зависимость — каждая блокируется ([§10.9](../architecture/frontend-input-ai.md#s10-9)).
- Установленная сборка проходит именованные тесты и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; опубликованы размер установщика, времена восстановления и незакрытые capabilities.
