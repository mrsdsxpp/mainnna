# 06 · Архитектура KINETRA: один компьютер, один настоящий клип

**Решение ADR-001 (проектное, не реализованное):** модульное локальное приложение. Браузер владельца проекта управляет процессом API, отдельный рабочий процесс последовательно обрабатывает тяжёлые задания, FFmpeg запускается как дочерний процесс. Общий каталог медиа + SQLite на **локальном** диске. Запись Интернета, облачные модели, аналитика соцсетей и публикация не нужны для первого MP4. Срез: 18.12.2026. Оценки ниже относятся к предлагаемой системе; предыдущий ClipDeck и малый эксперимент выделены отдельно.

## Что уже можно перенести

Прочитаны исходные точки входа и отчёт ClipDeck. Сверен SHA-256 прошлой поставки: `6a1a1e6e0092f23f0edf27f80c61a5b3eccbd149f6755c0b7e7de17aacecaeba`. Переиспользовать `renderer.render_clip`, `highlights.suggest_clips`, `loops.ensure_loop`, проверенный HTML/JS и синтетические тесты; заметно дешевле добавить долговечную модель проекта, чем заново писать кроп и синхронизацию звука. Старый `Studio` держит идентификаторы медиа/задач и статусы в памяти, а данные сеанса временны: одного нового названия или сохранения параметров в браузере недостаточно. Контракт старых маршрутов сохранять адаптером на период миграции: импорт `POST /api/media`, диапазонное чтение `GET/HEAD /api/media/{id}`, встроенные петли, предложения, постановка/статус/скачивание. Прежнюю `/api/clear` **не** превращать в удаление сохранённых проектов: только явно обозначенные временные данные. Точные входы сверяются исходными тестами, не этим описанием.

Доказательство прошлой команды: Linux, Chromium, синтетические файлы; 50/50 проверок с браузером, в отдельном режиме из ZIP 7/7 + 39/39. Это пересекающиеся наборы. **Независимо повторено в этом исследовании** из проверенного ZIP в отдельном временном каталоге Linux: побайтно одинаковый архив из 16 файлов, launcher help, 7/7 unit и 39/39 E2E включая реальные FFmpeg/HTTP и UI-логику с моделируемым DOM (не запуск Chromium на этом конкретном прогоне). На Windows подтверждена только прежняя диагностика PATH; это не доказывает отсутствия установок в других местах и не подтверждает работоспособность Windows-сборки. Вариант подключения TikTok в старом релизе отсутствовал. При передаче в новую браузерную сессию **приложить сам ClipDeck.zip**; если вложение недоступно, модель не должна объявлять код переиспользованным.

## Граница процессов

```text
Браузер (локальная статика, RU/EN)
   ⇅ same-origin HTTP /api/v1 + периодический опрос по job_id
API (проверка ввода) ──→ Application service ──→ SQLite / локальный каталог
                             │                      ↑
                             └── jobs + events ──→ worker (concurrency 1)
                                                     ├─ probe / analysis
                                                     ├─ motion / composition
                                                     └─ render → validate → artifact
Браузер ← готовый MP4 + понятный статус; публикация вручную вне очереди.
```

API быстро принимает команду и возвращает 202; обрыв вкладки не прерывает работу, закрытие **приложения/компьютера** прерывает и оставляет проверяемую точку восстановления. Не обещать фон при выключенном ПК. Последовательный worker бережёт CPU и диск; анализ не должен удерживать SQL-транзакцию. Передавать JSON/ID, не кадры через HTTP или БД. События MVP — только история состояния в таблице; завтра тот же доменный факт можно отправить через outbox без брокера сегодня.

| Вариант | Что даёт | Почему так |
|---|---|---|
| Модульный монолит + worker | Одна версия, одна установка, каталог и очередь доступны после падения API | **P0.** Модули — библиотеки без сетевых границ, worker не блокирует HTTP. |
| Event-driven | Реакция на завершение этапов, потенциальное повторное воспроизведение | Тактика внутри монолита: append-only события + ссылки на артефакты. Подписчиков включать только после фиксации транзакции. Не начинать с распределённого event sourcing. |
| Нативный desktop | Трей, системные диалоги, интеграция с ОС | P1 обёртка поверх готового API, не второй рендерер. Локальный веб уже даёт браузерный UI. |
| Веб через браузер | Переиспользование UI на Win/Linux, малый ZIP | **P0**, локальные static assets. Node отсутствует в runtime. |
| Docker / гибрид | Чистое Linux-окружение; локальный preview + серверный worker | P2 после измерения затрат на передачу гигабайтов. Не требовать Docker Desktop на Windows. |
| SaaS / микросервисы | Постоянный захват и многопользовательский доступ | P2/P3 при нагрузке/тенантах: отдельные workers, PostgreSQL, объектное хранилище, TLS, учёт расходов. Не масштабировать SQLite общей сетевой папкой. |

## Каталог модулей: назначение, контракт, статус первой версии

| Модуль | Вход → выход | Первый срез |
|---|---|---|
| Dashboard | read-model проектов/заданий → статус, свободный диск, следующий шаг | Действительные данные из БД, без счётчика фиктивных просмотров |
| Capture | выбранный файл → след происхождения, asset + probe | P0 импорт собственной/разрешённой записи; P1 запись поступающего разрешённого локального сигнала; мониторинг сервисов отдельно |
| Intelligence | asset → [candidate(start_ms,end_ms,evidence)] | P0 энергия/равномерный план, человек выбирает; не обещать оценку смешного |
| Motion | scene + seed + duration + fps → немая петля/кэш | P0 три старые оригинальные петли; физический симулятор как отдельный адаптер поверх того же формата |
| Video Production | выбор диапазона + layout + first track → clip revision | Неразрушающее редактирование, соотношение высот, crop/fit |
| Captions | дорожка текста → согласованные интервалы, language, revision | P0 без обязательного ASR. Полноценный SRT / редактор — P1; если включён в срез раньше, обязательны проверки из 14 |
| Audio | входное аудио + channel rules → план микшера | P0 основная дорожка, низ всегда mute; нет аудио — файл без audio track, а не случайная музыка |
| Render | immutable spec → progress/error/validated mp4 | CPU H.264, единый профиль предпросмотра геометрии и экспорта |
| Library | asset id → immutable media, integrity + references | Пользователь отличает исходник, кэш, финал; копии принадлежат workspace, оригинал неизменен |
| Flow | ожидаемые зависимости → job + events | P0 строгий конечный автомат, не визуальный редактор DAG |
| Publishing | утверждённые mp4 + caption → handoff/receipt | P0 локальный пакет для ручной загрузки, никогда не «опубликовано» от создания MP4 |
| Analytics | verified provider observations → метрики с датой и областью | P0 локальные числа: успешные рендеры/длительность. Метрики площадок в P2, неизвестное = null |
| Settings | версия схемы + настройки → валидированная конфигурация | RU/EN, каталог, лимит диска, путь к инструментам; секреты не в проектном JSON |
| Diagnostics | версия + capabilities + последние события → отчёт | Без токенов, исходных файлов, полной транскрипции; исключить полные пути из отправляемых отчётов |

## Минимальный репозиторий и API

```text
kinetra/
  app/domain/           # Asset, ClipSpec, JobState, ошибки и схемы
  app/services/         # import, edit, enqueue, recover, retention
  app/adapters/         # clipdeck_ffmpeg, highlights, loops, filestore, sqlite
  app/api/              # /api/v1, адаптер ClipDeck, static, security
  app/worker/           # claim, heartbeat, cancel, validate, finalize
  app/db/migrations/    # нумерованный SQL + контрольные суммы
  web/                 # готовые статические ресурсы, i18n RU/EN
  fixtures/            # генератор оригинальной синтетики + спецификации
  tests/               # contract, media, UI, fault, package
  scripts/             # doctor, run, test, backup, restore, pack
  docs/                # HOWTO_RU, handoff, security, migration, test evidence
  start.cmd; start.sh; LICENSE; THIRD_PARTY; manifest.json
```

* `POST /api/v1/projects` → `project_id`; загрузка файла потоком в `POST /api/v1/projects/{id}/assets` → `asset_id,sha256,probe` либо 413/422. Не принимать абсолютный путь из браузера, имя файла только для отображения. `GET /api/v1/assets/{id}/preview` поддерживает HEAD и Range; неподдерживаемый в браузере исходник не равен неподдерживаемому FFmpeg исходнику. Дать прокси-превью или честное сообщение.
* `POST /api/v1/candidates`: параметры длительности/числа валидируются; выдача `method,coverage,reason`, ручной диапазон разрешён независимо от результата. `PUT /api/v1/clips/{id}` требует версию (`If-Match`), конфликт → 409, чужие изменения не молча затирать.
* `POST /api/v1/jobs` c `Idempotency-Key`, immutable clip revision и export profile → `202 {job_id,state}`, повтор идентичного запроса возвращает прежний id; тот же ключ с другим payload → 409. `GET .../{id}` → стадия, прогресс либо null, этап, номер попытки, действие восстановления. `POST .../{id}/cancel`; `GET .../{id}/download` только после проверки результата. Задачи одного batch отдельно отменяются/переисполняются.
* Доменный JSON пример: `{"schema":1,"asset_id":"A1","source_sha256":"<64 hex>","start_ms":2400,"end_ms":7400,"framing":"contain","top_ratio":0.65,"lower":{"type":"builtin","scene":"orbit","revision":1},"audio":"main_only","export_profile":"vertical_h264_1080x1920_30_v1"}`. Публичный ClipSpec v1 принимает целые миллисекунды: [start,end), 0 ≤ start < end ≤ duration. На входе **однократно** умножить ms × 1000 → каноническая внутренняя шкала µs (целые микросекунды). Сохранить исходные raw PTS и рациональный time_base каждого потока отдельно; маппинг в µs рациональный относительно общего начала, включая исходное смещение аудио. Постоянные 30 fps — только профиль выхода; frame index источника не время VFR. Привязка граничных кадров на экспорт — явное документированное округление. 0.65 в примере — выбранный пресет, не норматив и не измерение. Ошибка: `{"code":"DISK_LOW","stage":"prepare","retryable":true,"action":"free_space","job_id":"…"}`; локализовать текст на клиенте.
* Порты: `probe(local_asset)→MediaInfo`; `suggest(asset,policy)→Candidate[]`; `motion(spec,cache)→AssetRef`; `render(spec,inputs,attempt_dir,on_progress,cancel)→CandidateArtifact`; `validate(file,profile)→QC`; `JobStore.claim/heartbeat/complete/fail`; `Publisher.capabilities/prepare/submit/status` существует только в поставках с разрешённым адаптером. Файлы между портами — ID + sha + schema, не имена пользовательских путей. Унифицированный интерфейс не требует одинаковой реализации в P0/P2.

## Данные, диск, жизненный цикл

| Сущности | Ключевые поля/связи | Срез |
|---|---|---|
| projects, assets, sources | UUID; owner/project; display_name; kind; sha256, size, relative_object_key, provenance, rights_note; unique storage hash но отдельные логические ссылки | P0 |
| recordings, segments | source_id, timebase, pts_start/end, discontinuity, segment_no и hash; unique(recording_id, segment_no) | импорт как запись P0; захват и сегменты P1 |
| candidates, clips, clip_revisions | recording_id, интервалы, метод/обоснование, ручное решение; JSON spec/version/SHA, optimistic version | P0 |
| presets, templates, simulations | versioned profile / scene id, seed, step, fps, geometry, color policy; immutable revisions referenced by clip | P0 три рецепта, полный каталог P1 |
| jobs, job_deps, attempts, events | id, idempotency_key + payload hash, state, stage, epoch, lease_until, run_after, attempts; deps уникальны; event_seq монотонен в рамках job | P0 |
| artifacts, project_artifacts | job_id, attempt_id, blob_key, SHA-256, qc_json, byte_size; один принятый результат на комбинацию ревизия+профиль+версия движка | P0 |
| settings, diagnostics | version, value (не секрет), correlation_id, code, UTC, redacted details, retention_days | P0 |
| streamers, broadcasts, transcripts, utterances | platform IDs, source, UTC observed, права, gap; text, start_ms/end_ms, lang, method, user_edit_revision | P1/P2 после появления функции |
| publications, publish_attempts, metric_samples | destination/account ref, artifact hash, approval snapshot, consent, external id, state; captured_at, source, metric & unit; unique target+intent | P2; секреты только по ссылке на OS vault |

Пакет хранить отдельно от данных: Windows `%LOCALAPPDATA%/KINETRA`, Linux XDG data/state/cache, поддержать пользовательский локальный диск. Пример: `db/, objects/sha256/ab/…, work/{job}/{epoch}/, exports/, cache/, logs/, backups/`. Никогда не очистить произвольную папку, путь назначения или исходную запись. Импорт копирует поток кусками в temp того же тома, считает фактические байты + SHA, проверяет содержимое, резерв места и лимиты; одна запись asset может ссылаться на существующий blob. Reference/pinned flags отличают кэш от результата. Не делать на Windows hardlink к исходнику как «защиту». Запретить импорт в сетевую БД WAL: shared memory требует один хост. [WAL](https://sqlite.org/wal.html).

SQL: foreign_keys=ON на каждом соединении, busy_timeout + короткие транзакции; очередь с ограниченным числом повторов при SQLITE_BUSY; FULL sync предпочтительнее для сильной долговечности, сравнить с NORMAL на эталоне; не обещать сохранение последней записи, если диск/ОС не выполняют flush. Проверять версию реальной SQLite из runtime по [известным ограничениям WAL](https://sqlite.org/wal.html#the_wal_reset_bug), не считать версию модуля Python версией библиотеки. Резерв: SQLite online backup, manifest ссылок/хешей, pin файлов до конца snapshot, копии объектов + проверка restore в отдельную папку. Не копировать только открытый .db при WAL. Миграция: запрет запуска двух апгрейдов, backup до изменения, transactional schema миграция, integrity_check + foreign_key_check, приложение отказывается писать в более новую версию. Правило очистки: (1) показать категории и оценки, (2) пропустить активные attempts/прикреплённые/ссылочные объекты, (3) автоматически только просроченный кэш, (4) удаление исходных копий/финалов исключительно по явной политике с предварительным списком, журналом и корзиной. [SQLite Backup](https://www.sqlite.org/backup.html).

## Очередь: как не потерять результат и не перепутать попытки

1. В одной транзакции создать immutable job, deps, первый event; CHECK диапазонов, лимит очереди. Зависимость failed/cancelled → blocked, **не** запускается невалидный следующий этап. Для P0 достаточно известного ациклического графа prepare → render → QC, не пользовательского кода.
2. Поток claim: `BEGIN IMMEDIATE`, выбрать готовую/просроченную запись по индексу `(state,run_after)`, сравнить её состояние, увеличить `epoch`, установить lease, закрыть транзакцию. Только затем запуск FFmpeg. Heartbeat продлевает **свой** epoch. Пример настроек, не SLA: lease 30 с, heartbeat 5 с, на старте проверка локальных процессов, monotonic timeout внутри процесса + сохранённое UTC для восстановления; следить за скачками часов/пробуждением. Очередь гарантирует повтор попытки, **не exactly-once исполнение**. [SQLite transactions](https://www.sqlite.org/lang_transaction.html).
3. Каждый attempt пишет уникальный временный путь, проверяет ffprobe и декодирование, хеширует; immutable файл помещается на том же диске. Только условная финальная транзакция `WHERE id=? AND epoch=? AND state=running` делает его видимым через запись artifact. Если она проиграна, файл остаётся orphan, исходный/принятый результат не перезаписывается. Не два независимых commit «готово» и «файл», не rename поверх опубликованного файла в общей папке до проверки token. При падении между file и DB — сверить manifest; принять проверенный только под актуальной lease либо убрать orphan после grace period. Если файл исчез после commit — repair_required; повтор из source, не ложный зелёный статус.
4. Явные состояния: queued → preparing → running → verifying → succeeded. Побочные: pausing → paused (очередь/граница этапа; FFmpeg не обещает продолжить с кадра N); cancel_requested → cancelled (дочерние процессы завершены); retry_wait → queued; lease expired → recovering → queued/failed/needs_input. Для неверного кодека/прав не ретраить; временная занятость — ограниченный backoff, например 2, 4, 8 с + jitter; disk full — needs_input, повтор только после освобождения. Статус живого процесса отдельно от прогресса; для источника без длительности ETA = неизвестно.
5. Публикация намеренно другая: после таймаута внешнего submit мог появиться пост; `unknown_remote → reconcile/needs_user`, запрет второго submit до проверки provider id/официального статуса. Нельзя гарантировать exactly-once у площадки без поддерживаемого протокола. Рендер остаётся доступен. [TikTok Direct Post](https://developers.tiktok.com/docs/en/content-posting-api-get-started).

**VERIFIED, отдельный малый эксперимент:** Linux Python 3.12.16/SQLite 3.55.0, временная дисковая БД WAL, не код будущего продукта. Две независимые connection из потоков после Barrier(2) делают BEGIN IMMEDIATE; условный UPDATE ... RETURNING устанавливает lease 30 у одного job. Из двух попыток победила одна: epochs [нет,1]; при t=29 вход закрыт, при t=30 claim вернул epoch=2; старый финализатор обновил 0 строк, новый 1. Два INSERT с одним UNIQUE key создали ровно 1 запись. Online backup → integrity_check=ok и запись (same,done,2). Репродукция: таблица (id PK,k UNIQUE,state,epoch,until); claim допускает state=ready или (state=run AND until≤t), увеличивает epoch. Complete требует соответствия epoch и state=run. Это не тест внезапного отключения питания, Windows/NTFS, медиа или сетевой FS. Полный протокол file/DB аттестуется отдельно (14).

## Граница доверия, установка и перенос

По умолчанию слушать только 127.0.0.1 на выбранном свободном порту; не 0.0.0.0. Запрос от localhost ещё не авторизация: проверять ожидаемые Host/Origin для браузера, одноразовое локальное связывание сессии, случайный токен в приватном контексте, write-действия требуют CSRF-маркер; не помещать секрет в лог, открытый query string, публично читаемую статику. No CORS wildcard, CSP без внешних скриптов, транскрипт — текст, а не HTML/инструкции; SQL только с параметрами. Файлы и manifest по серверному ID, контролируемая корневая папка и защита от ссылок наружу. Фиксированный argv с абсолютными путями к FFmpeg, без shell и сырых filtergraph из UI. Пробу/декодер ограничить размером, потоками, таймаутом и памятью; выключить сетевые протоколы для локальных демультиплексоров, не доверять плейлисту из загрузки. Логи без токенов/контента и приватных путей. Подробнее в 11. [http.server: не production-сервер](https://docs.python.org/3/library/http.server.html), [MDN CSRF](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/CSRF).

* P0-source: статическая сборка UI + исходники + тесты, `start.cmd` с относительными к приложению путями, `doctor`, ручной явный путь к runtime/FFmpeg/ffprobe. Проверять реальный executable и encoder/filter, а не только `where python`: Store alias не runtime. Source ZIP не называется EXE. Никаких обязательных установок Node, Docker, Redis, CUDA или загрузки весов. Проверяемый офлайн-запуск **после** подготовки зависимостей отделён от автономной установки на чистой машине.
* P0-Win дистрибутив отдельно: PyInstaller **one-folder** на Windows либо официальный embeddable Python + заранее включённые модули, redistributable builds FFmpeg/ffprobe и notices. Не использовать pip как обычный способ расширять embeddable runtime; держать файлы пакета в известной папке и проверять SHA. Подпись/SmartScreen, лицензии кодеков, доступность рантайма и чистая машина — реальные release gates. [CPython на Windows](https://docs.python.org/3/using/windows.html), [PyInstaller](https://pyinstaller.org/en/stable/operating-mode.html), [лицензирование FFmpeg](https://ffmpeg.org/legal.html). Автоматическая загрузка недопустима без согласия на размер/источник/сеть. Не выдавать неподписанный ZIP за установщик.
* P1 домашний удалённый доступ: отдельный явно включаемый режим; аутентификация, права, TLS через частную сеть/прокси, отзыв устройства, rate limits и зафиксированный аудит. Прямая публикация dev-сервера в Интернет недопустима. Для «монтажа со смартфона» сначала proxied preview, крупные файлы оставлять у worker; не обещать круглосуточную обработку на спящем ПК.
* P2 Linux VPS или выделенный хост: тот же домен, API/worker как отдельные процессы непривилегированного пользователя, локальное или объектное хранилище; контейнер необязателен. Удалённые узлы: поделить Capture (сегменты), Analysis (признаки/текст), Render (ссылки на объекты), capability/lease/epoch; передавать checksum, а не общий абсолютный путь. При измеренном contention или более одного хоста БД → PostgreSQL + `FOR UPDATE SKIP LOCKED` для queue-like access, broker только при доказанной необходимости, transactional outbox для DB+broker. SaaS требует tenant boundary, квоты диска/CPU/egress, secrets vault, независимый аудит восстановления. [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html).
* Размер: измерять реальные входной/выходной bitrate, proxy и retention; один час при 8 Mbit/s ≈3.6 GB (десятичные), значит 4 ч/сут × 7 дней ≈100.8 GB исходников **до** кэшей/бэкапа/результатов. Бюджет = compute-hours × rate + GB-month × storage rate + GB-out × egress + API-min × rate (+ налог/электричество отдельно). Число workers, RAM и месячная стоимость без benchmark/тарифа — не спецификация. Числовые сценарии: 12.
