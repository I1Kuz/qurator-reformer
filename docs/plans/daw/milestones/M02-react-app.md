# M02 — Всё приложение на React

Веха [плана DAW](../README.md#milestones). **Этап:** D0 · **Метка приёмки:** `M02` · **Оценка:** 5–9 нед. · **После:** M01 · **Статус:** не начата

## Что умеет приложение

Все экраны — Model Hub, задания, Lab, Bench, Addons, Mixer — на React через WS-протокол. Новый движок включён по умолчанию, прежний vanilla-UI и numpy-микшер удалены. Model Hub, Lab и Bench работают и без `bsr-engine`. Это первая сборка, которую можно выдать пользователям 1.x как обновление.

**Сценарий демо** на установленной сборке:
1. Установить поверх 1.x: настройки и модели на месте.
2. Скачать модель в Model Hub и разорвать соединение посередине: после reconnect очередь и загрузка актуальны.
3. Запустить задание в Lab и Bench, отменить его.
4. Убрать `bsr-engine.exe`: Model Hub, Lab и Bench работают, Mixer сообщает, что движка нет.
5. Открыть A/B-проект из 1.x: он мигрирует и звучит так же.

## Входит

- Адаптеры local dialog / upload ([§10.1](../architecture/frontend-input-ai.md#s10-1)).
- Перевод Model Hub и заданий, Lab, Bench, Addons.
- Доверенный reconnect.
- Миграция A/B-проектов 1.x и программный save/open минимального A/B-проекта ([§11.1](../architecture/reuse-and-migration.md#s11-1)).
- Черновики `FreezeManifestV1`, `PreviewManifestV1` и фикстура `integration96` ([§7.5](../architecture/project-model.md#s7-5)).
- Полная система проверок фронтенда ([§10.9](../architecture/frontend-input-ai.md#s10-9)).
- Packaging, CI manifest вех, release gate ([§8](../architecture/build-and-checks.md#s8)).

## Не входит

- Таймлайн — M03.

## Требования

FR-08, FR-51, NFR-14, NFR-18, NFR-20 — [требования](../requirements.md#r3).

## Контракты

[§0](../stages.md#s0), [§6.3.1](../architecture/protocol.md#s6-3-1), [§7.5](../architecture/project-model.md#s7-5), [§8](../architecture/build-and-checks.md#s8), [§10.1](../architecture/frontend-input-ai.md#s10-1), [§10.9](../architecture/frontend-input-ai.md#s10-9), [§11.1](../architecture/reuse-and-migration.md#s11-1).

## Задачи

Задачи [§15.1](../stages.md#s15-1) № 15, 16, 17, 26, 27, 23. Задача №23 ждёт и результатов [spike B4](../spikes/b4-plugin-probes.md).

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M02$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B3 пройден; вместе с B2 и B5 — новый backend по умолчанию ([§0](../stages.md#s0)).
- B4 закрыт или явно оставлен открытым по итогам spike B4; при открытом B4 ABI событий не замораживается.
- Схемы заморожены по [§0](../stages.md#s0) «Порядок заморозки схем».
- `pnpm check:full` зелёный в CI; намеренные `any`, `.skip`, правка скриншота, новая зависимость — каждая блокируется ([§10.9](../architecture/frontend-input-ai.md#s10-9)).
- Установленная сборка проходит именованные тесты и `pytest`; опубликованы размер установщика, времена восстановления и незакрытые capabilities.
