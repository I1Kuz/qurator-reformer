# M29 — Браузерный плеер: preview и транспорт

Веха [плана DAW](../README.md#milestones). **Этап:** DW · **Метка приёмки:** `M29` · **Оценка:** 5–9 нед. · **Зависит от:** [M02](M02-react-app.md), [spike DW](../spikes/dw-spike.md) · **Детализация:** задачи расписаны

## Что умеет приложение

Проект на сервере слышно в браузере: preview-сегменты Opus и lossless, кеш OPFS, часы проекта и планировщик клипов. Гейн и структура проекта пока на подготовленном PCM.

**Сценарий демо** на установленной сборке:
1. Открыть проект в Chrome и нажать Play.
2. Seek в 100 случайных точек: без щелчков и повторов.
3. Открыть проект 96 кГц при звуковой карте 44,1 кГц.

## Входит

- Задачи W1–W10 ([§12a.1](../architecture/wasm-player.md#s12a-1)–[§12a.5](../architecture/wasm-player.md#s12a-5)).

## Не входит

- Граф, эффекты и автоматизация в браузере — [M30](M30-browser-graph-fx.md).
- Freeze в браузере — [M31](M31-browser-freeze-report.md).

## Требования

FR-70 (прослушивание), NFR-23 — [требования](../requirements.md#r3).

## Контракты

[§12a](../architecture/wasm-player.md#s12a), [§12a.4](../architecture/wasm-player.md#s12a-4), [§12a.5](../architecture/wasm-player.md#s12a-5), [§15.2](../stages.md#s15-2).

<a id="tasks"></a>

## Задачи

Каждая задача 0,5–3 дня; повторяемые — отдельно на FX, браузер или профиль. Задача из другой вехи помечена в «После» своей вехой; D2 → M08, D6 → M25.

| № | Дни | После | Артефакт | Приёмка |
|---|---:|---|---|---|
| W1 | 2 | S7 (spike DW) | `preview-manifest-v1` + vectors | JS и сервер совпадают по диапазонам и digest, включая последний короткий сегмент |
| W2 | 2 | S7 (spike DW) | `freeze-manifest-v1` + vectors | native и JS читают main/aux, pre/post tap, preroll, tail, compensated origin (B6) |
| W3 | 2 | W1 | `preview_packager` | идемпотентная публикация всего представления; отмена не оставляет видимого неполного manifest |
| W4 | 3 | W1, W3 | `decode_worker` | demux, Opus, trim, random seek проходят S4 во всех обязательных браузерах (B8) |
| W5 | 2 на профиль | W1 | `lossless_reader` | integer PCM и float32 freeze побайтно совпадают с декодированным эталоном |
| W6 | 2 | W3 | `segment_cache` | cold, warm, eviction, отказ квоты, приватный режим, смена principal — предсказуемо |
| W7 | 2 | S5 (spike DW) | `pcm_ring` | wrap u32, заполнение, голодание, seek при активном producer — под нагрузкой |
| W8 | 2 | S5 (spike DW) | `pcm_transfer` | лимит кредитов при зависшем consumer, буферы возвращаются, устаревший пакет не слышен |
| W9 | 3 | W7, W8 | `project_clock` | четыре частоты [§7.1](../architecture/project-model.md#s7-1), ступени темпа, точная граница loop, непрерывный выходной SRC (B7) |
| W10 | 3 | W9 | `clip_scheduler` | split внутри fade, перекрывающиеся клипы и SRC сохраняют положение сэмпла |

Итого не меньше 23 рабочих дней задач (задачи «на профиль/семейство/браузер» повторяются).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M29$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- B7 и B8 пройдены ([§0](../stages.md#s0)).
- Lossless: 0 потерянных и 0 повторённых frames; Opus — по [§12a.5](../architecture/wasm-player.md#s12a-5).
