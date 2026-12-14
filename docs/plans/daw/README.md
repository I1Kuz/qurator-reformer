# DAW Architecture Plan — BS-RoFormer Studio → DAW (JUCE + Tracktion Engine)

**Версия:** v4.4 (2026-12-11). v4.4 вносит [анализ требований](requirements.md): правило «наш код или Tracktion» ([§5](architecture/engine-and-layers.md#s5), [§9b.8](architecture/builtin-dsp.md#s9b-8)), правило адаптера ([§6.4](architecture/protocol.md#s6-4)), пробелы требований в D1 и DF1 ([§10.8](architecture/frontend-input-ai.md#s10-8)), новые вопросы владельцу ([§13](decisions.md#s13)). v4.3 добавляет режим **Connect** ([§12b](architecture/server-and-connect.md#s12b), этап DN): один проект на всех устройствах, передача правки между ними, звук и задания на выбранном устройстве; заменяет прежний «Hybrid». v4.2 добавляет функции для конкуренции с массовыми DAW: каталог встроенных эффектов, модуляцию, секвенсор и паттерны, контроллеры, live-режим, синтезатор ([§9b](architecture/builtin-dsp.md#s9b), [§10.4](architecture/frontend-input-ai.md#s10-4)–10.6, этапы DF1, DM, DC, DF2, DL, DS). Remote-режим: WASM-плеер в браузере ([§12a](architecture/wasm-player.md#s12a)), сервер без рендера в реальном времени. Учтены четыре строгих ревью: [ревью 1](../reviews/DAW_PLAN_REVIEW_2026-12-10.md), [ревью 2](../reviews/DAW_PLAN_REVIEW_2_2026-12-10.md), [ревью 3](../reviews/DAW_PLAN_REVIEW_3_2026-12-10.md), [ревью 4](../reviews/DAW_PLAN_REVIEW_4_2026-12-10.md). Ключевые факты всех ревью перепроверены по исходникам в `docs/vendor/` и в коде проекта. В v4.1 внесена группа «до кода D0» ревью 4 (§10 ревью); пункты групп «внутри этапа» и «после измерений» вносятся в своих этапах.

**Статус:** можно начинать D0. Первыми идут задачи 1–6 из [§15.1](stages.md#s15-1), съёмка эталона A/B и spike DW ([§15.2](stages.md#s15-2), S1–S7). Блокеры B1–B5 — **контрольные точки внутри D0**, а не условие входа ([§0](stages.md#s0)).

**Как читать числа.** Все бюджеты, лимиты, квоты и оценки — **целевые значения, предложенные к приёмке**. Каждое подтверждается или правится по первому замеру на стенде ([§14](architecture/bench-and-ci.md#s14)) и записывается сюда с датой. Число, которого ещё нет, помечено `[ЗАМЕР Dn]`.

**Принятые решения владельца** (меняются только отдельным решением):
- лицензия **AGPL-3.0-or-later**;
- движок — **JUCE + Tracktion Engine**, отдельный нативный процесс `bsr-engine`;
- UI и команды пользователя — на фронтенде, **один протокол** для local и remote (граница ввода уточнена в [§10.1](architecture/frontend-input-ai.md#s10-1));
- плагины **VST3**; производственный **CLAP — после R4** (этап DCL, решение владельца 2026-12-11); VST2 нет.

## Как устроен план

План разнесён по файлам (v4.5, 2026-12-14). Содержание v4.4 перенесено без изменений, номера разделов «§N» сохранены: ссылка «§6.4» ведёт в файл, где теперь лежит этот раздел.

| Файл | Разделы | Что внутри |
|---|---|---|
| [README.md](README.md) | шапка, §1 | решения владельца, как читать числа, цели и не-цели |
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
