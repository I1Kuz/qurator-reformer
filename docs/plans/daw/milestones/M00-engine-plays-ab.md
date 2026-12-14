# M00 — Движок играет A/B через React-микшер

Веха [плана DAW](../README.md#milestones). **Этап:** D0 · **Метка приёмки:** `M00` · **Оценка:** 6–9 нед. · **Зависит от:** — · **Детализация:** задачи расписаны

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

<a id="tasks"></a>

## Задачи

Имена файлов и тестов — предлагаемые. Номера сквозные по D0; задача из другой вехи помечена в «После» своей вехой. Тесты несут метку вехи, железные — ещё `hardware`.

| № | Дни | После | Артефакт | Готово, когда |
|---|---:|---|---|---|
| 1 | 1 | — | `native/DEPENDENCIES.md`, lock сабмодулей | SHA всего дерева совпадают с [§8](../architecture/build-and-checks.md#s8); один JUCE target |
| 2 | 2 | 1 | `native/CMakeLists.txt`, пресеты Windows/Linux | чистые Release/Debug на Windows, Linux compile, отчёт реальных версий заголовков (B1) |
| 3 | 2 | 2 | `engine_app`, `hello_edit` | Edit создан, импульс прошёл через hosted-драйвер без устройства, процесс штатно завершился; Linux run smoke |
| 4 | 1,5 | — | `tests/fixtures/daw/legacy`, `test_ab_baseline` | эталон numpy-кода снят, включая экспорт при включённых original и level match ([§11.1](../architecture/reuse-and-migration.md#s11-1)) |
| 5 | 2 | — | `protocol/v1/registry.json`, таблица legacy API | каждый публичный вызов UI описан: args/result, роль, область, local-only или заменяющая команда |
| 6 | 2 | 5 | `protocol/v1/vectors`, тесты кодеков Python/JS/C++ | три реализации совпадают по digest, ошибкам, дубликатам ключей, граничным числам; оба обязательных vector [§6.3.1](../architecture/protocol.md#s6-3-1) и byte-фикстура snapshot [§6.2](../architecture/protocol.md#s6-2) воспроизводятся побайтно; int в поле `f64` принимается, float в `u53` → `E_SCHEMA` |
| 7 | 2 | 2, 6 | `EngineClient`, `engine/ipc`, `ipc_framing` | частичные чтения, EOF, wrong version, stale epoch, задержанный ответ покрыты |
| 8 | 2 | 3, 7 | `engine/ab_session`, `ab_mix_parity` | original/mix, solo/mute, master gain, attenuation совпадают с №4 |
| 9 | 2 | 8 | `ab_transport_export` | seek, loop, естественный конец, WAV-экспорт из original preview, закрытие сессии совпадают с эталоном (B5) |
| 13 | 1,5 | 7 | native telemetry reader, `spsc_wrap` | полное кольцо, wrap, медленный reader, другой epoch, неподдержанный ABI → ожидаемые статусы |
| 14 | 2 | 5, 6 | local bootstrap + WS-клиент + mock | повторный ticket и устаревшая сессия отвергнуты; Model Hub открывается без движка |
| 18 | 2 | 8, 9, 14 | перевод Mixer, интеграция shell | полный legacy-сценарий из UI, включая сохранение результата (B3) |
| 22 | 2 | 8, 13, 18 | `hardware_ab_smoke`, отчёт таймингов | WASAPI shared, выбранные block/rate, отсутствие и снятие устройства, физический выход проверены на стенде |

Итого 24 рабочих дней задач; остальное в оценке вехи — интеграция, проверки и исправления.

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M00$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B1 и B5 пройдены ([§0](../stages.md#s0)).
- Новый Mixer проходит legacy-сценарий из UI, включая сохранение результата.
- Намеренно сломанная ветка ловится: аллокация в `process` (`-Wfunction-effects`/RTSan), гонка данных (TSan), выход за буфер (ASan), ослабленный допуск golden (защита путей), голый `NOLINT` (clang-tidy) ([§8.1](../architecture/build-and-checks.md#s8-1)).
- Hardware smoke на стенде пройден; пропуск — «не проверено».
