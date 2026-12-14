# Модель проекта

Часть [плана DAW](../README.md).

<a id="s7"></a>

## 7. Модель проекта

<a id="s7-1"></a>

### 7.1 Сущности (схема v1)
Публичный ID сущности — **UUID в проекте**. Копирование и импорт назначают новые UUID с таблицей переноса ссылок; undo возвращает прежние. `EditItemID` Tracktion — приватная деталь адаптера. Ссылки проверяются до commit; неконечные числа запрещены; пустая коллекция = `[]`.

| Сущность | Поля и инварианты |
|---|---|
| Project | `id, schema_major=1, schema_minor=0, rev, name, rate:u32, ppq=960, master_id, track_ids[], tempo_ids[], meter_ids[], marker_ids[]`; `rate` ∈ {44100, 48000, 88200, 96000} |
| Track | `id, kind: audio/midi/group/return/master, name, parent_id?, clip_ids[], plugin_ids[], output_id?, gain_db, pan, mute, solo, arm`. Один master. `pan ∈ [-1,1]`, equal-power, центр −3,0103 dB на канал для mono. Циклы маршрутизации отклоняются |
| Asset | `id, sha256, role: import/record/stem/freeze, relpath, rate, channels, frames, sample_format`; неизменен после публикации; отсутствует → клип на месте, статус `missing_media`. Производные представления (preview, lossless-сегменты) адресуются относительно исходного asset через `representation_digest` и не подменяют его |
| Freeze | `id, boundary{track_ids[], plugin_ids[]}, manifest: FreezeManifestV1 ([§7.5](#s7-5); содержит outputs[] и asset_ids), render_key` — ключ **опубликованного** артефакта. **Статус в модели не хранится** (иначе каждое `rendering` порождало бы ревизию, [§6.0](protocol.md#s6-0)): хост вычисляет `fresh / stale / waiting_upstream / rendering / failed / unsupported_boundary / needs_desktop` и отдаёт его через `host.sync` и `event`. `needs_freeze` в UI ([§12a.7](wasm-player.md#s12a-7), DW) — агрегат статусов, отличных от `fresh`. Публикация результата — системный commit (`principal = system`, `kind = system`, вне undo-стека) |
| AudioClip | `id, track_id, asset_id, start_frame, length_frames, source_start_frame, source_length_frames, gain_db, fade_in, fade_out` (fade — [§7.4](#s7-4)) |
| MidiClip | `id, track_id, start_tick, length_ticks, note_ids[], cc_ids[]` |
| Note | `id, clip_id, start_tick, duration_ticks ≥ 1, channel 0..15, key 0..127, velocity: f64 [0,1], release_velocity: f64, expr_ids[]`. UUID ноты и runtime `int32 note_id` — разные сущности |
| Expression | `id, note_id, tick` (от начала ноты), `kind, value`; tuning — полутоны, pressure/brightness — [0,1] |
| CC | `id, clip_id, tick, channel, controller 0..127, value 0..127` |
| Automation | `Lane{id, target_id, param_id, domain: frames/ticks, points[]}`, точка `{id, t, value, curve: hold/linear}`; `t` уникальны и упорядочены; до первой точки — сохранённое значение, после последней — последнее; ступенчатые параметры — только `hold` |
| Plugin | `id, track_id, format, class_id, version, binary_sha256?, bypass, state_blob?, state_context, params[], ports[]`; `state_blob` — ссылка по SHA-256, ≤ 64 MiB |
| Endpoint | `{owner_kind: track/plugin, owner_id: uuid, port_id: string}` |
| Connection (send / sidechain / routing) | `id, src: Endpoint, dst: Endpoint, tap: pre_fader/post_fader, gain_db, enabled`. Порт отсутствует после загрузки → соединение хранится выключенным со статусом `missing_port`. Удаление занятого порта требует отключить соединения в той же транзакции |
| Tempo | `id, tick, bpm_milli: u32` ∈ 20000…400000 (темп в четвертях в минуту × 1000); D1 — ступени |
| Meter / Marker | `Meter{id, tick, num 1..32, den 1/2/4/8/16/32}` на границе такта; в tick 0 обязательны Tempo и Meter; `Marker{id, name, domain, t}` |
| AI provenance | `id, output_asset_ids[], source_asset_id, source_sha256, source_range, source_rate, model_id, model_revision, manifest_sha256, created_clip_ids[]` |

**Сущности следующих minor** (добавляются аддитивно, без изменения существующих полей; клиент, не знающий вида сущности, получает `E_SCHEMA_NEWER` при открытии и не теряет данные):

| Сущность | Поля (черновик) | Этап |
|---|---|---|
| Pattern | `id, name, length_ticks, step_ticks, row_ids[]` | D3 |
| StepRow | `id, pattern_id, target{track_id, key}`, `steps[]{on, velocity, gate, offset_ticks, prob}` | D3 |
| PatternClip | `id, track_id, pattern_id, start_tick, length_ticks, offset_ticks` — экземпляр паттерна на таймлайне; правка паттерна меняет все экземпляры | D3 |
| Modulator | `id, owner{track_id\|plugin_id\|container_id}, kind: lfo/envelope/random/follower/midi/macro, params, retrigger` | DM |
| ModRoute | `id, src_modulator_id, dst{plugin_id, param_id}, depth, polarity: uni/bi, curve_id?` | DM |
| Container | `id, track_id, kind: multiband/parallel, bands[]/lanes[], macro_ids[]` | DF2 |
| Scene / ClipSlot | `Scene{id, name, index}`, `ClipSlot{id, track_id, scene_id, clip_id?, launch: trigger/gate/toggle, quantize_ticks}` | DL |

<a id="s7-2"></a>

### 7.2 Время
- Сегмент темпа: `frames = Δticks × rate × 60 × 1000 / (960 × bpm_milli)`.
- Длительности сегментов суммируются в точной рациональной арифметике; округление до ближайшего frame (точная половина — вверх) выполняется один раз в конце. Обратное преобразование для UI — к ближайшему tick, половина вверх.
- Контрольное значение: 120 BPM, 48 кГц, 960 PPQ → 960 ticks = 24 000 frames.
- Десятичный ввод BPM переводится в `bpm_milli` округлением к ближайшему, половина вверх. Эталонный конвертер считает в больших целых (в JS — `BigInt`, не `Number`). Тесты: точная половина frame, тысячи смен темпа, большие ticks, время построения индекса.
- Позиция MIDI-события = `clip.start_tick + note.start_tick (+ expression.tick)`; каждая граница внутри клипа переводится через глобальную tempo map.
- Аудиоклип D1 привязан к frames, MIDI-клип — к ticks.

<a id="s7-3"></a>

### 7.3 Файлы и поколения
- `project.bsrproj` — UTF-8 JSON `{schema_major, schema_minor, project_id, generation, previous_generation}`.
- `generations/<generation>/` — `edit.tracktionedit`, `metadata.json`, manifest с SHA-256, размером и `checkpoint_rev` каждого файла. Медиа — в `audio/` или `stems/`, blobs — в `state/`, peaks пересоздаются.
- **Сохранение:** временное поколение на том же томе → запись и flush → публикация → атомарная замена `project.bsrproj` с резервной копией.
- Повреждён основной pointer → резервный + проверка manifest; оба → UI предлагает проверенные поколения по убыванию ревизии. `ENOSPC` оставляет предыдущее поколение целым.
- Гарантия при отключении питания — отдельный тест на поддерживаемой ФС `[ЗАМЕР D1]`.
- Checkpoint каждые 30 с при наличии правок и при Save. Удаление журнала — по правилу [§6.4.1](protocol.md#s6-4-1).
- **Миграции схемы** (`schema_major/minor`, не путать с `generation`): миграция схемы `M → M+1` читает поколение со схемой M и пишет **новое поколение** со схемой M+1; исходное поколение остаётся. Более новая major → `E_SCHEMA_NEWER`. Для каждой поддерживаемой схемы в CI есть проект с ожидаемыми UUID, размещением клипов и результатом рендера. Схема Tracktion и наша мигрируют раздельно.

<a id="s7-4"></a>

### 7.4 Undo, правила редактирования, лимиты
- **Undo включает:** сущности, маршруты, параметры, сохранённый plugin state, атомарный импорт ИИ-результата. **Не включает:** транспорт, выбор устройства, запуск и отмену заданий, телеметрию, Save. Источник истины после рестарта — долговечная история хоста; `juce::UndoManager` — только внутренний механизм текущего Edit.
- Undo/redo — новые ревизии, глубина 50, новая правка после undo очищает redo. Повтор receipt для undo возвращает прежний `ack` без второго undo.
- Отмена ИИ-импорта удаляет созданные ссылки и сущности; asset живёт, пока достижим из redo.
- **Жесты из GUI плагина:** `begin / value* / end` = одна транзакция со значениями до и после; промежуточные — preview. Закрытие редактора завершает незавершённый жест последним валидным значением. Изменение непрозрачного state без жеста — только через явную операцию «Применить preset/state» со снимками до и после. Скрытые изменения state без уведомлений отдельным шагом undo не обещаются; checkpoint сохраняет state, считанный на main.
- **Клипы D1:** координаты ≥ 0; длина клипа и диапазона источника ≥ 1; `source_start + source_length ≤ asset.frames`, иначе `E_SCHEMA`. Перекрывающиеся аудиоклипы на дорожке **суммируются** до track gain, без неявного crossfade.
- **Split** — строго внутри клипа; исходный UUID остаётся слева, новый создаётся справа. Fade хранится как **сегмент огибающей с амплитудами на границах и координатой в исходной огибающей**, поэтому split внутри fade сохраняет форму на обеих половинах. Проверка: PCM до и после split совпадает на всём диапазоне при неизменном графе; при SRC обе половины продолжают одну фазу чтения.
- **Автоматизация** D1/D2 привязана к таймлайну своего домена; перемещение клипа её не двигает.
- **Лимиты проекта v1:** 256 треков (включая master), 65 536 клипов, 250 000 нот, 250 000 точек автоматизации, сериализованный snapshot ≤ 64 MiB. Действует **первый достигнутый** предел. Все проверяются на конечном состоянии транзакции до ACK: нельзя подтвердить проект, который не помещается в recovery snapshot. Превышение → `E_LIMIT` с именем ограничения. В отчёт входят байты snapshot и пиковая RAM при декодировании. Большие проекты — через paged model в будущем minor.
- Лимиты модели ≠ бюджет плеера: проигрываемость в браузере оценивается отдельно ([§12a.6](wasm-player.md#s12a-6)).

<a id="s7-5"></a>

### 7.5 Freeze (`FreezeManifestV1`)
- Freeze заменяет **подграф** с определённой границей. Для каждого выходящего за границу аудиосигнала manifest указывает `source_endpoint, tap, channel_layout, asset_id, rate, timeline_origin_frame, valid_frames, tail_frames, compensated_latency_frames`.
- v1 поддерживает только границы, у которых все внешние выходы — аудио. Если границу пересекает исходящий MIDI/event-маршрут → подграф расширяется до получателя или статус `unsupported_freeze_boundary`.
- **`render_key`** = SHA-256 канонической сериализации всего, что влияет на звук: версия спецификации, диапазон, digest исходных PCM и blobs, порядок клипов и FX, state и стабильные параметры плагинов, hash бинарников и build DSP, layout, автоматизация, ноты и CC, затронутые участки tempo map, частота проекта, входящие сигналы с tap/gain/автоматизацией, настройки SRC, PDC, preroll, seed, tail policy и влияющие на результат настройки исполнения. **Не входят:** `head_rev`, имя и цвет дорожки. Для внешних сэмплов и импульсных откликов фиксируются digest зависимостей; при непрозрачном внешнем состоянии гарантируется воспроизведение опубликованного артефакта по его SHA.
- **Воспроизведение:** каждый внешний потребитель получает свой сигнал из manifest; узлы внутри границы второй раз не исполняются. Входящий sidechain, уже запечённый в freeze, повторно не применяется; исходящий sidechain остаётся живым ребром. Файл привязан к project frames; снятая задержка в PDC повторно не добавляется.
- **Пересчёт:** после commit обходятся только достижимые зависимые узлы в топологическом порядке; несколько правок одного жеста → одно решение. Одновременно не больше одного задания на `(tenant, render_key)`. Результат публикуется, только если ожидаемый ключ всё ещё совпадает. Одинаковый digest выходного сигнала позволяет переиспользовать зависимый результат.
- **Формат файла:** float32 PCM без клиппинга (значения за ±1 сохраняются), частота проекта. Freeze и preview не подменяют исходные файлы и plugin state.
