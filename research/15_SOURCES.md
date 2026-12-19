# 15 · Источники и журнал доказательств

**Проверка 18.12.2026.** Это навигатор по источникам из модульных глав, а не утверждение, что вся документация и каждое приложение проверены на ПК владельца. Точные ссылки на подразделы и контекст — в самих главах. Две ссылки на одну и ту же страницу с разными якорями в индексе сведены в одну запись. Прайс, поддержка платформ, SDK и версии лицензий могут измениться. Дата исследования не является датой публикации всех страниц.

## С каких источников начать

| Решение | Надёжная отправная точка | Что именно подтверждает |
|---|---|---|
| Принимать разрешённые записи; не путать событие и исходник | [Twitch API](https://dev.twitch.tv/docs/api/reference/), [OBS: контейнеры](https://obsproject.com/kb/audio-video-formats-guide) | Официальные поверхности и характеристики форматов, не лицензию на чужой материал |
| Время видеосегмента зависит от кадров | [FFmpeg: segment](https://ffmpeg.org/ffmpeg-formats.html#segment_002c-stream_005fsegment_002c-ssegment) | Поведение документировано; Linux-подтверждение с двумя GOP и командами в 01 |
| Прожиг и ресайз через один рендерер | [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html), [AMF: обсуждение RX 580 у разработчика](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/issues/408) | Возможности фильтров/ограничение backend; не совместимость данного Windows-драйвера |
| ASR не обязателен и не требует CUDA для CPU-ветки | [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2: процессоры](https://opennmt.net/CTranslate2/hardware_support.html), [карточка Whisper](https://github.com/openai/whisper/blob/main/model-card.md) | Поддерживаемые способы работы и заявленные пределы; фактическое качество RU и RTF ещё не измерены |
| Воспроизводимая физика и доступные эффекты | [Rapier determinism](https://rapier.rs/docs/user_guides/javascript/determinism/), [W3C: вспышки](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) | Условия детерминизма и критерии доступности, не доказательство универсальной бесшовности |
| Граница продукта — передача в соцсеть | [TikTok content sharing guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines), [журнал изменений YouTube API](https://developers.google.com/youtube/data/revision_history) | Требования и изменения политики. Ноябрьская поправка YouTube конфликтует со старой общей формулировкой: не полагаться на авто-private |
| SQLite и выпуск бинарников | [SQLite WAL](https://sqlite.org/wal.html), [схема транзакций](https://www.sqlite.org/lang_transaction.html), [FFmpeg legal](https://ffmpeg.org/legal.html) | Границы конкурентности, особенности версий и зависимость условий распространения от сборки |
| Ближайший конкурент и сценарии автора | [DelayClip](https://delayclip.io/), [OpusClip](https://www.opus.pro/pricing), [StreamLadder](https://www.streamladder.com/pricing), [Eklipse](https://eklipse.gg/auto-clipper/) | Собственными словами поставщиков, не наш сравнительный бенчмарк. Публичный DelayClip проверен напрямую в браузере без аккаунта |

## Не веб-источники и реплики экспериментов

* Бриф владельца «KINETRA — GLOBAL RESEARCH & DEVELOPMENT», §§1–39: требования и цели; не независимое подтверждение чужих продуктов. Публичную страницу DelayClip подтвердили отдельно; прошлое название пока известно только из брифа.
* Предыдущий пользовательский **ClipDeck.zip** (SHA-256 `6a1a1e6e0092f23f0edf27f80c61a5b3eccbd149f6755c0b7e7de17aacecaeba`) и его **REPORT.md**: действующий прототип, не реализация этого исследования. Они не включены в исследовательский архив; никто не должен реконструировать отсутствующие вложения из ссылок.
* Практические доказательства воспроизводятся по [01](01_STREAM_CAPTURE.md) — синтетические GOP/PTS; [02](02_AI_INTELLIGENCE.md) — ранжирование/тишина; [04](04_MOTION_ENGINE.md) — три петли ClipDeck; [05](05_PUBLICATION_ANALYTICS.md) — недопущение повтора на SQLite без сети; [06](06_SOFTWARE_ARCHITECTURE.md) — lease/backup и перепроверка базовой поставки; [12](12_PERFORMANCE_AND_COSTS.md) — шесть реальных рендеров. Не воспроизводились Windows, ASR на реальной речи, реальная публикация/монетизация/живой трафик.
* Свидетельство пользователя App Store подтверждает существование конкретного сообщения, а не частоту дефекта. Заявление сооснователя Framedrop значимее сохранившейся карточки старого расширения для вопроса о статусе компании. Советы лицензионной главы не заменяют проверки юридических обязательств конкретной поставки.

## Индекс по темам

364 различных базовых веб-адресов из глав 01–14 после нормализации якорей/конечного слеша/двух вариантов домена SQLite; 373 извлечённых различных полных URL до нормализации. Ссылки ниже даны один раз, с номерами всех глав, где они встречаются. Общий каталог — не 364 независимых вендоров: встречаются связанные страницы одной организации, исходные API-спецификации, карточки моделей, официальные репозитории и их релизы. Динамические API/прайсы, примеры и заявления продавцов читать с уровнем доказательности соответствующей главы.

### 01 · Захват и источники

- S001 · [OBS: запись](https://obsproject.com/kb/standard-recording-output-guide) · гл. 01.
- S002 · [контейнеры](https://obsproject.com/kb/audio-video-formats-guide) · гл. 01.
- S003 · [MediaMTX: возможности и протоколы](https://github.com/bluenviron/mediamtx) · гл. 01.
- S004 · [запись](https://mediamtx.org/docs/features/record) · гл. 01.
- S005 · [События](https://dev.twitch.tv/docs/eventsub/reference/stream) · гл. 01.
- S006 · [Streams](https://dev.twitch.tv/docs/api/reference/streams) · гл. 01.
- S007 · [Videos](https://dev.twitch.tv/docs/api/reference/videos) · гл. 01.
- S008 · [channel.chat.message и scopes](https://dev.twitch.tv/docs/eventsub/reference/chat) · гл. 01.
- S009 · [Параметры и ограничения](https://dev.twitch.tv/docs/api/reference/clips) · гл. 01.
- S010 · [Broadcasts](https://developers.google.com/youtube/data/reference/rest/v3/liveBroadcasts/list) · гл. 01.
- S011 · [Videos](https://developers.google.com/youtube/data/reference/rest/v3/videos) · гл. 01, 05.
- S012 · [чат](https://developers.google.com/youtube/data/reference/rest/v3/liveChatMessages/streamList) · гл. 01.
- S013 · [Правила](https://developers.google.com/youtube/terms/developer-policies) · гл. 01, 05, 11.
- S014 · [выгрузка владельцем](https://support.google.com/youtube/answer/56100) · гл. 01.
- S015 · [подача сигнала](https://developers.google.com/youtube/data/live/guides/implementation/broadcasts-and-streams) · гл. 01.
- S016 · [События](https://github.com/KickEngineering/KickDevDocs/blob/main/events/event-types.md) · гл. 01.
- S017 · [проверка webhook](https://github.com/KickEngineering/KickDevDocs/blob/main/events/webhook-security.md) · гл. 01.
- S018 · [список эфиров](https://github.com/KickEngineering/KickDevDocs/blob/main/apis/livestreams.md) · гл. 01.
- S019 · [портал DevAPI](https://dev.live.vkvideo.ru/docs/index) · гл. 01.
- S020 · [RFC 8216](https://www.rfc-editor.org/rfc/rfc8216) · гл. 01.
- S021 · [DASH-IF timing model](https://dashif.org/Guidelines-TimingModel/) · гл. 01.
- S022 · [FFmpeg segment](https://ffmpeg.org/ffmpeg-formats.html) · гл. 01, 03, 04.
- S023 · [События](https://dev.twitch.tv/docs/eventsub/) · гл. 01.
- S024 · [потеря WS](https://dev.twitch.tv/docs/eventsub/handling-websocket-events/) · гл. 01.
- S025 · [FFmpeg](https://ffmpeg.org/download.html) · гл. 01, 10.
- S026 · [репозиторий](https://github.com/FFmpeg/FFmpeg) · гл. 01, 10.
- S027 · [LGPL по умолчанию, опции GPL/nonfree меняют условия](https://www.ffmpeg.org/legal.html) · гл. 01.
- S028 · [OBS Studio](https://github.com/obsproject/obs-studio) · гл. 01, 08, 10.
- S029 · [релизы](https://github.com/obsproject/obs-studio/releases) · гл. 01.
- S030 · [репометаданные](https://api.github.com/repos/obsproject/obs-studio) · гл. 01.
- S031 · [релиз v1.22.1](https://github.com/bluenviron/mediamtx/releases/tag/v1.22.1) · гл. 01.
- S032 · [метаданные](https://api.github.com/repos/bluenviron/mediamtx) · гл. 01.
- S033 · [Streamlink](https://github.com/streamlink/streamlink) · гл. 01, 08, 10.
- S034 · [8.6.3](https://github.com/streamlink/streamlink/releases/tag/8.6.3) · гл. 01, 10.
- S035 · [справочник CLI/плагинов](https://streamlink.github.io/) · гл. 01, 10.
- S036 · [yt-dlp](https://github.com/yt-dlp/yt-dlp) · гл. 01, 10.
- S037 · [выпуск 2026.12.12](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12) · гл. 01, 10.
- S038 · [Метаданные](https://api.github.com/repos/yt-dlp/yt-dlp) · гл. 01.

### 02 · Интеллект и модели

- S039 · [MediaPipe Audio Classifier/YAMNet](https://ai.google.dev/edge/mediapipe/solutions/audio/audio_classifier) · гл. 02.
- S040 · [PySceneDetect ContentDetector и AdaptiveDetector](https://www.scenedetect.com/docs/latest/api/detectors.html) · гл. 02.
- S041 · [multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · гл. 02.
- S042 · [QVHighlights](https://arxiv.org/abs/2107.09609) · гл. 02.
- S043 · [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · гл. 02, 08, 10.
- S044 · [CTranslate2](https://opennmt.net/CTranslate2/hardware_support.html) · гл. 02.
- S045 · [Файлы base](https://huggingface.co/Systran/faster-whisper-base/tree/main) · гл. 02.
- S046 · [small](https://huggingface.co/Systran/faster-whisper-small/tree/main) · гл. 02.
- S047 · [whisper.cpp](https://github.com/ggml-org/whisper.cpp) · гл. 02, 08, 10.
- S048 · [Vosk](https://alphacephei.com/vosk/models) · гл. 02.
- S049 · [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) · гл. 02.
- S050 · [Silero VAD](https://github.com/snakers4/silero-vad) · гл. 02.
- S051 · [Silero Models](https://github.com/snakers4/silero-models) · гл. 02.
- S052 · [WhisperX](https://github.com/m-bain/whisperX) · гл. 02.
- S053 · [pyannote Community-1](https://huggingface.co/pyannote/speaker-diarization-community-1) · гл. 02, 10.
- S054 · [Официальная карта Whisper](https://github.com/openai/whisper/blob/main/model-card.md) · гл. 02.
- S055 · [док.](https://opennmt.net/CTranslate2/quantization.html) · гл. 02, 10.
- S056 · [ONNX Runtime](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html) · гл. 02, 03.
- S057 · [OpenCV YuNet, пример API](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html) · гл. 02.
- S058 · [веса и их MIT](https://huggingface.co/opencv/face_detection_yunet) · гл. 02.
- S059 · [MediaPipe Face Detector](https://ai.google.dev/edge/mediapipe/solutions/vision/face_detector/python) · гл. 02.
- S060 · [TalkNet-ASD](https://github.com/TaoRuijie/TalkNet-ASD) · гл. 02.
- S061 · [Ultralytics](https://www.ultralytics.com/license) · гл. 02.
- S062 · [FFmpeg](https://ffmpeg.org/ffmpeg-filters.html) · гл. 02, 03, 04.
- S063 · [llama.cpp](https://github.com/ggml-org/llama.cpp) · гл. 02.
- S064 · [Ollama локальный JSON Schema](https://docs.ollama.com/capabilities/structured-outputs) · гл. 02.
- S065 · [LM Studio локальный совместимый endpoint](https://lmstudio.ai/docs/developer/openai-compat) · гл. 02.
- S066 · [Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) · гл. 02.
- S067 · [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · гл. 02.
- S068 · [Anthropic Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · гл. 02.
- S069 · [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output) · гл. 02.
- S070 · [облачная транскрипция](https://developers.openai.com/api/docs/guides/speech-to-text) · гл. 02.
- S071 · [Presidio](https://presidio.dataprivacystack.org/) · гл. 02.
- S072 · [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) · гл. 02.
- S073 · [Google ShieldGemma 2 4B](https://huggingface.co/google/shieldgemma-2-4b-it) · гл. 02.
- S074 · [официальная text/image moderation](https://developers.openai.com/api/docs/guides/moderation) · гл. 02.
- S075 · [faster-whisper](https://github.com/SYSTRAN/faster-whisper/releases/latest) · гл. 02.
- S076 · [GitHub API](https://api.github.com/repos/SYSTRAN/faster-whisper) · гл. 02.
- S077 · [whisper.cpp](https://github.com/ggml-org/whisper.cpp/releases/latest) · гл. 02.
- S078 · [API](https://api.github.com/repos/ggml-org/whisper.cpp) · гл. 02.
- S079 · [WhisperX](https://github.com/m-bain/whisperX/releases/latest) · гл. 02.
- S080 · [API](https://api.github.com/repos/m-bain/whisperX) · гл. 02.
- S081 · [Vosk API](https://github.com/alphacep/vosk-api/releases/latest) · гл. 02.
- S082 · [API](https://api.github.com/repos/alphacep/vosk-api) · гл. 02.
- S083 · [Silero VAD](https://github.com/snakers4/silero-vad/releases/latest) · гл. 02.
- S084 · [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/releases/latest) · гл. 02.
- S085 · [API](https://api.github.com/repos/k2-fsa/sherpa-onnx) · гл. 02.
- S086 · [PySceneDetect](https://github.com/Breakthrough/PySceneDetect/releases/latest) · гл. 02.
- S087 · [релизах](https://github.com/TaoRuijie/TalkNet-ASD/releases) · гл. 02.
- S088 · [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/latest) · гл. 02.
- S089 · [API](https://api.github.com/repos/ggml-org/llama.cpp) · гл. 02.
- S090 · [OpenCV](https://github.com/opencv/opencv/releases/latest) · гл. 02.
- S091 · [API](https://api.github.com/repos/opencv/opencv) · гл. 02.

### 03 · Видеопроизводство

- S092 · [seek, streamcopy, progress](https://ffmpeg.org/ffmpeg.html) · гл. 03.
- S093 · [FFprobe](https://ffmpeg.org/ffprobe.html) · гл. 03, 09, 14.
- S094 · [libass](https://github.com/libass/libass) · гл. 03.
- S095 · [формат WebVTT](https://www.w3.org/TR/webvtt1/) · гл. 03.
- S096 · [официальный набор safe-zone для TikTok In-Feed Ads](https://ads.tiktok.com/help/article/tiktok-auction-in-feed-ads) · гл. 03.
- S097 · [EBU](https://tech.ebu.ch/publications/r128) · гл. 03.
- S098 · [RNNoise](https://github.com/xiph/rnnoise) · гл. 03.
- S099 · [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) · гл. 03.
- S100 · [librosa](https://github.com/librosa/librosa) · гл. 03.
- S101 · [Web Audio](https://www.w3.org/TR/webaudio/) · гл. 03.
- S102 · [официальная карточка именно RX 580](https://www.amd.com/en/support/downloads/drivers.html/graphics/radeon-600-500-400/radeon-rx-500-series/radeon-rx-580.html) · гл. 03.
- S103 · [AMD описывает интеграцию FFmpeg и AMF](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/FFmpeg-and-AMF-HW-Acceleration) · гл. 03.
- S104 · [FFmpeg D3D11VA](https://ffmpeg.org/doxygen/trunk/hwcontext__d3d11va_8h.html) · гл. 03.
- S105 · [ответу разработчика AMD об этой карте](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/issues/408) · гл. 03.
- S106 · [Microsoft: DirectML поверх DX12](https://learn.microsoft.com/en-us/windows/ai/directml/dml) · гл. 03.
- S107 · [официальной Windows HIP SDK матрице](https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html) · гл. 03.
- S108 · [VA-API](https://github.com/intel/libva) · гл. 03.
- S109 · [PyAV](https://pyav.org/) · гл. 03.
- S110 · [MoviePy](https://zulko.github.io/moviepy/) · гл. 03.
- S111 · [MLT](https://mltframework.org/) · гл. 03.
- S112 · [GStreamer Editing Services](https://gstreamer.freedesktop.org/documentation/gst-editing-services/) · гл. 03.
- S113 · [WebCodecs](https://www.w3.org/TR/webcodecs/) · гл. 03, 04.
- S114 · [Remotion](https://www.remotion.dev/docs/license) · гл. 03.
- S115 · [FFmpeg legal](https://ffmpeg.org/legal.html) · гл. 03, 04, 06, 08, 10, 11, 14.

### 04 · Движение и физика

- S116 · [Matter.js](https://brm.io/matter-js/docs/classes/Engine.html) · гл. 04, 10.
- S117 · [Rapier2D JavaScript/WASM](https://rapier.rs/docs/user_guides/javascript/determinism/) · гл. 04, 10.
- S118 · [нелинейный CCD](https://rapier.rs/docs/user_guides/javascript/rigid_body_ccd/) · гл. 04, 10.
- S119 · [Box2D](https://box2d.org/documentation/md_simulation.html) · гл. 04, 10.
- S120 · [Planck.js](https://github.com/piqnt/planck.js) · гл. 04, 10.
- S121 · [Pymunk](https://www.pymunk.org/en/latest/overview.html) · гл. 04.
- S122 · [Bullet](https://github.com/bulletphysics/bullet3) · гл. 04.
- S123 · [cannon-es](https://github.com/pmndrs/cannon-es) · гл. 04.
- S124 · [Jolt](https://github.com/jrouwe/JoltPhysics) · гл. 04.
- S125 · [Canvas2D](https://html.spec.whatwg.org/multipage/canvas.html) · гл. 04.
- S126 · [WebGL2](https://registry.khronos.org/webgl/specs/latest/2.0/) · гл. 04.
- S127 · [PixiJS v8](https://pixijs.com/8.x/guides/components/renderers) · гл. 04, 10.
- S128 · [WebGPU](https://www.w3.org/TR/webgpu/) · гл. 04.
- S129 · [Three.js](https://github.com/mrdoob/three.js) · гл. 04, 10.
- S130 · [Babylon.js](https://github.com/BabylonJS/Babylon.js) · гл. 04, 10.
- S131 · [Skia](https://skia.org/docs/) · гл. 04.
- S132 · [WCAG 2.3.1, Three Flashes or Below Threshold](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) · гл. 04.
- S133 · [pipe](https://ffmpeg.org/ffmpeg-protocols.html) · гл. 04, 11.
- S134 · [Chrome Headless](https://developer.chrome.com/docs/chromium/headless) · гл. 04.
- S135 · [Playwright screenshots](https://playwright.dev/docs/screenshots) · гл. 04.
- S136 · [Box2D collision](https://box2d.org/documentation/md_collision.html) · гл. 04.
- S137 · [Rapier serialization](https://rapier.rs/docs/user_guides/javascript/serialization/) · гл. 04.
- S138 · [Matter.js Runner](https://brm.io/matter-js/docs/classes/Runner.html) · гл. 04.

### 05 · Публикации и метрики

- S139 · [Журнал Google](https://developers.google.com/youtube/data/revision_history) · гл. 05.
- S140 · [гайд по аудиту](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits) · гл. 05.
- S141 · [правила TikTok](https://developers.tiktok.com/docs/en/content-sharing-guidelines) · гл. 05.
- S142 · [Обзор](https://developers.tiktok.com/docs/en/content-posting-api-overview) · гл. 05.
- S143 · [медиа](https://developers.tiktok.com/docs/en/content-posting-api-media-requirements) · гл. 05.
- S144 · [статус](https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status) · гл. 05.
- S145 · [Метод](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert) · гл. 05.
- S146 · [квота](https://developers.google.com/youtube/data/determine_quota_cost) · гл. 05.
- S147 · [Shorts](https://support.google.com/youtube/answer/15424877) · гл. 05.
- S148 · [Спецификация](https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media) · гл. 05.
- S149 · [процесс и права](https://developers.facebook.com/documentation/instagram-platform/content-publishing) · гл. 05.
- S150 · [Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/) · гл. 05.
- S151 · [Актуальная спецификация Meta](https://developers.facebook.com/documentation/video-api/guides/reels-publishing) · гл. 05.
- S152 · [Video Insights](https://developers.facebook.com/docs/graph-api/reference/video/video_insights) · гл. 05.
- S153 · [Схема VK](https://github.com/VKCOM/vk-api-schema/blob/master/video/methods.json) · гл. 05.
- S154 · [вопрос о публичном API](https://github.com/VKCOM/vk-api-schema/issues/243) · гл. 05.
- S155 · [Bot API](https://core.telegram.org/bots/api#sendvideo) · гл. 05.
- S156 · [сравнение серверов](https://core.telegram.org/bots/features) · гл. 05.
- S157 · [статистика](https://core.telegram.org/api/stats) · гл. 05.
- S158 · [Документация проекта](https://docs.joinpeertube.org/api-rest-reference/api/video.html) · гл. 05.
- S159 · [руководство](https://docs.joinpeertube.org/use/create-upload-video) · гл. 05.
- S160 · [Пошаговое описание](https://developers.tiktok.com/docs/en/content-posting-api-get-started-upload-content) · гл. 05.
- S161 · [Direct](https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post) · гл. 05.
- S162 · [передача](https://developers.tiktok.com/docs/en/content-posting-api-media-transfer-guide) · гл. 05, 11.
- S163 · [TikTok token lifecycle](https://developers.tiktok.com/docs/en/login-kit-manage-user-access-tokens) · гл. 05.
- S164 · [Google Desktop flow](https://developers.google.com/identity/protocols/oauth2/native-app) · гл. 05.
- S165 · [Meta Access Tokens](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens) · гл. 05.
- S166 · [API](https://buffer.com/api) · гл. 05.
- S167 · [поддержка каналов](https://support.buffer.com/articles/using-buffers-api-GtIYIQilz5) · гл. 05.
- S168 · [цены](https://buffer.com/pricing) · гл. 05.
- S169 · [Продукт](https://www.blotato.com/) · гл. 05.
- S170 · [прайс](https://www.blotato.com/pricing) · гл. 05, 07.
- S171 · [Тарифы и единица расчёта](https://www.ayrshare.com/pricing/) · гл. 05.
- S172 · [Руководство самого сервиса](https://help.metricool.com/basic-guide-for-api-integration-r97af) · гл. 05.
- S173 · [Лицензия](https://github.com/n8n-io/n8n/blob/master/LICENSE.md) · гл. 05.
- S174 · [Video Query](https://developers.tiktok.com/docs/en/tiktok-api-v2-video-query) · гл. 05.
- S175 · [Metrics](https://developers.google.com/youtube/analytics/metrics) · гл. 05.
- S176 · [Reports.query](https://developers.google.com/youtube/analytics/reference/reports/query) · гл. 05.
- S177 · [IG Insights](https://developers.facebook.com/documentation/instagram-platform/insights) · гл. 05.
- S178 · [справке YouTube](https://support.google.com/youtube/answer/16391400?hl=en) · гл. 05.
- S179 · [Правила YPP](https://support.google.com/youtube/answer/1311392?hl=en) · гл. 05.
- S180 · [правила оригинальности Meta](https://about.fb.com/news/2026/03/rewarding-original-creators-on-facebook/) · гл. 05.
- S181 · [критерии программы TikTok](https://newsroom.tiktok.com/introducing-the-new-creator-rewards-program?lang=en) · гл. 05.

### 06 · Архитектура

- S182 · [WAL](https://sqlite.org/wal.html) · гл. 06, 08, 09, 10.
- S183 · [SQLite Backup](https://www.sqlite.org/backup.html) · гл. 06, 09, 11, 14.
- S184 · [SQLite transactions](https://www.sqlite.org/lang_transaction.html) · гл. 06, 08.
- S185 · [TikTok Direct Post](https://developers.tiktok.com/docs/en/content-posting-api-get-started) · гл. 06, 08, 09, 14.
- S186 · [http.server: не production-сервер](https://docs.python.org/3/library/http.server.html) · гл. 06, 08.
- S187 · [MDN CSRF](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/CSRF) · гл. 06.
- S188 · [CPython на Windows](https://docs.python.org/3/using/windows.html) · гл. 06.
- S189 · [PyInstaller](https://pyinstaller.org/en/stable/operating-mode.html) · гл. 06, 08.
- S190 · [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html) · гл. 06.

### 07 · Продукт и интерфейс

- S191 · [официальный публичный лендинг](https://delayclip.io/) · гл. 07.
- S192 · [прайс](https://delayclip.io/pricing) · гл. 07.
- S193 · [Eklipse Auto Clipper](https://eklipse.gg/auto-clipper/) · гл. 07.
- S194 · [прайс](https://eklipse.gg/help/how-much-does-eklipse-premium-cost/) · гл. 07.
- S195 · [свежая справка](https://eklipse.gg/help/what-are-the-main-differences-between-the-free-and-premium-plans/) · гл. 07.
- S196 · [июльская статья команды](https://blog.eklipse.gg/eklipse-news-and-guide/is-eklipse-free-pricing-and-features-explained.html) · гл. 07.
- S197 · [StreamLadder](https://www.streamladder.com/pricing) · гл. 07.
- S198 · [OpusClip](https://www.opus.pro/pricing) · гл. 07.
- S199 · [Medal](https://medal.tv/features) · гл. 07.
- S200 · [Premium](https://medal.tv/premium) · гл. 07.
- S201 · [Framedrop: объявление сооснователя](https://www.linkedin.com/posts/mariotarouca_after-a-lot-of-thought-i-want-to-share-something-activity-7416830163591663616-D_w4) · гл. 07.
- S202 · [историческая карточка расширения](https://chromewebstore.google.com/detail/framedropai-convert-video/jligmpebbaedmkplfnfdnkhhjkjaccog) · гл. 07.
- S203 · [Vizard](https://vizard.ai/pricing) · гл. 07.
- S204 · [Klap](https://klap.app/pricing) · гл. 07.
- S205 · [CapCut Desktop](https://www.capcut.com/tools/desktop-ai-power) · гл. 07.
- S206 · [демонстрация workflow](https://www.capcut.com/resource/create-shorter-videos) · гл. 07.
- S207 · [Descript](https://www.descript.com/pricing) · гл. 07.
- S208 · [VEED Clips](https://support.veed.io/en/articles/11652474-how-to-use-our-clips-feature) · гл. 07.
- S209 · [страница функции](https://www.veed.io/tools/auto-video-editor/automatic-clip-maker) · гл. 07.
- S210 · [Submagic](https://www.submagic.co/pricing) · гл. 07.
- S211 · [расшифровка кредитов](https://help.blotato.com/settings/billing-and-credits) · гл. 07.
- S212 · [странице отзывов Eklipse в App Store](https://apps.apple.com/us/app/eklipse-gg/id1638105930?see-all=reviews) · гл. 07.
- S213 · [WCAG 2.2](https://www.w3.org/TR/WCAG22/) · гл. 07.
- S214 · [таблицы Carbon](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines) · гл. 07.
- S215 · [логика монтажа DaVinci Resolve](https://www.blackmagicdesign.com/products/davinciresolve/edit) · гл. 07.

### 08 · Матрица технологий

- S216 · [FastAPI](https://github.com/fastapi/fastapi) · гл. 08.
- S217 · [Background tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) · гл. 08.
- S218 · [React](https://github.com/react/react) · гл. 08, 10.
- S219 · [TypeScript](https://github.com/microsoft/TypeScript) · гл. 08.
- S220 · [Vite](https://github.com/vitejs/vite) · гл. 08.
- S221 · [PostgreSQL](https://www.postgresql.org/about/licence/) · гл. 08.
- S222 · [права](https://www.sqlite.org/copyright.html) · гл. 08, 10.
- S223 · [PyInstaller exception](https://pyinstaller.org/en/stable/license.html) · гл. 08, 14.
- S224 · [Tauri](https://v2.tauri.app/reference/webview-versions/) · гл. 08.
- S225 · [Electron](https://github.com/electron/electron) · гл. 08.
- S226 · [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) · гл. 08.
- S227 · [APScheduler](https://apscheduler.readthedocs.io/en/3.x/userguide.html) · гл. 08.
- S228 · [RQ](https://python-rq.org/) · гл. 08.
- S229 · [Dramatiq](https://dramatiq.io/guide.html) · гл. 08.
- S230 · [COPYING](https://github.com/Bogdanp/dramatiq) · гл. 08.
- S231 · [Celery](https://docs.celeryq.dev/en/stable/getting-started/introduction.html) · гл. 08.
- S232 · [Redis](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/) · гл. 08.
- S233 · [лицензия Redis зависит от версии](https://redis.io/legal/licenses/) · гл. 08.
- S234 · [Valkey](https://github.com/valkey-io/valkey) · гл. 08.
- S235 · [RabbitMQ](https://www.rabbitmq.com/docs/reliability) · гл. 08, 09.
- S236 · [Лицензии компонентов](https://github.com/rabbitmq/rabbitmq-server) · гл. 08.
- S237 · [Temporal](https://docs.temporal.io/workflows) · гл. 08.
- S238 · [сервера](https://github.com/temporalio/temporal) · гл. 08.
- S239 · [Prefect](https://docs.prefect.io/) · гл. 08.
- S240 · [у проекта](https://github.com/PrefectHQ/prefect) · гл. 08.
- S241 · [Box2D](https://github.com/erincatto/box2d) · гл. 08, 10.

### 10 · Репозитории и лицензии

- S242 · [Форматы/CLI](https://ffmpeg.org/documentation.html) · гл. 10.
- S243 · [FATE](https://ffmpeg.org/fate.html) · гл. 10.
- S244 · [KB](https://obsproject.com/kb/) · гл. 10.
- S245 · [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) · гл. 10.
- S246 · [Руководство и API](https://www.scenedetect.com/) · гл. 10.
- S247 · [CTranslate2](https://github.com/OpenNMT/CTranslate2) · гл. 10.
- S248 · [квантизация](https://opennmt.net/CTranslate2/) · гл. 10.
- S249 · [ONNX Runtime](https://github.com/microsoft/onnxruntime) · гл. 10.
- S250 · [Execution providers](https://onnxruntime.ai/docs/execution-providers/) · гл. 10.
- S251 · [SQLite](https://sqlite.org/) · гл. 10.
- S252 · [Тестирование](https://www.sqlite.org/testing.html) · гл. 10.
- S253 · [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO) · гл. 10.
- S254 · [Tauri](https://github.com/tauri-apps/tauri) · гл. 10.
- S255 · [Windows installer](https://v2.tauri.app/distribute/windows-installer/) · гл. 10.
- S256 · [releases по пакетам](https://v2.tauri.app/release/) · гл. 10.
- S257 · [Официальные гайды](https://react.dev/) · гл. 10.
- S258 · [Rapier2D](https://github.com/dimforge/rapier) · гл. 10.
- S259 · [переноса](https://github.com/dimforge/rapier.js) · гл. 10.
- S260 · [Matter.js](https://github.com/liabru/matter-js) · гл. 10.
- S261 · [FAISS](https://github.com/facebookresearch/faiss) · гл. 10.
- S262 · [Playwright](https://github.com/microsoft/playwright) · гл. 10.
- S263 · [Документация](https://playwright.dev/docs/intro) · гл. 10.
- S264 · [pytest](https://github.com/pytest-dev/pytest) · гл. 10.
- S265 · [Гайды](https://docs.pytest.org/) · гл. 10.
- S266 · [Alembic](https://github.com/sqlalchemy/alembic) · гл. 10.
- S267 · [Официальное руководство](https://alembic.sqlalchemy.org/) · гл. 10.
- S268 · [pip-audit](https://github.com/pypa/pip-audit) · гл. 10.
- S269 · [2026-12-17](https://github.com/FFmpeg/FFmpeg/commit/db69d6d3cb) · гл. 10.
- S270 · [LGPL/GPL по опциям](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md) · гл. 10.
- S271 · [33.0.3](https://github.com/obsproject/obs-studio/releases/tag/33.0.3) · гл. 10.
- S272 · [2026-12-17](https://github.com/obsproject/obs-studio/commit/aa9231ad9a) · гл. 10.
- S273 · [GPL-2.0-or-later](https://github.com/obsproject/obs-studio/blob/master/COPYING) · гл. 10.
- S274 · [2026-12-17](https://github.com/streamlink/streamlink/commit/d611f0475f) · гл. 10.
- S275 · [BSD-2-Clause](https://github.com/streamlink/streamlink/blob/master/LICENSE) · гл. 10.
- S276 · [2026-12-17](https://github.com/yt-dlp/yt-dlp/commit/8b7660b9b3) · гл. 10.
- S277 · [Unlicense, не вся сборка](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE) · гл. 10.
- S278 · [v0.7.4](https://github.com/Breakthrough/PySceneDetect/releases/tag/v0.7.4) · гл. 10.
- S279 · [2026-12-05](https://github.com/Breakthrough/PySceneDetect/commit/274d2aa7ea) · гл. 10.
- S280 · [BSD-3-Clause](https://github.com/Breakthrough/PySceneDetect/blob/main/LICENSE) · гл. 10.
- S281 · [v1.2.1](https://github.com/SYSTRAN/faster-whisper/releases/tag/v1.2.1) · гл. 10.
- S282 · [2026-12-17](https://github.com/SYSTRAN/faster-whisper/commit/995f3adf91) · гл. 10.
- S283 · [MIT](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE) · гл. 10.
- S284 · [v4.9.4](https://github.com/OpenNMT/CTranslate2/releases/tag/v4.9.4) · гл. 10.
- S285 · [2026-12-17](https://github.com/OpenNMT/CTranslate2/commit/288fa1043f) · гл. 10.
- S286 · [MIT](https://github.com/OpenNMT/CTranslate2/blob/master/LICENSE) · гл. 10.
- S287 · [v1.9.6](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.9.6) · гл. 10.
- S288 · [2026-12-11](https://github.com/ggml-org/whisper.cpp/commit/c331e9ca30) · гл. 10.
- S289 · [MIT](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE) · гл. 10.
- S290 · [v1.32.0](https://github.com/microsoft/onnxruntime/releases/tag/v1.32.0) · гл. 10.
- S291 · [2026-12-17](https://github.com/microsoft/onnxruntime/commit/1d38ea41cf) · гл. 10.
- S292 · [MIT](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) · гл. 10.
- S293 · [tauri crate 2.13.1](https://crates.io/crates/tauri/2.13.1) · гл. 10.
- S294 · [JS API 2.13.0](https://www.npmjs.com/package/@tauri-apps/api/v/2.13.0) · гл. 10.
- S295 · [2026-12-17](https://github.com/tauri-apps/tauri/commit/33b8fbe698) · гл. 10.
- S296 · [MIT](https://github.com/tauri-apps/tauri/blob/dev/LICENSE-MIT) · гл. 10.
- S297 · [Apache-2.0](https://github.com/tauri-apps/tauri/blob/dev/LICENSE-APACHE-2.0) · гл. 10.
- S298 · [v19.3.1](https://github.com/react/react/releases/tag/v19.3.1) · гл. 10.
- S299 · [MIT](https://github.com/react/react/blob/main/LICENSE) · гл. 10.
- S300 · [npm rapier2d-compat 0.21.0](https://www.npmjs.com/package/@dimforge/rapier2d-compat/v/0.21.0) · гл. 10.
- S301 · [2026-10-10](https://crates.io/crates/rapier2d/0.36.1) · гл. 10.
- S302 · [Apache-2.0](https://github.com/dimforge/rapier/blob/master/LICENSE) · гл. 10.
- S303 · [npm 0.20.0](https://www.npmjs.com/package/matter-js/v/0.20.0) · гл. 10.
- S304 · [2026-09-30](https://github.com/liabru/matter-js/commit/b8ee71cd7f) · гл. 10.
- S305 · [MIT](https://github.com/liabru/matter-js/blob/master/LICENSE) · гл. 10.
- S306 · [v3.2.0](https://github.com/erincatto/box2d/releases/tag/v3.2.0) · гл. 10.
- S307 · [2026-12-08](https://github.com/erincatto/box2d/commit/1b7aa84014) · гл. 10.
- S308 · [MIT](https://github.com/erincatto/box2d/blob/main/LICENSE) · гл. 10.
- S309 · [v1.16.1](https://github.com/facebookresearch/faiss/releases/tag/v1.16.1) · гл. 10.
- S310 · [2026-12-17](https://github.com/facebookresearch/faiss/commit/d0d21a3937) · гл. 10.
- S311 · [MIT](https://github.com/facebookresearch/faiss/blob/main/LICENSE) · гл. 10.
- S312 · [v1.66.0](https://github.com/microsoft/playwright/releases/tag/v1.66.0) · гл. 10.
- S313 · [2026-12-17](https://github.com/microsoft/playwright/commit/44965dee97) · гл. 10.
- S314 · [Apache-2.0](https://github.com/microsoft/playwright/blob/main/LICENSE) · гл. 10.
- S315 · [9.2.0](https://github.com/pytest-dev/pytest/releases/tag/9.2.0) · гл. 10.
- S316 · [2026-12-17](https://github.com/pytest-dev/pytest/commit/15a837dff1) · гл. 10.
- S317 · [MIT](https://github.com/pytest-dev/pytest/blob/main/LICENSE) · гл. 10.
- S318 · [rel_1_20_1](https://github.com/sqlalchemy/alembic/releases/tag/rel_1_20_1) · гл. 10.
- S319 · [2026-12-15](https://github.com/sqlalchemy/alembic/commit/a117ad8df6) · гл. 10.
- S320 · [MIT](https://github.com/sqlalchemy/alembic/blob/main/LICENSE) · гл. 10.
- S321 · [v2.10.1](https://github.com/pypa/pip-audit/releases/tag/v2.10.1) · гл. 10.
- S322 · [2026-11-19](https://github.com/pypa/pip-audit/commit/c225f52695) · гл. 10.
- S323 · [Apache-2.0](https://github.com/pypa/pip-audit/blob/main/LICENSE) · гл. 10.
- S324 · [3.55.0](https://www.sqlite.org/changes.html) · гл. 10.
- S325 · [официальный журнал Fossil](https://www.sqlite.org/src/timeline) · гл. 10.
- S326 · [PyPI 0.18.1](https://pypi.org/project/opentimelineio/0.18.1/) · гл. 10.
- S327 · [Релизы](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/releases) · гл. 10.
- S328 · [Apache-2.0](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/LICENSE.txt) · гл. 10.
- S329 · [FFmpeg security](https://ffmpeg.org/security.html) · гл. 10, 11.
- S330 · [GitHub Advisory Database](https://github.com/advisories) · гл. 10.
- S331 · [api.github.com/repos/](https://api.github.com/repos/) · гл. 10.
- S332 · [SPDX](https://spdx.org/licenses/) · гл. 10.
- S333 · [Apache](https://www.apache.org/licenses/LICENSE-2.0) · гл. 10.
- S334 · [GPL](https://www.gnu.org/licenses/gpl-3.0.html) · гл. 10.
- S335 · [AGPL §13](https://www.gnu.org/licenses/agpl-3.0.en.html#section13) · гл. 10.
- S336 · [LGPL](https://www.gnu.org/licenses/lgpl-3.0.html) · гл. 10.
- S337 · [лицензию проекта](https://www.videolan.org/developers/x264.html) · гл. 10.
- S338 · [OpenAI Whisper](https://github.com/openai/whisper#license) · гл. 10.
- S339 · [pyannote.audio code](https://github.com/pyannote/pyannote-audio/blob/develop/LICENSE) · гл. 10.
- S340 · [Creative Commons](https://creativecommons.org/share-your-work/cclicenses/) · гл. 10.
- S341 · [Noto Sans OFL](https://github.com/google/fonts/blob/main/ofl/notosans/OFL.txt) · гл. 10.
- S342 · [полный OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) · гл. 10.
- S343 · [SPDX](https://spdx.dev/) · гл. 10.
- S344 · [libass](https://github.com/libass/libass/blob/master/COPYING) · гл. 10.
- S345 · [auto-editor](https://github.com/WyattBlue/auto-editor) · гл. 10.

### 11 · Безопасность и права

- S346 · [OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) · гл. 11.
- S347 · [OWASP Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) · гл. 11.
- S348 · [Microsoft AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) · гл. 11.
- S349 · [Job limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information) · гл. 11.
- S350 · [OWASP SQL](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html) · гл. 11.
- S351 · [OWASP SSRF](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) · гл. 11.
- S352 · [RFC 8252](https://www.rfc-editor.org/rfc/rfc8252.html) · гл. 11.
- S353 · [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html) · гл. 11.
- S354 · [Microsoft DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) · гл. 11.
- S355 · [OWASP LLM prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) · гл. 11.
- S356 · [TikTok webhook verification](https://developers.tiktok.com/docs/en/webhooks-verification) · гл. 11.
- S357 · [OWASP logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) · гл. 11.
- S358 · [Meta deletion](https://developers.facebook.com/documentation/development/create-an-app/app-dashboard/data-deletion-callback) · гл. 11.
- S359 · [Creative Commons](https://creativecommons.org/cc-licenses/) · гл. 11.
- S360 · [FAQ](https://creativecommons.org/faq/) · гл. 11.

### 12 · Нагрузка и деньги

- S361 · [AWS Fargate, пример US East N. Virginia, Linux x86](https://aws.amazon.com/fargate/pricing/) · гл. 12.
- S362 · [Cloudflare R2 Standard](https://developers.cloudflare.com/r2/pricing/) · гл. 12.
- S363 · [Deepgram, PAYG Nova-3 Multilingual](https://deepgram.com/pricing) · гл. 12.

### 13 · Сборка

- S364 · [pip secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/) · гл. 13.
