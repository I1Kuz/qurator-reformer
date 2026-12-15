# M11 — Стемы, DAWproject, шаблоны треков

Веха [плана DAW](../README.md#milestones). **Этап:** D2 · **Метка приёмки:** `M11` · **Оценка:** 4–7 нед. · **Зависит от:** [M06](M06-ai-timeline-export.md), [M08](M08-workspace.md), [M10](M10-builtin-fx-automation.md) · **Детализация:** черновик

## Что умеет приложение

Экспорт стемов, обмен проектами с другими DAW через DAWproject, шаблоны треков с цепочками эффектов.

**Сценарий демо** на установленной сборке:
1. Экспортировать стемы всех треков.
2. Экспортировать проект в DAWproject и импортировать обратно: темп, аудиоклипы, громкость и pan совпадают.
3. Импортировать DAWproject с несколькими темпами: до импорта выдаётся точное предупреждение.
4. Сохранить трек с цепочкой FX как шаблон и создать из него новый трек.

## Входит

- Экспорт стемов ([§9.2](../architecture/realtime-and-render.md#s9-2)).
- DAWproject: обязательный профиль без MIDI.
- Шаблоны треков ([§10.8](../architecture/frontend-input-ai.md#s10-8)).

## Не входит

- MIDI-ноты в обязательном профиле DAWproject — [M14](M14-midi-piano-roll.md).
- MIDI-треки и piano roll — [M14](M14-midi-piano-roll.md).
- Сторонние плагины — [M19](M19-plugin-scanner-safe-mode.md)–[M21](M21-vst3-instruments.md).

## Требования

FR-61, FR-62 — [требования](../requirements.md#r3).

## Контракты

[§9.2](../architecture/realtime-and-render.md#s9-2), [§10.8](../architecture/frontend-input-ai.md#s10-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M11$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Обязательный профиль DAWproject (один темп, один размер, аудиоклипы, громкость и pan треков): импорт и round-trip ±1 tick без предупреждений. Остальное — round-trip или точное предупреждение до импорта. Текущий импортёр Tracktion игнорирует `isBeats` ([DAWprojectImport.cpp:984](../../../vendor/tracktion/repo/modules/tracktion_engine/project/dawproject/tracktion_DAWprojectImport.cpp)).
