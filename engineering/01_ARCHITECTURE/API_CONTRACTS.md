# HTTP v1 · контракт приложения, не публичный веб-сервис

Префикс **/api/v1**. Id доменной сущности = строка UUID; путь не принимает пользовательские абсолютные пути или URL. На wire имена snake_case, JSON UTF‑8; размер, depth, count элементов ограждены до разбора. HTTP/1.1 не открыт для других машин. На старте HTTPS не обязателен на loopback: не считать это частной сетью без auth. Static GET только из пакета (не из workspace). Неподдерживаемая версия → 422 с next_action=upgrade_or_migrate; будущая БД открывается только в режиме диагностики.

## Запросы/ответы

Для краткости `P=/api/v1/projects/{project_id}`, остальные пути начинаются с /api/v1. Все project-scoped id из тела/URL проверяются на принадлежность одному project. Сессия на запуск, read/write access storage и CSRF — см. ARCHITECTURE.md. Collection GET: `?cursor=<opaque>&limit=1..100` → `{items:[],next_cursor:null}`. Граница стабильна по (created_at,id); scope и filters входят в cursor. Время статуса UTC epoch milliseconds, не timestamps видео.

| Маршрут | Вход | Успех и контракт |
|---|---|---|
| POST /session/bootstrap | {launch_ticket}; Origin; единственный исключённый из session/CSRF обмен | 200 Set-Cookie, {csrf,locale,api_version}; одноразово, deadline, no-store |
| GET /capabilities; GET /diagnostics | сессия; overview без полных путей | версии, tested_at, status, profile, backend, bounded failure reason, свободный диск. Никаких токенов |
| POST /projects; GET /projects; GET P | {title,locale}; details/read | 201 {id,revision,title,created_at}; текущая версия для UI |
| PATCH P | If-Match + изменяемые поля | 200 + ETag следующего revision |
| POST P/assets | поток octet-stream, Content-Length и session+CSRF, display name в отдельно закодированном поле/metadata; принимается только явный пользовательский выбор | 201 {asset_id,sha256,size_bytes,probe_job_id,status:"probing"}; upload truncation не создаёт usable asset; duplicate content можно привязать повторно без дублирования vault |
| GET P/assets/{id}; GET/HEAD P/assets/{id}/media | asset id; один безопасный byte Range | 200 metadata или media; 206 + Content-Range; 416 неверный range; HEAD не декодирует контент; неподдерживаемый preview → запросить proxy job |
| POST P/analyses | {asset_id,mode,language,duration_policy,profile,markers}, Idempotency-Key | 202 {job_id}; по окончании GET P/analyses/{id}/candidates → список с числом/границами/покрытием, typed reasons/источником; обработанный input revision фиксирован |
| POST P/specs; GET P/specs/{kind}/{id}; GET P/specs/{kind}/{id}/revisions/{n} | канонические DTO в DATA_FORMATS | 201 initial revision=1, immutable snapshot; latest или конкретная версия; ETag соответствует именно head выбранной сущности |
| PUT P/specs/{kind}/{id} | If-Match: `"7"`, тело с тем же kind,id и revision=8 | Атомарно записать revision и сменить head. Успех 200 ETag `"8"`. Без precondition → 428, конфликт → 412 с current_revision; UI предлагает сравнить изменения, не затирает |
| POST P/candidates/{id}/accept | ссылка + правка диапазона по желанию | 201 ClipSpec ref, не изменяет исходный candidate; explicit copy-on-edit |
| POST P/captions/import | asset_id локального SRT UTF-8/UTF-8 BOM, clip_ref, входная ось source либо clip | 201 CaptionSpec, исходные номера/строки сохранены, без фальшивых word timings |
| POST P/crops/suggest | {clip_ref,mode,profile} | 202 job → track в выбранной ориентации; пока пользователь его не примет, действующая revision та же |
| GET /catalog/motion; GET /catalog/presets | scene/preset manifests | capabilities, supported parameters+ranges+defaults, render mode, resource cap, engine_build |
| POST P/workflow-runs | workflow_ref, input refs, auto/manual gates, Idempotency-Key | 202 {run_id,job_ids}, DAG validated до постановки; сохранены заполненные effective defaults |
| GET P/workflow-runs/{run_id}; POST P/workflow-runs/{run_id}/{pause,resume} | scope; explicit operator intent | pause stops new claims, active job finishes unless explicitly cancelled. Типизированный результат, не preemption |
| POST /jobs | {project_id,job_kind,spec_ref,profile_policy}, Idempotency-Key required | 202 {job_id,state,revision}; repeated exact body → same job_id; key reuse diff body → 409, не дублировать кодирование |
| GET /jobs/{id}; GET /jobs?project_id=… | optional If-None-Match: «revision» | 200 snapshot, 304 если неизменен. Poll 1s active, 3–10s background как настройки, без постоянной отправки кадров |
| POST /jobs/{id}/cancel; POST /jobs/{id}/retry | cancel: reason; retry: explicit retry of terminal failed/cancelled or eligible blocked, Idempotency-Key | cancel queued → cancelled; running → cancel_requested=true, не формальное завершение. retry — новая попытка по правилам 05; terminal success не перезаписывается |
| GET P/library; GET/HEAD /artifacts/{id}/media | verified artifacts only | MP4 range, display name через безопасный Content-Disposition; original sub-path скрыт |
| GET P/library/{id}/receipt | verified output metadata | spec refs, cache/effective backend, dimensions,fps,duration, audio, QC status, output sha256; local “exported”, не “posted” |
| POST /maintenance/preview; POST /maintenance/commit | категории owned temp/cache, ожидаемый план, одноразовое подтверждение | лимиты и dry-run со списком агрегированных объёмов; повторный refcount под блокировкой; никогда не трогать исходные внешние файлы |
| GET/PATCH /settings | только allowlist полей профиля/locale/quotas, If-Match для edit | нет произвольных команд, secrets, URLs для загрузки; настройки облака физически выключены без выбора+разрешения |

Job snapshot: `{id,project_id,run_id,state,stage,revision,attempt,cancel_requested,not_before_ms,progress:{done,total,unit},error:null,artifact_ids:[]}`, total=null допускается, неизвестный этап не притворяется 100%. job_kind задаёт строгий input Contract по операции, не пользовательский plugin/FFmpeg argv. Разные clips одного batch независимы, у каждого свой result. Точки входа pipeline используют тот же application service, что API, а не HTTP запрос к самому себе. Session bootstrap использует одноразовый токен, не равный publish credential.

Ошибка: `{"error":{"code":"DISK_LOW","stage":"prepare","retryable":true,"action":"free_space","detail_id":"…"}}`. 400 malformed, 401 session, 403 forbidden origin/scope, 404 unknown/not available, 409 duplicate conflict/busy, 412 revision mismatch, 413 limit, 415 unsupported, 422 invalid ranges/ref/project/permissions in plan, 429 limited, 507 disk, 503 unavailable. Корреляционный id не включает контент. Для семантической ошибки на **уже принятом** job HTTP статус GET остаётся 200, job.state=blocked/failed и typed error указывает действие. На обрыве во время POST status “unknown”; повтор с **тем же** idempotency key и тем же нормализованным request, никогда новый случайный key по HTTP таймауту. Не смешивать 409 idempotency conflict и 412 optimistic edit conflict.

**Двухстадийный asset import для восстановления.** Пишем приватный временный файл ограниченными блоками, обновляем sha256; если не хватает места, дождаться ручного выбора/отменить, никакой незаметной замены. End-of-stream и фактический размер сверены; create-or-reuse immutable blob, в одной транзакции создать asset и probe job, fsync по поддерживаемым платформой гарантиям. Если SQL не приняла запись после file write, orphan не виден; TTL-клининг под lock. Для multi-GB можно добавить resumable chunks в v1.1 после подтверждения chunk hash и expected total; P0 не обязан обещать возобновление во время upload, только безопасный повтор.
