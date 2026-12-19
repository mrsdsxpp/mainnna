# Активное задание на разработку KINETRA

Ты исполнитель одного большого запроса. У тебя есть этот GitHub-репозиторий как источник файлов, и после работы ты обязан выдать скачиваемый `KINETRA_SOURCE.zip`, если среда поддерживает создание артефакта. Не переспрашивай, не заканчивай на планировании, не требуй прикрепления архивов. Изучи `AGENTS.md` и `SOURCE_INDEX.md`; реальные файлы здесь заменяют вложения. Создай полноценный проект в `kinetra-app/`, работай и тестируй поэтапно.

## Продукт

Windows-first локальная русско-английская студия коротких видео. Целевая RX 580 8 ГБ, CPU/RAM неизвестны. CPU-first; Python 3.11+, SQLite WAL, браузерный UI, локальные HTML/CSS/ES modules, FFmpeg/FFprobe, отдельный worker. Не вводить обязательные CUDA, Docker, Redis, Node runtime, платные API или SaaS. Установка optional ASR явная. Конкретный стек, схема БД, REST, пять DTO и page atlas содержатся в Phase 02.

### P0 — обязательные рабочие направления

- Импорт пользовательского файла, probe, проекты, сохранение/повторное открытие, immutable original, хеш и источник данных.
- Объяснимый автоматический отбор нескольких непересекающихся клипов (audio/visual + текст при наличии); ручные границы; локальный Faster Whisper или проверенный альтернативный backend с CPU RU/EN, не обязательная установленная модель; без ASR честный audio/scene + manual fallback. Настоящее автокадрирование с ручным override. Результаты ранжирования не гарантируют просмотры.
- Реальный видеоредактор: full/split/video+video/PiP/blur; fit/cover, слои, crop/zoom/position, логотипы/текст/баннеры, пресеты, таймлайн, SRT и редактируемые субтитры; word highlight только с подлинными таймкодами; звук по дорожкам, fades, нормализация, duck, limiter. Preview/final один effective plan. H.264 MP4 720×1280 и 1080×1920, CFR 30; 60 FPS отдельный gate. AAC если есть активная дорожка; нижний слой mute по умолчанию. CPU обязателен; AMF только после фактического hardware smoke.
- Motion Studio: шесть независимых физически симулируемых механик ring_escape, marble_race, ball_multiplication, breakout, plinko, tower_collapse; детерминированный fixed step, реальные коллизии, seed, настраиваемая физика и визуальные эффекты, синтез оригинального collision audio; preview, replay, batch seeds, экспорт standalone и как нижний слой. Существующие эксперименты Ring/Tower — только два spike, не готовые 6 сцен. Остальные реализовать по `04_MOTION_ENGINE/`.
- Пакетное производство клипов; очередь durable с cancel/retry/lease epoch/idempotency/recovery, журнал попыток, CRC/hash, полная проверка decode, atomic result commit, библиотека verified output; backup/restore и bounded cleanup. Реальные статусы, не fake progress. Автоматизация через versioned WorkflowSpec, review/auto gates.
- Интерфейс CUTLINE, собственный визуальный стиль, все 12 рабочих пространств и основные действия из `06_DESIGN/SCREEN_SPECIFICATIONS.md`. Русский/английский, клавиатура, валидация, честные offline/error/empty states, реальные preview и download. Settings/Diagnostics с actual capability checks.
- Security: loopback only, Host/Origin/session/CSRF, validated project-scoped IDs, safe upload/paths/argv, ограничение subprocess и недоверенных медиа, consent для будущих внешних провайдеров, отсутствие сетевого вызова по умолчанию. Сохранять пользовательские оригиналы.

### P1/P2 — позже, не имитировать

Собственный/разрешённый live ingest, VOD, много источников, расширенный CV/ASR, дополнительные motion scenes, планировщик, удалённое исполнение, официальная публикация/аналитика. В P0 только локальный экспорт и ручной handoff; никаких реальных внешних аккаунтов, публикаций, чужого контента и обходов DRM, CAPTCHA, доступа или квот.

## Порядок исполнения

G0: baseline и doctor. G1: import/vault/schema/time. G2: первый реальный CPU MP4. G3: durable queue и fault tests. G4: ranking/crop/captions/ASR. G5: 6 physical scenes + standalone render. G6: UI/presets/batches/audio. G7: тесты на доступной ОС, offline и fault qualification. G8: чистая упаковка.

Сначала закончи действующий вертикальный путь. Не выдавай незакрытые обязательные пункты как реализованные. Если часть задач не успевает, оставь working project и точный перечень пробелов, не переносить весь P0 в «позже». Не расходуй рабочее время на фиктивные P1/P2 fixtures. Сверяй progress с `docs/engineering/12_MASTER_ACCEPTANCE_CRITERIA.md` и `07_QA/ACCEPTANCE_MATRIX.md`.

## Итоговая выдача

`KINETRA_SOURCE.zip` должен содержать новый production-проект с исходным кодом, готовой локальной статикой, `start.cmd`, `start.sh`, `README_RU.md`, установкой и остановкой, `doctor`, backup/restore, миграциями, schemas, тестовыми генераторами собственных медиа, зависимостями/лицензиями, `docs/TEST_REPORT.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/LIMITATIONS.md`, `docs/HANDOFF.md` и проверяемым манифестом. Проверь архив из чистой распаковки. Прогони реальные команды, сохрани FFprobe/полный decode, checksum и результаты. Фиксируй OS, runtime, зависимости, PASS/FAIL/SKIP/UNVERIFIED. Windows/portable/AMD/качество ASR только при соответствующих реальных тестах. Не включай пользовательские записи, credentials, downloaded weights, node_modules, старые ZIP или неподтверждённые EXE.

Краткий финальный ответ по-русски: настоящая ссылка/артефакт скачивания, команда запуска, зависимости, реализованный функционал, результаты тестов, непройденные gates и SHA-256 ZIP. Если исполнение или доставка артефакта недоступны, прямо укажи ограничение; не выдумывай скачиваемый файл.
