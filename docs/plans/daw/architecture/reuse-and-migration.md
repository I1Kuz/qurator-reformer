# Что переиспользуется

Часть [плана DAW](../README.md).

<a id="s11"></a>

## 11. Что переиспользуется

| Сейчас | В DAW |
|---|---|
| `audio_engine/player_process.py` + numpy-микшер | не переносится и не служит эталоном: B5 — golden-тест движка с аналитическим эталоном ([§0](../stages.md#s0)); заменяется на «Edit из N треков» с режимом сравнения и удаляется |
| `ui_core/*` | обработчики команд реестра [§6.3](protocol.md#s6-3); `ControllerError` → `err.domain_code` |
| `webui/static` | остаётся; + ARRANGE и piano roll; `pywebview.api` → WS-клиент |
| ИИ (`worker_process`, очередь) | без изменений; результат — импорт [§10.3](frontend-input-ai.md#s10-3) |
| AI Lab / мастеринг (Python DSP) | эталоны C++-порта D2; текущие тесты проверяют свойства, для порта добавляются фикстуры |
| Анализатор LUFS/TP/спектр | офлайн в Python; real-time метры — в движке (D2) |

<a id="s11-1"></a>

### 11.1 Миграция текущего A/B-микшера
- Старые `manifest.json` открываются через `build_session_from_manifest`, текущие задания — через `build_session_from_job` ([contracts.py:208–240](../../../../src/app/audio_engine/contracts.py)). Сохраняются порядок `created_files`, `attenuation_factor`, `export_sample_rate`, warnings, ручной выбор original.
- Открытие создаёт **временную** сессию. `.bsrproj` пишется только по явной команде; входные файлы и manifest остаются доступны прежнему приложению.
- **Семантика, которую нужно сохранить** ([mixer.py:244](../../../../src/app/audio_engine/mixer.py), [mixer.py:418](../../../../src/app/audio_engine/mixer.py)):
  - в `mix` mute/solo применяются к стемам;
  - для `original` при level match коэффициент = `min(1, attenuation_factor)`; при `attenuation_factor > 1` mix с доступным original ослабляется на обратный коэффициент;
  - **экспорт всегда рендерит `mix` без level match**, независимо от текущего preview.
- Фикстуры: отсутствующий original, частично отсутствующие exports, пустой набор читаемых файлов, `attenuation_factor` = 1, < 1 и > 1.
- Приёмка на PCM после декодирования: одинаковое число frames и положение импульса; max |разность| ≤ 1e-6 на float32-фикстуре одной частоты. SRC и lossy-кодеки — отдельные фикстуры с допусками.
