# Архитектурный spike

Из этого каталога: `python -B check.py`. Требуется только Python с sqlite3; sqlite-файлы создаются во временной директории и исчезают при штатном выходе. Не нужен вход в интернет, аккаунт, медиафайлы или установленная KINETRA. Реальная запись прошлой проверки в `results.json`. Команда не запускает GUI и не тестирует Windows. Здесь проверяется маленький срез семантики и сохранения проекта. Полная production validation и real media gates в 01 и 07.

- `samples.json`: пять синтетических документов и ссылки друг на друга; placeholder source hash не хеш реального файла.
- `spec-core.schema.json`: JSON Schema Draft 2020-12 для минимального wire-ядра. Envelope запретит посторонние поля. Payload специальных модулей частично открыт и **не является финальным allowlist валидатором**. Проверка start<end, valid DAG, существование ассета и принадлежность проекту обязательны сверх JSON Schema.
- `0001_init.sql`: executable subset core migration, не полная БД приложения.
- `check.py`: 11 именованных групп инвариантов; JSON Schema validation optional separately using available jsonschema package, не runtime dependency приложения.
- Для дополнительной проверки на машине с уже установленным jsonschema: `python -B check_json_schemas.py` (чистые in-memory данные); standards validator и 5 positive + 5 negative проверяют shape, не все производственные edge cases.
