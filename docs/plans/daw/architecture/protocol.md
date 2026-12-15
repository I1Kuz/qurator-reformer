# Протокол v1

Часть [плана DAW](../README.md).

<a id="s6"></a>

## 6. Протокол v1

<a id="s6-0"></a>

### 6.0 Счётчики
| Имя | Что это | Когда меняется |
|---|---|---|
| `rev` | долговечный счётчик commit проекта | только успешно зафиксированная правка модели, включая undo/redo; открытие и рестарт не меняют |
| `engine_epoch` | UUID процесса движка | при каждом запуске `bsr-engine` |
| `generation` | UUID опубликованного checkpoint, хранит `checkpoint_rev` | при публикации поколения ([§7.3](project-model.md#s7-3)) |
| `layout_rev` | версия порядка треков в телеметрии | при изменении состава или порядка треков |
| transport `seq` | эфемерный счётчик транспорта | при каждой команде транспорта; не долговечен |

Восстановление заканчивается сообщением `ready{engine_epoch, project_id, head_rev}`.

<a id="s6-1"></a>

### 6.1 Кодирование
- Один бинарный кадр WS = одна MessagePack map, ключи UTF-8. `?` — необязательное поле.
- `id` — UUID, нижний регистр, с дефисами; на проводе — `str` 36 B. `u53` — целое `0…2⁵³−1`. `f64` — конечное.
- Поле `f64` принимает MessagePack int и float (JS-кодеки кодируют целочисленный `Number` как int) и канонизируется в binary64. Поле `u53` принимает только int; float → `E_SCHEMA`.
- Дубликат ключа, неверный тип, глубина > 32, неизвестное обязательное поле → `E_SCHEMA`.
- Кадр ≤ **1 MiB**. Медиа и plugin state — только через blob API ([§6.3.2](#s6-3-2)).

<a id="s6-2"></a>

### 6.2 Сообщения

| Сообщение | Поля (после `type`) | Семантика |
|---|---|---|
| `hello` | `major:u16, minor:u16, client:id, ticket?, project:id?, last_rev:u53?, engine_epoch:id?` | первое после аутентификации (local — с ticket) |
| `welcome` | `major, minor, registry_digest, session:id, caps:string[]` | другой major → `E_VERSION`; minor = min двух; `registry_digest` = digest реестра согласованного minor ([§6.3.1](#s6-3-1)) |
| `cmd` | `id, project:id?, base_rev:u53?, name, args:map` | правки проекта требуют `project` и `base_rev`; команды хоста — без `project` |
| `ack` | `id, rev:u53?, result:map` | правка: долговечный commit, `rev` есть. Задание: `result={job_id}` = принято |
| `err` | `id?, code, message, retryable:bool, current_rev:u53?, domain_code?, retry_after_ms:u32?` | коды: `E_SCHEMA, E_SCHEMA_NEWER, E_VERSION, E_AUTH, E_FORBIDDEN, E_CONFLICT, E_ID_REUSE, E_LIMIT, E_BUSY, E_NOT_FOUND, E_UNSUPPORTED, E_DISK_FULL, E_ENGINE_LOST, E_CORRUPT, E_HASH, E_OFFSET, E_INTERNAL`. Прикладной код `ControllerError` — в `domain_code`. Состояния `device_lost`, `missing_media`, `source_changed`, `version_mismatch` — не коды отказа, а статусы сущностей |
| `patch` | `project, engine_epoch, from_rev, to_rev, cmd_id, ops` | `to_rev = from_rev+1`, атомарно. `ops` — нормализованные `put / del / place` с итоговыми UUID ([§6.3.1](#s6-3-1)) |
| `invalidate` | `project, engine_epoch, to_rev, cmd_id` | патч длиннее 1 MiB не отправляется; клиент делает `project.sync`. Если в нужной цепочке есть недоставляемая ревизия, `project.sync` **сразу** возвращает snapshot. Плеер публикует новый граф только после полной синхронизации |
| `host.sync` (cmd) | — | без проекта и без движка: задания, скачивания, возможности backend для этого principal |
| `project.sync` (cmd) | `project, engine_epoch?, after:u53?` | до 1024 последних ревизий — патчами; иначе snapshot. Ревизии долговечны, поэтому смена `engine_epoch` (рестарт, выгрузка и пробуждение сессии [§12](server-and-connect.md#s12)) сама по себе snapshot не вызывает: при `after = head` ответ пустой, при `after < head` — патчи. `engine_epoch` влияет только на телеметрию |
| `snap_begin` / `snap_part` / `snap_end` | `id, project, engine_epoch, rev, bytes:u53, parts:u32, sha256` / `id, index:u32, data:bin` / `id` | см. ниже |
| `event` | `job_id, seq:u53, kind, status, progress:f64?, error:map?` | `kind`: separate/download/verify/addon/lab/render/preview/freeze; `status`: queued/running/succeeded/failed/cancelled/interrupted. Прогресс объединяется по `job_id`; терминальный результат хранится у хоста и приходит в `host.sync` |
| `telemetry` | *(только local; в remote источник позиции — плеер, [§10.2](frontend-input-ai.md#s10-2))* `engine_epoch, seq, rev, layout_rev, frame:u53, rate:u32, playing:bool, cpu:f32, xruns:u53?, gr_db:f32, meters:bin` | `cpu` = время callback / бюджет блока. `xruns` отсутствует = драйвер не даёт счётчик; 0 = измеренное отсутствие. `meters` — LE-пары `(peak, rms)` f32 линейной амплитуды, L/R каждого трека в порядке snapshot, **затем мастер**; при чужом `layout_rev` кадр пропускается |
| `ping` / `pong` | `nonce:u53` | каждые 10 с; 30 с без ответа → закрытие |

**Snapshot.** Содержимое — каноническая MessagePack map `{schema, project, entities, orders, layout_rev}` по правилам канонизации [§6.3.1](#s6-3-1). `entities` — map `kind → array`, каждый массив отсортирован по байтам UUID; `orders` — map `relation → map parent_uuid → [child_uuid]` (те же отношения, что в `place`, порядок детей модельный). Byte-фикстура snapshot входит в vectors №6 [§15.1](../stages.md#s15-1). SHA-256 считается по конкатенации `snap_part.data` в порядке `index`. Части одного `id` не смешиваются с другим snapshot. Snapshot ≤ 64 MiB несжатых, части ≤ 256 KiB с индекса 0. **В исходящей очереди одновременно не больше 4 частей**, следующая ставится после освобождения места. Правки после `snap_begin` догружаются патчами из журнала; если клиент вышел из окна 1024 ревизий, выдаётся новый snapshot. Состояние UI меняется после проверки длины и SHA-256. До выделения памяти проверяются `bytes ≤ 64 MiB`, число частей и лимиты [§7.4](project-model.md#s7-4); декодирование — в worker. Превышение профильного бюджета памяти клиента → `E_LIMIT`, проект остаётся доступен для редактирования. Приёмка измеряет пиковую память при смене двух предельных snapshot.

<a id="s6-3"></a>

### 6.3 Реестр команд

<a id="s6-3-1"></a>

#### 6.3.1 Реестр, операции, канонизация
- `protocol/v1/registry.json` — источник имён команд, аргументов, результатов, роли, области (`host` / `project`), допустимых режимов развёртывания (`local` / `remote`), `since_minor`, required capability. Вызов команды, не разрешённой в текущем режиме, → `E_UNSUPPORTED`. Digest реестра встраивается в сборку клиента и хоста. Одна пара `(major, minor)` = один опубликованный digest; при согласовании меньшего minor используется digest его реестра; расхождение → `E_VERSION`. Новая опциональная команда → новый minor; изменение смысла поля → новый major.
- **Формат реестра:** JSON Schema 2020-12; `registry_digest = SHA-256(JCS(registry.json))` ([RFC 8785](https://www.rfc-editor.org/rfc/rfc8785)). Запись команды: `scope: host|project`, `class: edit|job|query|session`, `roles` (явный список, без наследования ролей), `modes: [local|remote]`, `since_minor`, `capability|null`, `rate_cost`, `args`, `result` (JSON Schema, `additionalProperties: false`), закрытый список `errors`. Типы провода задаются ключом `x-msgpack: uuid|u53|i64|f64|bin|str`.
- **Классы:** `edit` и `job` с `scope=project` требуют `project` и `base_rev` и имеют receipt в журнале проекта ([§6.4.1](#s6-4-1)). Host-команды класса `job` имеют receipt в `host.sqlite3` той же схемы `receipts`. `query` и `session` receipt не имеют, идемпотентны и стоят 1 токен. Распределение: `project.open` — `host/session`; `freeze.request`, `render.start`, `ai.separate` — `project/job` с `base_rev`, результат `{job_id}`; `job.get`, `device.list` — `query`.
- Произвольный вызов метода по имени запрещён. Всё вне allowlist полей → `E_SCHEMA`.
- **`model.apply.ops`:** `create{kind, id, fields}`, `set{kind, id, fields}`, `place{relation, parent, child, before_id|null}`, `delete{kind, id}`.
  - `before_id = null` — в конец; сосед должен быть в том же списке; перенос удаляет прежнее вхождение и вставляет один раз.
  - Порядок операций значим. Ссылки и отсутствие циклов проверяются на конечном состоянии транзакции. Ошибка → отклоняется вся команда.
  - После commit у каждого ребёнка ровно один владелец, упорядоченные списки без повторов; сервер обновляет обе стороны отношения в одной транзакции.
  - **Закрыты для `set`:** `id`, вид сущности, `Project.rev`, версия схемы, hash/размер/путь asset, plugin binary identity, совместимые layouts, AI provenance, списки владения (меняются только `place`).
  - **Изменяемы:** имена проекта и треков, параметры микшера, позиции и диапазоны клипов, fades, pitch/velocity/координаты нот и CC, точки автоматизации, BPM, размер, маркеры, значения и bypass плагина, gain/enabled/tap маршрута.
  - Blob, класс плагина, медиа — только типизированными командами хоста. Присланный клиентом `relpath` отклоняется.
- **Канонизация для `cmd_id`:** `request_hash = SHA-256(canonical_bytes)`; `id` выдаёт инициатор. Хешируется `{major, project?, name, base_rev?, args}` — **без `minor`**: повтор после reconnect к хосту с другим согласованным minor не должен давать ложный `E_ID_REUSE`. Поэтому в пределах major новое поле существующей команды добавляется только **без default** (отсутствие ≠ значение), и материализация default по реестру не зависит от minor.
  - Ключи map сортируются по байтам UTF-8, **рекурсивно**; порядок массивов сохраняется; строки — исходные байты UTF-8 без нормализации.
  - Отсутствующее необязательное поле — ключ опущен, не `nil`. У команд хоста ключи `project` и `base_rev` опущены.
  - Неотрицательное целое — минимальный из `positive fixint, uint8, uint16, uint32, uint64`; отрицательное — минимальный из `negative fixint, int8, int16, int32, int64`. `f64` — всегда `float64` (`0xcb`), `-0 → +0`. Минимальные заголовки `fixmap/map16/map32`, `fixarray/array16/array32`, `fixstr/str8/str16/str32`, `bin8/bin16/bin32`.
  - UUID валидируется до хеширования и кодируется `str` 36 B.
  - Тот же `id` с другим `base_rev` = другое содержимое; повтор после конфликта — с новым ID.
  - **Обязательные vectors №6** (байты публикуются до digest):
    - `{major:1, project:"00000000-0000-4000-8000-000000000001", name:"history.undo", base_rev:5, args:{}}` → 88 B `85a46172677380a8626173655f72657605a56d616a6f7201a46e616d65ac686973746f72792e756e646fa770726f6a656374d92430303030303030302d303030302d343030302d383030302d303030303030303030303031`, SHA-256 `bc894e06e5a05ae1ed9f5b12e3ace610ce082cb10db21bd255ae0cff67c43f31`;
    - `{major:1, name:"host.sync", args:{}}` → 29 B `83a46172677380a56d616a6f7201a46e616d65a9686f73742e73796e63`, SHA-256 `6d4ba333ae2d10f3e2d666706e2a6da46e7c3f73d918733aaf3127a3aa45f8d0`.
- **Словарь DAW v1:** `model.apply{ops}`, `history.undo{}`, `history.redo{}`, `transport.set{playing?, frame?, loop_start?, loop_end?, loop_enabled?}` *(local; в remote UI направляет play/seek/loop в локальный Player API плеера, на сервер они не уходят; транспорт двух вкладок remote независим)*, `mixer.compare{mode: original|mix, level_match}` *(local)*, `media.import{upload_id}`, `render.start{range_start, range_end, format, mode, track_ids}`, `ai.separate{clip_id, model_id}`, `freeze.request{track_id, expected_render_key}` (editor/owner; статус и готовые результаты видит viewer), `job.get{id}`, `job.cancel{id}`, `project.open{id}`, `project.save{}`, `device.list{}`, `device.set{device_id, mode, rate, block}` *(local)*, `editor.open{instance_id}` / `editor.close{instance_id}` *(local)*. Диапазоны полуоткрытые; пустой результат `{}`.
- Существующие функции Model Hub, Lab, Bench, Addons переносятся (Lab и Bench удалены [решением владельца 2026-12-15](../decisions.md#owner-2026-12-15)) в реестр из текущего `WebApi` ([bridge.py](../../../../src/app/webui/bridge.py)); для каждого вызова указаны args/result, роль, область, local-only или заменяющая команда. Выбор файла: local — нативный диалог хоста, remote — upload.

<a id="s6-3-2"></a>

#### 6.3.2 Медиа и blobs
- `POST /projects/{id}/uploads {size, sha256, role}` → `{upload_id, offset: 0, chunk_bytes: 4194304}`.
- Лимиты v1: asset 4 GiB, plugin state 64 MiB, до 4 одновременных upload на principal, плюс квота tenant.
- `HEAD` → следующий подтверждённый offset. `PATCH` — ровно один фрагмент с ожидаемым offset и digest части; последний может быть короче. Несовпадение offset → HTTP 409 с фактическим offset (`E_OFFSET`).
- Завершение проверяет длину и SHA-256; несовпадение → staging удаляется, `E_HASH`. TTL незавершённой загрузки — 24 ч. Каждая операция заново проверяет principal, project и роль.
- Blob публикуется неизменяемым **до** commit ссылки на него. Совпадение hash в чужом проекте не даёт доступа к содержимому, не раскрывает владельца и не обходит upload.
- Сборщик удаляет опубликованный blob через 24 ч после исчезновения ссылок из поколений, журнала, истории undo и активных заданий.

<a id="s6-4"></a>

### 6.4 Доставка и фиксация
- **Один writer на проект.** Хост проверяет права и `(principal, project, cmd_id)` **до** `base_rev`: тот же ID и то же содержимое → сохранённый результат; другое содержимое → `E_ID_REUSE`; устаревший `base_rev` → `E_CONFLICT` без изменений.
- **Порядок:** (1) движок на message thread применяет транзакцию и возвращает нормализованный delta и inverse с итоговыми ID → (2) хост одной SQL-транзакцией пишет commit, receipt, head и изменение undo-стека ([§6.4.1](#s6-4-1)) → (3) только после `COMMIT`: `ack`, `patch`, приём следующей правки.
- **Отказ фиксации после apply:** если SQL `COMMIT` не удался после успешного `apply` (в том числе `ENOSPC`) при живом pipe, движок опережает долговечный head. Хост прекращает приём правок, определяет долговечный результат по receipt и выполняет ограждение ниже. Этот случай входит в матрицу B2. Порядок:
  1. `ROLLBACK` (ошибку игнорировать: SQLite может уже откатить транзакцию сам, а может нет — [документация](https://sqlite.org/lang_transaction.html)) и закрыть соединение;
  2. открыть новое соединение, прочитать `head.rev` и receipt по `(principal, cmd_id)`; при `SQLITE_IOERR` исход неизвестен, и только это чтение его определяет;
  3. оградить движок и восстановить его до прочитанного `head.rev`;
  4. receipt найден → отправить сохранённый `ack` и разослать `patch` для `(прежний head, head]` из журнала; не найден → `err{id, code: E_DISK_FULL | E_INTERNAL, retryable: true, current_rev: head}`. Повтор того же `id` исполняется один раз: receipt либо есть, либо движок уже восстановлен до head.
- **`write_blocked` после `E_DISK_FULL`:** новые правки проекта отклоняются **до** `apply` с `E_DISK_FULL` без рестарта движка, пока проверка свободного места (≥ 64 MiB на томе журнала, не чаще раза в 5 с) не пройдёт. Иначе каждый повтор клиента стоил бы рестарта движка.
- **Ограждение движка:** если исход `apply` неизвестен (обрыв pipe, таймаут, падение хоста) или commit не удался, этот экземпляр движка больше не принимает команд. Хост ограждает старый `engine_epoch`, завершает процесс, ждёт освобождения устройства и файлов, восстанавливает подтверждённый head и получает новый `ready`. Любой `applied` от старого epoch игнорируется. При потере хоста дочерний движок завершается сам (pipe EOF).
- **Правило адаптера:** долговечные изменения `tracktion::Edit` происходят **только** внутри `apply`. Механизмы Tracktion, которые меняют `Edit` сами (control surfaces, `MidiLearn`, автоматизация из GUI плагина, comping), либо выдают **намерение** в хост, которое становится обычной командой, либо их результат перехватывается как жест ([§7.4](project-model.md#s7-4)). Debug-сборка сравнивает сериализацию `Edit` до и после каждого блока событий вне `apply`; расхождение — провал теста. Проверка входит в матрицу B2.
- **Размер:** до применения хост проверяет размеры канонических подопераций. Результат больше одного IPC-кадра передаётся частями ([§6.6](#s6-6) `part` / `part_end`) с SHA-256 целого. Патч больше 1 MiB по WS не идёт — вместо него `invalidate` ([§6.2](#s6-2)).
- **Задания:** команда, receipt, запись задания и outbox фиксируются вместе до `ack`. После рестарта dispatcher сверяет `job_id` с уже опубликованным результатом; завершённый импорт повторно не делает побочных эффектов. Неизвестный исход внешнего worker → статус `interrupted` с явным действием «перезапустить». Replay журнала задания не перезапускает.
- **Фронт:** подтверждённая модель + слой незавершённых жестов. `err` снимает жест и показывает причину. Жест снимается ровно один раз — первым из двух событий: патч со своим `cmd_id` **или** подтверждённая модель клиента достигла `ack.rev` (через патчи или snapshot после `invalidate`, который тоже несёт `cmd_id`). До этого `ack` только запоминается.

<a id="s6-4-1"></a>

#### 6.4.1 Журнал, checkpoint, replay
- Хранилище — `journal.sqlite3` на локальном поддерживаемом томе, один writer на проект, `journal_mode=WAL`, `synchronous=FULL` ([SQLite](https://sqlite.org/pragma.html#pragma_synchronous)). На старте фактические PRAGMA читаются и проверяются.
- Один файл журнала — один проект, поэтому столбца `project` нет. Схема (DDL vectors — часть задачи №10 вехи [M02](../milestones/M02-edits-survive-crash.md#tasks)):

```sql
PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA foreign_keys=ON;
CREATE TABLE meta(key TEXT PRIMARY KEY, value BLOB NOT NULL);      -- project_id, journal_schema, created_utc_us
CREATE TABLE head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
  rev INTEGER NOT NULL CHECK(rev>=0), chain BLOB NOT NULL CHECK(length(chain)=32));
CREATE TABLE commits(rev INTEGER PRIMARY KEY CHECK(rev>=1),
  cmd_id TEXT NOT NULL, principal TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN('edit','undo','redo','system')),
  forward BLOB NOT NULL, inverse BLOB NOT NULL,
  chain BLOB NOT NULL CHECK(length(chain)=32),
  utc_us INTEGER NOT NULL);
CREATE TABLE receipts(principal TEXT NOT NULL, cmd_id TEXT NOT NULL,
  request_hash BLOB NOT NULL CHECK(length(request_hash)=32),
  outcome TEXT NOT NULL CHECK(outcome IN('committed','job_accepted')),
  rev INTEGER, result BLOB NOT NULL, utc_us INTEGER NOT NULL,
  PRIMARY KEY(principal, cmd_id));                                  -- без FK на commits: commits подвержен GC
CREATE TABLE history(pos INTEGER PRIMARY KEY CHECK(pos BETWEEN 1 AND 50),
  rev INTEGER NOT NULL, forward BLOB NOT NULL, inverse BLOB NOT NULL);
CREATE TABLE history_cursor(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
  undo_top INTEGER NOT NULL, redo_top INTEGER NOT NULL);
CREATE TABLE jobs(job_id TEXT PRIMARY KEY, cmd_id TEXT NOT NULL, principal TEXT NOT NULL,
  kind TEXT NOT NULL, status TEXT NOT NULL
    CHECK(status IN('queued','running','succeeded','failed','cancelled','interrupted')),
  base_rev INTEGER NOT NULL, generation TEXT, render_key BLOB,
  result BLOB, error BLOB, created_utc_us INTEGER NOT NULL, updated_utc_us INTEGER NOT NULL);
CREATE TABLE outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id TEXT NOT NULL REFERENCES jobs(job_id), payload BLOB NOT NULL, dispatched_utc_us INTEGER);
```

- `chain(rev) = SHA-256(chain(rev−1) ‖ u64le(rev) ‖ forward ‖ inverse)`; для первой строки после checkpoint `chain(rev−1)` берётся из manifest поколения. Разрыв цепочки = неверная checksum [§6.4.1](#s6-4-1) «Открытие».
- Инварианты: `commits.rev` без пропусков до `head.rev`; `head.chain = chain(head.rev)`; каждый receipt `committed` имеет `rev ≤ head.rev`; одна SQL-транзакция пишет commit + receipt + head + history (+ jobs + outbox).
- Receipts хранятся только для `committed` и `job_accepted`. Отказы (`E_CONFLICT`, `E_SCHEMA`, …) не хранятся; повтор того же `id` после отказа исполняется заново. Host-receipts — в `host.sqlite3` с той же таблицей `receipts`.
- Pin офлайн-задания = строка `jobs(base_rev, generation)`, записанная в одной транзакции с receipt. GC удаляет deltas и каталоги поколений только в транзакции, которая читает минимум `base_rev` и множество `generation` по `jobs` в статусах `queued|running`.
- Цена fsync заранее не гарантируется: публикуется p50/p95/p99 в мс для релизной ФС и диска `[ЗАМЕР D0]`.
- **Checkpoint** на ревизии `R` строится из одного зафиксированного состояния; поколение хранит `checkpoint_rev = R`. Сначала долговечно публикуются и проверяются оба доступных pointer и их поколения; только после этого можно удалить forward deltas до **меньшей** из их ревизий включительно (replay начинается со следующей). GC также учитывает: базу и диапазон журнала, удерживаемые активным офлайн-заданием (или его собственный snapshot), историю undo/redo, state blobs и незавершённую публикацию. Тест: падение между публикацией pointer и GC, затем восстановление из резервного. Последние 50 undo-операций и нужные blobs хранятся отдельно. Компактизация WAL SQLite и удаление логических commit — разные операции.
- **Receipts** переживают checkpoint, рестарт и undo; в v1 хранятся до удаления проекта. Копия проекта, открытая как новый проект, получает новый project ID.
- **Открытие:** проверить manifest → загрузить целое поколение → применить подтверждённые `rev+1…head` → сверить итоговую ревизию и digest → `ready`. Незавершённую SQL-транзакцию откатывает SQLite. Разрыв последовательности или неверная checksum **подтверждённой** строки → открыть последнее доказуемо целое состояние read-only с `E_CORRUPT`, сохранить оригиналы, предложить восстановление в копию. Молча отсекать такой хвост запрещено.

<a id="s6-5"></a>

### 6.5 Лимиты и бюджеты
- **Rate limit** на **principal** (сохраняется между reconnect, общий для вкладок): token bucket, новый bucket стартует с 200, пополнение 100/с по монотонным часам, стоимость команды 1. При нехватке `retry_after_ms = ceil(1000 × deficit / 100)`. Отдельно — не больше 32 незавершённых на сессию, со своей причиной в `E_BUSY`. Повтор receipt вторую операцию не запускает.
- Исходящая надёжная очередь ≤ 8 MiB; переполнение → закрытие с требованием `project.sync`.
- Телеметрия: один последний кадр на клиента; потери видны по `seq`.
- **Цели local D0** `[ЗАМЕР D0]`:
  - RTT пустой команды: измеряется host send → host receive, payload 256 B, 6000 запросов, Release, отдельно cold и warm; цель p95 ≤ 5 мс, публикуются также p99 и число ошибок.
  - Commit простой правки при 100 правок/с в течение 60 с: цель p99 end-to-end ≤ 25 мс **и** среднее время обслуживания < 10 мс (иначе последовательный writer не держит 100/с). В отчёте: commit/s, p99, максимальная глубина очереди, доля `E_BUSY`; прогоны отдельно в простое и при параллельном экспорте/ИИ.

<a id="s6-6"></a>

### 6.6 IPC Python ↔ движок
- Windows: named pipe с ACL текущего пользователя, движок получает private bootstrap handle. Linux (сервер): только **унаследованная** пара `socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC)`, дочернему процессу передаётся один fd; тот же framing и поведение EOF. `SO_PEERCRED` на такой паре возвращает учётные данные процесса, вызвавшего `socketpair`, то есть самого хоста ([unix(7)](https://man7.org/linux/man-pages/man7/unix.7.html)), поэтому как проверка не используется; защиту даёт то, что fd не покидает пару процессов. Изоляция процесса tenant (uid, namespaces, cgroups) — задача D7. B2 и пробуждение сессии прогоняются на выбранной серверной ОС. Хост ждёт `engine_hello` 5 с.
- Кадр: `u32le length` + ровно `length` байт MessagePack, ≤ 1 MiB; больше — частями с digest ([§6.4](#s6-4)). EOF внутри кадра = конец этого `engine_epoch`.
- Сообщения: `engine_hello{major, minor, build_sha, engine_epoch, pid}`, `engine_ready{engine_epoch, limits}`, `apply{cmd}`, `applied{id, delta, inverse, result}`, `restore{project, generation, rev}`, `ready{engine_epoch, project_id, head_rev}`, `shutdown{}`.
- **Части:** сообщение больше 1 MiB передаётся как `part{xfer_id:id, index:u32, count:u32, data:bin}` (каждая часть — целый кадр ≤ 1 MiB, индексы с 0 подряд), затем `part_end{xfer_id, sha256}`. Получатель собирает ≤ 64 MiB (больше → `E_LIMIT`) и декодирует собранные байты как одно сообщение. Пропуск или повтор index, чужой `xfer_id` посреди передачи или несовпадение SHA-256 → конец этого `engine_epoch` (ограждение [§6.4](#s6-4)).
- Несовместимая версия → перезапуски прекращаются.
- Восстановление и safe mode — единое правило [§9a.8](plugins.md#s9a-8).
- SLO: p95 ≤ 5 с от обнаружения выхода движка до `ready(head_rev)` на фикстуре D0 при первом успешном запуске; backoff и terminal failure проверяются отдельным тестом.

<a id="s6-7"></a>

### 6.7 Shared memory (телеметрия)
- SPSC-кольцо 8 слотов × 16 KiB (8 кадров = 133,3 мс при 60 Гц). Producer — единственный агрегатор в движке; consumer — **native reader** в Python-хосте (`struct.unpack` не даёт acquire/release).
- Заголовок слота: `slot_length:u32` + кадр [§6.2](#s6-2) `telemetry`. 256 треков × 16 B = 4096 B — помещается.
- Mapping создаёт Python на каждый `engine_epoch`, закрывает после выхода процесса.
- Индексы `write` и `read` — монотонные `uint64` **на разных cache lines** (выравнивание 64 B).
- Producer: загружает `read` (**acquire**) до повторной записи слота; пишет только свободный слот; публикует `write` (**release**); при полном кольце пропускает **новый** кадр и `read` не трогает.
- Consumer: загружает `write` (**acquire**) до копирования; копирует; публикует `read` (**release**). При отставании может сам пропустить старые готовые кадры.
- На старте проверяются lock-free атомики и ABI заголовка; иначе `telemetry_unavailable`, воспроизведение продолжается.
