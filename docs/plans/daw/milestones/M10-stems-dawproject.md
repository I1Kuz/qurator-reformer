# M10 — Стемы, DAWproject, шаблоны треков

Веха [плана DAW](../README.md#milestones). **Этап:** D2 · **Релиз:** R1 · **Метка приёмки:** `M10` · **Оценка:** 4–7 нед. · **Зависит от:** [M06](M06-ai-timeline-export.md), [M07](M07-workspace.md), [M09](M09-builtin-fx-automation.md) · **Детализация:** черновик

## Что умеет приложение

Экспорт стемов, обмен проектами с другими DAW через DAWproject, шаблоны треков с цепочками эффектов. Сборка вехи — публичный релиз **R1 «ранний доступ»**: таймлайн, ИИ-стемы на таймлайне, сведение с шинами и автоматизацией, эффекты волны 0, экспорт, темы.

**Сценарий демо** на установленной сборке:
1. Экспортировать стемы всех треков.
2. Экспортировать проект в DAWproject и импортировать обратно: темп, аудиоклипы, громкость и pan совпадают.
3. Импортировать DAWproject с несколькими темпами: до импорта выдаётся точное предупреждение.
4. Сохранить трек с цепочкой FX как шаблон и создать из него новый трек.

## Входит

- Экспорт стемов ([§9.2](../architecture/realtime-and-render.md#s9-2)).
- DAWproject: обязательный профиль без MIDI.
- Шаблоны треков ([§10.8](../architecture/frontend-input-ai.md#s10-8)).
- Release gate R1.

## Не входит

- MIDI-ноты в обязательном профиле DAWproject — [M11](M11-midi-piano-roll.md).
- MIDI-треки и piano roll — [M11](M11-midi-piano-roll.md).
- Сторонние плагины — [M17](M17-plugin-scanner-safe-mode.md)–[M19](M19-vst3-instruments.md).

## Требования

FR-61, FR-62 — [требования](../requirements.md#r3).

## Контракты

[§9.2](../architecture/realtime-and-render.md#s9-2), [§10.8](../architecture/frontend-input-ai.md#s10-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M10$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Обязательный профиль DAWproject (один темп, один размер, аудиоклипы, громкость и pan треков): импорт и round-trip ±1 tick без предупреждений. Остальное — round-trip или точное предупреждение до импорта. Текущий импортёр Tracktion игнорирует `isBeats` ([DAWprojectImport.cpp:984](../../../vendor/tracktion/repo/modules/tracktion_engine/project/dawproject/tracktion_DAWprojectImport.cpp)).
- Вехи M00–M10 приняты на установленной сборке R1.
