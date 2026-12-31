# psychology-quiz

`psychology-quiz` — репозиторий PsychologyAtlas. Согласованная цель — учебная платформа с PWA, тестами (включая домашние задания в формате тестов), повторением, прогрессом и source-backed учебными материалами. Требования и AC находятся в [спецификации](docs/project-spec.md).

Текущая реализация — Telegram-бот на Python/FastAPI, Mini App и самостоятельный PWA quiz client на React/TypeScript/Vite. Клиенты используют общий backend и банк. Owner PWA опубликована на `psy.cloud-nodes.net`; доступ и поставка описаны в [PWA procedure](docs/pwa-delivery.md). Backend поддерживает SQLite и PostgreSQL; [процедура переноса](docs/postgres-storage.md) сохраняет user state и включает verified backup/restore. Фактический cutover требует operator records. Внутренний pgvector/search обслуживается отдельно от публичного приложения по [операторской процедуре](docs/private-search-operations.md).

Текущее состояние продукта: утверждённые вопросы и термины хранятся в `content/`; актуальный состав банка проверяют canonical validators ниже. Вопросы без достаточного подтверждения сохраняются для истории, но снимаются с новой выдачи.

Бот по умолчанию работает в режиме **long polling**; production также может работать в validated webhook mode за конфиг-флагом. Самостоятельный Web UI находится в [pwa](pwa/); Telegram Mini App остаётся opt-in UX внутри Telegram. В чате команда `/literature` открывает тот же личный список чтения и позволяет отметить статус материала; связанная PWA и Mini App видят это состояние. Внешняя генерация вопросов во время работы (RAG/retrieval) отсутствует.

## Переменные окружения

Обязательные/основные runtime-переменные:
- `BOT_TOKEN`
- `BOT_USERNAME` (опционально)
- `APP_ENV` (по умолчанию `dev`)
- `LOG_LEVEL` (по умолчанию `INFO`)
- `DB_PATH` (по умолчанию `/data/quiz.sqlite3`)
- `DATABASE_URL` — приватный PostgreSQL URI; непустое значение имеет приоритет над `DB_PATH`, без fallback при ошибке. Commands/ownership/cutover — в [storage procedure](docs/postgres-storage.md).

Telegram update delivery mode:
- `TELEGRAM_UPDATE_MODE` — `polling` или `webhook`; по умолчанию `polling`.
- `TELEGRAM_WEBHOOK_URL` — публичный HTTPS URL webhook endpoint; обязателен только при `TELEGRAM_UPDATE_MODE=webhook`.
- `TELEGRAM_WEBHOOK_LISTEN` — локальный listen host для webhook сервера python-telegram-bot; обязателен только в webhook mode.
- `TELEGRAM_WEBHOOK_PORT` — локальный listen port для webhook сервера python-telegram-bot; обязателен только в webhook mode.
- `TELEGRAM_WEBHOOK_SECRET_TOKEN` — secret token для Telegram webhook header; не логируется и должен задаваться только как секрет окружения.
- `CLASSIC_QUIZ_SEND_NEXT_AS_NEW_MESSAGE` — экспериментальный UX-флаг для classic quiz: при `true` кнопка «Дальше» отправляет следующий вопрос новым сообщением вместо редактирования предыдущего; по умолчанию `false`.
- `CLASSIC_QUIZ_REPLY_KEYBOARD_MODE` — recommended production classic chat UX: при `true` ответы и действие «Далее» идут обычными Telegram text message updates через bottom reply keyboard вместо inline callback-кнопок; production smoke подтвердил 15 classic quiz questions без hangs. При `false` сохраняется legacy/fallback inline callback mode; env default не меняется.

Дополнительно для owner-only аналитики:
- `ADMIN_TELEGRAM_IDS` (опционально) — список numeric Telegram user id через запятую.
  Пример: `ADMIN_TELEGRAM_IDS=123456789,987654321`

Команда `/stats` скрыта из публичного меню/списка команд и доступна только owner-пользователям из `ADMIN_TELEGRAM_IDS` в личном чате.

`/privacy` показывает цели хранения и стандартную политику Telegram; `/delete_data` с повторным подтверждением удаляет учебную историю, сохраняя доступ к боту. Состав данных, ограничения удаления и незакрытые операторские вопросы — в [карте обработки данных](docs/data-processing.md).

Кратко по конфигурации:
- `BOT_TOKEN` — обязательный.
- `MINI_APP_URL` — опциональный; включает экспериментальный opt-in Telegram Mini App runner (`/ui`).
- `ADMIN_TELEGRAM_IDS` — опциональный список numeric Telegram user id через запятую для owner-only команд (например, `/stats`).

## Telegram update delivery mode: polling vs webhook

Production can run in either long polling or webhook mode. Long polling remains the default runtime mode, while webhook mode is an optional infrastructure/runtime configuration guarded by environment flags.

Правила повседневной работы, проверок и поставки находятся в [AGENTS.md](AGENTS.md), проектные deployment/manual QA процедуры — в [Mini App deployment / QA](docs/miniapp-deployment-qa.md). [ci-cd-rules.md](ci-cd-rules.md) применяется при настройке CI/CD и исправлении pipeline.

## CI/CD and deployment model

### Условия применения в PsychologyAtlas

[CI/CD Rules](ci-cd-rules.md) задают порядок PR (§1), поставки и восстановления (§2–3), ручной регрессии (§4), настройки, защиты и проверки pipeline (§5–7). Изменения workflow и внешних настроек требуют соответствующего поручения. [Операторская процедура](docs/miniapp-deployment-qa.md) описывает SSH, очередь, backup, recovery, smoke и привязки окружения. Публикация [PWA](docs/pwa-delivery.md) входит в общую поставку на VPS.

[CI](.github/workflows/ci.yml) проверяет merge ref PR к `main` и отдельно точный push SHA на `main`. Обязательны оба статуса GitHub Actions, `pwa-client` и `validate-and-smoke-test`, на свежей базе. Обход администратором, force push и удаление основной ветки запрещены. CI не получает SSH-доступ к production. Ошибка [селектора](scripts/ci_scope.py) блокирует обе проверки.

| Вход | Проверки и сборка |
| --- | --- |
| Полный непустой diff только из корневых README.md, AGENTS.md, ci-cd-rules.md и Markdown в docs/ | `runtime_checks=false`. Остаются ссылки, контракт заголовков deployment / QA, Python, shell, JSON, четыре валидатора, SQLite init/seed/parity и whitespace. Backend использует runtime lock. В PR сборки пропускаются. На main остаются компонентные тесты и сборки точной ревизии. |
| Код, контент, Vault, зависимости, workflow или другие пути | `runtime_checks=true`. Dev lock, pytest, Compose, проверки отказов поставки, сборки, Chromium с SQLite и после импорта в PostgreSQL, Nginx. Изолированный pgvector и восстановление пользовательских данных проверяются при изменении входов поиска, БД, тестовой среды или CI по селектору. |
| Ручная регрессия, неполный или пустой diff | Все проверки, включая pgvector. Запасное сравнение с родителем или пустым деревом применяется только для ссылок и whitespace. |

Кэш pip зависит от lock-файлов. Установка проверяет hashes. Только push CI на main публикует артефакты PWA и backend с SHA для CD. Результаты PR не заменяют проверку новых артефактов main.

[CD](.github/workflows/cd.yml) после успешного push CI сверяет последний CI точной текущей версии main и [сравнивает](.github/scripts/deployment_scope.py) её с последней подтверждённой production-поставкой. Учитываются успешные записи прежних путей Deploy. Документация, перечисленные файлы контроля CD и проверенные переходы CI, селектора и ручного профиля по точным Git-объектам проходят без production job. Другие изменения этих входов и накопленный runtime требуют CD. Неизвестная база или неожиданный runtime при переходе профилей останавливают автоматическую поставку до доступа к production. Отдельно разрешённый ручной CD требует успешного CI точного main. Environment production принимает только main без ручного approval.

## Быстрый старт и проверки

Для обычного PR выбирайте точечные проверки по затронутому поведению и рискам. До push обновите тесты и проверьте совокупный diff. Для документации сверьте ссылки, ID и затронутые контракты. Штатный CI проходит в GitHub Actions без LocalCI. Общий LocalCI доступен только по явному запросу на конкретную полную регрессию или специальную диагностику. Сначала смотрите сводку, при сбое — нужный фрагмент лога. Повтор успешного прогона нужен при изменении его входов, обязательном повторе или конкретной причине.

Для проверки выбора CI и CD выполните `python -m pytest -q tests/test_ci_scope.py tests/test_deployment_scope.py tests/test_deploy_production_contract.py`. В Windows для этих тестов можно указать путь к рабочему Git Bash через `GIT_BASH`. Тесты используют временные репозитории и синтетические данные без подключения к production.

Полную регрессию запускайте по явному запросу на конкретный прогон и точный SHA из `main`. Для локального прогона используйте checkout заказанного SHA. При ручном запуске [Full Regression](.github/workflows/full-regression.yml) выберите `main` и передайте полный заказанный SHA в `expected_sha`. Первая проверка сверяет ветку и фактический SHA до checkout и тяжёлых jobs. Затем вызывается тот же CI без публикации артефактов и запуска CD. Сразу после запуска проверьте `head_sha` записи. При несовпадении остановите свой ещё выполняющийся прогон и исключите его результат из приёмки. Условия отдельной диагностики и поставки описаны в [CI/CD Rules](ci-cd-rules.md).

Рабочий каталог — корень репозитория. Runtime/CI: Python 3.12, package manager — pip; прямые зависимости задают [requirements.txt](requirements.txt), [requirements-dev.txt](requirements-dev.txt) и [requirements-search.txt](requirements-search.txt). До runtime dependencies устанавливается [requirements-bootstrap.lock](requirements-bootstrap.lock): закреплённый pip с актуальным bundled CA. Linux runtime/CI устанавливают соответствующие `*.lock` с проверкой хешей; эти файлы получены для Python 3.12 на x86_64 Linux. Для локальной работы используйте изолированное Python-окружение; команды ниже предполагают, что оно активировано. На Windows установка из прямых requirements остаётся локальным вариантом и не подтверждает точный Linux dependency graph.

Карта: [app](app/) — bot/API/domain code, [pwa](pwa/) — исходники обоих React-клиентов, [miniapp-react](miniapp-react/) — проверяемая статика Telegram Mini App, [miniapp](miniapp/) — legacy frontend reference, [content](content/) — производный учебный контент, [sql](sql/) — SQLite/PostgreSQL schemas, [scripts](scripts/) — init/seed/validators, [tests](tests/) — pytest suite (включая unittest cases). Entrypoints: [bot](app/main.py) и [FastAPI](app/miniapp_fastapi_runtime.py). Generated audit JSON в docs/audits — прежнее Evidence, не source of truth.

Общий quiz backend: [quiz_service](app/quiz_service.py) задаёт setup/state/answer/feedback для проверенного `users.id`; [quiz_runner](app/quiz_runner.py) — переходы попытки. Telegram API проверяет initData отдельно; `miniapp_runner` сохраняет совместимые imports для bot. [Identity migration](app/identity_schema.py) выполняется через canonical init command, сохраняет legacy данные и допускает пользователей без Telegram. Процедура production migration — в [runbook](docs/miniapp-deployment-qa.md#identity-v1-для-pwa).

[Каталог домашних заданий](content/homework.json) содержит только учебные названия, классификацию и ID утверждённых вопросов общего банка. Исходные материалы Drive и редакторские досье остаются приватными. Telegram `/homework`, Mini App и owner PWA используют [общую модель попыток](app/homework.py): отметка «Выполнено» требует не менее 80% в одной завершённой попытке и не подтверждает выполнение эссе или упражнения. Additive SQLite/PostgreSQL миграции выполняет та же canonical `scripts/init_db.py`; источник и границы AC описаны в [спецификации](docs/project-spec.md#e08--домашние-задания-в-формате-тестов).

```bash
pip install -r requirements.txt
python -m compileall app scripts
python scripts/validate_questions.py
python scripts/validate_topics.py
python scripts/validate_glossary.py
python scripts/validate_literature.py
python scripts/validate_learning_reviews.py
# Bash: один временный DB_PATH для init, seed и локального запуска
export DB_PATH=/tmp/quiz-local.sqlite3
python scripts/init_db.py
python scripts/seed_questions.py
git diff --check
python -m app.main
```

`DATABASE_URL`, если задан, имеет приоритет над `DB_PATH`; перед SQLite quickstart убедитесь, что он пуст. PostgreSQL init/import и test target — в [storage procedure](docs/postgres-storage.md).

PowerShell: вместо Bash export задайте `$env:DB_PATH = Join-Path $env:TEMP 'quiz-local.sqlite3'`; остальные Python-команды те же. Используйте отдельную тестовую БД. Init/seed берут approved fixtures из content; production data не нужны. Для bot/API нужен тестовый BOT_TOKEN, для validators и DB smoke он не нужен. Значения env имеют приоритет над .env согласно [config](app/config.py); Docker Compose дополнительно задаёт service overrides в [compose](docker-compose.yml).

| Назначение | Canonical команда / условие |
| --- | --- |
| Полная Python behavioral suite | На Linux `python -m pip install --require-hashes -r requirements-dev.lock`; на Windows `python -m pip install -r requirements-dev.txt`, затем `python -m pytest -q`; временные/in-memory DB внутри tests. Frontend security regression требует Node.js без npm dependencies; Docker compose contract требует Docker CLI (локально иначе skip; в CI обязателен) |
| Выбранная suite | `python -m pytest tests/test_miniapp_frontend_contract.py -q` для frontend/docs contracts; выбирайте другие существующие test modules по diff |
| FastAPI local run | `python -m uvicorn app.miniapp_fastapi_runtime:app --host 127.0.0.1 --port 8081`; тот же тестовый DB_PATH/BOT_TOKEN; подробности в [runbook](docs/miniapp-deployment-qa.md) |
| Python format / lint / typecheck | N/A: отдельных команд нет; whitespace проверяет `git diff --check`. Frontend typecheck — ниже |
| Python build | N/A отдельная компиляция; runtime image собирает действующая Docker delivery procedure |

## Повторная проверка учебных источников

Результаты обработки хранятся отдельно от учебной папки «Психология»: в Google Drive владельца найдите папку **PsychologyAtlas — результаты проверки источников**, затем снимок **2026-10-26 — BANK-QUALITY-20261022 — 1ba5486**. Доступ закрыт; ссылки/Drive ID, исходные тексты и capture mapping в Git не публикуются. Для восстановления используйте только завершённый снимок с `CACHE_READY.json`, `drive-index.json` и `cache-manifest.json`. Незавершённая загрузка без completion marker не является доступным полным архивом. Локальная резервная цепочка на D сохраняется независимо от облачной копии.

Снимок переносим: относительные logical paths указывают на immutable объекты SHA-256; исходные absolute paths остаются историческими сведениями. В него входят все 14 018 полезных файлов текущей проверенной копии, включая текущий журнал 425 материалов, 31 новый источник, извлечения, original files, visual evidence, досье и сохранённые scientific holds. Исключены 17 сгенерированных файлов Python bytecode; keys, learner databases и временные authenticated URLs не являются содержимым архива. `cache-manifest.json` содержит точные covered/excluded entries и authoritative paths текущих inventory/processing/registry/topics/links/accepted indexes. Это датированный результат, а не утверждение, что все научные положения источников верны.

| Слой | Части | Назначение |
| --- | --- | --- |
| `core` | `cache-core.zip.part001`–`003`, около 153 MiB | Тексты, журналы, metadata, review/hold records и прошлые operator artifacts; обычная сверка начинается с него |
| `originals` | `cache-originals.zip.part001`–`004`, около 229 MiB | Сохранённые исходные PDF/Office files для точной проверки |
| `renders` | `cache-renders.zip.part001`–`023`, около 1410 MiB | Изображения страниц и visual evidence; скачиваются при необходимости визуальной проверки |

Каждый слой разбит на части до 64 MiB. Скачайте manifest, recovery helper и все части нужного слоя. Прежде чем исполнять скачанный `restore_cache.py`, проверьте его SHA-256: `b02f3be970df5f8c3bfde9f0138b3fd1309bf5961d921ed4271d03d25cdee4a2`. SHA-256 manifest этого снимка: `d648835fd4003f8aa4ebf1c708d040b053c732b1aca3ce6138b0c07dc33a5211`. Для новой версии снимка нужны её отдельно проверенные digests, старые значения не заменяются догадкой.

Из корня репозитория восстановите core в ignored `data/`, заменив только `<скачанный-снимок>` фактическим каталогом загрузки:

```bash
python "<скачанный-снимок>/restore_cache.py" --manifest "<скачанный-снимок>/cache-manifest.json" --manifest-sha256 d648835fd4003f8aa4ebf1c708d040b053c732b1aca3ce6138b0c07dc33a5211 --parts-dir "<скачанный-снимок>" --output data/source-review-cache/2026-10-26 --layers core
```

Для visual/original verification скачайте соответствующие части и повторите ту же команду с `--layers originals,renders`. Helper проверяет SHA/size частей, собранных ZIP и каждого объекта, отвергает escape paths/неожиданные члены архива/конфликтующие существующие файлы. Он создаёт `objects/`, читаемый `view/`, `PATHS.json` и `cache-state.json`; данные по historical absolute paths не записывает, источники/досье/holds не меняет и approvals не создаёт. `complete_snapshot:false` после core-only восстановления ожидаем: недостающие слои нельзя выдавать за проверенные. Старые scripts внутри view являются историческими данными; для восстановления исполняется только проверенный recovery helper.

Адресное восстановление отдельного материала поддерживает [source_material_cache.py](scripts/source_material_cache.py). В закрытой папке результатов готовность набора подтверждает `MATERIAL_CACHE_READY.json`. Сверьте SHA-256 индекса с полем `index.sha256` в отметке готовности. Индекс связывает редакции источников с пакетами и содержит их проверенные размеры и хеши. Реальные ID и точные связи хранятся в закрытом индексе.

После выбора записи в индексе скачайте её ZIP и передайте проверенный SHA-256. Если у записи есть `revision_overlay`, восстановите его в отдельный каталог и сверьте `requires_base_package` с базовым пакетом.

```bash
python scripts/source_material_cache.py restore --package data/selected-material.zip --package-sha256 <проверенный-SHA256> --source-id <ID-из-private-index> --output data/selected-material
```

Команда требует новый ignored/private destination, проверяет весь package digest, source identity, размеры/хеши объектов и переносимые paths до активации папки. Она сохраняет exact bytes и материал с processing/journal/related holds; файлы архива не исполняются. Подмена пакета, чужой source ID, повреждение или существующая папка останавливают восстановление. Missing layers и неполный historical lineage остаются явными ограничениями, а не разрешением публикации.

Для подготовки нового per-source пакета используйте private dossier с exact `source_id`, `revision`, `processing`, `files` (logical paths pinned snapshot), `scientific_or_publication_approval:false` и сохранёнными данными профиля/удержаний. `package` читает исходные split archives на месте и проверяет каждый выбранный объект; не создаёт ещё один общий ZIP и не распаковывает весь слой:

```bash
python scripts/source_material_cache.py package --manifest data/cache-manifest.json --manifest-sha256 <проверенный-SHA256> --parts <каталог-частей> --dossier data/material-dossier.json --package data/material.zip
```

После восстановления:

1. Через `cache-manifest.json` → `authoritative_paths` откройте текущие inventory, journal, processing и accepted indexes. Historical references разрешайте через `PATHS.json`, сохраняя оригинальные bytes/fingerprints; immutable досье не редактируются ради нового пути.
2. Получите текущий полный metadata inventory разрешённой папки, проверьте pagination, revisions и перемещения. Используйте извлечения/прежние review при совпадении content digest, профиля извлечения и редакции; changed metadata требует адресной сверки, а не автоматического approval.
3. Содержательно проверьте новые/изменённые вопросы, затронутые fragments/дубли и новые научные противоречия. Все прежние own/related holds сохраняются; cache hit не отменяет publication gates. Не делайте вывод об отсутствии проверки только из-за отсутствия старого локального пути.
4. Сохраните следующий versioned snapshot с актуальным manifest/изменениями и прежней историей. Не включайте папку результатов в обход учебных источников и не создавайте полный backup ZIP на каждый commit. Если нужного объекта или слоя нет, восстановите его либо обозначьте точный пробел; полный аудит всего банка запускается отдельно по [согласованным правилам](docs/question_bank_content_rollout.md#обычное-обновление-и-отдельный-полный-аудит).

Для приватного рекурсивного metadata export Drive используйте `python scripts/source_inventory_report.py --current data/source-inventory-current.json` из корня репозитория. Опциональные `--previous`, `--processed` и `--links` принимают приватные JSON snapshots того же обхода, обработанных редакций и подтверждённых связей занятий; каждая связь теперь требует текущую revision/path и evidence редакторской сверки. Формат и границы публикации описаны в [content rollout](docs/question_bank_content_rollout.md#проверка-происхождения-и-публикация). Держите входные файлы в ignored `data/`: по умолчанию команда только читает их и выводит агрегаты без file IDs, названий и путей. Неполную pagination chain она отвергает.

`--reviewed` в inventory report дополнительно сверяет приватный metadata snapshot с `content/source-corpus.json` и `content/curriculum.json`: выводит только агрегаты по текущим, изменённым, перемещённым и отсутствующим источникам и связей с занятиями. Совпадение metadata не подтверждает содержательный review. Без `--processed` поле `new_unprocessed` означает отсутствие переданного private processing snapshot, а не отсутствие уже выполненного review; без `--links` поле `linked_lessons` не учитывает связи из curriculum (`reviewed_graph.reviewed_lesson_edges`).

Для пофайлового review запустите `python scripts/source_inventory_report.py --current data/source-inventory-current.json --reviewed --private-queue data/source-review-queue.json` из корня репозитория. Передайте `--processed` и `--links`, если нужны сохранённые состояния обработки и проверенные связи форматов в очереди. Новый JSON создаётся только в реально ignored `data/` и содержит private IDs, пути, статусы registry/processing, связи с темами/занятиями и item IDs из `learning-quality-reviews.json`; partial/disputed, устаревшее source evidence или locator вида `0:<end>` попадает в отдельный priority list без автоматического approval. Признак `locator_precision_review_required` означает лишь необходимость проверить точность фрагмента вручную. `format_variant_candidates` группирует файлы разных форматов (PDF, DOCX, Google Docs) с одинаковым нормализованным именем в одной папке только для редакторской сверки; `link_state: linked` означает, что все файлы группы разделяют проверенный lesson ID, а `candidate` требует дальнейшей сверки. Совпадение имени не объединяет файлы и не подтверждает одинаковое содержание. Существующий файл не перезаписывается; его нельзя включать в PR или assets. При наличии `--previous` отдельное состояние `relocated` означает перемещение файла без изменения его содержательной редакции: требуется перепроверить lesson link, а не автоматически переутвердить derivative.

Для обнаруженного содержательного противоречия `python scripts/source_conflict.py --current data/source-inventory-current.json --prior data/source-processing-current.json --source-id ID --related-source-id ID --reason 'Что расходится' --locator 'Раздел или страница' --output data/source-processing-next.json` создаёт новый приватный snapshot с `conflict_review`. Он не исправляет исходный Drive-файл и не утверждает derivative. Перед последующей публикацией редактор проверяет обе версии и обновляет review; при повторном запуске inventory report передайте этот snapshot через `--processed`: очередь удерживает derivatives обеих связанных сторон даже при неизменной Drive metadata.
Для нескольких уже полученных приватных извлечений используйте `python scripts/source_batch_capture.py --current data/source-inventory-current.json --prior data/source-processing-current.json --manifest data/source-batch.json --output data/source-processing-next.json` из корня репозитория. Игнорируемый Git файл `data/source-batch.json` содержит `{"schema_version":1,"sources":[{"source_id":"ID","content":"data/source-extract.txt","snapshot_kind":"extracted_text"}]}`; для исходных байтов вместо `extracted_text` укажите `file_bytes`. Для текстового извлечения можно указать `extraction_profile` со стабильным идентификатором метода (например, `docs-paragraphs-v1`), чтобы позднее воспроизвести именно тот же способ извлечения. Все content files должны находиться прямо в ignored `data/`. Команда записывает один новый `pending_review` snapshot только после проверки всего batch; ни один источник и derivative не получает approval автоматически.

Для поиска книжных упоминаний в уже извлечённых материалах всех форматов выполните
`python scripts/source_bibliography.py --current data/source-inventory-current.json --processed data/source-processing-current.json --manifest data/bibliography-captures.json --output data/bibliography-candidates-next.json`

Для использования сохранённых решений добавьте `--reuse-decisions data/review-first.json`; параметр можно повторять для нескольких приватных receipts. Решения объединяются до сверки revision/hash/locator: противоречащие друг другу записи оставляют упоминание pending, порядок файлов не даёт приоритета и не разрешает публикацию.

Discovery schema v2 reports `uncaptured_source_ids` / `uncaptured_in_batch`: files absent from this supplied capture manifest, not unread or unreviewed files. `coverage_scope: supplied_capture_manifest` and `content_review_completed: false` keep extraction coverage separate from the revision-bound content-review ledger. Historical schema v1 `unread_source_ids` has the same batch-only meaning and must not create a rereading queue.
из корня репозитория. Manifest содержит `schema_version: 1` и `sources` с
`source_id` и `content` (UTF-8 файл непосредственно в ignored `data/`). Команда
сверяет revision и SHA извлечений, сохраняет приватные фрагменты/координаты,
кандидатов существующих works и список источников, отсутствующих в переданном capture manifest.
Результат — очередь проверки, а не approval: совпадение названия не объединяет
works, не публикует книги и не меняет личные отметки. Неоднозначные названия,
неизвестные книги и предполагаемые упоминания проверяются до изменения каталога.


Для редакторской сверки извлечённого текста с существующими вопросами/терминами запустите `python scripts/source_claim_candidates.py --current data/source-inventory-current.json --processed data/source-processing-current.json --manifest data/source-batch.json --output data/source-claim-candidates.json` из корня репозитория. Команда сверяет SHA-256 с private capture и текущую metadata revision, затем сохраняет в новый ignored JSON возможные диапазоны фрагментов для связанных quality-review записей. Добавьте `--discover-existing`, чтобы получить отдельный ранжированный список ещё не связанных approved вопросов/терминов, которые могут уже покрывать материал; их нужно сверить вручную перед созданием новых вопросов. Диапазоны относятся к exact decoded UTF-8 с сохранёнными CRLF; обычное `read_text()` на Windows меняет координаты. Лексическое совпадение не доказывает смысловую поддержку и не утверждает публикацию; отсутствие кандидата не доказывает отсутствие поддержки. Редактор читает исходник и каждое утверждение до смены review state.

Для инкрементального контроля покрытия запустите из корня `python scripts/audit_topic_evidence.py --summary`; краткий отчёт показывает темы без подтверждённого вопроса и approved вопросы без точной связи с учебной темой. Передайте актуальные ignored `--inventory` и `--processed`, чтобы различить удержанный источник и непроверенный статус; для подписанных вопросов передайте их приватные `--signed-dossier`. Отчёт не публикует source ID, не удостоверяет истинность текста и не требует автоматически добавлять вопрос из спорного материала. Семантические дубли новых/изменённых вопросов редактор сверяет с действующим банком до approval.

Если текущая редакция файла после чтения оказалась только организационным материалом, завершите точный private capture командой `python scripts/source_finalize.py --current data/source-inventory-current.json --prior data/source-processing-current.json --source-id ID --content data/source-extract.txt --reviewer editor --review-note 'Причина исключения' --source-kind excluded --output data/source-processing-next.json`. Отчёт показывает `excluded` отдельно от учебных `processed`; новая редакция снова требует review. Такой файл нельзя зарегистрировать как учебный источник или подписать как основание вопроса. Для спорных учебных утверждений используйте `source_conflict.py`, а не исключение всего файла.

Для длинного уже захваченного источника можно дополнительно ранжировать связанные утверждения по смысловому сходству: установите `requirements-search.txt`, укажите `SEARCH_MODEL_CACHE` на существующий локальный cache закреплённой модели и запустите `python scripts/source_semantic_candidates.py --candidates data/source-claim-candidates.json --source-id SOURCE_ID --output data/source-semantic-candidates.json`. Скрипт работает офлайн, проверяет digest исходного extract, сохраняет только диапазоны в новый ignored JSON и не принимает решений о корректности или публикации. Каждый диапазон и ответ нужно сверить вручную с полной редакцией первичного материала; source ID здесь — операторский аргумент и не добавляется в вопрос.

Повторный `source_capture.py` не снимает конфликт той же редакции; после новой редакции Drive он возвращает источник в `pending_review` с новым digest и сохраняет `conflict_hold`. Для завершения такого review укажите `--conflict-resolution-note` в `source_finalize.py` с конкретным результатом сравнения; до этого обе стороны остаются в очереди.

Перед продолжением сохранённой проверки выполните `python scripts/source_review_resume.py --ledger data/source-reading-ledger.json --queue data/source-review-queue.json --processing data/source-processing-current.json --checkpoint data/source-review-checkpoint.json` из корня репозитория. Передавайте фактические private paths текущей работы: команда только читает records и останавливается при возврате завершённого источника в очередь, рассинхроне счётчиков, изменении SHA/revision capture, разрыве диапазонов или несовпадении cursor. Согласованный cursor возвращается без вывода исходного текста. Проверка не подтверждает само чтение человеком, не увеличивает прогресс и не разрешает публикацию.

После содержательного review захваченного файла `python scripts/source_finalize.py --current data/source-inventory-current.json --prior data/source-processing-current.json --source-id ID --content data/source-extract.txt --reviewer 'Имя редактора' --review-note 'Что и по каким разделам проверено' --output data/source-processing-next.json` записывает отдельное приватное решение `processed`. Команда сверяет Drive metadata revision и SHA-256 с `pending_review`, не снимает `conflict_review`, не утверждает derivative и не публикует исходный файл. `--content` должен указывать на те же сохранённые байты, что использовались при capture.

Для ручной проверки сложности есть приватный **read-only** отчёт `python -m scripts.report_difficulty_evidence` из корня репозитория. До запуска задайте `DATABASE_URL` либо `DB_PATH` для известной БД в process environment; если указан PostgreSQL URI, он имеет приоритет. Команда не создаёт SQLite-файл, не меняет `difficulty` и выводит только агрегаты по редакциям: число первых ответов независимых пользователей, долю ошибок и 95% интервал Уилсона. Повторные ответы одного пользователя и неподтверждённые legacy snapshots исключены; интервал не устраняет смещение состава обучающихся. Для production отчёт содержит историю пользователей в агрегированном виде и должен оставаться приватным operator output, без публикации raw JSON в CI/artifacts.

Базовые local services — SQLite и FastAPI; live Telegram smoke требует тестовый bot/client. PostgreSQL runtime и проверки описаны в [PostgreSQL storage](docs/postgres-storage.md). Образ PostgreSQL с pgvector и приватный поисковый индекс подтверждены на VPS: verify на `3c10221592bdc749f349f8a34db9e7f603f80097` прошёл 06.10.2026 (estimate/probe/rebuild/status/QA/benchmark и сохранность user state). Это snapshot названной версии, а не подтверждение любого последующего пакета; дальнейшие операции — по [операторской процедуре](docs/private-search-operations.md) и выбранной Goal. Яндекс 360 требуется для реального PWA onboarding; synthetic suite использует test mailbox. Применимые CI-проверки указаны в [CI/CD Rules](ci-cd-rules.md).

Owner PWA auth backend поставляется выключенным по умолчанию. Переменные, API contract, mail/session/linking policy и условия включения — в [PWA auth](docs/pwa-auth.md). Новые credentials не заменяют Telegram initData в прежних routes.

## PWA local run и проверки

Рабочий каталог `pwa/`; Node **22.23.1**, npm **12.0.2**, [package-lock.json](pwa/package-lock.json). Установите Python dependencies в отдельное окружение по командам выше. Для обычного PR выбирайте из команд ниже только проверки затронутых частей. Для узкой проверки компонента укажите файл теста, например `npm test -- tests/progress.test.tsx`. Сборки и browser checks запускайте по риску и применимым требованиям.

```bash
npm ci --ignore-scripts
npm test
npm run build
npm run build:miniapp
npx playwright install chromium
npm run test:e2e
```

`build` включает `typecheck`; отдельно доступны `npm run typecheck` и `npm run icons` (SVG → checked-in PNG). Format/lint scripts пока N/A, whitespace — корневой `git diff --check`. Linux без browser dependencies: `npx playwright install --with-deps chromium`.

После обеих сборок из корня репозитория запустите `python scripts/audit_public_assets.py --asset-dir pwa/dist --asset-dir miniapp-react --approved-content`. Он проверяет содержимое и имена публичных файлов, а также видимые поля approved questions/glossary/literature на прямые Drive-ссылки. Tracked registry использует анонимные aliases; полный поиск реальных IDs требует приватного inventory. Оператор с полным ignored Drive inventory добавляет `--private-inventory data/source-inventory-current.json`; без него проверка не охватывает источники вне registry. Команда не печатает найденный закрытый ID.

Browser tests сами поднимают изолированный backend на loopback 8085 и production preview на 4173; оба порта должны быть свободны. `python` должен указывать на выбранное окружение; иначе задайте `PWA_TEST_PYTHON` абсолютным путём к interpreter (PowerShell: `$env:PWA_TEST_PYTHON = '...'`). Используются только synthetic DB/mail/owner; внешние сервисы не нужны.

Для ручного preview: из `pwa/` запустите `python tests/backend.py`, во втором терминале `npm run preview`. Synthetic owner `owner@example.test`, пароль `A synthetic browser passphrase`; это публичные тестовые данные, не production credentials. Открывайте loopback 127.0.0.1, порт 4173. Backend не сохраняет данные между запусками. Для разработки исходников `npm run dev` использует 5173; реальному dev API задайте matching `PWA_ORIGIN`, loopback exception и отдельную DB согласно [PWA auth](docs/pwa-auth.md), порт API 8085. Synthetic harness намеренно разрешает origin только preview 4173.

[Клиент, caching и artifact identity](docs/pwa-client.md); [auth/API и конфигурация](docs/pwa-auth.md); [действующие static release/Nginx/smoke процедуры](docs/pwa-delivery.md). Existing Mini App и его Cloudflare target не заменяются новой PWA.

## Личная база Obsidian

База знаний из проверенных источников поставляется отдельным переносимым ZIP в закрытой папке Google Drive с результатами, вне учебных источников. В Git остаются средства подготовки и [инструкция открытия](vault/README.md); готовые заметки, исходники и досье хранятся приватно. Команды проверки архива и безопасного обновления личной базы — в [процедуре](docs/obsidian-vault.md). Клиенты не используют Vault как runtime dependency.

## Учебная практика через внешнюю модель

Раздельные пакеты вводной ученика, роли клиента и учебного разбора экспортируются локально из опубликованных кейсов. Команда, порядок ручной передачи и границы данных — в [процедуре](docs/practice-packages.md). Встроенный LLM API и хранение транскриптов не используются.

## Текущий продуктовый контур

Активные категории в продукте формируются из БД по `approved`-вопросам (не хардкодятся в UI).

Доступность задают current publication policy и validators, а не исторические module counts. Канонические [questions](content/questions/), [glossary](content/glossary/), [literature](content/literature/) и [homework](content/homework.json) сохраняют IDs и отдельные правила готовности. [База знаний](docs/obsidian-vault.md) — отдельный проверенный пакет. Обзор владельца получает только [сводку подготовки](content/knowledge-coverage.json), отдельно от датированного снимка проверки источников и нерешённых возражений.

## Режимы викторины (UX v2)

Поддерживаются три режима запуска:
- `Конкретная тема`
- `Микс из выбранных тем`
- `Все темы`

Краткий сценарий:
- `Конкретная тема` → выбор одной категории → выбор количества вопросов → первый вопрос.
- `Микс из выбранных тем` → мультивыбор категорий → `Готово` / `Сбросить` → выбор количества вопросов → первый вопрос.
- `Все темы` → выбор количества вопросов → первый вопрос.

По умолчанию используются все уровни сложности. На экране количества кнопка «Настроить сложность (необязательно)» позволяет выбрать фильтр, затем количество. Фильтр не меняет difficulty metadata вопросов по ответам пользователя. Кнопки ранее отправленных сообщений сохраняют свой сценарий.

Для режима `Микс из выбранных тем` выбранный набор категорий сохраняется на уровне сессии.

## Поток данных: Drive → проверенный JSON → seed → runtime DB

- Первичные учебные знания — согласованный Drive corpus; JSON в репозитории — canonical approved derivative для runtime банка.
- Новый/изменённый published derivative требует review точного content/source fingerprint; вопрос и термин дополнительно требуют актуального `supported` quality review той же редакции и источников, с адресными локаторами вместо ссылки `0:<end>` на извлечённый текст. Библиография не подтверждает содержание книги; legacy baseline не объявляется source-certified. [Контракт публикации](docs/question_bank_content_rollout.md#проверка-происхождения-и-публикация) действует для quiz, glossary и literature.
- Рабочие директории банка:
  - `content/questions/module1/`
  - `content/questions/module2/`
  - `content/questions/module3/`
- Ни SQLite, ни PostgreSQL не являются source of truth для содержания: это runtime-хранилища выдачи и личного прогресса. В production используется PostgreSQL; SQLite остаётся локальным/совместимым режимом.
- Заполнение и обновление runtime DB выполняется сидером `scripts/seed_questions.py`: полный sync снимает approval с non-approved/отсутствующих IDs без удаления истории. Quiz attempts сохраняют immutable question/options snapshot; legacy backfill явно помечен как доступная текущая редакция. Контракт и recovery — в [content rollout](docs/question_bank_content_rollout.md) и [PostgreSQL storage](docs/postgres-storage.md).

Runtime sync for JSON/content changes is deployment-environment-specific. Repository-visible CI validates question-bank syntax and seedability, but does not mutate production DB. When deployment matters, verify deployed commit/runtime state in the target environment after merge; docs-only changes do not require runtime sync.

Операционные процедуры находятся в [deployment / QA](docs/miniapp-deployment-qa.md) и [content rollout](docs/question_bank_content_rollout.md); правила работы агента — в [AGENTS.md](AGENTS.md). Настройка pipeline регулируется [ci-cd-rules.md](ci-cd-rules.md).

## Вспомогательный UX

- постоянная клавиатура reply keyboard в личном чате: `🎯 Начать` / `🚀 В окне`, `👁 Чтение` / `📚 Глоссарий`, `ℹ️ Помощь`, `🙈 Скрыть меню`
- classic `/quiz` остаётся дефолтным Telegram chat entry point
- `📚 Глоссарий` / `/glossary` opens a glossary test/quiz mode backed by static `content/glossary/*.json`, not a reference dictionary; it includes `Качественные методы исследования` and `Основы экспериментальной психологии` and uses the same bottom-button numeric answer style as the classic chat quiz
- для production classic chat UX рекомендуется `CLASSIC_QUIZ_REPLY_KEYBOARD_MODE=true`: ответы и «Далее» отображаются в нижней Telegram reply keyboard и приходят в бот как обычные text message updates, поэтому сообщения викторины не засоряются inline-кнопками
- production smoke для reply keyboard mode: пользователь завершил 15 classic quiz questions без hangs
- recent UX polish loop завершён для меню/`/start`/`/help`, Reading Mode, classic feedback/final screen и Mini App setup/result screens; текущая posture — observation/manual QA без immediate code PR при отсутствии багов
- legacy/fallback classic inline callback mode остаётся доступен при `CLASSIC_QUIZ_REPLY_KEYBOARD_MODE=false`
- ручное скрытие меню через `🙈 Скрыть меню`
- во время активной викторины меню скрывается без отдельного уведомления
- после завершения викторины итоговый результат автоматически возвращает главное меню
- резервное восстановление через `/start`
- режим чтения: `Обычный` / `Бионическое чтение`


## Telegram Mini App (experimental note)

- PWA входит в согласованный target scope; текущий Mini App остаётся отдельным Telegram-клиентом.
- Telegram Mini App доступен как экспериментальный opt-in UX mode внутри Telegram: через `/ui` или через кнопку нижнего меню `🚀 В окне`.
- Кнопка `🚀 В окне` запускает безопасный fresh-flow: бот отправляет новое сообщение с inline WebApp-кнопкой `🚀 Открыть викторину`, а не хранит persistent `web_app` URL в reply keyboard.
- Текущий Mini App MVP покрывает setup/contour chooser, state hydration, показ текущего вопроса, отправку ответа, feedback, переход к следующему шагу и итоговый результат с рестартом в окне Mini App.
- `/ui` и `🚀 В окне` открывают setup/contour chooser с контурами `Тесты по темам`, `Глоссарий` и `Литература` даже если активен normal quiz runner; chat `📚 Глоссарий` остаётся отдельным Telegram chat glossary quiz.
- Режим глоссария в Mini App использует существующие Mini App API endpoints (`GET /miniapp/setup-options`, `POST /miniapp/setup`, `POST /miniapp/answer`) и статические JSON-файлы `content/glossary`; provenance/source refs не показываются пользователям.
- `/quiz` остаётся дефолтным entry point и классическим chat-based runner.
- Mini App использует dedicated FastAPI backend service `psych_quiz_miniapp_api` с endpoints (`GET /miniapp/state`, `GET /miniapp/setup-options`, `POST /miniapp/setup`, `POST /miniapp/answer`) и server-authoritative state. Глоссарий использует те же endpoints; `mode=glossary, action=state` восстанавливает сохранённую попытку, её варианты, feedback или результат из общей БД.
- «Литература» в PWA, Mini App и Telegram — книги по самостоятельным [темам чтения](content/literature-topics.json), без выбора занятий и учебных списков. Рекомендуемая последовательность показывает подготовку, этап и цель чтения; [проверенные карточки провайдеров](content/literature-access.json) дополняют поисковый запрос. Повторные упоминания одной работы сгруппированы; отметка хранится для произведения и общая для всех тем и Telegram. Внутренние source/curriculum связи и исторические отметки сохраняются; неизвестное издание не подменяется догадкой. [Контракт каталога](docs/question_bank_content_rollout.md#каталог-литературы) объясняет стабильные IDs, неизвестные metadata и границы source review.
- PWA, Mini App и classic `/glossary` используют общий actor и durable glossary service. Незавершённый тест заменяется только после явного подтверждения; повтор answer/next/restart не увеличивает результат. `/glossary` после перезапуска восстанавливает display context. Прежние in-memory попытки, созданные до миграции, восстановить невозможно; quiz/literature history миграция сохраняет.
- «Мой прогресс» → «Сбросить учебный прогресс» в PWA показывает preview для темы или всего quiz/glossary learning. Отмена ничего не меняет; подтверждение привязано к показанному состоянию. Accounts/linking, банк и Reading Tracker/private notes сохраняются; поздний запрос не возвращает удалённую попытку. История/статистика quiz по-прежнему относятся к вопросам, glossary показывает собственную сохранённую попытку и результат.

## Границы дальнейшей работы

- Дальнейшее развитие PWA, PostgreSQL, прогресса и повторения определяется [спецификацией](docs/project-spec.md); реализованное подтверждается кодом, CI и соответствующей поставкой
- webhook как обязательный/единственный runtime mode; доступен только опциональный infrastructure experiment за `TELEGRAM_UPDATE_MODE=webhook`
- runtime LLM-генерация вопросов запрещена; optional RAG поверх retrieval требует отдельного решения и оценки
- расширение Module 2 на новые темы без отдельного согласованного решения (помимо уже открытых активных категорий)

## Mini App deployment / QA runbook

Для ручной deployment-валидации Mini App runner используйте чеклист:
- [`docs/miniapp-deployment-qa.md`](docs/miniapp-deployment-qa.md)

Важно: Mini App собирается из `pwa/miniapp-app` и `pwa/src/miniapp` командой `cd pwa && npm run build:miniapp` в `miniapp-react/`; этот проверяемый статический каталог публикует отдельная Cloudflare Git integration. VPS runtime/deploy-скрипты не публикуют Mini App assets.

Ручная публикация уже проверенной сборки Mini App: из `pwa/`, после `npm ci --ignore-scripts`, выполните `npm run deploy:miniapp`. Команда использует закреплённый в `package-lock.json` Wrangler и root `wrangler.toml` с assets из `miniapp-react/`. Для публикации нужны права на существующий Cloudflare Worker; команда не заменяет штатную Git integration.

## Документация

README is the repository entrypoint and navigation layer, not the full product specification or delivery journal.


| Документ | Роль | Когда читать |
|---|---|---|
| [AGENTS.md](AGENTS.md) | Постоянный router, Goal, AC/Evidence, проверки, Git/PR и поставка | При старте и восстановлении контекста |
| [Project Specification](docs/project-spec.md) | Каноническая продуктовая/проектная спецификация | Нужно проверить scope, продуктовые правила, модель контента и runtime-ограничения |
| [Обработка учебных данных](docs/data-processing.md) | Фактические цели/потоки по коду, границы удаления и открытые runtime вопросы | При проверке Telegram/PWA privacy и Q-09/11 |
| [CI/CD Rules](ci-cd-rules.md) | Правила настройки workflows, gates, artifacts, окружений и recovery | При настройке CI/CD и исправлении pipeline |
| [Workflow adoption record](docs/archive/ai-delivery-infrastructure-plan.md) | Происхождение принятых документов и прежнее решение по Context Bundle Builder | При проверке истории workflow |
| [Mini App deployment / QA runbook](docs/miniapp-deployment-qa.md) | Чеклист/runbook по настройке `MINI_APP_URL`, HTTPS static hosting и ручной Telegram QA | Перед deployment-валидацией или ручным Mini App QA |

Source-of-truth модель:
- Product scope хранится в `docs/project-spec.md`.
- Source of truth банка вопросов — JSON-файлы в `content/questions/`.
- PostgreSQL — действующее production-хранилище; SQLite остаётся для локальных и совместимых проверочных сценариев.


## Повторное использование обработки источников

Перед сверкой банка с источниками найди сохранённый снимок по [процедуре README](#повторная-проверка-учебных-источников), проверь его manifest и completion marker. При отсутствии локальных файлов сначала восстанови нужный слой из закрытого Google Drive либо проверенной локальной копии. Утрата worktree или прежнего absolute path не означает утрату журнала и не требует повторного чтения всего корпуса.

Сопоставляй текущую metadata revision и digest, профиль извлечения, исходный фрагмент, fingerprint проверяемого элемента и все known/related scientific holds. Неизменённые проверенные тексты/решения используй повторно; новые/изменённые источники, вопросы и новые противоречия проверяй адресно. Метаданные, наличие кэша и совпадение SHA не являются самостоятельным scientific/publication approval. Missing layer или устаревшее основание обозначай конкретно. Полный аудит запускает отдельное поручение, обычное обновление — затронутую часть.

Сохранённые досье/receipts не переписывай ради путей. PATHS.json связывает historical prefixes с локальным view; старые operator scripts внутри снимка остаются данными истории и не запускаются автоматически. Новые досье используют актуальные локальные пути и проходят прежние gates. Ключи/ученические DB и transient authenticated download URLs в снимок не включаются. Новые снимки используют сохранённые объекты/изменения, а не полный ZIP на каждом commit.

## Инварианты PsychologyAtlas

- Captured editions и история ответов неизменны при обновлении approved bank; actor isolation и идемпотентные receipts сохраняются во всех клиентах.
- Реальные Drive IDs/URLs, тексты и exact capture mapping хранятся в ignored локальных данных либо в закрытом архиве результатов Google Drive по прямому поручению владельца. Git использует stable обезличенные references. Изменение provenance сохраняет publication guards и существующие review receipts; очистка истории Git не подразумевается обычной миграцией.
- Cloudflare cloud-nodes.net остаётся custom Full; Strict только exact psy.cloud-nodes.net. Unrelated host rules сохраняются. Mini App — assets-only Worker, а не VPS origin. Изменения settings выполняются только в отдельно порученном scope.
- Managed Vault содержит source-backed atomic notes и meaningful links; quiz/catalogue dump не заменяет базу знаний. Тематическая связь не равна независимому подтверждению источника; scientific holds не снимаются счётчиком notes.

## Рабочее состояние

Из чистого клона начните с [AGENTS.md](AGENTS.md), [Project Spec](docs/project-spec.md) и профильного runbook. Требования, команды и процедуры доступны в репозитории.

План и checkpoint цели хранятся в `~/.codex/project-state/github.com/just9120/psychology-quiz/active/<goal-id>.md`. Отложенные обязательства находятся в `backlog.md`, материалы проверок и исторические снимки — в `audits/` того же каталога. Привязка общая для клонов и worktrees этого remote. При переносе на другую машину локальные записи передаются отдельно. Статус поставки проверяйте по GitHub CI/CD и операторским записям соответствующей ревизии.

## Mini App setup (MVP)

Worker Builds следит за `miniapp-react/*`, `wrangler.toml`, `pwa/package.json`, `pwa/package-lock.json` и `.node-version`. `SKIP_DEPENDENCY_INSTALL=true` выключает auto install; точный npm install остаётся в build command. [Security headers](pwa/miniapp-app/public/_headers) входят в собранные assets и допускают Telegram SDK/embedding. Каталог использует `/miniapp/literature/catalog-compact`; личный cache существует только в текущей Telegram identity и требует readback после неподтверждённой записи. Старый API сохраняется.

В Telegram литература разбита на страницы, домашние задания выбираются по дисциплине, теме и заданию. Полные названия видны в тексте; переход по страницам сам не начинает попытку. Windows browser harness использует отдельную временную БД на запуск и nonce receipt для адресной очистки после завершения или прерывания; каталоги других запусков сохраняются.

- `MINI_APP_URL` (optional): URL статического Telegram Mini App runner для opt-in команды `/ui`; при отсутствии переменной бот продолжает работать только в classic chat UX режиме.
- `miniapp-react/index.html` публикуется отдельно Cloudflare Git integration; runtime-секреты и Telegram токены в frontend не размещаются. Старый `miniapp/index.html` сохранён как legacy reference до завершения cross-client миграции.
