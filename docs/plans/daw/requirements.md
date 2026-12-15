# Требования

Часть [плана DAW](README.md).

**Зачем этот документ.** План описывает *как* строить. Здесь собрано *что* требуется: требования с ID, приоритетом и проверкой. Против этих требований проверены принятые решения и выбрана архитектура для функций, добавленных в v4.2: эффекты, модуляция, паттерны, контроллеры, live-режим, синтезатор, темы. Принятые решения владельца (JUCE + Tracktion, отдельный процесс движка, веб-UI, один протокол, VST3 + CLAP, AGPL, браузерный WASM-плеер) не пересматриваются молча. Для каждого показано, какие требования его обосновывают.

<a id="r2"></a>

## 2. Заинтересованные стороны и сценарии

| Роль | Что ей нужно | Где в плане |
|---|---|---|
| Битмейкер / продюсер электроники | паттерны, сэмплы, синт, эффекты, модуляция, быстрый воркфлоу | [§9b](architecture/builtin-dsp.md#s9b), [§10.4](architecture/frontend-input-ai.md#s10-4), DF1, DM, D3 |
| Музыкант с записью | запись, punch, comping, низкая задержка, ASIO | D5 |
| Пользователь ИИ-разделения (текущая аудитория) | стемы на таймлайне, ремикс, мастеринг | [§10.3](architecture/frontend-input-ai.md#s10-3), D6 |
| Сведение и мастеринг | шины, PDC, LUFS, лимитер, точный экспорт | D2, [§9.2](architecture/realtime-and-render.md#s9-2) |
| Слушатель / соавтор в браузере | открыть по ссылке, послушать, поправить | [§12a](architecture/wasm-player.md#s12a), DW, D7 |
| Live-исполнитель | лаунчер клипов, контроллер | DL, DC |
| Оператор сервиса | изоляция, квоты, восстановление | [§12](architecture/server-and-connect.md#s12), D7 |
| Разработчик плагинов и DSP | стабильный контракт ядра, тесты | [§9a.6](architecture/plugins.md#s9a-6) |

**Ключевые сценарии (UC):**
- **UC1.** Перетащить песню → ИИ-стемы → ремикс → экспорт.
- **UC2.** Набить бит паттернами → добавить бас синтом → свести → экспорт MP3.
- **UC3.** Записать вокал дублями → comping → коррекция высоты → сведение.
- **UC4.** Открыть проект в браузере → послушать → поправить громкость → серверный экспорт.
- **UC5.** Сыграть live-сет с контроллера сценами.
- **UC6.** Открыть проект через год после обновления плагинов и программы.

---

<a id="r3"></a>

## 3. Требования

Приоритет — MoSCoW **для полного первого релиза R4** (desktop после D5 + DF1, DM, DC): **M** — обязательно, **S** — желательно, **C** — можно позже, **W** — не в этом релизе. Колонка «Этап» с 2026-12-15 называет релиз, в котором требование появляется; состав ранних релизов — в [§3.0](#r3-0). Колонка «Проверка» ссылается на приёмку этапа или раздел плана.

<a id="r3-0"></a>

### 3.0 Ранние релизы

MoSCoW по ранним релизам ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)). Требование, которого нет в строке релиза, в него не входит (**W**). Вехи — [покрытие](#coverage).

| Релиз | M — обязательно | S — если успеваем без сдвига релиза |
|---|---|---|
| **R0a** (приложение 1.x + сервер) | FR-90, FR-92, FR-93; NFR-27; условия использования, DMCA, автоудаление через 7 дней | — |
| **R0b** | FR-01 (аудиотреки, master), FR-02–FR-05, FR-06 (нормализация), FR-07 (импорт), FR-50, FR-51, FR-60 (WAV, FLAC, MP3), FR-63, FR-82, FR-88 (обновления); NFR-01–NFR-06, NFR-09, NFR-12–NFR-14, NFR-17–NFR-22, NFR-26 | FR-07 (браузер сэмплов) |
| **R1** | всё из R0b + FR-01 (группы, return), FR-07 (сэмплы), FR-20, FR-21, FR-22 (волна 0), FR-25 (метры), FR-30, FR-55 (клипы, автоматизация, FX), FR-60, FR-61, FR-83, FR-84 (громкость, транспонирование), FR-85 (папки, панель, полоса), FR-86, FR-88, FR-91, FR-94; NFR-11, NFR-24 | FR-52 (Auto-Suggest) |

<a id="r3-1"></a>

### 3.1 Функциональные

**Проект и правка**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-01 | Аудио- и MIDI-треки, группы, return, master | M | D1–D2 | [§7.1](architecture/project-model.md#s7-1), D1/D2 |
| FR-02 | Клипы: move, trim, split, fade, gain; перекрытия суммируются | M | D1 | [§7.4](architecture/project-model.md#s7-4), D1 |
| FR-03 | Undo/redo 50 шагов, переживает рестарт | M | D0–D1 | [§7.4](architecture/project-model.md#s7-4), B2 |
| FR-04 | Темп и размер, сетка, метроном | M | D1 | [§7.2](architecture/project-model.md#s7-2) |
| FR-05 | Save/Open, поколения, восстановление после сбоя записи | M | D1 | [§7.3](architecture/project-model.md#s7-3) |
| FR-06 | Недеструктивная правка аудио: реверс, нормализация, нарезка | M | R0b (нормализация), R2 (реверс, нарезка) | [§10.4](architecture/frontend-input-ai.md#s10-4) |
| FR-07 | Импорт аудио, браузер сэмплов, библиотека сэмплов | M | R0b (импорт), R1 (сэмплы) | [§9b.6](architecture/builtin-dsp.md#s9b-6) |
| FR-08 | Миграция A/B-проектов текущего приложения — снято ([решение 2026-12-15](decisions.md#owner-2026-12-15)); A/B на движке остаётся тестом движка | — | D0 | [§11.1](architecture/reuse-and-migration.md#s11-1), B5 |

**Сочинение**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-10 | Piano roll: ноты, velocity, CC, expression, квантизация | M | D3 | D3 |
| FR-11 | Пошаговый секвенсор и паттерны с экземплярами | M | D3 | [§10.4](architecture/frontend-input-ai.md#s10-4) |
| FR-12 | Инструменты piano roll: лад (с первой MIDI-вехи), аккорды, strum, арпеджиатор, humanize | M | D3 | [§10.4](architecture/frontend-input-ai.md#s10-4) |
| FR-13 | Сэмплер, нарезка в сэмплер | M | D3 | D3 |
| FR-14 | Простой синт | M | D3 | D3 |
| FR-15 | Модульный wavetable-синт уровня Phase Plant | W | DS | [§9b.4](architecture/builtin-dsp.md#s9b-4) |
| FR-16 | SMF import/export | S | D3 | D3 |

**Звук и сведение**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-20 | Шины, посылы, sidechain, PDC | M | D2 | [§9.1](architecture/realtime-and-render.md#s9-1) |
| FR-21 | Автоматизация, sample-accurate | M | D2 | [§7.1](architecture/project-model.md#s7-1), D2 |
| FR-22 | Встроенные FX волн 0–1 (~27); волна 0 — с фильтром, дилеем и ревербератором ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R1 (волна 0), R2–R4 (DF1) | [§9b.2](architecture/builtin-dsp.md#s9b-2) |
| FR-23 | FX волны 2 и контейнеры | C | DF2 | [§9b.2](architecture/builtin-dsp.md#s9b-2) |
| FR-24 | Модуляторы и 8 макросов | M | DM | [§9b.7](architecture/builtin-dsp.md#s9b-7) |
| FR-25 | LUFS/TP-метры, мастеринг | M | D2/D6 | D2 |
| FR-26 | Сторонние VST3: эффекты, инструменты, multi-out, sidechain, GUI | M | D4 | D4 |
| FR-26a | Сторонние CLAP (решение владельца 2026-12-11: после R4) | C | DCL | DCL |
| FR-27 | Безопасный режим при падении плагина | M | D4 | [§9a.8](architecture/plugins.md#s9a-8) |
| FR-28 | Freeze/bounce (в том числе для экономии CPU на desktop) | M | D6 | [§7.5](architecture/project-model.md#s7-5) |
| FR-29 | Офлайн time-stretch, warp-маркеры | S | D6 | [§9b.5](architecture/builtin-dsp.md#s9b-5) |
| FR-30 | Realtime time-stretch, warp ([решение 2026-12-15](decisions.md#owner-2026-12-15)) | M | R1 | [§9b.5](architecture/builtin-dsp.md#s9b-5) |
| FR-31 | Коррекция высоты (моно) | C | DF2 | [§9b.5](architecture/builtin-dsp.md#s9b-5) |

**Запись и исполнение**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-40 | Запись аудио и MIDI, punch, count-in, дубли, comping | M | D5 | D5 |
| FR-41 | ASIO и WASAPI, смена устройства на лету | M | D5 | D5 |
| FR-42 | MIDI learn | M | D3 | [§10.5](architecture/frontend-input-ai.md#s10-5) |
| FR-43 | Mackie Control + профили контроллеров + обратная связь | M | DC | [§10.5](architecture/frontend-input-ai.md#s10-5) |
| FR-44 | Live-режим: сцены, слоты, квантованный запуск; равноправно с аранжировкой ([решение 2026-12-15](decisions.md#owner-2026-12-15)) | M | R3 (сцены), DL (запись) | [§10.6](architecture/frontend-input-ai.md#s10-6) |

**ИИ (отличие продукта)**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-50 | ИИ-разделение клипа на таймлайне одной транзакцией | M | D1 | [§10.3](architecture/frontend-input-ai.md#s10-3) |
| FR-51 | Model Hub и задания работают без движка; Lab и Bench удалены ([решение 2026-12-15](decisions.md#owner-2026-12-15)) | M | D0 | B3 |
| FR-53 | ИИ: аудио → MIDI, beatbox → MIDI-барабаны | M | R2 | [§10.3](architecture/frontend-input-ai.md#s10-3) |
| FR-54 | ИИ: замена голоса, генерация по тексту и лупов, шумоподавление и de-reverb; только модели со свободной лицензией | S | D6 | [§2](architecture/licensing.md#s2) |
| FR-55 | LLM-ассистент: правки выделенного фрагмента через LLM-прокси нашего сервера; одна транзакция, отмена одним undo, только внутри выделения ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R1 (клипы, автоматизация, FX), R2 (ноты) | eval-набор M53 |
| FR-52 | ИИ-ремикс, мастеринг по стемам, Auto-Suggest, темп/тональность | S | R1 (темп, тональность, ремикс-набор), D6 (мастеринг по стемам) | D6 |
| FR-91 | Remix Kit: трек → стемы, сетка темпа, тональность, секции → готовый ремикс-проект одной транзакцией ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R1 | [§10.3](architecture/frontend-input-ai.md#s10-3) |

**Экспорт**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-60 | WAV/AIFF/FLAC/MP3/OGG/Opus, пресеты громкости, метаданные | M | R0b (WAV, FLAC, MP3), R1 (AIFF, OGG, Opus) | [§9.2](architecture/realtime-and-render.md#s9-2) |
| FR-61 | Экспорт стемов | M | R1 | [§9.2](architecture/realtime-and-render.md#s9-2) |
| FR-62 | DAWproject: обязательный профиль | S | R2 | D2 |
| FR-63 | Ссылка на прослушивание с комментариями на таймлайне; микс рендерит desktop, сервер хранит и раздаёт ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R0b | [§12](architecture/server-and-connect.md#s12) |
| FR-94 | Публикация ремикса: профили громкости площадок, видео 9:16 с волной, ссылка, вопрос о правах на исходник; для чужого исходника — только приватная ссылка ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R1 | [§9.2](architecture/realtime-and-render.md#s9-2) |

**Браузер и сервер** (не в первом релизе)

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-70 | Прослушивание и правка проекта в браузере | W | DW | B7–B9 |
| FR-71 | Сервер: хранение, роли, ИИ, экспорт, квоты, изоляция | W | D7 | B10, D7 |
| FR-73 | Connect: проект на всех устройствах, передача правки, звук и задания на выбранном устройстве (решение владельца 2026-12-11) | W | DN | [§12b](architecture/server-and-connect.md#s12b) |
| FR-72 | Совместное редактирование | W | D8 | — |
| FR-90 | ИИ-задания на нашем сервере для машин без GPU; вход по ссылке на email; кредиты и тарифы ([решение 2026-12-15](decisions.md#owner-2026-12-15), [стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R0a | [§12](architecture/server-and-connect.md#s12) |
| FR-92 | Веб-сплиттер: разделение на стемы на сайте без установки, с защитой от ботов и лимитами ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R0a | [§12](architecture/server-and-connect.md#s12) |
| FR-93 | Доводка ИИ-треков на сервере: цепочки очистки и мастеринга из каталога, только модели с правом hosted-использования ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | M | R0a | [§12](architecture/server-and-connect.md#s12) |

**Интерфейс**

| ID | Требование | Приор. | Этап | Проверка |
|---|---|---|---|---|
| FR-80 | Темы: светлая, тёмная (по умолчанию), акцент, свои темы из файла | M | R3 | [§10.7](architecture/frontend-input-ai.md#s10-7) |
| FR-81 | Масштаб UI 75–200 % | M | R3 | [§10.7](architecture/frontend-input-ai.md#s10-7) |
| FR-82 | Горячие клавиши | M | D1 | [§10.2](architecture/frontend-input-ai.md#s10-2) |
| FR-83 | Панель истории правок и именованные версии проекта | M | R1 | [§7.3](architecture/project-model.md#s7-3) |
| FR-84 | Огибающие внутри клипа: громкость, высота; транспонирование клипа | M | R1 (громкость, транспонирование), R2 (высота) | — |
| FR-85 | Папки треков; микшер панелью, экраном и окном; цепочка устройств полосой и слотами | M | R1 (папки, панель, полоса), R3 (экран, окно, слоты) | — |
| FR-86 | Анализаторы мастера: LUFS, спектр, корреляция, референс-трек | M | R1 | — |
| FR-87 | Драм-машина с пэдами | M | R2 | — |
| FR-88 | Обновление по кнопке, каналы stable/beta/nightly, отчёты о сбоях по согласию, язык ES | M | R0b (обновления, stable и beta), R1 (отчёты о сбоях, ES) | [§14.1](architecture/bench-and-ci.md#s14-1) |

<a id="r3-2"></a>

### 3.2 Нефункциональные

| ID | Категория | Требование (число) | Источник в плане | Статус числа |
|---|---|---|---|---|
| NFR-01 | Надёжность | 0 потерянных и 0 дублированных подтверждённых правок при падении любого процесса | B2, [§6.4](architecture/protocol.md#s6-4) | цель, проверяется матрицей |
| NFR-02 | Надёжность | восстановление движка ≤ 5 с p95 | [§6.6](architecture/protocol.md#s6-6) | `[ЗАМЕР D0]` |
| NFR-03 | Надёжность | сбой записи на диск сохраняет предыдущее поколение | [§7.3](architecture/project-model.md#s7-3) | тест D1 |
| NFR-04 | Реальное время | 32 stereo × 5 мин, буфер 256: 0 xrun на стенде | D1 | `[ЗАМЕР D1]` |
| NFR-05 | Реальное время | в RT-путях наших модулей нет heap, mutex, I/O | [§9](architecture/realtime-and-render.md#s9) | instrumented build |
| NFR-06 | Задержка | RTT команды p95 ≤ 5 мс; commit p99 ≤ 25 мс | [§6.5](architecture/protocol.md#s6-5) | `[ЗАМЕР D0]` |
| NFR-07 | Задержка | MIDI→DAC p95 ≤ 10 мс на заявленном стенде | D3 | `[ЗАМЕР D3]` |
| NFR-08 | Задержка | audio RTL ±1 frame после калибровки | D5 | стенд |
| NFR-09 | Точность звука | golden-тест микшера движка по семантике A/B ≤ 1e-6 | [§11.1](architecture/reuse-and-migration.md#s11-1) | B5 |
| NFR-10 | Точность звука | native ↔ WASM ≤ −120 dBFS на контролируемых фикстурах | [§9a.6](architecture/plugins.md#s9a-6) | DW, DF1 |
| NFR-11 | Точность звука | PDC ±1 frame | D2 | фикстуры |
| NFR-12 | Отзывчивость UI | p95 кадра ≤ 16,7 мс при 32 треках | [§10.2](architecture/frontend-input-ai.md#s10-2) | `[ЗАМЕР D1]` |
| NFR-13 | Масштаб | 256 треков, 65 536 клипов, 250 000 нот, snapshot ≤ 64 MiB | [§7.4](architecture/project-model.md#s7-4) | лимиты |
| NFR-14 | Безопасность | loopback + одноразовый ticket локально; OIDC + роли удалённо; изоляция tenant | [§5](architecture/engine-and-layers.md#s5), [§12](architecture/server-and-connect.md#s12) | D0, D7 |
| NFR-15 | Безопасность | тема и пресет не исполняют код и не грузят внешние ресурсы | [§10.7](architecture/frontend-input-ai.md#s10-7) | тест D1 |
| NFR-16 | Совместимость | проект открывается после обновления плагина (копия, исходный state цел) | [§9a.9](architecture/plugins.md#s9a-9) | D4 |
| NFR-17 | Совместимость | миграции схемы проекта, старые поколения не трогаются | [§7.3](architecture/project-model.md#s7-3) | CI |
| NFR-18 | Лицензии | AGPL; каждый сторонний код и контент с совместимой лицензией и notice | [§2](architecture/licensing.md#s2), [§9b.3](architecture/builtin-dsp.md#s9b-3), [§9b.6](architecture/builtin-dsp.md#s9b-6) | release gate |
| NFR-19 | Переносимость | ядро без Windows-only API; Linux compile + smoke | [§8](architecture/build-and-checks.md#s8) | CI |
| NFR-20 | Поставка | прирост установщика ≤ +80 MiB; подписанные сборки, откат обновления | [§8](architecture/build-and-checks.md#s8) | D0 |
| NFR-21 | Наблюдаемость | JSONL-логи, minidump локально, без отправки без согласия | [§14.1](architecture/bench-and-ci.md#s14-1) | D0 |
| NFR-22 | Тестируемость | приёмка вехи — именованные тесты по метке CI; hardware-пропуск = «не проверено» | [§15](stages.md#s15) | CI |
| NFR-23 | Браузер | первый звук ≤ 2 с из кеша, ≤ 5 с из сети; правка gain ≤ 100 мс | DW | `[ЗАМЕР DW]` |
| NFR-24 | Сопровождаемость | одна реализация каждого встроенного FX для всех целей | [§9a.6](architecture/plugins.md#s9a-6) | ревью кода |
| NFR-25 | Детерминизм | рендер, freeze и браузер дают одинаковый PCM при одном seed | [§9b.7](architecture/builtin-dsp.md#s9b-7), [§7.5](architecture/project-model.md#s7-5) | DM, DF1 |
| NFR-26 | Слабый ноутбук | на стенде «слабый ноутбук» (8 ГБ RAM, встроенная графика, 4 ядра): память всех процессов приложения и p95 кадра UI на проекте 16 треков × 4 мин в пределах опубликованного бюджета ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | [§14](architecture/bench-and-ci.md#s14) | `[ЗАМЕР D1]` |
| NFR-27 | Лицензии | на сервере только модели с `hosted_ok: true`; у каждой модели каталога заполнены `license`, `training_data`, `hosted_ok` ([стратегия 2026-12-15](decisions.md#strategy-2026-12-15)) | [§2](architecture/licensing.md#s2) | тест каталога, release gate R0a |

<a id="r3-3"></a>

### 3.3 Ограничения
- **C-1.** AGPL-3.0-or-later — исключает проприетарные библиотеки (élastique) и VST2 SDK.
- **C-2.** Windows x64 — первая и единственная desktop-платформа: нет стенда для macOS.
- **C-3.** Сторонние плагины в браузере не исполняются (машинный код).
- **C-4.** Один разработчик сейчас; календарь — в ревью 4 §9.2.
- **C-5.** Текущий продукт (ИИ-разделение, Model Hub, Lab) не должен регрессировать при переходе (B3, B5).

<a id="r3-4"></a>

### 3.4 Допущения
- **A-1.** Пользователь первого релиза работает локально; браузер — отдельный будущий релиз.
- **A-2.** Tracktion 3.5.0 на пине [§8](architecture/build-and-checks.md#s8) достаточно стабилен для графа, плагинов и записи. Проверяется B1, B4, Hello-Edit.
- **A-3.** Контент (сэмплы, пресеты) с подходящими лицензиями найдётся ([§9b.6](architecture/builtin-dsp.md#s9b-6)).

---

<a id="r6"></a>

## 6. Пробелы: требования, которых нет в плане

| # | Пробел | Почему важно | Предложение | Когда |
|---|---|---|---|---|
| G-1 | **Доступность**: клавиатурная навигация, экранный диктор, контраст | у конкурентов слабое место; веб-UI делает это дешёвым | ARIA-роли на всех элементах управления, фокус-навигация, режим высокого контраста как встроенная тема | D1 |
| G-2 | **Локализация** | в коде уже есть `src/app/core/i18n.py`; DAW-экраны не упомянуты | все строки DAW через i18n, на языках `AppLanguage` (сейчас EN и UK) | D1 |
| G-3 | **Состояние UI** (зум, открытые панели, выделение) | не часть модели и журнала; без него открытие проекта «сбрасывает» рабочее место | файл `ui_state.json` рядом с проектом, вне undo, без гарантии восстановления | D1 |
| G-4 | **Пресеты встроенных FX и синта** | у FL и Kilohearts это основной контент | формат пресета [§9a.9](architecture/plugins.md#s9a-9) для встроенных FX, браузер пресетов, заводские пресеты с лицензией | DF1 |
| G-5 | **Шаблоны проектов и треков** | быстрый старт (UC2) | проект-шаблон = поколение без медиа; трек-шаблон = трек с цепочкой FX | D1/D2 |
| G-6 | **Время открытия проекта** | нет NFR | цель: проект 32 трека × 5 мин открывается ≤ 3 с с тёплого диска `[ЗАМЕР D1]` | D1 |
| G-7 | Индикатор CPU и пиков в UI | пользователь должен видеть перегрузку до щелчков | CPU по телеметрии ([§6.2](architecture/protocol.md#s6-2)) и счётчик xrun в статус-баре | D1 |
| G-8 | Command palette / поиск действий | скорость работы | реестр действий фронтенда с горячими клавишами | S, D3 |
| G-9 | Ableton Link (есть в Tracktion: `AbletonLink.cpp`) | синхронизация с другими приложениями и устройствами | решение владельца; лицензия Link — GPLv2+ или коммерческая, проверить совместимость | C |
| G-10 | ARA (Melodyne) | правка вокала (FR-31) | Tracktion поддерживает ARA (`plugins/ARA`); решение после D4 (уже в [§9b.5](architecture/builtin-dsp.md#s9b-5)) | C |
| G-11 | Видео в проекте | музыка к видео | вне первого релиза | W |
| G-12 | Автосохранение настроек и профилей контроллеров | NFR-01 касается только проекта | атомарная запись файлов настроек тем же приёмом, что поколения | D1 |
| G-13 | Импорт проектов FL Studio / Ableton | переход пользователей | только через DAWproject (FR-62); прямой импорт — нет | W |
| G-14 | Политика телеметрии продукта | в плане только локальные логи | без сбора по умолчанию; опциональная анонимная статистика — отдельное решение | S |

---

<a id="r7"></a>

## 7. Трассировка: требование → решение → проверка

| Требование | Решение | Проверка |
|---|---|---|
| NFR-01 | отдельный процесс, журнал [§6.4](architecture/protocol.md#s6-4), AD-1, AD-9, AD-10 | B2, матрица №12/№24 |
| NFR-10, NFR-24 | AD-2, AD-3, AD-6, AD-11…AD-13 | DF1, DW W13, фикстуры [§9b.1](architecture/builtin-dsp.md#s9b-1) |
| NFR-25 | [§9b.7](architecture/builtin-dsp.md#s9b-7), `render_key` | DM: двойной рендер и freeze |
| FR-11 | AD-5 | D3: паттерн 16 шагов × 4 экземпляра |
| FR-43 | AD-9 | DC: MCU на стенде, одна запись undo на жест |
| FR-44 | AD-7 | DL |
| FR-70 | [§12a](architecture/wasm-player.md#s12a), AD-2…AD-6 | B6–B9 |
| FR-80/81, NFR-15 | AD-15 | [§10.7](architecture/frontend-input-ai.md#s10-7), D1 |

---

<a id="coverage"></a>

## Покрытие требований вехами

NFR-05, NFR-18, NFR-19, NFR-22 проверяются в каждой вехе; в таблице — веха, где проверка вводится.

| ID | Вехи |
|---|---|
| FR-01 | [M04](milestones/M04-timeline-player.md) (аудиотреки, master); [M09](milestones/M09-buses-sends-pdc.md) (группы, return); [M14](milestones/M14-midi-piano-roll.md) (MIDI-треки) |
| FR-02 | [M05](milestones/M05-clip-editor.md) |
| FR-03 | [M02](milestones/M02-edits-survive-crash.md) (undo переживает рестарт); [M04](milestones/M04-timeline-player.md) |
| FR-04 | [M05](milestones/M05-clip-editor.md) |
| FR-05 | [M04](milestones/M04-timeline-player.md) |
| FR-06 | [M05](milestones/M05-clip-editor.md) (нормализация); [M15](milestones/M15-sampler-midi-learn.md) (реверс, нарезка по транзиентам в клипы и в сэмплер) |
| FR-07 | [M04](milestones/M04-timeline-player.md) (импорт); [M52](milestones/M52-remix-kit.md) (браузер и библиотека сэмплов) |
| FR-08 | снято; A/B на движке — [M00](milestones/M00-engine-plays-ab.md) как тест движка |
| FR-10 | [M14](milestones/M14-midi-piano-roll.md) |
| FR-11 | [M16](milestones/M16-patterns-step-sequencer.md) |
| FR-12 | [M14](milestones/M14-midi-piano-roll.md) (лад); [M17](milestones/M17-composition-tools.md) |
| FR-13 | [M15](milestones/M15-sampler-midi-learn.md) |
| FR-14 | [M14](milestones/M14-midi-piano-roll.md) |
| FR-15 | [DS](spikes/ds-synth.md) |
| FR-16 | [M15](milestones/M15-sampler-midi-learn.md) |
| FR-20 | [M09](milestones/M09-buses-sends-pdc.md) (шины, посылы, PDC); [M10](milestones/M10-builtin-fx-automation.md) (sidechain) |
| FR-21 | [M10](milestones/M10-builtin-fx-automation.md) |
| FR-22 | [M10](milestones/M10-builtin-fx-automation.md) (волна 0: порт мастеринга); [M56](milestones/M56-remix-fx.md) (волна 0: фильтр, дилей, ревербератор); [M22](milestones/M22-df1-filters-presets.md) (волна 1, пачка 1 с де-эссером и имиджером); [M23](milestones/M23-df1-delay-reverb.md) (волна 1, пачка 2); [M26](milestones/M26-df1-dynamics-distortion.md) (волна 1, пачка 3 с сатуратором); [M27](milestones/M27-df1-modulation-rhythm.md) (волна 1, пачка 4) |
| FR-23 | [M46](milestones/M46-df2-basic.md); [M47](milestones/M47-df2-character.md); [M48](milestones/M48-df2-eq-convolution.md); [M49](milestones/M49-df2-tables-pitch.md); [M50](milestones/M50-df2-containers-pitch-correction.md) |
| FR-24 | [M28](milestones/M28-modulation.md) |
| FR-25 | [M10](milestones/M10-builtin-fx-automation.md) (метры); [M31](milestones/M31-ai-remix-mastering.md) (мастеринг по стемам) |
| FR-26 | [M19](milestones/M19-plugin-scanner-safe-mode.md) (эффекты); [M20](milestones/M20-vst3-state-latency.md) (GUI, state); [M21](milestones/M21-vst3-instruments.md) (инструменты, multi-out, sidechain) |
| FR-26a | [M45](milestones/M45-clap.md) |
| FR-27 | [M19](milestones/M19-plugin-scanner-safe-mode.md) |
| FR-28 | [M30](milestones/M30-freeze-bounce.md) |
| FR-29 | [M31](milestones/M31-ai-remix-mastering.md) |
| FR-30 | [M12](milestones/M12-warp-clip-envelopes.md) |
| FR-31 | [M50](milestones/M50-df2-containers-pitch-correction.md) |
| FR-40 | [M24](milestones/M24-recording.md) (запись, punch, count-in); [M25](milestones/M25-takes-comping.md) (дубли, comping) |
| FR-41 | [M24](milestones/M24-recording.md) |
| FR-42 | [M15](milestones/M15-sampler-midi-learn.md) |
| FR-43 | [M29](milestones/M29-controllers.md) |
| FR-44 | [M13](milestones/M13-live-scenes.md) (сцены, запуск); [M51](milestones/M51-live-recording.md) (запись) |
| FR-50 | [M06](milestones/M06-ai-timeline-export.md) |
| FR-51 | [M03](milestones/M03-react-app.md); [M08](milestones/M08-workspace.md) (Model Hub на React) |
| FR-52 | [M52](milestones/M52-remix-kit.md) (темп, тональность, ремикс-набор); [M31](milestones/M31-ai-remix-mastering.md) (мастеринг по стемам, Auto-Suggest) |
| FR-53 | [M18](milestones/M18-ai-audio-to-midi.md) |
| FR-54 | [M32](milestones/M32-ai-tools.md) |
| FR-55 | [M53](milestones/M53-assistant-arranger.md) (клипы, стемы, автоматизация, FX, разбор сведения); [M39](milestones/M39-llm-assistant.md) (ноты) |
| FR-60 | [M06](milestones/M06-ai-timeline-export.md) (WAV, FLAC, MP3); [M55](milestones/M55-export-publish.md) (AIFF, OGG, Opus) |
| FR-61 | [M55](milestones/M55-export-publish.md) |
| FR-62 | [M11](milestones/M11-stems-dawproject.md) (включая MIDI-ноты) |
| FR-63 | [M54](milestones/M54-share-link.md) (ссылка и комментарии); [M38](milestones/M38-remote-release.md) (открытие в браузерном плеере) |
| FR-70 | [M35](milestones/M35-browser-player-preview.md) (прослушивание); [M36](milestones/M36-browser-graph-fx.md) (правка); [M37](milestones/M37-browser-freeze-report.md); [M38](milestones/M38-remote-release.md) |
| FR-71 | [M33](milestones/M33-server-sessions.md) (хранение, роли, изоляция); [M34](milestones/M34-server-jobs-export.md) (ИИ, экспорт, квоты); [M38](milestones/M38-remote-release.md) |
| FR-73 | [M40](milestones/M40-connect-devices.md) (устройства); [M41](milestones/M41-connect-replication.md) (синхронизация); [M42](milestones/M42-connect-handover.md) (передача); [M43](milestones/M43-connect-media-audio.md) (медиа, звук); [M44](milestones/M44-connect-jobs.md) |
| FR-72 | [D8](spikes/d8-collaboration.md) |
| FR-90 | [M07](milestones/M07-ai-server.md) (приложение 1.x, веб); [M06](milestones/M06-ai-timeline-export.md) (на таймлайне) |
| FR-91 | [M52](milestones/M52-remix-kit.md) |
| FR-92 | [M07](milestones/M07-ai-server.md) |
| FR-93 | [M07](milestones/M07-ai-server.md) |
| FR-94 | [M55](milestones/M55-export-publish.md) |
| FR-80 | [M25](milestones/M25-takes-comping.md) |
| FR-81 | [M25](milestones/M25-takes-comping.md) |
| FR-82 | [M05](milestones/M05-clip-editor.md) |
| FR-83 | [M08](milestones/M08-workspace.md) |
| FR-84 | [M12](milestones/M12-warp-clip-envelopes.md) (громкость, транспонирование); [M11](milestones/M11-stems-dawproject.md) (высота) |
| FR-85 | [M09](milestones/M09-buses-sends-pdc.md) (папки, микшер панелью, цепочка полосой); [M25](milestones/M25-takes-comping.md) (микшер экраном и окном, цепочка слотами) |
| FR-86 | [M10](milestones/M10-builtin-fx-automation.md) |
| FR-87 | [M15](milestones/M15-sampler-midi-learn.md) |
| FR-88 | [M03](milestones/M03-react-app.md) (обновления, каналы stable и beta); [M08](milestones/M08-workspace.md) (отчёты о сбоях, ES) |
| NFR-01 | [M02](milestones/M02-edits-survive-crash.md) |
| NFR-02 | [M02](milestones/M02-edits-survive-crash.md) |
| NFR-03 | [M04](milestones/M04-timeline-player.md) |
| NFR-04 | [M04](milestones/M04-timeline-player.md) |
| NFR-05 | [M01](milestones/M01-device-and-checks.md) |
| NFR-06 | [M02](milestones/M02-edits-survive-crash.md) |
| NFR-07 | [M14](milestones/M14-midi-piano-roll.md) |
| NFR-08 | [M24](milestones/M24-recording.md) |
| NFR-09 | [M00](milestones/M00-engine-plays-ab.md) |
| NFR-10 | [M22](milestones/M22-df1-filters-presets.md); [M36](milestones/M36-browser-graph-fx.md) |
| NFR-11 | [M09](milestones/M09-buses-sends-pdc.md) |
| NFR-12 | [M04](milestones/M04-timeline-player.md) |
| NFR-13 | [M04](milestones/M04-timeline-player.md) (аудио); [M14](milestones/M14-midi-piano-roll.md) (ноты) |
| NFR-14 | [M00](milestones/M00-engine-plays-ab.md) (локально: loopback + ticket); [M03](milestones/M03-react-app.md); [M33](milestones/M33-server-sessions.md) (удалённо: OIDC, роли, tenant) |
| NFR-15 | [M22](milestones/M22-df1-filters-presets.md) (пресеты); [M25](milestones/M25-takes-comping.md) (темы) |
| NFR-16 | [M20](milestones/M20-vst3-state-latency.md) |
| NFR-17 | [M04](milestones/M04-timeline-player.md) |
| NFR-18 | [M03](milestones/M03-react-app.md) |
| NFR-19 | [M00](milestones/M00-engine-plays-ab.md) |
| NFR-20 | [M03](milestones/M03-react-app.md) |
| NFR-21 | [M02](milestones/M02-edits-survive-crash.md); [M08](milestones/M08-workspace.md) (отчёты о сбоях по согласию) |
| NFR-22 | [M00](milestones/M00-engine-plays-ab.md); [M01](milestones/M01-device-and-checks.md) (hardware-пропуск) |
| NFR-23 | [M35](milestones/M35-browser-player-preview.md); [M37](milestones/M37-browser-freeze-report.md) |
| NFR-24 | [M10](milestones/M10-builtin-fx-automation.md); [M56](milestones/M56-remix-fx.md) |
| NFR-25 | [M28](milestones/M28-modulation.md); [M30](milestones/M30-freeze-bounce.md) |
| NFR-26 | [M04](milestones/M04-timeline-player.md) (стенд и бюджет вводятся), далее каждая веха с UI |
| NFR-27 | [M07](milestones/M07-ai-server.md) |
