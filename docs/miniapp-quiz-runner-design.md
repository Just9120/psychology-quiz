# Mini App quiz runner: current runtime and historical design

## Действующий runtime

[Compose](../docker-compose.yml) запускает API как `uvicorn app.miniapp_fastapi_runtime:app` в отдельном сервисе `psych_quiz_miniapp_api` на loopback port 8081. Бот запускается отдельно; `MINIAPP_LEGACY_API_ENABLED=false` отключает встроенный `ThreadingHTTPServer` в этом delivery configuration. Legacy adapter сохранён для совместимости и адресных проверок; исторические слова «current MVP» ниже относятся к первоначальной реализации и не описывают текущий deployment. Фактическая запущенная версия подтверждается только delivery records и post-checks в [процедуре поставки](miniapp-deployment-qa.md).

Общие продуктовые контракты задаёт [spec](project-spec.md), запуск и hydration — [reference](miniapp_setup_hydration.md), текущую работу и gates — [рабочее состояние](../README.md#рабочее-состояние). Старый phased rollout FastAPI ниже завершён как изменение архитектуры; это не новая последовательность PR и не основание повторно переключать production.

## Current transport resource guard

Общий [request-body reader](../app/request_body.py) задаёт прежний PWA wire limit 16 KiB и применяется также к POST Mini App ASGI, включая simple-body initData envelope. Chunk превышения не копируется в аккумулятор; оставшийся stream не читается. Oversize даёт JSON 413/body_too_large до auth/domain/DB dispatch с обычными no-store и разрешёнными CORS headers. Допустимый header-auth и simple-body protocol сохраняется; это ограничение transport buffering, не размер ответа, вопроса или учебного корпуса. Сохраняемый [legacy HTTP adapter](../app/miniapp_api.py) отвергает malformed/ambiguous длину и неподдерживаемый transfer framing до чтения, закрывая соединение с JSON 400; oversize — 413. Reverse-proxy/infrastructure capacity отдельно проверяется по deployment records и не выводится из этих tests.

## Status and scope
- Document type: **historical/supporting design + implemented architecture summary**.
- The [project specification](project-spec.md) defines current product behavior. See [local project state](../README.md#рабочее-состояние).
- This file must not authorize new Mini App implementation by itself. Treat old plans, slices, and tradeoffs below as supporting context only.
- Original Mini App runner work implemented setup, state hydration, in-app question rendering, answer submission, feedback, next transition, completed/result view, and in-window new quiz restart.
- Runtime behavior in current state:
  - `/quiz` stays the default classic chat entry point.
  - `/ui` stays experimental opt-in.
  - Mini App uses dedicated API endpoints (`GET /miniapp/state`, `GET /miniapp/setup-options`, `POST /miniapp/setup`, `POST /miniapp/answer`) with `initData` auth and resilient retry/recovery behavior.
  - `/stats` remains owner-only and outside Mini App.

## Historical implementation summary
- Client transport for critical POSTs uses `simple_body`; retries include pre-retry state resync and early hedge recovery.
- API responses in current MVP are served by legacy `ThreadingHTTPServer` path with HTTP/1.1 + explicit `Content-Length` hardening.
- Historical target considered after the original runner work: migrate HTTP serving layer to FastAPI + uvicorn while preserving endpoint contracts and server-authoritative quiz semantics. See [local project state](../README.md#рабочее-состояние).
- Automatic `sendData` fallback after API failure is intentionally disabled to avoid duplicate/misaligned state transitions.

- Historical FastAPI target was phased: Phase 1 repo-only implementation (no production traffic/CD change), Phase 2 separate production switch-over PR, Phase 3 legacy HTTP-layer cleanup after soak.

## Historical target scope considered during Mini App runner design
These UX capabilities were considered during the Mini App runner design. The core setup/question/answer/feedback/result flow is now implemented as product-facing opt-in Mini App behavior; use `docs/project-spec.md` for current product behavior and [local project state](../README.md#рабочее-состояние) for active delivery state.

1. Question display inside Mini App.
2. Answer selection inside Mini App.
3. Progress display inside Mini App.
4. Result screen inside Mini App.
5. Safe fallback to classic chat UX when needed.

## Entry-point model
- `/quiz`: unchanged classic default flow.
- `/ui`: experimental Mini App flow for users who opt in.
- `🚀 В окне`: bottom-menu opt-in entry that delegates to `/ui` and returns a fresh inline launch button `🚀 Открыть викторину`.
- Product safety rule: no switch of default UX in this phase; any default switch needs a separate product decision.

## Session model (authoritative server state)
1. **Session create**
   - User starts from `/ui` setup and confirms parameters.
   - Backend creates/updates quiz session server-side (owner user id, mode, allowed categories, question_count, difficulty, derived question set).
2. **Load current question state**
   - Mini App requests (or receives) current session snapshot with current question index and allowed options.
   - Client-rendered progress is display-only; canonical progress is server-calculated.
3. **Answer submit**
   - Mini App sends selected answer event with session reference and question reference.
   - Backend validates ownership + active state + expected current question + allowed option, then applies answer idempotently.
4. **Progress derive**
   - Backend returns next state (`next_question` or `completed`) with derived counters.
5. **Result produce**
   - Backend computes completion/result summary server-side and returns read-only result payload for display.

## Transport options considered (historical)

### Option A: `Telegram.WebApp.sendData` per answer
**How it works**
- Mini App sends each answer through `sendData`; bot receives `web_app_data` updates and drives session progression.

**Tradeoffs**
- Implementation complexity: low/medium (fits existing bot update handling).
- Security/validation: strong if all checks stay server-side, but message-only contract can be tighter and less explicit than HTTP API contracts.
- UX responsiveness: medium; depends on bot round-trip and chat-update path, can feel slower than direct API calls.
- Deployment requirements: minimal (no extra API surface).
- Compatibility: high with current architecture.
- Observability/debugging: medium/low; harder to inspect structured request/response timelines.
- Failure/retry: needs careful dedupe/idempotency on repeated `sendData` and Telegram delivery edge cases.

### Option B: Dedicated backend API for Mini App runner
**How it works**
- Mini App calls backend endpoints for session state, current question, answer submit, result state.

**Tradeoffs**
- Implementation complexity: medium/high (new endpoints, auth verification, request/response contracts).
- Security/validation: strongest and explicit; easier to enforce typed contracts and idempotency keys.
- UX responsiveness: high (direct in-app request cycle).
- Deployment requirements: higher (API exposure, routing/CORS/security hardening).
- Compatibility: medium; requires adding API layer patterns to current bot-centric runtime.
- Observability/debugging: high (logs/metrics per endpoint).
- Failure/retry: high control (HTTP codes, retry semantics, dedupe strategies).

### Option C: Hybrid (recommended for first implementation phase)
**How it works**
- Keep session authority in current bot/backend domain.
- Use `sendData` for answer events in the first slices.
- Add a minimal state-sync endpoint (or equivalent lightweight fetch contract) for Mini App to recover/render current question and progress on reopen.

**Tradeoffs**
- Implementation complexity: medium (smaller than full API, safer than pure event-only).
- Security/validation: strong if backend remains authoritative for every transition.
- UX responsiveness: medium/high (fast state reload on reopen; answer loop still compatible with current flow).
- Deployment requirements: moderate (small incremental API surface only when needed).
- Compatibility: high with existing bot design and `/ui` opt-in path.
- Observability/debugging: medium/high (state fetch points improve diagnosis).
- Failure/retry: good with idempotent answer handling + explicit state refresh channel.

## Historical architecture recommendation for first implementation phase
The original design recommended **Hybrid (Option C)** as the safest first implementation approach:
- Preserves existing bot-centric authority and validation model.
- Minimizes risky platform changes while enabling in-Mini App question rendering.
- Supports reopen/recovery better than pure `sendData` alone.
- Avoids immediate full API expansion and associated deployment/security overhead.
- Keeps `/quiz` classic default unchanged and `/ui` strictly opt-in.

## Security and validation requirements (must remain explicit)
- Mini App client state is **untrusted**.
- Server/bot/backend must validate on each state transition:
  - user identity and session ownership;
  - active quiz session existence/status;
  - expected current question;
  - allowed answer options for that question;
  - category/mode/count/difficulty constraints;
  - completion and result calculation.
- Client-provided question IDs, answer IDs, category metadata, and progress values are hints only and must not be trusted blindly.
- No secrets/tokens/private hostnames/private internal paths/production env values in docs.
- `/stats` must not be exposed via Mini App in this phase.

## Reopen/recovery/failure behavior
1. **Mini App closed mid-session**
   - Session stays server-side with TTL/state marker.
2. **User reopens `/ui`**
   - Mini App requests current authoritative state and resumes from current question when session is active.
3. **Session expired/not found**
   - Show recoverable UI state: prompt to restart quiz via `/ui` setup or fallback to `/quiz`.
4. **Stale question submission**
   - Backend returns stale-state response; client refreshes current question snapshot.
5. **Duplicate answer submission**
   - Backend handles idempotently (ignore duplicate or return same resolved transition).
6. **Network failure / `sendData` failure**
   - Client shows retry affordance and performs state refresh before resubmit.
7. **Fallback to classic chat flow**
   - User can always continue/start via `/quiz`; fallback remains supported during rollout.
8. **Launch context URL size limit**
   - `/ui` launch context is encoded into URL query and guarded by `MAX_MINIAPP_URL_LENGTH`.
   - Canonical payload uses `runner_state` and must not duplicate the current question via both `runner_state.current_question` and top-level `current_question_snapshot`.
   - If full `runner_state` is too large (e.g., long question/options), bot retries with compact setup-focused context (categories + compact server-derived runner metadata without full question/result payload).
   - If compact context still exceeds limit, Mini App opening is rejected with: `Mini App временно недоступен: слишком большой launch context. Используйте /quiz.`

## Historical phased implementation slices

### Slice 1 — session/transport contract baseline
- Status: **implemented** in earlier Mini App runner work (PR #126).
- Delivered baseline: minimal authoritative server-side contract for answer submission with explicit ownership/session/current-question/allowed-option validation and predictable stale/duplicate handling.
- Validation approach: unit tests for ownership, stale submission, duplicate safety, and invalid option rejection.
- Non-goals kept: no full Mini App UI runner screens in this slice.
- Risks: contract drift between Mini App payload and backend expectations.

### Slice 2 — render current question in Mini App
- Status: **implemented** in earlier Mini App runner work.
- Goal: show authoritative current question/answers in Mini App for opt-in `/ui` users.
- Likely files: Mini App frontend rendering logic, minimal state-load contract, bot/backend state adapter.
- Validation approach: manual QA + targeted tests for empty/expired state rendering.
- Non-goals: final result screen completeness.
- Risks: reopen race conditions and stale client cache assumptions.
- Implementation note: because Mini App assets are static and no dedicated backend API is introduced in this slice, snapshot delivery is embedded into `/ui` launch context from bot-side authoritative DB state.

### Slice 3 — answer submission + next transition
- Status: **implemented** in earlier Mini App runner work (minimal `sendData` transport and chat-confirmed transition).
- Goal: submit answers from Mini App and transition to next question safely.
- Likely files: answer submit handlers, Mini App submit UI state, dedupe/idempotency handling.
- Validation approach: stale/duplicate/out-of-order submission tests and manual Telegram QA.
- Non-goals: default UX switch away from `/quiz`.
- Risks: double-submit under poor network conditions.

### Slice 4 — progress + result screen
- Status: **implemented** in earlier Mini App runner work.
- Goal: add in-app progress indicators and final server-derived result view.
- Note: due to static hosting and no dedicated backend state-refresh API, users still reopen `/ui` to render refreshed authoritative snapshots after each submit.
- `/ui` resolution order: latest `in_progress` session is preferred; if none exists, latest `finished` session is used for server-derived completed/result screen.
- Likely files: Mini App progress/result components, backend result payload formatter.
- Validation approach: result consistency checks against server session data.
- Non-goals: `/stats` integration.
- Risks: mismatched client display vs server canonical score if mapping is wrong.

### Slice 5 — recovery/reopen hardening + polish
- Status: **implemented** in earlier Mini App runner work.
- Delivered: clearer `/ui` experimental messaging, safer reopen/recovery wording, strict answer payload parsing (`bool` rejected), and compact retry/fallback guidance in Mini App UI and bot replies.
- Validation approach: parser/state unit tests + regression checks + manual QA checklist updates.
- Remaining limitation: no dedicated state-refresh API; reopen `/ui` is still required for authoritative refresh.
- Non-goals preserved: default UX switch, `/stats` exposure, broad backend API expansion.

## Historical non-goals for this design phase
- No runtime code changes.
- No default UX switch from classic chat to Mini App.
- No `/stats` exposure in Mini App.
- No DB schema change required by this design document itself.

## Adaptive launch context profiles
- setup mode includes categories and setup payload.
- runner mode includes runner_state and omits categories.
- completed mode includes result runner_state and omits categories.
- completed mode now also attempts to include `setup_url` that points to a setup-context Mini App launch (with categories and optional `api_base_url`) when it fits URL limits.
- if completed `setup_url` cannot fit launch URL limits, frontend must not silently reload completed state; it shows explicit reopen `/ui` guidance.
- If URL is too long, compact runner/setup state is used; if still too long, /ui is rejected and user is sent to /quiz.


### Compact runner question URL profile (post-#133 fix)
- Runner `/ui` launch now prefers compact `runner_q` payload with short keys (`m,s,q,n,t,a,r,qt,o`) derived from server runner state.
- Compact payload includes only fields needed for rendering/submission and excludes correctness flags, score, stats, and categories.
- Fallback order for `mode=runner`: compact question payload -> compact progress-only `runner_state` (`compact_progress_only=true`) -> reject `/ui` if still too large.

- 2026-05-22 UX hardening: /ui при active in_progress показывает явный путь Continue + отдельную кнопку нового setup; после sendData бот присылает кнопку переоткрытия Mini App для следующего серверного шага/результата.

- Force setup path now carries explicit context markers (`force_setup=true`, `abandons_active_session=true`) so Mini App can warn users before replacing active attempt.

- 2026-05-23 setup completion update: after valid `quiz_setup`, bot creates session and sends a Mini App open button for the first authoritative question; it no longer auto-sends the first question in chat.

- 2026-05-23: Added narrow Mini App API (`GET /miniapp/state`, `POST /miniapp/answer`) authenticated by Telegram `initData`; Mini App now prefers in-window fetch progression and falls back to `sendData` on API failure/unavailability.
- 2026-05-23 polish follow-up (post-#140): Mini App keeps API in-window progression as primary UX, diagnostics are gated behind debug mode (`debug=1` or `context.debug=true`), and completed state now includes explicit in-app next actions (`Новая викторина`, optional close button).

- 2026-05-23 PR #137 fix: wired `MINI_APP_API_BASE_URL` into all `/ui` launch contexts (including compact runner payload), added CORS/OPTIONS + configured origin allowlist, and enforced configurable initData TTL in API handlers.

- API startup is now explicit opt-in: set `MINIAPP_API_ENABLED=true` together with `MINI_APP_API_BASE_URL` and `MINIAPP_API_ALLOWED_ORIGIN`. Without this, bot does not start the Mini App API server and Mini App stays on `sendData` fallback.

- 2026-05-24 stabilization: added authenticated `POST /miniapp/setup`, startup hydration via `GET /miniapp/state`, request timeouts/recoverable UI states, and post-answer feedback (`correct/incorrect`, correct option, explanation, `Далее`).

- 2026-05-24 follow-up for PR #143: startup hydration is now guarded for explicit setup launches (skipped in setup unless `hydrate_on_setup=true`) to prevent completed-result override after `Новая викторина`; feedback view now marks selected/correct options and renders explicit selected/correct answer text.

- 2026-05-24 follow-up after #144: setup submit now emits debug-safe setup status markers (`api_attempted/api_success/api_failed/fallback_sendData`), completed `Новая викторина` prefers in-place setup render, and setup API failures are recoverable without silent fallback.
