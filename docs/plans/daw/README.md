# DAW Architecture Plan — BS-RoFormer Studio → DAW (JUCE + Tracktion Engine)

**Версия:** v4.6 (2026-12-15): ранний релиз R0 «таймлайн + ИИ» с минимальным платным ИИ-сервером, ответы владельца на анкету из 100 вопросов ([решения](decisions.md#owner-2026-12-15)). v4.5 (2026-12-14): план разнесён по файлам, этапы разрезаны на вехи по 4–8 недель ([карта вех](#milestones)). v4.4 (2026-12-11) вносит [анализ требований](requirements.md): правило «наш код или Tracktion» ([§5](architecture/engine-and-layers.md#s5), [§9b.8](architecture/builtin-dsp.md#s9b-8)), правило адаптера ([§6.4](architecture/protocol.md#s6-4)), пробелы требований в D1 и DF1 ([§10.8](architecture/frontend-input-ai.md#s10-8)), новые вопросы владельцу ([§13](decisions.md#s13)). v4.3 добавляет режим **Connect** ([§12b](architecture/server-and-connect.md#s12b), этап DN): один проект на всех устройствах, передача правки между ними, звук и задания на выбранном устройстве; заменяет прежний «Hybrid». v4.2 добавляет функции для конкуренции с массовыми DAW: каталог встроенных эффектов, модуляцию, секвенсор и паттерны, контроллеры, live-режим, синтезатор ([§9b](architecture/builtin-dsp.md#s9b), [§10.4](architecture/frontend-input-ai.md#s10-4)–10.6, этапы DF1, DM, DC, DF2, DL, DS). Remote-режим: WASM-плеер в браузере ([§12a](architecture/wasm-player.md#s12a)), сервер без рендера в реальном времени. Учтены четыре строгих ревью: [ревью 1](../reviews/DAW_PLAN_REVIEW_2026-12-10.md), [ревью 2](../reviews/DAW_PLAN_REVIEW_2_2026-12-10.md), [ревью 3](../reviews/DAW_PLAN_REVIEW_3_2026-12-10.md), [ревью 4](../reviews/DAW_PLAN_REVIEW_4_2026-12-10.md). Ключевые факты всех ревью перепроверены по исходникам в `docs/vendor/` и в коде проекта. В v4.1 внесена группа «до кода D0» ревью 4 (§10 ревью); пункты групп «внутри этапа» и «после измерений» вносятся в своих этапах.

**Статус:** можно начинать D0. Первыми идут задачи 1–6 вехи [M00](milestones/M00-engine-plays-ab.md#tasks), съёмка эталона A/B и [spike DW](spikes/dw-spike.md#tasks) (S1–S7). Блокеры B1–B5 — **контрольные точки внутри D0**, а не условие входа ([§0](stages.md#s0)).

**Как читать числа.** Все бюджеты, лимиты, квоты и оценки — **целевые значения, предложенные к приёмке**. Каждое подтверждается или правится по первому замеру на стенде ([§14](architecture/bench-and-ci.md#s14)) и записывается сюда с датой. Число, которого ещё нет, помечено `[ЗАМЕР Dn]`.

**Принятые решения владельца** (меняются только отдельным решением):
- лицензия **AGPL-3.0-or-later**;
- движок — **JUCE + Tracktion Engine**, отдельный нативный процесс `bsr-engine`;
- UI и команды пользователя — на фронтенде, **один протокол** для local и remote (граница ввода уточнена в [§10.1](architecture/frontend-input-ai.md#s10-1));
- плагины **VST3**; производственный **CLAP — после R4** (этап DCL, решение владельца 2026-12-11); VST2 нет.

## Как устроен план

План разнесён по файлам (v4.5, 2026-12-14). Номера разделов «§N» сохранены: ссылка «§6.4» ведёт в файл, где теперь лежит этот раздел.

| Файл | Разделы | Что внутри |
|---|---|---|
| [README.md](README.md) | шапка, §1 | решения владельца, как читать числа, цели и не-цели |
| [milestones/](#milestones) | — | вехи: что умеет каждая сборка, задачи, приёмка |
| [spikes/](#milestones) | — | исследования без новой сборки |
| [stages.md](stages.md) | §0, §15 | вход в D0, контрольные точки, этапы, пошаговые планы D0 и DW |
| [requirements.md](requirements.md) | анализ требований §2, §3, §6, §7 | сценарии, требования FR/NFR, пробелы, трассировка |
| [decisions.md](decisions.md) | §13; анализ требований §4, §5 | продуктовые решения, выбор архитектуры (AD), конфликты требований |
| [risks.md](risks.md) | §16 | риски |
| [architecture/licensing.md](architecture/licensing.md) | §2 | лицензирование |
| [architecture/engine-and-layers.md](architecture/engine-and-layers.md) | §3–§5 | задержка, процесс движка, слои |
| [architecture/protocol.md](architecture/protocol.md) | §6 | протокол v1, журнал, IPC, телеметрия |
| [architecture/project-model.md](architecture/project-model.md) | §7 | сущности, время, файлы, undo, freeze |
| [architecture/build-and-checks.md](architecture/build-and-checks.md) | §8 | сборка, поставка, проверки C++ и Python |
| [architecture/realtime-and-render.md](architecture/realtime-and-render.md) | §9 | реальное время, PDC, офлайн-рендер |
| [architecture/plugins.md](architecture/plugins.md) | §9a | VST3 и CLAP |
| [architecture/builtin-dsp.md](architecture/builtin-dsp.md) | §9b | встроенные эффекты, модуляция, инструменты |
| [architecture/frontend-input-ai.md](architecture/frontend-input-ai.md) | §10 | ввод, фронтенд, ИИ, контроллеры, проверки фронтенда |
| [architecture/reuse-and-migration.md](architecture/reuse-and-migration.md) | §11 | переиспользование, миграция A/B-микшера |
| [architecture/wasm-player.md](architecture/wasm-player.md) | §12a | WASM-плеер |
| [architecture/server-and-connect.md](architecture/server-and-connect.md) | §12, §12b | серверный режим, Connect |
| [architecture/bench-and-ci.md](architecture/bench-and-ci.md) | §14 | стенд, наблюдаемость, фикстуры и CI |

Разделы анализа требований помечены якорями `#rN`, разделы плана — `#sN`.

<a id="milestones"></a>

## Карта вех

Этап из [§15](stages.md#s15) разрезан на **вехи по 4–8 недель**. Каждая веха заканчивается **устанавливаемой сборкой**, в которой работает всё, что сделано до неё; сценарий демо в файле вехи проходится вручную. Сборки R0–R4 — публичные релизы, остальные — для владельца и тестеров. Метка приёмки вехи в CI — её номер (`M00`, `M01`, …). Оценки вех — деление оценок этапов из [§15](stages.md#s15) (ревью 2, для D7 и DW — ревью 3), а не новый замер; DM (M28) оставлен одной вехой 6–10 недель. Новые вехи M07, M12, M18, M32, M39 и состав R0–R4 — по [анкете владельца 2026-12-15](decisions.md#owner-2026-12-15); их оценки — предварительные, не деление оценок этапов.

**Как читать таблицу.**
- **Номер** — порядок, выбранный владельцем: один разработчик, вехи идут последовательно ([§15](stages.md#s15)).
- **Зависит от** — что вехе действительно нужно. Веху, у которой все зависимости приняты, можно сдвинуть раньше или вести параллельно другим агентом.
- **Задачи:** «есть» — таблица задач по 1–3 дня в файле вехи; «черновик» — таблицу составляют в начале вехи отдельным docs-PR на одобрение владельца (навык `daw-task`). Дальние вехи — черновики: их состав и приёмка уточняются.
- **Статус** ведётся только здесь: «не начата», «в работе», «принята». Веха принята, когда пройдена её приёмка.
- **Приёмка** — только в файле вехи (раздел «Приёмка»); в таблице этапов [§15](stages.md#s15) остались ссылки на неё.

| Веха | Что умеет приложение | Этап | Зависит от | Оценка, нед. | Релиз | Задачи | Статус |
|---|---|---|---|---|---|---|---|
| [M00](milestones/M00-engine-plays-ab.md) | Движок играет A/B через React-микшер | D0 | — | 4–7 |  | есть | не начата |
| [M01](milestones/M01-device-and-checks.md) | Движок устойчив к устройству и защищён проверками | D0 | M00 | 3–5 |  | есть | не начата |
| [M02](milestones/M02-edits-survive-crash.md) | Правки переживают падение движка | D0 | M00 | 4–7 |  | есть | не начата |
| [M03](milestones/M03-react-app.md) | Всё приложение на React | D0 | M02, spike B4 | 3–6 |  | есть | не начата |
| [M04](milestones/M04-timeline-player.md) | Плеер таймлайна | D1 | M03 | 5–8 |  | есть | не начата |
| [M05](milestones/M05-clip-editor.md) | Редактор клипов | D1 | M04 | 5–8 |  | есть | не начата |
| [M06](milestones/M06-ai-timeline-export.md) | ИИ-разделение на таймлайне и экспорт | D1 | M04 | 4–7 |  | черновик | не начата |
| [M07](milestones/M07-ai-server.md) | ИИ-сервер для машин без GPU | D7 (ранняя часть) | M06 | 5–8 | R0 | черновик | не начата |
| [M08](milestones/M08-workspace.md) | Рабочее место: история, версии, шаблоны | D1 | M04 | 4–7 |  | черновик | не начата |
| [M09](milestones/M09-buses-sends-pdc.md) | Шины, посылы и PDC | D2 | M04 | 4–7 |  | черновик | не начата |
| [M10](milestones/M10-builtin-fx-automation.md) | Встроенные эффекты и автоматизация | D2 | M09 | 5–9 |  | черновик | не начата |
| [M11](milestones/M11-stems-dawproject.md) | Стемы, DAWproject, шаблоны треков | D2 | M06, M08, M10 | 4–7 |  | черновик | не начата |
| [M12](milestones/M12-warp-clip-envelopes.md) | Warp и огибающие клипа | D1 (warp) | M05 | 5–8 |  | черновик | не начата |
| [M13](milestones/M13-live-scenes.md) | Live: сцены и слоты | DL | M11, M12 | 4–6 | R1 | черновик | не начата |
| [M14](milestones/M14-midi-piano-roll.md) | MIDI и piano roll | D3 | M05, spike B4 | 5–8 |  | черновик | не начата |
| [M15](milestones/M15-sampler-midi-learn.md) | Сэмплер, драм-машина, MIDI learn, SMF | D3 | M14 | 5–8 |  | черновик | не начата |
| [M16](milestones/M16-patterns-step-sequencer.md) | Паттерны и пошаговый секвенсор | D3 | M14 | 4–7 |  | черновик | не начата |
| [M17](milestones/M17-composition-tools.md) | Инструменты сочинения | D3 | M14 | 4–8 |  | черновик | не начата |
| [M18](milestones/M18-ai-audio-to-midi.md) | ИИ: аудио → MIDI и бит голосом | D6 (ранняя часть) | M07, M14 | 4–7 |  | черновик | не начата |
| [M19](milestones/M19-plugin-scanner-safe-mode.md) | Сканер плагинов и безопасный режим | D4 | M03, spike B4 | 4–8 |  | черновик | не начата |
| [M20](milestones/M20-vst3-state-latency.md) | VST3: state, пресеты, задержка, свой GUI | D4 | M09, M19 | 4–8 |  | черновик | не начата |
| [M21](milestones/M21-vst3-instruments.md) | VST3-инструменты, MIDI-FX, multi-out, sidechain | D4 | M10, M14, M20 | 5–9 |  | черновик | не начата |
| [M22](milestones/M22-df1-filters-presets.md) | Эффекты DF1, пачка 1: фильтры и пресеты | DF1 | M10, spike DW (S2) | 5–9 |  | черновик | не начата |
| [M23](milestones/M23-df1-delay-reverb.md) | Эффекты DF1, пачка 2: дилеи и ревербератор | DF1 | M15, M16, M17, M22 | 4–7 | R2 | черновик | не начата |
| [M24](milestones/M24-recording.md) | Запись | D5 | M09, M14 | 4–7 |  | черновик | не начата |
| [M25](milestones/M25-takes-comping.md) | Дубли, comping, темы и доступность | D5 | M21, M24 | 5–8 | R3 | черновик | не начата |
| [M26](milestones/M26-df1-dynamics-distortion.md) | Эффекты DF1, пачка 3: динамика и искажения | DF1 | M22 | 4–8 |  | черновик | не начата |
| [M27](milestones/M27-df1-modulation-rhythm.md) | Эффекты DF1, пачка 4: модуляционные и ритмические | DF1 | M22 | 4–7 |  | черновик | не начата |
| [M28](milestones/M28-modulation.md) | Модуляция | DM | M22, M20 | 6–10 |  | черновик | не начата |
| [M29](milestones/M29-controllers.md) | MIDI-контроллеры | DC | M15, M20, M26, M27, M28 | 4–7 | R4 | черновик | не начата |
| | **После R4** — порядок предварительный, решение владельца | | | | | | |
| [M30](milestones/M30-freeze-bounce.md) | Freeze и bounce | D6 | M10, M21 | 5–9 |  | черновик | не начата |
| [M31](milestones/M31-ai-remix-mastering.md) | ИИ-ремикс и мастеринг по стемам | D6 | M06, M10 | 4–8 |  | черновик | не начата |
| [M32](milestones/M32-ai-tools.md) | ИИ-инструменты: голос, генерация, очистка | D6 | M07, M31 | 5–8 |  | черновик | не начата |
| [M33](milestones/M33-server-sessions.md) | Сервер: сессии и хранение | D7 | M07, M04, M19 | 5–9 |  | черновик | не начата |
| [M34](milestones/M34-server-jobs-export.md) | Сервер: очередь заданий и экспорт | D7 | M30, M33 | 5–9 |  | черновик | не начата |
| [M35](milestones/M35-browser-player-preview.md) | Браузерный плеер: preview и транспорт | DW | M03, spike DW | 5–9 |  | есть | не начата |
| [M36](milestones/M36-browser-graph-fx.md) | Граф и эффекты в браузере | DW | M10, M35 | 5–9 |  | есть | не начата |
| [M37](milestones/M37-browser-freeze-report.md) | Freeze в браузере и отчёт по браузерам | DW | M30, M36 | 4–7 |  | есть | не начата |
| [M38](milestones/M38-remote-release.md) | Remote-выпуск | D7 + DW | M34, M37 | 4–8 | Remote | черновик | не начата |
| [M39](milestones/M39-llm-assistant.md) | LLM-ассистент | DA | M33 | 5–8 |  | черновик | не начата |
| [M40](milestones/M40-connect-devices.md) | Connect: устройства и ретрансляция | DN | M38 | 4–7 |  | черновик | не начата |
| [M41](milestones/M41-connect-replication.md) | Connect: репликация журнала | DN | M40 | 5–8 |  | черновик | не начата |
| [M42](milestones/M42-connect-handover.md) | Connect: передача правки между устройствами | DN | M41 | 4–7 |  | черновик | не начата |
| [M43](milestones/M43-connect-media-audio.md) | Connect: медиа и звук между устройствами | DN | M42 | 4–7 |  | черновик | не начата |
| [M44](milestones/M44-connect-jobs.md) | Connect: задания на устройстве и помощь браузеру | DN | M43 | 4–7 | Connect | черновик | не начата |
| [M45](milestones/M45-clap.md) | Производственный CLAP | DCL | M21, spike B4 | 5–9 |  | черновик | не начата |
| [M46](milestones/M46-df2-basic.md) | Эффекты DF2, пачка 1 | DF2 | M27, M28 | 4–7 |  | черновик | не начата |
| [M47](milestones/M47-df2-character.md) | Эффекты DF2, пачка 2 | DF2 | M27, M28 | 4–7 |  | черновик | не начата |
| [M48](milestones/M48-df2-eq-convolution.md) | Эффекты DF2, пачка 3 | DF2 | M27, M28 | 4–7 |  | черновик | не начата |
| [M49](milestones/M49-df2-tables-pitch.md) | Эффекты DF2, пачка 4 | DF2 | M27, M28 | 4–7 |  | черновик | не начата |
| [M50](milestones/M50-df2-containers-pitch-correction.md) | Эффекты DF2, пачка 5 | DF2 | M27, M28 | 4–7 |  | черновик | не начата |
| [M51](milestones/M51-live-recording.md) | Live: запись в слот и в аранжировку | DL | M13, M24, M29 | 3–5 |  | черновик | не начата |

Исследования без новой сборки: [Spike B4: пробы plugin ABI](spikes/b4-plugin-probes.md), [Spike DW: WASM-плеер](spikes/dw-spike.md), [Исследование D8: совместное редактирование](spikes/d8-collaboration.md), [Spike DS: синтезатор](spikes/ds-synth.md).

Покрытие требований вехами — в [requirements.md](requirements.md#coverage).

<a id="s1"></a>

## 1. Цели и не-цели

**Цели**
1. DAW: аудио- и MIDI-треки, клипы, микшер с шинами и посылами, автоматизация, VST3 (CLAP — после R4), запись, экспорт.
2. Сохранить уникальное: ИИ-разделение на таймлайне, Model Hub, AI Audio Lab, мастеринг.
3. Один фронтенд (WebView2 локально / браузер удалённо) и один протокол.
4. **C++ владеет графом воспроизведения, записью с устройства и аудио-callback. Python runtime выполняет офлайн-DSP и инференс; результат входит в проект одной транзакцией импорта.**

**Не-цели первого релиза**
- Запись, живой мониторинг и игра на плагинном инструменте в браузере. Remote v1 — прослушивание и редактирование: звук считает WASM-плеер в браузере ([§12a](architecture/wasm-player.md#s12a)), дорожки со сторонними плагинами играют как freeze-аудио. Для записи и живой игры — desktop-приложение. Управление проектом на своём ПК из браузера и продолжение работы на другом устройстве — режим Connect ([§12b](architecture/server-and-connect.md#s12b), этап DN) после D7.
- Сторонние плагины (VST3/CLAP) в браузере: браузер не загружает нативные DLL.
- Гарантия воспроизведения в браузере **любого** desktop-проекта: она зависит от полноты freeze и мощности устройства слушателя. UI до Play показывает неслышимые дорожки и причины ([§12a.7](architecture/wasm-player.md#s12a-7)); частичное прослушивание — по явному выбору.
- Рендер звука на сервере в реальном времени. Поток звука в браузер в режиме Connect идёт с устройства пользователя, а не с сервера ([§12b.5](architecture/server-and-connect.md#s12b-5)).
- Совместное редактирование (исследование D8).
- Realtime warp (офлайн-stretch — D6; выбор библиотеки — [§9b.5](architecture/builtin-dsp.md#s9b-5)). Профили MIDI-контроллеров и Mackie Control входят в первый релиз (DC), прочие control surfaces — позже.
- Собственный синтезатор уровня «модульный синт с wavetable» — после первого релиза (этап DS, [§9b.4](architecture/builtin-dsp.md#s9b-4)); в первом релизе — сэмплер и простой синт D3.
- **VST2.** Steinberg прекратил выдачу новых лицензий на VST2 SDK (2018), а его условия несовместимы с AGPL. Хостинг через реверс-инжиниринговые заголовки — юридический риск. Поддержки нет.
- macOS/Linux-клиент. Ядро без Windows-only API; headless Linux — серверная цель: compile + run smoke с виртуальным драйвером с D0.
- 32-битные плагины (`unsupported_arch`).
- Перенос произвольного проекта с плагинами на сервер в desktop-релизе D5 (совместимый freeze — приёмка D6 и условие D7).
