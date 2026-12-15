# M32 — Freeze в браузере и отчёт по браузерам

Веха [плана DAW](../README.md#milestones). **Этап:** DW · **Метка приёмки:** `M32` · **Оценка:** 4–7 нед. · **Зависит от:** [M26](M26-freeze-bounce.md), [M31](M31-browser-graph-fx.md) · **Детализация:** задачи расписаны

## Что умеет приложение

Треки с desktop-only плагинами играют в браузере через freeze; UI показывает неслышимые дорожки и `needs_freeze`. Плеер проверен в Chrome, Edge, Firefox.

**Сценарий демо** на установленной сборке:
1. Открыть проект с замороженным VST3-треком: он звучит.
2. Изменить трек: UI показывает `needs_freeze`.
3. Играть 32 трека 10 минут в трёх браузерах.

## Входит

- Задачи W17–W21 ([§12a.6](../architecture/wasm-player.md#s12a-6), [§12a.7](../architecture/wasm-player.md#s12a-7), [§12a.8](../architecture/wasm-player.md#s12a-8)).

## Не входит

- Remote-выпуск — [M33](M33-remote-release.md).

## Требования

FR-70, NFR-23 — [требования](../requirements.md#r3).

## Контракты

[§12a.6](../architecture/wasm-player.md#s12a-6), [§12a.7](../architecture/wasm-player.md#s12a-7), [§12a.8](../architecture/wasm-player.md#s12a-8), [§15.2](../stages.md#s15-2).

<a id="tasks"></a>

## Задачи

Каждая задача 0,5–3 дня; повторяемые — отдельно на FX, браузер или профиль. Задача из другой вехи помечена в «После» своей вехой; D2 → M09, D6 → M26.

| № | Дни | После | Артефакт | Приёмка |
|---|---:|---|---|---|
| W17 | 3 | W2 (M30), W14 (M31), D6 (M26) | `freeze_substitution` | два независимых выхода, входящий и исходящий sidechain, unfreeze, устаревший результат |
| W18 | 2 | W16 (M31), W17 | `player_ui` | playhead, метры, `buffering`, частичная смесь, `needs_freeze`, отмена и ошибка задания видны |
| W19 | 2 | W4 (M30), W6 (M30), W18 | `remote_auth_smoke` | OIDC redirect, восстановление проекта, изолированный и fallback-профили, отказ доступа к сегменту |
| W20 | 2 на браузер | W15–W19 (W15 — M31, W19 — M32) | `DW-browser-report` | Chrome, Edge, Firefox на матрице [§14](../architecture/bench-and-ci.md#s14): пропуски, p99/max, память, режим питания, точные builds |
| W21 | 2 | W20 | `DW-release-manifest` | обязательные трассы и тесты в CI; hardware-пропуск — «не проверено» |

Итого не меньше 11 рабочих дней задач (задачи «на профиль/семейство/браузер» повторяются).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M32$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B6 (JS, тест `b6_js`, W17).
- 32 stereo × 5 мин: 0 недостающих frames за 10 мин на основном ПК в Chrome, Edge, Firefox по внешней записи.
- Первый звук от Play после `resume()` ≤ 2 с из кеша и ≤ 5 с из сети 25 Мбит/с (подготовленный Opus; авторизация, загрузка WASM и генерация preview — отдельные таймеры).
- Устаревший freeze → `needs_freeze`.
