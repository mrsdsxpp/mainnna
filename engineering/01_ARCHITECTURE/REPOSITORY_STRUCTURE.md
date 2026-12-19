# Репозиторий и передача разработки

Один архив исходников, один корень. Структура **будущего приложения**, не перечень файлов Phase 02:

```text
KINETRA/
  start.cmd; start.sh; README_RU.md; README_EN.md
  pyproject.toml; requirements/{core,asr-cpu,motion,dev}.lock
  kinetra/
    __main__.py            # launcher: workspace, token bootstrap, doctor
    domain/               # ids, spec revisions, clock mapping, typed errors
    contracts/{v1,migrations}/  # JSON schemas, examples, compatibility fixtures
    http/{server,routes,auth,limits,assets,range}.py
    store/{db,blobs,backup,gc}.py; store/migrations/0001_init.sql
    application/{projects,ingest,edit,workflow,library}.py
    worker/{runner,claim,heartbeat,finalize,recover}.py
    media/{probe,clock,geometry,captions,audio,render,qc}.py
    analysis/{features,ranking,asr,explain,reframe}.py
    motion/{engine,scenes,raster,audio,export}.py
    adapters/{clipdeck,ffmpeg,asr,platforms}/
    diagnostics/{doctor,report,capabilities}.py
  web/{index.html,app.css,modules/,locales/{ru,en}.json,fonts/}
  config/{defaults,profiles,presets}.json
  scripts/{release,doctor,backup,restore,migrate,smoke}/
  tests/{unit,contracts,integration,e2e,media,faults,performance}/
  fixtures/{generate.py,golden/,fixtures.json}
  docs/{SETUP_WINDOWS,HOWTO,ACCEPTANCE,HANDOFF,TEST_REPORT}.md
  third_party/{notices,sbom,models-manifest,asset-rights}/
  release/MANIFEST.json
```

**Модули.** domain не импортирует UI, сеть, subprocess, sqlite. application зависит от domain + Protocol портов; adapters реализуют их по инъекции. worker использует application (без HTTP roundtrip), web обращается только к /api/v1; тест проверяет отсутствие прямых SQL-подключений из рендерера и импортов платформ в ядре. Во время обычного запуска нет Node, devserver, загрузки шрифтов/CDN. Дистрибутив и workspace данных разведены, обновление исходников не трогает проекты. Пакет сохраняет относительные пути и регистр. Никаких привязок к устройствам автора.

```text
<user-chosen local workspace>/
  projects.sqlite{,-wal,-shm}
  vault/sha256/ab/<digest>         # неизменяемые копии источников и ресурсов
  attempts/<job_uuid>/<epoch>/    # временный output.private на том же volume
  objects/<job_uuid>/<epoch>/verified.mp4
  cache/{analysis,asr,preview,motion}/
  backups/<UTC>-<schema>/         # БД и каталог referenced blobs
  logs/                           # ограничение по ротации
```

На Windows по умолчанию отдельная папка LocalAppData приложения, экспорт в пользовательский каталог **только по выбору**; данные не в Program Files. Запись оригинала только в собственный vault через temp+verify+atomic publish, не move пользовательского файла. Работа с внешним input по пути после импорта запрещена, portable-перенос содержит только лицензированные файлы, избранные пользователем. Кэш можно пересобрать, vault и final objects не кэш. Восстановление проверяет manifest/hashes, сопоставляет версию схемы и наличие файлов, метит отсутствующие а не перезаписывает. Для сетевых shares/OneDrive SQLite на смонтированной папке не поддерживается.

**Entry points release.** start.cmd (quote path, detect Store alias, реальный Python и оба FFmpeg CLI), сначала doctor в **этом же** окружении → local app; start.sh такое же поведение. `python -m kinetra doctor --json`, `python -m kinetra serve --workspace <dir>`, `python -m unittest discover -s tests`, `python scripts/smoke/run.py --new-workspace <temp>`, `python scripts/release/pack.py --output <new.zip>` — имена интерфейса к будущему архиву, не команды, существующие в этой спецификации. Бинарная сборка отдельным воспроизводимым рецептом; распространять бинарники только при verified license/docs/build provenance и чистой smoke. Указать фиксацию исходного и поставленного артефакта, OS/версии/флаги, непрошедшие условия.

**Владелец интерфейса.** Изменение доменного поля требует миграцию либо новую major версию DTO, specimen правок, симметричный frontend decoder, unit+HTTP+export fixture и обновление HANDOFF. Новая сцена/модель добавляется в реестр без изменений базовой схемы. Сломанный optional plugin не блокирует импорт/проект/CPU export. Нельзя использовать общий сериализованный произвольный Python объект вместо схемы.
