# M11 — DAWproject, шаблоны, огибающая высоты клипа

Веха [плана DAW](../README.md#milestones). **Этап:** D2 · **Метка приёмки:** `M11` · **Оценка:** 4–8 нед. (было 4–7 в R1; перенесена в R2, экспорт стемов — в M55, добавлены MIDI-ноты из M14, шаблоны проектов из M08 и огибающая высоты из M12 по [стратегической оценке 2026-12-15](../decisions.md#strategy-2026-12-15)) · **Зависит от:** [M10](M10-builtin-fx-automation.md), [M14](M14-midi-piano-roll.md) · **Детализация:** черновик

## Что умеет приложение

Обмен проектами с другими DAW через DAWproject, включая MIDI-ноты; шаблоны проектов и треков с цепочками эффектов; огибающая высоты внутри клипа.

**Сценарий демо** на установленной сборке:
1. Экспортировать проект с аудио- и MIDI-треками в DAWproject и импортировать обратно: темп, аудиоклипы, ноты, громкость и pan совпадают.
2. Импортировать DAWproject с несколькими темпами: до импорта выдаётся точное предупреждение.
3. Сохранить трек с цепочкой FX как шаблон и создать из него новый трек; создать проект из шаблона.
4. Нарисовать огибающую высоты внутри клипа и разрезать клип: форма сохранилась.

## Входит

- DAWproject: обязательный профиль, включая MIDI-ноты.
- Шаблоны проектов (из [M08](M08-workspace.md)) и треков ([§10.8](../architecture/frontend-input-ai.md#s10-8)).
- Огибающая высоты клипа (из [M12](M12-warp-clip-envelopes.md), [§9b.5](../architecture/builtin-dsp.md#s9b-5)).

## Не входит

- Экспорт стемов — [M55](M55-export-publish.md).
- Сторонние плагины — [M19](M19-plugin-scanner-safe-mode.md)–[M21](M21-vst3-instruments.md).

## Требования

FR-62, FR-84 (высота) — [требования](../requirements.md#r3).

## Контракты

[§7.2](../architecture/project-model.md#s7-2), [§9b.5](../architecture/builtin-dsp.md#s9b-5), [§10.8](../architecture/frontend-input-ai.md#s10-8).

<a id="tasks"></a>

## Задачи

**Черновик.** Перед стартом вехи агент составляет таблицу задач по образцу [M04](M04-timeline-player.md#tasks) и выносит её отдельным docs-PR на одобрение владельца (навык `daw-task`).

<a id="acceptance"></a>

## Приёмка

- На установленной сборке зелёные `ctest --test-dir build -C Release -L '^M11$' --no-tests=error --output-on-failure` и `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`; hardware-пропуск — «не проверено».
- Сценарий демо пройден вручную владельцем.
- Обязательный профиль DAWproject (один темп, один размер, аудиоклипы, MIDI-ноты, громкость и pan треков): импорт и round-trip ±1 tick без предупреждений. Остальное — round-trip или точное предупреждение до импорта. Текущий импортёр Tracktion игнорирует `isBeats` ([DAWprojectImport.cpp:984](../../../vendor/tracktion/repo/modules/tracktion_engine/project/dawproject/tracktion_DAWprojectImport.cpp)).
- Огибающая высоты применяется с точностью до сэмпла и сохраняет форму при split.
