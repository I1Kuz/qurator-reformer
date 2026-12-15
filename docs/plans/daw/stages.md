# Этапы и контрольные точки

Часть [плана DAW](README.md).

<a id="s0"></a>

## 0. Вход в D0 и контрольные точки

**Вход в D0:** согласованы envelope протокола ([§6.1](architecture/protocol.md#s6-1)–6.2), правила версий и области ответственности; есть доступ к пин-репозиториям ([§8](architecture/build-and-checks.md#s8)). Полный реестр команд и двоичные vectors — результаты задач №5–6 вехи [M00](milestones/M00-engine-plays-ab.md#tasks). B1 блокирует только работы, которым нужна нативная сборка; эталоны A/B, схемы и spike DW начинаются параллельно с B1.

| № | Контрольная точка (B1–B5 — внутри D0, B6–B10 — spike DW, DW, D7) | Условие прохождения | Что разрешает |
|---|---|---|---|
| **B1** | Версии | Пины [§8](architecture/build-and-checks.md#s8) записаны в `native/DEPENDENCIES.md`. Чистая сборка использует одну копию JUCE. Артефакт сборки содержит реальные include paths и версии из скомпилированных заголовков | всю остальную работу D0 |
| **B2** | Подтверждённая правка не теряется и не дублируется | Матрица отказов — задача №12 и случаи №24 вехи [M02](milestones/M02-edits-survive-crash.md#tasks): убить host и engine до и после apply, commit и ACK; потерять ACK без убийства процессов. 100 повторов на точку: 0 потерь подтверждённых правок, 0 дубликатов | вместе с B3 и B5 — включить новый backend по умолчанию |
| **B3** | Нет универсального RPC | Реестр команд [§6.3.1](architecture/protocol.md#s6-3-1) покрывает каждый публичный вызов `WebApi` с ролью, областью и схемой ответа. Ни одна сетевая команда не принимает путь хоста. Все экраны работают через WS, Model Hub / Lab / Bench — без движка | то же |
| **B4** | Богатые события доходят до плагина | **Два независимых результата: CLAP и VST3.** CLAP здесь — минимальный хост только для тестового `clap_probe` (производственный CLAP — этап DCL): проба держит ABI событий и `PluginInstance` независимыми от VST3. Trace, записанный самими тестовыми плагинами: две перекрывающиеся ноты одной высоты и канала с разными ID; точка параметра на сэмпле 37 из 128; offset 0 и 127; кусочная обработка блока; seek; два параллельных Edit. Матрица потерь сохраняется | заморозить ABI событий (только при прохождении **обоих**). Провал VST3 через JUCE → spike прямого VST3-адаптера; D0 при этом может выпускать A/B-preview, ABI не замораживается |
| **B5** | Паритет с текущим A/B-микшером | Эталон [§11.1](architecture/reuse-and-migration.md#s11-1) снят с numpy-кода до переключения. Тот же набор действий на движке даёт тот же результат с допусками [§11.1](architecture/reuse-and-migration.md#s11-1) | вместе с B2 и B3 — включить backend по умолчанию |
| **B6** | Контракт freeze | Native и JS независимо читают один `FreezeManifestV1` ([§7.5](architecture/project-model.md#s7-5)). Фикстура: инструмент 440 Гц в main и 880 Гц в aux уходят в разные returns, плюс pre-fader sidechain — после подмены freeze на выходах те же сигналы. Закрыт, когда зелёные оба теста: `D6/b6_native` и `DW/b6_js` (W17) | заморозить `FreezeManifestV1` и формат freeze D6 |
| **B7** | Частота графа в браузере | Граф плеера исполняется на частоте **проекта**; один выходной SRC с непрерывной фазой выдаёт ровно запрошенные `N`. Сверка native ↔ WASM до SRC проходит для всех четырёх частот [§7.1](architecture/project-model.md#s7-1) при контексте 44,1 и 48 кГц | обещание звукового паритета [§12a](architecture/wasm-player.md#s12a) |
| **B8** | Адресация preview по сэмплам | Абсолютные диапазоны [§12a.5](architecture/wasm-player.md#s12a-5); проверка каждого стыка и 100 случайных seek. Lossless — точный PCM; Opus — 0 потерянных и 0 повторённых frames относительно непрерывного декода | DW preview и seek |
| **B9** | Смена графа во время воспроизведения | План строится вне worklet; на границе кванта ставится готовая версия. Тест: PCM незатронутой ветви не меняется, состояние FX не сбрасывается, граф отменённого seek не публикуется | DW во время редактирования |
| **B10** | Экспорт с desktop-only плагином | Сервер рендерит из актуального **lossless** freeze на тех же границах, включая aux. Устаревший ключ → явный отказ до старта рендера | серверный экспорт D7 |

Порядок: B1 → Hello-Edit → (B5, B2, B3 параллельно) → переключение backend; B4 — независимо, к заморозке ABI. B6–B9 — в spike DW ([§15.2](#s15-2)) и DW; B10 — к D7.

**Главная интеграционная фикстура:** проект **96 кГц** с многовыходным инструментом, sidechain и freeze, проигранный в браузере при **44,1 кГц** и экспортированный на сервере **без исходного плагина**. Её данные и native-эталон PCM создаются в D0 (№27), а проходится она по частям: B6 — в D6 и W17, B7 — в W9, B9 — в W15, B10 — в D7.

**Порядок заморозки схем:**
- в конце D0 замораживаются envelope и реестр [§6](architecture/protocol.md#s6), канонизация и vectors №6, SQL журнала [§6.4.1](architecture/protocol.md#s6-4-1), `protocol/events/v1` ([§9a.3](architecture/plugins.md#s9a-3), №25) и схема модели [§7.1](architecture/project-model.md#s7-1)–7.4 с правилом аддитивного minor;
- `PreviewManifestV1` — после S4 (W1);
- `FreezeManifestV1` и `render_key` — после B6.

До этого обе схемы манифестов публикуются со `status: "draft"`: код на них опирается, совместимость не обещается.

**Факты, из-за которых введён B4:** в Tracktion velocity ноты хранится в `uint8_t` ([MidiNote.h:87](../../vendor/tracktion/repo/modules/tracktion_engine/midi/tracktion_MidiNote.h)); `PluginRenderContext` содержит только `MidiMessageArray*`, `bufferStartSample` и `editTime` — публичного поля для своей очереди событий нет ([Plugin.h:85](../../vendor/tracktion/repo/modules/tracktion_engine/plugins/tracktion_Plugin.h)). Реальный путь описан в [§9a.3](architecture/plugins.md#s9a-3).

---

<a id="s15"></a>

## 15. Этапы

**Вехи.** Этап — группа вех по 4–8 недель; каждая веха заканчивается устанавливаемой сборкой ([карта вех](README.md#milestones)). D0 → M00–M03, D1 → M04–M06, M08, M12, D2 → M09–M11, D3 → M14–M17, DF1 → M22, M23, M26, M27, D4 → M19–M21, D5 → M24, M25, DM → M28, DC → M29, D6 → M18, M30–M32, D7 → M07, M33, M34, M38, DW → M35–M37, DN → M40–M44, DCL → M45, DF2 → M46–M50, DL → M13, M51, DA → M39 (M38 — также DW); D8 и DS — исследования ([spikes/](README.md#milestones)). Этап принят, когда приняты все его вехи.

**Приёмка вехи:** `ctest --test-dir build -C Release -L '^<MILESTONE>$' --no-tests=error --output-on-failure`, где CI подставляет номер вехи из manifest (`M00`, `M01`, …). CI дополнительно сверяет список обязательных имён тестов вехи с manifest — пустая или неполная метка не даёт зелёной приёмки. Пропуск hardware-теста имеет статус «не проверено», а не «пройдено». Для каждой вехи также `uv run pytest -q -p no:cacheprovider -k "not real_cuda"`.

**Оценки** — человеко-недели одного опытного разработчика, с интеграцией, тестами и исправлениями. Приведены две: ревью 1 и ревью 2. **Для планирования берём ревью 2**, кроме DW и D7 — для них оценка ревью 3 (покрывает состав v4).

| Этап | Цель и состав | Приёмка — в файлах вех | Зависит от | Ревью 1 | **Ревью 2** |
|---|---|---|---|---|---|
| **D0** | Пины, Hello-Edit, A/B на движке, протокол v1 + реестр, журнал и ограждение движка, WS + bootstrap, перевод всех экранов **на TypeScript + React ([§10.2](architecture/frontend-input-ai.md#s10-2)) с системой проверок [§10.9](architecture/frontend-input-ai.md#s10-9)**, системы проверок C++ ([§8.1](architecture/build-and-checks.md#s8-1)) и Python ([§8.2](architecture/build-and-checks.md#s8-2)), программный save/open минимального A/B-проекта, пробы двух plugin ABI, схема endpoint/шин | [M00](milestones/M00-engine-plays-ab.md#acceptance), [M01](milestones/M01-device-and-checks.md#acceptance), [M02](milestones/M02-edits-survive-crash.md#acceptance), [M03](milestones/M03-react-app.md#acceptance). | — | 6–10 | **15–26** *(9–15 + 3–5 за перенос фронтенда и [§10.9](architecture/frontend-input-ai.md#s10-9) + 2–4 за [§8.1](architecture/build-and-checks.md#s8-1) + 1–2 за [§8.2](architecture/build-and-checks.md#s8-2))* |
| **D1** | Аудиотаймлайн: треки, клипы (move/trim/split/fade/gain), транспорт, луп, метроном, темп/размер, сетка; импорт, peak cache, клавиши, пользовательский Save/Open, ИИ-импорт, офлайн-экспорт; **браузер сэмплов ([§9b.6](architecture/builtin-dsp.md#s9b-6)), реверс/нормализация/нарезка по транзиентам в клипы ([§10.4](architecture/frontend-input-ai.md#s10-4)), экспорт WAV/AIFF/FLAC/MP3/OGG/Opus с пресетами громкости ([§9.2](architecture/realtime-and-render.md#s9-2)), темы и масштаб интерфейса ([§10.7](architecture/frontend-input-ai.md#s10-7)), доступность, локализация, состояние рабочего места, шаблоны, индикатор нагрузки ([§10.8](architecture/frontend-input-ai.md#s10-8))** | [M04](milestones/M04-timeline-player.md#acceptance), [M05](milestones/M05-clip-editor.md#acceptance), [M06](milestones/M06-ai-timeline-export.md#acceptance), [M08](milestones/M08-workspace.md#acceptance), [M12](milestones/M12-warp-clip-envelopes.md#acceptance). | D0 | 8–14 | **18–30** *(10–17 + 3,5–5,5 за сэмплы, аудиоправку, форматы + 1–2 за темы и масштаб + 3–5 за [§10.8](architecture/frontend-input-ai.md#s10-8))* |
| **D2** | Шины, группы, посылы, sidechain (встроенный компрессор), PDC, автоматизация, встроенные FX (порт мастеринга) в `bsr_dsp_core` [§9a.6](architecture/plugins.md#s9a-6), LUFS/TP, экспорт стемов [§9.2](architecture/realtime-and-render.md#s9-2), DAWproject | [M09](milestones/M09-buses-sends-pdc.md#acceptance), [M10](milestones/M10-builtin-fx-automation.md#acceptance), [M11](milestones/M11-stems-dawproject.md#acceptance). | D1 | 10–18 | **13–23** |
| **D3** | Piano roll, сэмплер (из стемов) и простой синт, CC, expression, квантизация, MIDI learn с сохранением назначений, SMF import/export; **пошаговый секвенсор и паттерны, инструменты piano roll, арпеджиатор, нарезка в сэмплер ([§10.4](architecture/frontend-input-ai.md#s10-4))** | [M14](milestones/M14-midi-piano-roll.md#acceptance), [M15](milestones/M15-sampler-midi-learn.md#acceptance), [M16](milestones/M16-patterns-step-sequencer.md#acceptance), [M17](milestones/M17-composition-tools.md#acceptance). | D0 event bridge, D1 time map | 7–12 | **18–30** *(9–15 + 8,5–15 за секвенсор, паттерны, инструменты piano roll, слайсер)* |
| **D4** | Производственный VST3 (CLAP — этап DCL), сканер, generic и native GUI, state, пресеты, версии [§9a.9](architecture/plugins.md#s9a-9), MIDI-FX, multi-out, safe mode | [M19](milestones/M19-plugin-scanner-safe-mode.md#acceptance), [M20](milestones/M20-vst3-state-latency.md#acceptance), [M21](milestones/M21-vst3-instruments.md#acceptance). | D0, D2 PDC, D3 события | 12–22 | **13–25** *(16–30 без производственного CLAP)* |
| **D5** | Запись, punch, count-in, лупинг-тейки, comping, смена устройства, ASIO | [M24](milestones/M24-recording.md#acceptance), [M25](milestones/M25-takes-comping.md#acceptance). | D1, D2 PDC, стенд | 6–11 | **8–14** |
| **DF1** | Встроенные эффекты волны 1 — 20 штук ([§9b.2](architecture/builtin-dsp.md#s9b-2)) в `bsr_dsp_core`: карточки, golden-фикстуры, автоматический редактор параметров, собственные дисплеи фильтра/дилея/ревербератора; пресеты встроенных устройств и браузер пресетов ([§10.8](architecture/frontend-input-ai.md#s10-8)) | [M22](milestones/M22-df1-filters-presets.md#acceptance), [M23](milestones/M23-df1-delay-reverb.md#acceptance), [M26](milestones/M26-df1-dynamics-distortion.md#acceptance), [M27](milestones/M27-df1-modulation-rhythm.md#acceptance). | D2 (контракт ядра [§9a.6](architecture/plugins.md#s9a-6), PDC); S2 (lock emsdk) | — | **16–31** *(15–29 + 1–2 за пресеты)* |
| **DM** | Модуляция: LFO, огибающая, random, sample & hold, audio follower, MIDI-источники, 8 макросов, ModRoute ([§9b.7](architecture/builtin-dsp.md#s9b-7)) | [M28](milestones/M28-modulation.md#acceptance). | D2, DF1 (цели модуляции) | — | **6–10** |
| **DC** | MIDI-контроллеры: Mackie Control, 2 профиля устройств, обратная связь, макросы и плагин в фокусе ([§10.5](architecture/frontend-input-ai.md#s10-5)) | [M29](milestones/M29-controllers.md#acceptance). | D3 (MIDI learn), D4 (плагин в фокусе), DM (макросы), стенд с контроллером | — | **4–7** |
| **DF2** *(после первого релиза)* | Эффекты волны 2 — 18 штук, многополосный и параллельный контейнеры, коррекция высоты ([§9b.2](architecture/builtin-dsp.md#s9b-2), [§9b.5](architecture/builtin-dsp.md#s9b-5)) | [M46](milestones/M46-df2-basic.md#acceptance), [M47](milestones/M47-df2-character.md#acceptance), [M48](milestones/M48-df2-eq-convolution.md#acceptance), [M49](milestones/M49-df2-tables-pitch.md#acceptance), [M50](milestones/M50-df2-containers-pitch-correction.md#acceptance). | DF1, DM | — | **20–35** |
| **DL** *(после первого релиза)* | Live-режим: сцены, слоты, квантованный запуск, запись в слот и в аранжировку ([§10.6](architecture/frontend-input-ai.md#s10-6)) | [M13](milestones/M13-live-scenes.md#acceptance), [M51](milestones/M51-live-recording.md#acceptance). | D3, D5, DC | — | **6–10** |
| **DS** *(будущее)* | Синтезатор по функциональному референсу Phase Plant ([§9b.4](architecture/builtin-dsp.md#s9b-4)) | Отдельный spike: качество, CPU, сборка Emscripten, лицензии модулей; приёмка — после spike | DF2, DM | — | **16–30** *(оценка до spike)* |
| **DCL** *(после R4)* | Производственный CLAP-хост на `clap` SDK ([§9a](architecture/plugins.md#s9a)): сканер в изолированном процессе, lifecycle, state и state-context, пресеты, GUI embedded/floating, timer и thread check, thread pool, latency и tail, note expressions и `param_mod`, multi-out, sidechain | [M45](milestones/M45-clap.md#acceptance). | D4, проба B4 | — | **5–9** |
| **D6** | ИИ-ремикс, stem-aware мастеринг, Auto-Suggest, темп/тональность → tempo map, render-to-new-clip, freeze/bounce по `FreezeManifestV1` и `render_key` ([§7.5](architecture/project-model.md#s7-5)), включая многовыходные границы, офлайн-stretch с warp-маркерами | [M18](milestones/M18-ai-audio-to-midi.md#acceptance), [M30](milestones/M30-freeze-bounce.md#acceptance), [M31](milestones/M31-ai-remix-mastering.md#acceptance), [M32](milestones/M32-ai-tools.md#acceptance). | D1, D2, D4 | 5–10 | **9–17** |
| **DW** | WASM-плеер: `bsr_dsp_core` → Emscripten, AudioWorklet на частоте проекта, планировщик клипов, `opus48-v1` и lossless, OPFS-кеш, смена графа по rev, подмена freeze, UI неслышимых дорожек ([§12a](architecture/wasm-player.md#s12a)) | [M35](milestones/M35-browser-player-preview.md#acceptance), [M36](milestones/M36-browser-graph-fx.md#acceptance), [M37](milestones/M37-browser-freeze-report.md#acceptance), [M38](milestones/M38-remote-release.md#acceptance). Spike: [S1–S7](spikes/dw-spike.md). | Spike — нет; W11–W14 — D2; W17 — D6 | — | **16–28** *(ревью 3; v3.1 давал 8–14)* |
| **D7** | Изолированный сервис: сессии без звука, офлайн-очередь, квоты, upload, preview-задания, раздача исходников ([§12](architecture/server-and-connect.md#s12)) | [M07](milestones/M07-ai-server.md#acceptance), [M33](milestones/M33-server-sessions.md#acceptance), [M34](milestones/M34-server-jobs-export.md#acceptance), [M38](milestones/M38-remote-release.md#acceptance). | D0, D1, D4 allowlist, D6; очередь, квоты и изоляция — до DW; релиз — после совместного прогона с DW | 10–18 | **14–26** *(ревью 3: Linux IPC, жизненный цикл writer, резервы, pinning ревизий, подмена freeze при экспорте)* |
| **DN** *(после D7)* | Режим Connect ([§12b](architecture/server-and-connect.md#s12b)): регистрация устройств, ретрансляция протокола через сервер, репликация журнала, аренда writer'а и передача, медиа по содержимому с докачкой, поток звука WebRTC с TURN/443, помощь браузеру freeze, удалённые задания, защита от сна | [M40](milestones/M40-connect-devices.md#acceptance), [M41](milestones/M41-connect-replication.md#acceptance), [M42](milestones/M42-connect-handover.md#acceptance), [M43](milestones/M43-connect-media-audio.md#acceptance), [M44](milestones/M44-connect-jobs.md#acceptance). | D7 (учётные записи, хранение, изоляция), D6 (freeze), DW (браузерный плеер), D4 (автоматический редактор плагинов) | — | **20–34** *(предварительно: синхронизация и аренда 9–15, связь и регистрация 4–7, поток звука 3–5, помощь браузеру и задания 4–7)* |
| **DA** *(после R4)* | LLM-ассистент: правки выделенного фрагмента трека через наш сервер ([решение владельца](decisions.md#owner-2026-12-15)) | [M39](milestones/M39-llm-assistant.md#acceptance). | D7 | — | **5–8** *(предварительно)* |
| **D8** | Исследование: совместное редактирование | Collaboration: 2 клиента, 1000 конфликтующих операций с фиксированным seed → совпадающий snapshot или воспроизводимый список отвергнутых правок | D7 | 3–6 | **2–4** |

**Состав этапов уточнён [анкетой владельца 2026-12-15](decisions.md#owner-2026-12-15)**: часть функций переехала между этапами (warp и сцены — в R1, VST3 — в R2, темы и доступность — в R3, Lab и Bench удалены). Источник истины по составу — файлы вех.

**Итого:**
- **до первого публичного релиза** (D0–D5, DF1, DM, DC): **111–196 человеко-недель**;
- **до D7 включительно** (плюс D6, DW, D7): **150–267** (без новых функций было 104–185 по ревью 3);
- **до Connect включительно** (плюс DN): **170–301**;
- **по вехам после анкеты 2026-12-15:** R0–R4 — 130–226 человеко-недель (R0 — 33–56);
- **после релиза отдельно:** DCL (CLAP) 5–9, DF2 20–35, DL 6–10, DS 16–30 (до spike).

Это трудоёмкость, а не календарный срок команды. Production collaboration (одновременная правка) и серверный OOP-hosting не входят. Оценки D1, D3, DF1, DM, DC, DF2, DL, DS — предварительные (ревью 4 + каталог [§9b](architecture/builtin-dsp.md#s9b)), уточняются по первым двум эффектам DF1 и по первому паттерну D3.

**Команда — один разработчик (решение владельца 2026-12-11).** Этапы идут последовательно: D0 → D1 → D2 → D3 → D4 → D5, эффекты DF1 — пачками по 4–6 между этапами, DM — после первых 5 эффектов DF1, DC — после D4. При ~46 рабочих неделях в году 130–226 человеко-недель (по вехам после анкеты; до неё 111–196) — это **34–59 месяцев** до полного первого релиза, поэтому выпуск идёт **поэтапными релизами** R0 → R1 → R2 → R3 → R4 в порядке ниже (подтверждено владельцем 2026-12-11; R0 добавлен [2026-12-15](decisions.md#owner-2026-12-15)). Трудоёмкость — сумма оценок вех:

| Релиз | Состав | Вехи | Трудоёмкость | Нарастающим итогом |
|---|---|---|---|---|
| **R0 — таймлайн + ИИ** | D0, начало D1 и минимальный ИИ-сервер: движок, React-приложение, таймлайн, редактор клипов, ИИ-разделение на таймлайне локально или на сервере, экспорт; первая платная функция | M00–M07 | 33–56 | 9–15 мес. |
| **R1 — ранний доступ** | рабочее место, шины и папки, эффекты волны 0, автоматизация, анализаторы, стемы, DAWproject, warp, сцены и слоты | M08–M13 | 26–44 | 15–26 мес. |
| **R2** | MIDI с ладом, драм-машина, сэмплер, паттерны, инструменты piano roll, аудио → MIDI, сторонние VST3, первые ~8 эффектов DF1 | M14–M23 | 44–79 | 27–47 мес. |
| **R3** | запись, дубли, comping, темы и доступность | M24–M25 | 9–15 | 29–51 мес. |
| **R4 — полный первый релиз** | остальные эффекты DF1, DM, DC | M26–M29 | 18–32 | 34–59 мес. |

Календарь — моя оценка, а не замер. Каждый релиз — законченный продукт со своей приёмкой; форматы проекта и протокол не меняются между релизами (журнал, [§7](architecture/project-model.md#s7), события B4, PDC закладываются в D0–D2). Сократить срок без переделки архитектуры можно отложенными пунктами из ревью 4 §9.2 (−9…−16 недель). D6, DW, D7 и DN (59–105 человеко-недель) при одном разработчике — ещё ~15–27 месяцев после R4.

<a id="s15-1"></a>

### 15.1 Пошаговый план D0
Задачи D0 (№ 1–27, номера сквозные) лежат в файлах вех: [M00](milestones/M00-engine-plays-ab.md#tasks) — № 1–9, 13, 14, 18; [M01](milestones/M01-device-and-checks.md#tasks) — № 22, 27 и задачи системы проверок C++; [M02](milestones/M02-edits-survive-crash.md#tasks) — № 10–12, 24, 25; [M03](milestones/M03-react-app.md#tasks) — № 15–17, 23, 26; [spike B4](spikes/b4-plugin-probes.md#tasks) — № 19–21 (тесты с меткой `M03`). Образец таблицы задач для остальных вех — [M04](milestones/M04-timeline-player.md#tasks).

Spike DW (S1–S7, [§15.2](#s15-2)) идёт параллельно задачам №1–23 и входит в оценку DW, а не D0.

<a id="s15-2"></a>

### 15.2 Пошаговый план DW
Spike — первые 10 рабочих дней одного разработчика, стартует в D0 на синтетической модели: задачи S1–S7 и решения стоп/продолжать — в [spike DW](spikes/dw-spike.md#tasks). Задачи после spike лежат в файлах вех: W1–W10 — [M35](milestones/M35-browser-player-preview.md#tasks), W11–W16 — [M36](milestones/M36-browser-graph-fx.md#tasks), W17–W21 — [M37](milestones/M37-browser-freeze-report.md#tasks). W1–W10 работают на синтетическом manifest параллельно D2/D6. D2 закрывает интеграцию реальных FX и PDC, D6 — реальный производитель freeze.
