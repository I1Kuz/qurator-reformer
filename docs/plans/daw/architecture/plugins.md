# Плагины: VST3 + CLAP

Часть [плана DAW](../README.md).

<a id="s9a"></a>

## 9a. Плагины: VST3 + CLAP

**Объём по этапам (решение владельца 2026-12-11):** D0 — минимальный CLAP-хост только для пробы B4; D4 — производственный VST3; производственный CLAP-хост (сканер, GUI, state, пресеты, thread pool, `param_mod`) — этап **DCL после R4**. Таблицы ниже описывают оба формата, чтобы `PluginInstance` с самого начала не зависел от VST3.

### Факты (проверено по исходникам)
- JUCE хостит VST3; Tracktion оборачивает в `tracktion::ExternalPlugin`. Upstream-тест проверяет stereo main + mono aux, `getBusses()`, `canSidechain()` на искусственном процессоре ([ExternalPlugin.test.cpp](../../../vendor/tracktion/repo/modules/tracktion_engine/plugins/external/tracktion_ExternalPlugin.test.cpp)); путь **реального VST3** с независимым aux-выходом через наш `HostedPlugin` не подтверждён — проверяется фикстурой D4.
- **Штатного CLAP-хостинга нет ни в JUCE (пин [§8](build-and-checks.md#s8)), ни в Tracktion 3.5.0.** `ClapPlugin` в Tracktion — строка XML DAWproject. CLAP-хост пишем на `clap` SDK.
- Авторинг CLAP и AudioProcessor v2 в выбранном JUCE не подтверждены — в смету не входят.
- `HostedPlugin` сам не даёт PDC, sample-accurate automation, note expression и state: конвертация событий, сериализация и пересборка графа — наша работа.
- VST3 SDK: события имеют `sampleOffset`, note on/off — `noteId`, expression ссылается на начатую ноту, `IParameterChanges::addPoint(sampleOffset, value)` задаёт точку **глобального** параметра (голос не адресует). Доставка этим путём через JUCE не подтверждена — это B4.

<a id="s9a-1"></a>

### 9a.1 Идентичность
- Класс: `(format, class_id)`. Установка: `binary_sha256`. Экземпляр в проекте: UUID.
- Порт: `id, direction, role (main/sidechain/aux), layout, channels, dialect` (для note-портов: clap/midi1/midi2). Порты запрашиваются **после** согласования конфигурации.
- Один продукт в двух форматах не гарантирует совпадения ID параметров и state.

<a id="s9a-2"></a>

### 9a.2 `PluginInstance`: операции и потоки

| Операции | Поток и контракт |
|---|---|
| `create, destroy, describe, enumeratePorts, selectConfig, enumerateParams` | main (политика нашего хоста строже SDK: factory thread-safe). `enumeratePorts`, `selectConfig` — только деактивированному |
| `activate(rate, minBlock, maxBlock), deactivate` | main, вне process; не пересекаются с audio-функциями. Ошибка оставляет экземпляр выключенным |
| `startProcessing, process, stopProcessing, reset` | audio. CLAP: start — active и не processing; process/stop — active и processing; reset — active. Один экземпляр никогда не обрабатывает два блока одновременно |
| `getState(context), setState(context, blob)` | main. CLAP: `state-context`, при отсутствии — `state`. VST3: component и controller state раздельно, с версией контейнера; тест восстановления controller из component state до загрузки controller state |
| `flush` / `requestFlush` | CLAP `params.flush`: audio при active, main при inactive, никогда параллельно с process ([params.h:303](../../../vendor/clap/clap/include/clap/ext/params.h)). `request_flush` — отдельный thread-safe запрос, только не из audio; хост планирует flush сам |
| **Latency** | CLAP `latency.get` — только main и **being-activated или active** ([latency.h:13](../../../vendor/clap/clap/include/clap/ext/latency.h)). Порядок: порты перечислить в deactivated → activate → прочитать latency во время активации или в active. `host.latency.changed` допустим только во время activate; в active плагин вызывает `request_restart` |
| **Tail** | `tail.changed` может прийти на audio thread; значение ≥ `INT32_MAX` = infinite ([tail.h](../../../vendor/clap/clap/include/clap/ext/tail.h)). Храним `finite(frames)/infinite/unknown` |
| **Restart / ports changed** | callback только ставит флаг. Main: аудиопоток дорабатывает блок и подтверждает остановку → stop → deactivate → перечитать порты (deactivated) → activate → перечитать latency → пересчитать latency всех зависимых путей → опубликовать граф на границе блока. Не активировался → state сохранён, экземпляр в bypass с видимым статусом; инструмент выдаёт тишину |
| GUI | main. Сначала API и embedded/floating, затем размер и scale. `set_parent` — только для embedded, для floating не обязателен ([gui.h](../../../vendor/clap/clap/include/clap/ext/gui.h)). Отказ resize сохраняет последний согласованный размер. **Окно-владелец создаёт движок; протокол передаёт только `instance_id`** |
| Timer / main / thread check | `on_timer` и `on_main_thread` — main ([timer-support.h:12](../../../vendor/clap/clap/include/clap/ext/timer-support.h)); `thread_check` отвечает фактической ролью потока |
| Thread pool | `request_exec` вызывается внутри process и блокирует вызывающий поток до завершения задач; хост может отказать ([thread-pool.h](../../../vendor/clap/clap/include/clap/ext/thread-pool.h)). В D4 не рекламируется; включение — отдельное решение с замером RT-бюджета |
| Preset load / remote controls / voice info / POSIX FD | опциональны. `preset_load` и перечисление remote controls — main; `voice_info.get` — main **и active**; POSIX FD на Windows не объявляется |
| VST3 controller/buses | разбирать маску `restartComponent` по флагам ([ivsteditcontroller.h:116](../../../vendor/vst3/vst3sdk/pluginterfaces/vst/ivsteditcontroller.h)): опрос controller, пересогласование шин `setBusArrangements`, пересборка PDC по конкретному флагу; неизвестный флаг → полный переопрос вне callback. `IUnitInfo`, `IMidiMapping` опциональны; `IEditController2` — через query interface |

<a id="s9a-3"></a>

### 9a.3 События блока

**Путь доставки (решение B4).** Стандартный `PluginRenderContext` даёт только `MidiMessageArray`. Поэтому наш `bsr::HostedPlugin : tracktion::Plugin` при каждом вызове берёт **неизменяемое расписание событий своего экземпляра** для интервала `editTime` текущего графа, выбирает события интервала и сам вызывает адаптер CLAP/VST3. Расписание принадлежит экземпляру и графу (не глобальный «последний блок»); его работа при loop, seek, кусочной обработке блока, офлайн-рендере и двух параллельных Edit **проверяется B4** (trace двух Edit), до этого не считается доказанной. Live MIDI и цепочки MIDI-FX получают отдельные event-рёбра графа.

**Формат записи** — поля по фиксированным смещениям, little-endian, `sizeof` C++-структур не используется. Версионированная таблица `protocol/events/v1` задаёт для **каждого** типа: числовой `type`, разрешённые `flags`, смещение каждого поля payload, длину `data`, максимальный `count`, значение `size` с учётом padding (stride до следующей записи). Независимый JS-reader читает native-фикстуру и наоборот; есть отрицательные vectors (CLAP wildcard в недопустимом поле, неверный `size`). Заголовок 16 байт: `size@0:u32, offset@4:u32, type@8:u16, flags@10:u16, serial@12:u32`. Payload выровнен на 8, зарезервированные поля = 0. `size` = 16 + длина payload, кратно 8 (stride). `flags`: bit0 `live`, bit1 `dont_record`, остальные биты = 0, иначе запись отвергается. `serial` — монотонный на экземпляр в пределах блока, с 0. `offset < numFrames`; сортировка по `(offset, serial)`; событие на правой границе `[begin, end)` уходит в следующий блок с offset 0. Буфер блока начинается заголовком 16 байт: `magic@0:u32 = "BEV1"`, `count@4:u32`, `bytes@8:u32` (включая заголовок), `block_frames@12:u32`. Неизвестный `type` → запись отвергается по `size`, чтение продолжается. Значение `-1` в адресе допустимо только в полях и типах, где CLAP разрешает wildcard; таблица допустимости — часть vectors №25.

| Тип | Payload | Перенос |
|---|---|---|
| `note_on/off/choke/end` (type 1–4) | `port@0:i16, channel@2:i16, key@4:i16, reserved@6:u16, note_id@8:i32, reserved@12:u32, velocity@16:f64` — 24 байта, stride 40 | CLAP — напрямую. **`-1` в CLAP значит «не задан» или wildcard** в зависимости от типа события и поля ([events.h:165](../../../vendor/clap/clap/include/clap/events.h)); wildcard не превращается в одну VST3-ноту. VST3 on/off получают `noteId` и offset; choke/end без эквивалента → потеря в capability; voice-end от инструмента — хосту |
| `expression` (type 5) | `port@0:i16, channel@2:i16, key@4:i16, reserved@6:u16, note_id@8:i32, expr@12:u32, value@16:f64` — 24 байта, stride 40. `expr`: 0 volume, 1 pan, 2 tuning, 3 vibrato, 4 expression, 5 brightness, 6 pressure (порядок CLAP) | VST3 NoteExpression — только для объявленного type ID с явным пересчётом диапазона; неизвестный тип хранится в проекте и помечается недоставленным |
| `param_value / param_mod` (type 6 / 7) | адрес цели как у ноты (`port@0, channel@2, key@4, reserved@6, note_id@8`; `-1` = глобальный), `param@12:u32, value@16:f64` — 24 байта, stride 40. `value` — **plain** в единицах параметра; для `param_mod` — смещение в тех же единицах | CLAP различает значение и модуляцию. VST3: глобальное значение нормализуется в [0,1] и идёт точкой в `IParameterChanges`; **per-note модуляция в VST3 не отправляется** (глобальная очередь голос не адресует) — потеря показывается пользователю |
| `midi1` (type 8) / `ump` (type 9) | `midi1`: `port@0:u16, count@2:u16 (=3), data@4:u8[3], reserved@7:u8` — 8 байт, stride 24; SysEx в v1 не передаётся. `ump`: `port@0:u16, count@2:u16 (1–4 слова), reserved@4:u32, words@8:u32[4]` — 24 байта, stride 40 | только на порт с подходящим диалектом; VST3 CC — через `IMidiMapping`; произвольный UMP passthrough не обещается |
| `gesture_begin/end` (type 10 / 11) | `param@0:u32, reserved@4:u32` — 8 байт, stride 24 | автоматизация и группировка undo; порядок с событиями значения сохраняется |

- **Лимит:** 4096 событий и 256 KiB на экземпляр и блок, **отдельно для каждого направления**. Это жёсткий предел, а не доказанная производительность: на стенде проверяются 0, 64, 1024, 4096 и переполнение с замером callback и числа сохранённых note-off.
- **Завершение нот:** число активных голосов на экземпляр ограничено; есть отдельная приоритетная очередь завершений, которая учитывает **будущие** блоки, и политика panic. Новая нота не запускается, если её завершение не помещается.
- Потерянный непрерывный контроллер — сохраняется последнее значение, растёт счётчик переполнения.
- Seek, стоп и отключение устройства завершают активные голоса.
- Некорректный offset или размер в выходных событиях плагина отбрасываются до чтения payload; ошибки считаются и диагностируются вне RT.

<a id="s9a-4"></a>

### 9a.4 Сканирование
- `bsr-plugin-scan`: **один bundle — один дочерний процесс**, 15 с до завершения перечисления классов.
- Ключ кеша: формат, архитектура, hash содержимого bundle, версия сканера. Hash bundle = SHA-256 по списку `(относительный путь в UTF-8 с '/', размер, SHA-256 файла)`, отсортированному по байтам пути; для одиночного файла — SHA-256 файла.
- Статусы: `ok`, `timeout`, `crashed`, `modal_dialog`, `license_required` (только если плагин явно об этом сообщил; иначе это `timeout` или `modal_dialog`), `unsupported_arch`. Скан продолжается со следующего bundle.
- Сканирование CLAP тоже исполняет код плагина, поэтому изолируются оба формата.

<a id="s9a-5"></a>

### 9a.5 Отсутствующий плагин
Эффект пропускает главный вход, инструмент выдаёт тишину. UI показывает имя, сохранённый state и статус; исходный blob при сохранении не меняется.

<a id="s9a-6"></a>

### 9a.6 Встроенные FX и общее ядро `bsr_dsp_core`
- Встроенные FX (EQ, компрессор, де-эссер, сатуратор, имиджер, true-peak лимитер, gain/pan, fades, SRC) и микширование клипов реализуются **один раз** в `native/dsp_core` — библиотеке на C++20 **без JUCE и Tracktion**: без потоков, без аллокаций в `process`, без I/O, только `float` и фиксированные буферы.
- Нативно её оборачивает `BuiltinInstance : tracktion::Plugin`; для браузера та же библиотека собирается Emscripten в WASM ([§12a](wasm-player.md#s12a)). Двух реализаций одного эффекта нет.
- **Контракт ядра:** `prepare(project_rate, max_frames, layout)`, `reset()`, `process(inputs, outputs, N, param_events)`; один источник `latency_frames`, `tail`, стабильных ID параметров. Событие параметра применяется с сэмпла его offset. Нативный адаптер переводит автоматизацию Tracktion в эту шкалу, в браузере ту же последовательность строит планировщик. Двойное сглаживание и двойная регистрация latency запрещены.
- **Эталонный профиль детерминизма:** порядок суммирования по стабильным ID; коэффициенты округляются до binary32; одинаковая политика обнуления малых состояний в обоих targets (FTZ/DAZ в WASM нет — денормалы обнуляются явно); FP-флаги без `-ffast-math` и с выключенной контракцией FMA (`-ffp-contract=off` / `/fp:precise`), сгенерированный код проверяется на contraction; версия toolchain пиннится; скалярная реализация. Для критичных коэффициентов — общие таблицы или одна наша реализация `exp/pow/sin` вместо libm. SIMD-путь включается только после сравнения с эталоном при `N` = 64, 128, 256, 512, на хвостах, тишине, автоматизации и входе около порога. NaN или Inf = провал.
- **Сравнение native ↔ WASM:** до выходного SRC, на одинаковом PCM и одинаковой частоте проекта, peak residual по всем каналам без подбора сдвига: ≤ −120 dBFS (`max|native − wasm| ≤ 10⁻⁶`). Порог только для контролируемых фикстур; для внешних FX и lossy preview он не задаётся. Python-паритет, позиция импульса, loudness и true peak — отдельные критерии D2. Алгоритмы с анализом всего файла остаются офлайн или получают отдельную спецификацию потокового варианта.
- Экспорт встроенных FX как VST3/CLAP-плагинов — отдельное решение о релизе.

<a id="s9a-7"></a>

### 9a.7 Изоляция плагинов в отдельном процессе
Плоские события и state-blob допускают сериализацию, но **бесшовность OOP не гарантируется**. OOP-профиль требует отдельного spike: дедлайн IPC на блок, дополнительная latency и PDC, владение GUI, обрыв процесса и восстановление state, совместимость с текущим планировщиком. Отдельное решение о релизе после D4.

<a id="s9a-8"></a>

### 9a.8 Восстановление после падения (единое правило)
1. Первый неожиданный выход движка во время **открытия проекта или воспроизведения** → следующая загрузка этого проекта сразу идёт в **safe mode**: все внешние плагины отключены, их state сохранён.
2. Запуск в safe mode повторяется с паузами 0,25 / 1 / 4 с. После третьей неудачи автоматические попытки прекращаются, UI показывает последнее подтверждённое состояние и предлагает действия.
3. Виновника в общем процессе по последнему callback не определяем. Quarantine — только при воспроизводимом сбое в изолированном сканере или пробе. Повторное включение экземпляров — решение пользователя.

<a id="s9a-9"></a>

### 9a.9 Версии, пресеты, шины
- При открытии ищется точный `(format, class_id, binary_sha256)`. Есть только другая версия → статус `version_mismatch` и предложение открыть **копию** проекта. Исходный blob сохраняется.
- На копии: загрузить state, опросить параметры и порты, сопоставить значения **по стабильному ID**; использовать официальную миграцию формата, если плагин её объявляет. Совпадение отображаемого имени — не основание переназначать автоматизацию. Пропавшие параметры и порты — `unresolved`. Изменённый диапазон показывается пользователю; значения вне диапазона в оригинал не записываются.
- Preset приложения — manifest `{format, class_id, version, state_context=preset, blob_sha256, params_snapshot}`. Пресеты проекта и пользовательская библиотека хранятся раздельно.
- **MIDI-эффекты** имеют явные event in/out, поддерживаемые диалекты и позицию в ациклической цепи.
- **Multi-out:** каждая пара `(instance_id, port_id)` маршрутизируется независимо. Фикстура: тестовый инструмент выдаёт 440 Гц только в main и 880 Гц только в aux; каждое назначение записывается и проверяется отдельно.
