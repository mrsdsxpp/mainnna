# Карта материалов

Модель должна читать реально доступные файлы, не только выдачу поиска. Для бинарных MP4 достаточно проверки, а не текстового чтения.

## 1. Обязательное чтение до реализации

- [Правила и приоритеты](AGENTS.md)
- [Активное задание](TASK.md)
- [Граница продукта и доказательств](docs/engineering/00_EXECUTIVE_SUMMARY.md)
- [Каноническая спецификация](docs/engineering/10_CONSOLIDATED_SPECIFICATION.md)
- [Порядок работ](docs/engineering/11_IMPLEMENTATION_PLAN.md)
- [Ворота приёмки](docs/engineering/12_MASTER_ACCEPTANCE_CRITERIA.md)
- [Дефолты и непроверенные вопросы](docs/engineering/13_UNRESOLVED_QUESTIONS.md)

## 2. Технические спецификации Phase 02

Открой каждый профильный раздел до изменения соответствующего модуля; для контракта, реализуемого несколькими модулями, согласуй форматы заранее.

### 01_ARCHITECTURE

- [API_CONTRACTS.md](docs/engineering/01_ARCHITECTURE/API_CONTRACTS.md)
- [ARCHITECTURE.md](docs/engineering/01_ARCHITECTURE/ARCHITECTURE.md)
- [ARCHITECTURE_DECISIONS.md](docs/engineering/01_ARCHITECTURE/ARCHITECTURE_DECISIONS.md)
- [DATABASE_SCHEMA.md](docs/engineering/01_ARCHITECTURE/DATABASE_SCHEMA.md)
- [DATA_FORMATS.md](docs/engineering/01_ARCHITECTURE/DATA_FORMATS.md)
- [REPOSITORY_STRUCTURE.md](docs/engineering/01_ARCHITECTURE/REPOSITORY_STRUCTURE.md)

### 02_INTELLIGENCE

- [AI_PROVIDER_CONTRACT.md](docs/engineering/02_INTELLIGENCE/AI_PROVIDER_CONTRACT.md)
- [ASR_INTEGRATION.md](docs/engineering/02_INTELLIGENCE/ASR_INTEGRATION.md)
- [AUTO_FRAMING.md](docs/engineering/02_INTELLIGENCE/AUTO_FRAMING.md)
- [CLIP_RANKING_ALGORITHM.md](docs/engineering/02_INTELLIGENCE/CLIP_RANKING_ALGORITHM.md)
- [INTELLIGENCE_SPEC.md](docs/engineering/02_INTELLIGENCE/INTELLIGENCE_SPEC.md)

### 03_VIDEO_PRODUCTION

- [AUDIO_ENGINE_SPEC.md](docs/engineering/03_VIDEO_PRODUCTION/AUDIO_ENGINE_SPEC.md)
- [CAPTIONS_SPEC.md](docs/engineering/03_VIDEO_PRODUCTION/CAPTIONS_SPEC.md)
- [COMPOSITION_SCHEMA.md](docs/engineering/03_VIDEO_PRODUCTION/COMPOSITION_SCHEMA.md)
- [EXPORT_PIPELINE.md](docs/engineering/03_VIDEO_PRODUCTION/EXPORT_PIPELINE.md)
- [HARDWARE_ACCELERATION.md](docs/engineering/03_VIDEO_PRODUCTION/HARDWARE_ACCELERATION.md)
- [VIDEO_ENGINE_SPEC.md](docs/engineering/03_VIDEO_PRODUCTION/VIDEO_ENGINE_SPEC.md)

### 04_MOTION_ENGINE

- [COLLISION_AUDIO.md](docs/engineering/04_MOTION_ENGINE/COLLISION_AUDIO.md)
- [DETERMINISTIC_EXPORT.md](docs/engineering/04_MOTION_ENGINE/DETERMINISTIC_EXPORT.md)
- [MOTION_EDITOR_SPEC.md](docs/engineering/04_MOTION_ENGINE/MOTION_EDITOR_SPEC.md)
- [MOTION_ENGINE_SPEC.md](docs/engineering/04_MOTION_ENGINE/MOTION_ENGINE_SPEC.md)
- [PHYSICS_ALGORITHMS.md](docs/engineering/04_MOTION_ENGINE/PHYSICS_ALGORITHMS.md)
- [SIMULATION_CATALOG.md](docs/engineering/04_MOTION_ENGINE/SIMULATION_CATALOG.md)

### 05_AUTOMATION

- [AUTOMATION_SPEC.md](docs/engineering/05_AUTOMATION/AUTOMATION_SPEC.md)
- [FAILURE_RECOVERY.md](docs/engineering/05_AUTOMATION/FAILURE_RECOVERY.md)
- [JOB_STATE_MACHINE.md](docs/engineering/05_AUTOMATION/JOB_STATE_MACHINE.md)
- [PUBLISHING_ADAPTERS.md](docs/engineering/05_AUTOMATION/PUBLISHING_ADAPTERS.md)
- [STREAM_ADAPTERS.md](docs/engineering/05_AUTOMATION/STREAM_ADAPTERS.md)
- [WORKFLOW_SCHEMA.md](docs/engineering/05_AUTOMATION/WORKFLOW_SCHEMA.md)

### 06_DESIGN

- [DESIGN_SYSTEM.md](docs/engineering/06_DESIGN/DESIGN_SYSTEM.md)
- [INTERACTION_RULES.md](docs/engineering/06_DESIGN/INTERACTION_RULES.md)
- [SCREEN_SPECIFICATIONS.md](docs/engineering/06_DESIGN/SCREEN_SPECIFICATIONS.md)
- [UI_UX_SPEC.md](docs/engineering/06_DESIGN/UI_UX_SPEC.md)
- [USER_FLOWS.md](docs/engineering/06_DESIGN/USER_FLOWS.md)

### 07_QA

- [ACCEPTANCE_MATRIX.md](docs/engineering/07_QA/ACCEPTANCE_MATRIX.md)
- [COMPATIBILITY_REPORT.md](docs/engineering/07_QA/COMPATIBILITY_REPORT.md)
- [EXPERIMENT_RESULTS.md](docs/engineering/07_QA/EXPERIMENT_RESULTS.md)
- [PERFORMANCE_TEST_PLAN.md](docs/engineering/07_QA/PERFORMANCE_TEST_PLAN.md)
- [QA_MASTER_PLAN.md](docs/engineering/07_QA/QA_MASTER_PLAN.md)
- [SECURITY_REVIEW.md](docs/engineering/07_QA/SECURITY_REVIEW.md)
- [TECHNICAL_RISK_REGISTER.md](docs/engineering/07_QA/TECHNICAL_RISK_REGISTER.md)

## 3. Реальные прототипы и схемы

Не копируй результаты тестов в новый TEST_REPORT без повторного запуска. Используй записи результатов как ориентир.

### architecture

- [0001_init.sql](docs/engineering/08_PROTOTYPES/architecture/0001_init.sql)
- [README.md](docs/engineering/08_PROTOTYPES/architecture/README.md)
- [check.py](docs/engineering/08_PROTOTYPES/architecture/check.py)
- [check_json_schemas.py](docs/engineering/08_PROTOTYPES/architecture/check_json_schemas.py)
- [results.json](docs/engineering/08_PROTOTYPES/architecture/results.json)
- [samples.json](docs/engineering/08_PROTOTYPES/architecture/samples.json)
- [spec-core.schema.json](docs/engineering/08_PROTOTYPES/architecture/spec-core.schema.json)

### design

- [README.md](docs/engineering/08_PROTOTYPES/design/README.md)
- [index.html](docs/engineering/08_PROTOTYPES/design/index.html)
- [verify.py](docs/engineering/08_PROTOTYPES/design/verify.py)
- [verify_model.cjs](docs/engineering/08_PROTOTYPES/design/verify_model.cjs)

### flow

- [README.md](docs/engineering/08_PROTOTYPES/flow/README.md)
- [flow_probe.py](docs/engineering/08_PROTOTYPES/flow/flow_probe.py)
- [results.txt](docs/engineering/08_PROTOTYPES/flow/results.txt)

### intelligence

- [LONG_RESULTS.json](docs/engineering/08_PROTOTYPES/intelligence/LONG_RESULTS.json)
- [RESULTS.json](docs/engineering/08_PROTOTYPES/intelligence/RESULTS.json)
- [rank.py](docs/engineering/08_PROTOTYPES/intelligence/rank.py)
- [verify.py](docs/engineering/08_PROTOTYPES/intelligence/verify.py)
- [verify_long.py](docs/engineering/08_PROTOTYPES/intelligence/verify_long.py)

### motion

- [README.md](docs/engineering/08_PROTOTYPES/motion/README.md)
- [demo_result.json](docs/engineering/08_PROTOTYPES/motion/demo_result.json)
- [motion_spike.py](docs/engineering/08_PROTOTYPES/motion/motion_spike.py)
- [samples/ring.mp4](docs/engineering/08_PROTOTYPES/motion/samples/ring.mp4)
- [samples/tower.mp4](docs/engineering/08_PROTOTYPES/motion/samples/tower.mp4)
- [test_result.json](docs/engineering/08_PROTOTYPES/motion/test_result.json)

### qa

- [README.md](docs/engineering/08_PROTOTYPES/qa/README.md)
- [negative_checks.py](docs/engineering/08_PROTOTYPES/qa/negative_checks.py)
- [pack.py](docs/engineering/08_PROTOTYPES/qa/pack.py)
- [verify_release.py](docs/engineering/08_PROTOTYPES/qa/verify_release.py)

### video

- [README.md](docs/engineering/08_PROTOTYPES/video/README.md)
- [audio_results.json](docs/engineering/08_PROTOTYPES/video/audio_results.json)
- [probe_audio.py](docs/engineering/08_PROTOTYPES/video/probe_audio.py)
- [probe_video.py](docs/engineering/08_PROTOTYPES/video/probe_video.py)
- [video_results.json](docs/engineering/08_PROTOTYPES/video/video_results.json)

## 4. Исходный прототип ClipDeck

Изучи README, renderer, highlights, loops, server и UI; сохрани работающие сценарии тестов. Исходники остаются reference — новая программа должна заменить временный state и ограничения старого продукта.

- [README.md](reference/clipdeck/README.md)
- [REPORT.md](reference/clipdeck/REPORT.md)
- [highlights.py](reference/clipdeck/highlights.py)
- [loops.py](reference/clipdeck/loops.py)
- [qa/QA_REPORT.md](reference/clipdeck/qa/QA_REPORT.md)
- [renderer.py](reference/clipdeck/renderer.py)
- [scripts/package.py](reference/clipdeck/scripts/package.py)
- [server.py](reference/clipdeck/server.py)
- [start.cmd](reference/clipdeck/start.cmd)
- [start.sh](reference/clipdeck/start.sh)
- [tests/test_e2e.py](reference/clipdeck/tests/test_e2e.py)
- [tests/test_highlights.py](reference/clipdeck/tests/test_highlights.py)
- [tests/test_ui_logic.cjs](reference/clipdeck/tests/test_ui_logic.cjs)
- [web/app.css](reference/clipdeck/web/app.css)
- [web/app.js](reference/clipdeck/web/app.js)
- [web/index.html](reference/clipdeck/web/index.html)

## 5. Дополнительные материалы Phase 02

История решений и доказательств. Прежний prompt относится к режиму передачи вложений и не заменяет TASK.md.

- [09_ADDITIONAL_RESEARCH/DEPENDENCY_CHECKS.md](docs/engineering/09_ADDITIONAL_RESEARCH/DEPENDENCY_CHECKS.md)
- [14_AGENT_CONTRIBUTIONS.md](docs/engineering/14_AGENT_CONTRIBUTIONS.md)
- [15_MASTER_PROMPT_CLAUDE.md](docs/engineering/15_MASTER_PROMPT_CLAUDE.md)
- [16_MANIFEST.md](docs/engineering/16_MANIFEST.md)

## 6. Архив Phase 01 — справочно

При необходимости альтернатив, ограничений, лицензий, первоисточников и перспектив. Старые приоритеты и master prompt не активны.

- [00_EXECUTIVE_SUMMARY.md](docs/research/00_EXECUTIVE_SUMMARY.md)
- [01_STREAM_CAPTURE.md](docs/research/01_STREAM_CAPTURE.md)
- [02_AI_INTELLIGENCE.md](docs/research/02_AI_INTELLIGENCE.md)
- [03_VIDEO_PRODUCTION.md](docs/research/03_VIDEO_PRODUCTION.md)
- [04_MOTION_ENGINE.md](docs/research/04_MOTION_ENGINE.md)
- [05_PUBLICATION_ANALYTICS.md](docs/research/05_PUBLICATION_ANALYTICS.md)
- [06_SOFTWARE_ARCHITECTURE.md](docs/research/06_SOFTWARE_ARCHITECTURE.md)
- [07_PRODUCT_RESEARCH.md](docs/research/07_PRODUCT_RESEARCH.md)
- [08_TECHNOLOGY_MATRIX.md](docs/research/08_TECHNOLOGY_MATRIX.md)
- [09_FALLBACK_SOLUTIONS.md](docs/research/09_FALLBACK_SOLUTIONS.md)
- [10_OPEN_SOURCE_CATALOG.md](docs/research/10_OPEN_SOURCE_CATALOG.md)
- [11_SECURITY_AND_RISKS.md](docs/research/11_SECURITY_AND_RISKS.md)
- [12_PERFORMANCE_AND_COSTS.md](docs/research/12_PERFORMANCE_AND_COSTS.md)
- [13_IMPLEMENTATION_ROADMAP.md](docs/research/13_IMPLEMENTATION_ROADMAP.md)
- [14_ACCEPTANCE_CRITERIA.md](docs/research/14_ACCEPTANCE_CRITERIA.md)
- [15_SOURCES.md](docs/research/15_SOURCES.md)
- [16_UNRESOLVED_QUESTIONS.md](docs/research/16_UNRESOLVED_QUESTIONS.md)
- [17_MASTER_RECOMMENDATIONS.md](docs/research/17_MASTER_RECOMMENDATIONS.md)

## 7. Поставка и происхождение

- [PROVENANCE.md](PROVENANCE.md) — входные архивы и границы доказательств.
- [SHARING.md](SHARING.md) — передача через GitHub.
- [MANIFEST.sha256](MANIFEST.sha256) — точный состав development kit.
