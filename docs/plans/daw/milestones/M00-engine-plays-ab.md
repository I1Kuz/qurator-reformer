# M00 — Движок играет A/B через React-микшер

Веха [плана DAW](../README.md#milestones). **Этап:** D0 · **Метка приёмки:** `M00` · **Оценка:** 6–9 нед. · **После:** — · **Статус:** не начата

## Что умеет приложение

Текущее приложение 1.x, в котором оболочка и экран Mixer переписаны на TypeScript + React и работают через WS-протокол v1. При включённой настройке «Новый движок (бета)» A/B-микшер звучит через процесс `bsr-engine` (JUCE + Tracktion) и совпадает с прежним numpy-микшером. По умолчанию Mixer работает по-старому: переключение на движок — в M02, после B2, B3 и B5 ([§0](../stages.md#s0)). Model Hub, Lab, Bench и Addons пока открываются как прежние страницы внутри новой оболочки.

**Сценарий демо** на установленной сборке:
1. Установить сборку и открыть приложение: оболочка на React, Model Hub работает как раньше.
2. Разделить трек на стемы прежним способом.
3. Включить «Новый движок (бета)» и открыть Mixer: стемы играют через `bsr-engine`.
4. Проверить original/mix, solo/mute, master gain, seek, loop.
5. Экспортировать WAV из original preview и сравнить с экспортом прежнего микшера.
6. Отключить аудиоустройство во время воспроизведения: приложение сообщает об ошибке и не падает.

## Входит

- Пины зависимостей, CMake-пресеты Windows/Linux, `engine_app`, Hello-Edit (B1, [§8](../architecture/build-and-checks.md#s8)).
- Эталон numpy-микшера, снятый до переключения ([§11.1](../architecture/reuse-and-migration.md#s11-1)).
- Реестр команд v1 и кодеки Python/JS/C++ с vectors ([§6.3.1](../architecture/protocol.md#s6-3-1)).
- IPC host ↔ движок, A/B-сессия на движке, транспорт и экспорт ([§6.6](../architecture/protocol.md#s6-6), B5).
- Телеметрия через shared memory для метров ([§6.7](../architecture/protocol.md#s6-7)).
- Local bootstrap, WS-клиент, React-оболочка, перевод Mixer ([§10.2](../architecture/frontend-input-ai.md#s10-2)).
- Система проверок C++ целиком ([§8.1](../architecture/build-and-checks.md#s8-1)) и базовые проверки фронтенда: `tsc` strict, eslint, vitest ([§10.9](../architecture/frontend-input-ai.md#s10-9)).
- Hardware smoke на стенде: WASAPI shared, отсутствие и снятие устройства.

## Не входит

- Журнал правок и восстановление после падения — M01.
- Перевод остальных экранов и движок по умолчанию — M02.
- Пробы plugin ABI (B4) — [spike B4](../spikes/b4-plugin-probes.md), идёт параллельно M00–M02.

## Требования

FR-08 (A/B на движке), NFR-05, NFR-09, NFR-14 (локально: loopback + ticket), NFR-19, NFR-22 — [требования](../requirements.md#r3).

## Контракты

[§0](../stages.md#s0), [§6.1](../architecture/protocol.md#s6-1), [§6.2](../architecture/protocol.md#s6-2), [§6.3.1](../architecture/protocol.md#s6-3-1), [§6.6](../architecture/protocol.md#s6-6), [§6.7](../architecture/protocol.md#s6-7), [§8](../architecture/build-and-checks.md#s8), [§8.1](../architecture/build-and-checks.md#s8-1), [§10.2](../architecture/frontend-input-ai.md#s10-2), [§10.9](../architecture/frontend-input-ai.md#s10-9), [§11.1](../architecture/reuse-and-migration.md#s11-1).

## Задачи

Задачи [§15.1](../stages.md#s15-1) № 1–9, 13, 14, 18, 22.

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M00$' --no-tests=error --output-on-failure` и `pytest`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B1 и B5 пройдены ([§0](../stages.md#s0)).
- Новый Mixer проходит legacy-сценарий из UI, включая сохранение результата.
- Намеренно сломанная ветка ловится: аллокация в `process` (`-Wfunction-effects`/RTSan), гонка данных (TSan), выход за буфер (ASan), ослабленный допуск golden (защита путей), голый `NOLINT` (clang-tidy) ([§8.1](../architecture/build-and-checks.md#s8-1)).
- Hardware smoke на стенде пройден; пропуск — «не проверено».
