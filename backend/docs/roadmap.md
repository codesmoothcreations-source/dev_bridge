🚀 DevBridge — Master Build Blueprint (Backend)
What this is: the single source of truth for building the DevBridge FastAPI backend, top to bottom. Phases are ordered so nothing is blocked by missing dependencies. Each phase has steps, file paths, and an explicit "done when" checklist.

What this is not: the Flutter app. The mobile side is a separate blueprint. This one is backend only.

0. Workflow contract (read first)
We build phase by phase, not all at once.

You say: "Phase N" (or paste the phase section).

I return a self-contained coding-agent prompt for that phase containing:

Exact files to create or edit, with full content where the agent shouldn't guess.

The acceptance criteria copied from this blueprint.

The verification commands to run at the end.

Constraints the agent must not violate (e.g. "never use sync SQLAlchemy", "never store raw refresh tokens", "never compute scoring client-side").

You run the prompt, verify locally, then come back for the next phase.

No phase starts until the previous phase's "done when" checklist passes.

I will never bundle two phases into one prompt unless you ask. If a phase is large (like Phase 6 — Code Execution), I'll offer to split it.

1. Stack (locked — do not swap mid-build)
Layer	Choice
API	FastAPI (async)
ORM	SQLAlchemy 2.0 async + asyncpg
Migrations	Alembic (async env)
DB	PostgreSQL 16
Cache / rate-limit	Redis
Passwords	bcrypt (off-loop via asyncio.to_thread)
Tokens	JWT access + SHA-256 hashed opaque refresh/reset/OTP
Code execution	Judge0 CE (proxied — key never leaves the server)
Payments	Paystack (subscriptions only, not escrow)
Push	FCM (optional in V1 — notification inbox first, push later)
Email	SMTP (verify email, password reset, alerts)
Config	pydantic-settings + .env
Testing	pytest + pytest-asyncio + httpx.AsyncClient
Deployment	Docker (anywhere — Render / Railway / Fly / DigitalOcean)
Deliberately excluded from V1: Firebase. No Firestore, no Firebase Auth, no Firebase Functions. Auth is our own JWT. (The original brief mentioned Firebase; the Python route replaced it. That's the locked decision.)

2. Backend architecture at a glance
text
backend/
├── app/
│   ├── main.py                     # app factory, CORS, exception handlers, router mounts
│   ├── core/
│   │   ├── config.py               # settings, env loading
│   │   ├── database.py             # async engine, session, Base
│   │   ├── security.py             # bcrypt, JWT, SHA-256 token helpers
│   │   ├── enums.py                # all enums (single source of truth)
│   │   ├── exceptions.py           # AppError tree + handler
│   │   ├── deps.py                 # get_db, CurrentUser, require_roles
│   │   └── registry.py             # imports every model so Base.metadata sees them
│   │
│   ├── modules/                    # feature modules (one folder per feature)
│   │   ├── auth/
│   │   ├── users/
│   │   ├── cohorts/
│   │   ├── content/                # tracks, topics, drops, tests
│   │   ├── execution/              # Judge0 proxy + cache
│   │   ├── attempts/
│   │   ├── scoring/                # Rep, Rank, Streak
│   │   ├── radar/                  # Weak-Topic Radar
│   │   ├── alerts/                 # off-track detection
│   │   ├── solutions/              # gallery + Best Answer
│   │   ├── subscriptions/          # Paystack + state machine
│   │   ├── notifications/
│   │   ├── admin/
│   │   └── arenas/                 # V2 stub only
│   │
│   ├── domain/                     # pure Python, no FastAPI, no SQLAlchemy imports
│   │   ├── radar.py
│   │   ├── offtrack.py
│   │   ├── scoring.py
│   │   └── gating.py
│   │
│   └── services/                   # external I/O wrappers (judge0, paystack, smtp, fcm)
│
├── alembic/
│   ├── env.py                      # async env
│   └── versions/
├── tests/
│   ├── unit/                       # domain tests (pure Python, no DB)
│   └── integration/                # httpx against a test DB
├── scripts/                        # seeds, generators, exports
├── alembic.ini
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
The one rule that keeps this maintainable: app/domain/ imports nothing from FastAPI or SQLAlchemy. radar.py and offtrack.py are plain functions you can pytest with zero infrastructure. Everything else is plumbing around them.





3. Conventions (apply to every phase)
All endpoints are async def. Never block the event loop. bcrypt runs via asyncio.to_thread. SMTP, Judge0, Paystack, FCM all go through httpx.AsyncClient.

All DB access uses AsyncSession. No sync SQLAlchemy, ever.

All errors are AppError subclasses (NotFoundError, ConflictError, ForbiddenError, ValidationError, etc.). One exception handler in main.py maps them to JSON with {code, message, details}.

All enums live in core/enums.py. Never redeclare an enum inside a module.

All model imports go through core/registry.py. If a model isn't registered, Base.metadata won't see it and migrations will skip it.

Every model has created_at and updated_at (timezone-aware UTC). Soft deletes use deleted_at where needed.

UUIDs for primary keys (not auto-increment) — except sequential number columns for human-facing IDs (receipts, statements if needed later).

Token discipline: access tokens = JWT (short-lived, e.g. 15 min). Refresh / reset / OTP tokens = random 32-byte URL-safe strings stored as SHA-256 hashes in the DB. Never store raw tokens.

Role checks go through require_roles(...) — a dependency, never an inline if user.role == ... in route handlers.

No secrets in code. Everything from .env via core/config.py.

Every admin action writes an audit_logs row. This is non-negotiable (from the FarmConnect pattern — same rule applies here).

Domain logic is unit-tested before any route touches it. If radar.py has no test, the phase isn't done.

Phase 0 — Foundation & skeleton
Goal: the repo runs, DB connects, settings load, main.py boots a /health endpoint. No features yet.

Steps

0.1 — Create the folder tree above. Empty __init__.py in every Python package.

0.2 — requirements.txt locked to the stack table.

0.3 — .env.example with: DATABASE_URL, REDIS_URL, JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_TTL_MIN, JUDGE0_URL, JUDGE0_KEY, PAYSTACK_SECRET, SMTP_*, FCM_*, ENVIRONMENT.

0.4 — core/config.py — Settings(BaseSettings) with _env_file anchored to repo root, NoDecode on list fields (origins), lru_cache singleton.

0.5 — core/database.py — async engine, AsyncSessionLocal, Base = declarative_base(), session dependency.

0.6 — core/enums.py — every enum: Role, Track, Tier, DropType, DropStatus, AttemptPhase, AttemptStatus, SubscriptionPlan, SubscriptionStatus, AlertSeverity, AlertStatus, AlertResolution, NotificationType, ExecutionPhase, VoteOutcome.

0.7 — core/exceptions.py — AppError tree + one handler.

0.8 — core/security.py — bcrypt hash/verify (off-loop), JWT create/verify, SHA-256 token helpers.

0.9 — core/deps.py — get_db, get_current_user (placeholder that decodes JWT), require_roles.

0.10 — core/registry.py — empty for now; the file that will import all models. Add the import block as a comment so future phases know to add to it.

0.11 — main.py skeleton — FastAPI(title="DevBridge"), CORS from settings, exception handler, /health returning {"status": "ok"}. No routers mounted yet.

0.12 — alembic.ini + alembic/env.py (async env). First migration comes in Phase 1.

0.13 — pytest.ini / pyproject.toml — pytest-asyncio mode = auto.

✅ Done when

uvicorn app.main:app --reload boots and GET /health returns {"status": "ok"}.

python -c "from app.core.config import settings; print(settings)" prints config with no secret errors.

python -c "from app.core.enums import Role; print(list(Role))" prints the enum.

pytest runs (zero tests OK for now, but the runner works).

Phase 1 — Auth models + baseline migration
Goal: every auth table exists in Postgres, one migration captures the whole baseline.

Steps

1.1 — modules/auth/models.py:

UserCredential — id (UUID), email (unique, indexed), password_hash, email_verified (bool), role (Role enum), is_active, failed_login_attempts, locked_until, created_at, updated_at.

RefreshToken — id, user_id (FK), token_hash (unique), family_id, expires_at, revoked_at, replaced_by, created_at.

OTPCode — id, user_id (FK), purpose (enum), code_hash, expires_at, consumed_at, created_at.

PasswordResetToken — id, user_id (FK), token_hash, expires_at, consumed_at, created_at.

1.2 — Add the four models to core/registry.py.

1.3 — Generate Alembic baseline: alembic revision --autogenerate -m "auth baseline".

1.4 — Inspect the generated migration. Confirm: enums created, indexes on email, token_hash, FK constraints present.

1.5 — alembic upgrade head.

✅ Done when

alembic upgrade head succeeds on a fresh DB.

\dt in psql shows the 4 auth tables.

alembic downgrade base && alembic upgrade head succeeds cleanly.

pytest still passes (add a trivial model import test).

⚠️ Parked blocker: if Postgres auth fails (wrong DATABASE_URL / password), fix .env before running the migration. Do not "work around" it with a different DB — the whole stack depends on PG 16.

Phase 2 — Auth endpoints
Goal: register, login, refresh, logout, verify-otp, forgot-password, reset-password all work end to end.

Steps

2.1 — modules/auth/schemas.py — Pydantic request/response models for every endpoint.

2.2 — modules/auth/service.py — bcrypt hash/verify, JWT issue, refresh rotation (rotate on use; reuse of revoked token ⇒ kill entire token family), lockout after N failed attempts, OTP verify, password reset flow.

2.3 — modules/auth/router.py — the 7 endpoints, all async def, all wrapped in AppError handling.

2.4 — Mount the router in main.py (this is the first router mount — the rest come in later phases).

2.5 — Unit tests: tests/unit/test_auth_service.py — hash/verify, token rotation, reuse detection, lockout.

2.6 — Integration tests: tests/integration/test_auth_api.py — httpx async client against test DB.

✅ Done when

POST /auth/register creates a user (email + password, role defaults to learner).

POST /auth/login returns {access_token, refresh_token, user}.

POST /auth/refresh rotates and returns a new pair.

Reusing a revoked refresh token kills the whole family — proven by test.

POST /auth/verify-otp marks email_verified = true.

POST /auth/forgot-password → POST /auth/reset-password works end to end (SMTP stub or real).

Lockout after 5 failed logins → 6th returns 429 or 403 with a locked message.

All tests pass.

Phase 3 — Profiles + Cohorts
Goal: learners have a profile; mentors own cohorts; join code flow works.

Steps

3.1 — modules/users/models.py — UserProfile (user_id FK, display_name, avatar_url, bio, created_at, updated_at).

3.2 — modules/cohorts/models.py — Cohort (id, mentor_id FK, name, join_code unique, created_at) and CohortMember (cohort_id, learner_id, joined_at, composite PK).

3.3 — Register both in core/registry.py.

3.4 — Alembic migration: alembic revision --autogenerate -m "profiles and cohorts" → review → upgrade.

3.5 — Endpoints:

GET /me — profile + role + rep + rank + streak (stubs for rep/rank/streak until Phase 7).

PATCH /me — update display name, bio, avatar_url.

POST /cohorts (mentor only) — create cohort, generate join_code.

POST /cohorts/join (learner only) — join by join_code.

GET /cohorts/{id} — cohort detail (mentor of that cohort OR admin).

GET /cohorts/{id}/members — member list (same permission).

3.6 — Role guards: require_roles(Role.mentor) on create; require_roles(Role.learner) on join; cohort-scoped access enforced in queries, not just in the route.

✅ Done when

Register → login → GET /me returns profile.

Mentor creates cohort → learner joins with code → both see each other's membership.

A learner cannot join a cohort they're not invited to via ID (join is by code only).

A mentor cannot read a cohort they don't own.

Migration up/down/up succeeds.






Phase 4 — Content models (Tracks, Topics, Drops, Tests)
Goal: the entire challenge content layer exists in the DB. No CRUD endpoints yet.

Steps

4.1 — modules/content/models.py:

Track — id, language (Track enum, unique), display_name, is_active.

Topic — id, track_id (FK), name, slug (unique per track).

Drop — id, track (Track enum), tier (Tier enum), type (DropType enum), title, prompt_md, starter_code, reference_solution, rep_reward (int), time_limit_sec (int, default 300), status (DropStatus enum), created_by (FK user), created_at, updated_at.

DropTest — id, drop_id (FK), kind (sample | hidden), name, input, expected_output, position (int), created_at.

DropTopicTag — drop_id, topic_id, composite PK.

4.2 — Register all four in core/registry.py.

4.3 — Migration: alembic revision --autogenerate -m "content models" → review → upgrade.

4.4 — Constraint check: rep_reward derived from tier via domain function (see Phase 7) — store the value now, compute on write later.

✅ Done when

Tables exist with FKs and indexes.

A drop can have multiple tests (sample + hidden) and multiple topic tags.

Migration up/down/up succeeds.

pytest model import test still passes.

Phase 5 — Content CRUD (admin endpoints)
Goal: admin can create, update, publish, archive Drops. Learners can list published Drops (read-only). No execution yet.

Steps

5.1 — modules/content/schemas.py — Drop create/update/read, Test create/update, Topic create, Track read.

5.2 — modules/content/service.py — business rules: draft → published → archived transitions; cannot edit tests of a published drop without re-publishing; rep_reward computed from tier on create.

5.3 — modules/content/router.py:

Admin: POST /admin/tracks, POST /admin/topics, POST /admin/drops, PATCH /admin/drops/{id}, POST /admin/drops/{id}/publish, POST /admin/drops/{id}/archive, POST /admin/drops/{id}/tests.

Public: GET /drops (filter by track, tier, topic; only published), GET /drops/{id} (only published; hidden tests NOT returned).

5.4 — Critical rule: the public drop response includes sample_tests but never hidden_tests. Enforced by response schema, not by hiding fields.

5.5 — Audit: every admin content write calls audit_logs (the model comes in Phase 13 — for now, a stub service that logs to console; real writes land when the model exists).

✅ Done when

Admin creates a Drop → publishes → GET /drops shows it.

Learner GET /drops/{id} returns sample_tests and not hidden_tests (proven by response assertion).

Non-admin POST /admin/* returns 403.

Draft drops are invisible to learners.

alembic upgrade head still clean.

Phase 6 — Code execution (Judge0 proxy)
Goal: the backend can execute code against test cases via Judge0, with caching and human-readable error mapping.

Steps

6.1 — services/judge0.py — Judge0Client wrapping httpx.AsyncClient; submit + poll (or wait=true), parse stdout/stderr/compile output, return a normalized result object.

6.2 — modules/execution/models.py — ExecutionCache (id, code_hash, language, test_set_hash, result_json, created_at, unique on the triple).

6.3 — Migration: execution cache table.

6.4 — modules/execution/service.py:

Compute code_hash = sha256(code + language + test_set_hash).

Cache hit → return cached result, no Judge0 call.

Cache miss → call Judge0, store, return.

Error mapping: IndexError, SyntaxError, NameError, TypeError, ZeroDivisionError, Timeout, MemoryError → human-readable string in feedback field.

Rate-limit handling: on 429 from Judge0, retry with backoff up to N times; on final failure return a friendly ExecutionUnavailable error.

6.5 — Endpoint: POST /execution/run (auth required) — body {language, source_code, tests: [{input, expected}]}. Returns normalized per-test results. This is used by both the Sample-Test run and the submission run.

6.6 — Unit tests: test_judge0_client.py with respx mocking Judge0 responses.

6.7 — Integration test: one real Judge0 call (skip if JUDGE0_KEY missing).

✅ Done when

POST /execution/run with a valid Python snippet + one test returns passed: true.

Same call twice → second call hits cache (proven by Judge0 call count).

Syntax error returns status: error with a human-readable feedback.

Timeout returns status: timeout.

Judge0 key is never in the response and never logged.

Tests pass.

⚠️ Split offer: if this phase feels large, I can split into 6a (client + cache + service) and 6b (endpoint + tests). Say the word.

Phase 7 — Attempts + scoring (Rep, Rank, Streak)
Goal: every submission becomes an immutable Attempt, and Rep/Rank/Streak update correctly.

Steps

7.1 — modules/attempts/models.py:

Attempt — id, learner_id (FK), drop_id (FK), phase (AttemptPhase enum), submitted_code, status (AttemptStatus enum), results_json, score (float), rep_awarded (int), created_at, evaluated_at.

AttemptTopicScore — id, attempt_id (FK), topic_id (FK), score (float).

7.2 — modules/scoring/models.py — LearnerStats (learner_id PK, total_rep, rank, current_streak, longest_streak, last_solve_at) OR compute on the fly. Decision: store it — streaks are cheap to store and expensive to compute. LearnerStats updated on every successful submission.

7.3 — modules/domain/scoring.py — pure functions:

rep_for_tier(tier) -> int — Tier 1=10, 2=25, 3=60, 4=150, 5=400.

rank_for_rep(rep) -> Rank — the 6-rank table from the blueprint.

apply_streak(current_streak, last_solve_at, now) -> new_streak — same-day = unchanged, yesterday = +1, older = reset to 1.

7.4 — Register models → migration.

7.5 — modules/attempts/service.py:

run_sample_tests(learner, drop, code) → calls execution service with drop.sample_tests; returns per-test result; does not write Attempt (sample runs are not scored).

submit_attempt(learner, drop, code) → calls execution service with drop.hidden_tests; creates Attempt; if passed: award rep (first solve full, repeat 10%), update LearnerStats, write AttemptTopicScore per topic (computed from per-test pass rate × topic weight — V1: equal weight per tag).

7.6 — Endpoints:

POST /drops/{id}/run — sample tests (auth required, subscription check deferred to Phase 11).

POST /drops/{id}/submit — hidden tests + Attempt creation.

GET /attempts/me — own attempt history.

GET /attempts/{id} — own attempt detail (or mentor/admin with permission).

7.7 — Unit tests: test_scoring.py — rep table, rank table, streak transitions (today, yesterday, gap, first solve).

7.8 — Integration: submit a passing and a failing attempt; verify Rep + Rank + Streak update.

✅ Done when

First-pass submission awards full rep; repeat pass awards 10%.

Failing submission does not award rep and does not break streak logic incorrectly.

Streak: solve today + yesterday → +1; skip a day → reset to 1.

GET /me now returns real rep, rank, current_streak.

Attempt is immutable once evaluated (attempt edit endpoint doesn't exist).

All tests pass.

Phase 8 — Weak-Topic Radar
Goal: per-learner, per-topic rolling proficiency, plus decay detection. This is the product's intelligence layer.

Steps

8.1 — domain/radar.py — pure functions:

proficiency(scores: list[(score, tier, age_days)]) -> float — the EMA formula: w = 0.5^(age/14) * (1 + 0.5*(tier-1)), proficiency = Σ(score*w)/Σ(w).

decay_flag(current, peak_30d, last_attempt_age_days) -> bool — current < peak_30d - 15 AND last_attempt_age_days >= 7.

focus_areas(proficiencies: dict[topic_id, Prof]) -> list[topic_id] — top 2–3 weakest, decayed topics included.

8.2 — Unit tests first (test_radar.py) — empty, single, recency matters, difficulty matters, decay triggers, decay does not trigger. Pass these before touching the DB.

8.3 — modules/radar/models.py — TopicProficiency (id, learner_id, topic_id, proficiency, peak_30d, decay_flag, last_attempt_at, updated_at, unique (learner_id, topic_id)).

8.4 — Migration.

8.5 — modules/radar/service.py — on every scored attempt (hook into Phase 7's submit path): recompute proficiency for each tagged topic using that learner's last N attempts (N=20 rolling window), update peak_30d, recompute decay_flag.

8.6 — Endpoints:

GET /radar/me — learner's Focus Areas (simplified view: weak topics + suggested next drops).

GET /radar/{learner_id} — full radar chart data (mentor of that learner's cohort OR admin).

8.7 — Permission check: mentor can only read radar for learners in their cohorts.

✅ Done when

Solving a topic 3× raises its proficiency; getting it wrong lowers it.

A topic strong 2 weeks ago and never attempted since → decay_flag = true.

A topic strong yesterday and attempted today correctly → decay_flag = false.

Learner sees only their own Focus Areas.

Mentor sees full chart for cohort members only.

pytest tests/unit/test_radar.py passes with zero DB.

Phase 9 — Off-track detection + Alerts
Goal: four rules detect at-risk learners; alerts are created, surfaced to mentors, and resolvable.

Steps

9.1 — domain/offtrack.py — pure functions:

evaluate_rules(signals) -> list[RuleFired] where signals = {days_since_last_submission, weak_topic_count, weekly_submission_ratio, consecutive_failures}.

severity(rules) -> MEDIUM | HIGH — 1 rule = MEDIUM, 2+ = HIGH.

9.2 — Unit tests first (test_offtrack.py) — each rule fires independently, combined severity works, no false positives.

9.3 — modules/alerts/models.py — Alert (id, learner_id, cohort_id, rule, severity, status (AlertStatus), resolution (AlertResolution), resolved_by, resolved_at, created_at, metadata_json).

9.4 — Migration.

9.5 — modules/alerts/service.py:

evaluate_learner(learner_id) — gathers signals, runs rules, deduplicates (no duplicate alert for the same rule within 24h), creates Alert with severity, triggers a notification (Phase 12 stub for now — console log until then).

resolve_alert(alert_id, mentor_id, resolution) — role check, sets fields, writes audit log.

run_nightly_sweep() — job function that evaluates every active learner (V1: callable via a /admin/alerts/sweep admin endpoint; cron wiring comes in Phase 16).

9.6 — Hook into Phase 7 submit path: after scoring, call evaluate_learner for that learner (so rules R2 and R4 fire on submit, not just nightly).

9.7 — Endpoints:

GET /alerts/me — learner's own open alerts (so the nudge is transparent).

GET /alerts?cohort_id= — mentor's alert queue (own cohorts only).

POST /alerts/{id}/resolve — mentor resolves; resolution ∈ {contacted, escalated, dismissed}.

✅ Done when

A learner with 7 days inactivity → R1 fires → Alert created.

A learner with ≥2 weak topics → R2 fires.

A learner with 3+ alerts → severity HIGH.

Same rule doesn't re-fire within 24h.

Mentor sees only their cohorts' alerts.

Learner sees their own open alerts (why-flagged transparency).

Resolution persists and clears the learner's alert view.

pytest tests/unit/test_offtrack.py passes.

Phase 10 — Solutions gallery + Best Answer
Goal: after a learner's first successful solve, they can view and vote on others' solutions.

Steps

10.1 — modules/solutions/models.py:

Solution — id, drop_id (FK), author_id (FK), code, best_answer_votes (int default 0), is_hidden (bool default false), created_at.

SolutionVote — id, solution_id (FK), drop_id (FK), voter_id (FK), created_at, unique (drop_id, voter_id) (one vote per learner per drop — matches CodeWars).

10.2 — Migration.

10.3 — modules/solutions/service.py:

list_solutions(drop_id, viewer) — reject if viewer has not passed the drop (check Attempts table).

create_solution(drop_id, author, code) — requires pass.

vote(drop_id, solution_id, voter) — requires pass; unique per (drop, voter); insert vote, increment solution count in same transaction; voting a different solution later flips the vote.

hide(solution_id) — admin only; sets is_hidden; audit-logged.

10.4 — Endpoints:

GET /drops/{id}/solutions

POST /drops/{id}/solutions

POST /drops/{id}/solutions/{sid}/vote

POST /admin/solutions/{sid}/hide

10.5 — Ordering: best_answer_votes DESC, created_at ASC.

✅ Done when

Learner who hasn't passed the drop gets 403 on listing solutions.

After pass, listing works and sorted correctly.

One vote per learner per drop — enforced by DB unique constraint (proven by test on duplicate insert).

Voting a second solution flips the vote (old vote removed, count decremented, new incremented).

Admin hide works and is audited.

Phase 11 — Subscriptions + Paystack + gating
Goal: weekly / monthly / semester plans with a real state machine; gating enforced at the data layer, not just route checks.

Steps

11.1 — domain/gating.py — pure state machine:

next_status(current_status, event, now) -> SubscriptionStatus — events: payment_succeeded, renewed, grace_expired, cancelled.

can_access_tier(subscription, tier) -> bool — Tier 1–2 always; Tier 3–5 require active or grace.

can_access_track(subscription, track) -> bool — V1: one track free, all tracks with active subscription. (Confirm policy with product — default: all tracks allowed, tiers gated.)

11.2 — Unit tests (test_gating.py).

11.3 — modules/subscriptions/models.py:

Plan — id, name (SubscriptionPlan enum), duration_days, price_kobo, is_active.

Subscription — id, learner_id, plan, status (SubscriptionStatus), starts_at, ends_at, grace_until, payment_ref, created_at, updated_at.

11.4 — Migration. Seed the three plans (script lands in Phase 15, but a one-line seed in the migration is fine).

11.5 — services/paystack.py — initialize_transaction, verify_transaction, webhook signature verify.

11.6 — modules/subscriptions/service.py:

start_subscription(learner, plan) → creates Paystack transaction → returns auth URL.

verify_payment(ref) → verifies with Paystack → transitions subscription to active → sets ends_at and grace_until (ends_at + 3 days).

webhook_handler(payload, signature) → verify signature → process charge.success → idempotent update.

expire_due() — job function: any active subscription past grace_until → expired.

11.7 — Gating enforcement:

modules/content/service.py — list_drops and get_drop apply gating: Tier 3–5 drops only returned to active/grace subscribers. This is in the service layer, not the router — so no endpoint can bypass it.

modules/execution/service.py — same check before executing a hidden test for a Tier 3–5 drop.

A lapsed learner calling POST /drops/{id}/submit on a Tier 4 drop gets 403 SubscriptionRequired — proven by test.

11.8 — Endpoints:

GET /plans

POST /subscriptions/start

POST /subscriptions/verify

POST /subscriptions/webhook (Paystack, no auth, signature-verified)

GET /subscriptions/me

✅ Done when

Full payment flow works against Paystack test keys.

Webhook is idempotent (same payment_ref twice → no double extension).

Grace period keeps access for 3 days after ends_at.

After grace, Tier 3–5 drop fetch returns 403 even with a valid JWT (gating at data layer, not just UI).

expire_due() transitions lapsed subscriptions to expired.

test_gating.py passes.

Phase 12 — Notifications + FCM
Goal: notification inbox + FCM push. Inbox first, push second (push is optional in V1).

Steps

12.1 — modules/notifications/models.py:

Notification — id, user_id, type (NotificationType), title, body, data_json, read_at, created_at.

DeviceToken — id, user_id, fcm_token (unique), platform, last_seen_at.

12.2 — Migration.

12.3 — services/fcm.py — send_push(user_id, title, body, data) — wraps FCM HTTP v1; no-op if FCM_* not configured (keeps local dev clean).

12.4 — modules/notifications/service.py — notify(user_id, type, title, body, data) → writes Notification row + calls fcm.send_push. Called from: off-track alert creation (Phase 9), session reminders (future Arena), subscription expiry warnings.

12.5 — Endpoints:

GET /notifications/me — paginated, newest first.

POST /notifications/{id}/read

POST /notifications/read-all

POST /devices/register — learner registers FCM token.

DELETE /devices/{token} — logout unregisters.

12.6 — Wire alert creation from Phase 9 to call notify (mentor gets alert_mentor, learner gets off_track_nudge).

✅ Done when

Alert creation produces a Notification row.

GET /notifications/me returns them, unread count correct.

Registering a device token works; duplicate token is idempotent.

If FCM env vars are absent, notifications still write to DB and no errors occur.

Tests pass.

Phase 13 — Admin analytics + audit logs
Goal: admin can see department-level analytics and every admin action is audited.

Steps

13.1 — modules/admin/models.py — AuditLog (id, actor_id, action, entity_type, entity_id, metadata_json, ip_address, created_at).

13.2 — Migration.

13.3 — services/audit.py — audit(actor_id, action, entity_type, entity_id, metadata=None) — single write path. Retrofitted into every admin endpoint from Phases 5, 10, 11.

13.4 — modules/admin/service.py — analytics queries:

Weekly active learners (learners with ≥1 submission in last 7 days).

Subscribed vs total learners.

Pass rate by track, by tier.

Off-track rate per cohort + resolution rate.

Topics with lowest average proficiency (curriculum feedback).

13.5 — Endpoints (admin only):

GET /admin/analytics/overview

GET /admin/analytics/tracks

GET /admin/analytics/cohorts

GET /admin/audit-logs?actor=&action=&entity_type=&from=&to=

13.6 — Every admin GET of PII/analytics also writes an audit row (action='view', entity_type='analytics').

✅ Done when

Every admin write from earlier phases now writes an audit_logs row (spot-check 3 endpoints).

Admin analytics return real numbers.

Non-admin gets 403 on /admin/*.

Audit log query filters work.

Phase 14 — Arena (V2 stub only)
Goal: schema exists so V2 doesn't need a destructive migration. Do not build the engine.

Steps

14.1 — modules/arenas/models.py — Arena (id, track, tier, starts_at, ends_at, status (ArenaStatus enum), drop_ids JSONB) and ArenaParticipant (arena_id, learner_id, score, rank, joined_at, submitted_at).

14.2 — Migration.

14.3 — Optional admin endpoint POST /admin/arenas to create a scheduled arena (no join/run/leaderboard logic — returns 501 Not Implemented if called for a live session).

14.4 — Note in code: "V2 — full engine deferred."

✅ Done when

Tables exist, migration clean.

No arena logic is executed anywhere; attempting POST /arenas/{id}/join returns 501 with a clear message.

Phase 15 — Seeds + scripts
Goal: the app feels alive on first boot — 10–15 drops per track, topics, plans, an admin user.

Steps

15.1 — scripts/seed_drops.py — reads scripts/data/drops/{cpp,python,php,web}.json and inserts Tracks → Topics → Drops → DropTests. Idempotent (upsert by title + track).

15.2 — scripts/seed_plans.py — the three plans.

15.3 — scripts/create_admin.py — --email --password CLI; creates UserCredential with role=admin, email_verified=true.

15.4 — scripts/data/drops/*.json — 10–15 real drops per track with sample + hidden tests. This is real content work — budget an afternoon.

15.5 — scripts/gen_hidden_tests.py — helper for generating edge-case inputs for a reference solution.

15.6 — scripts/export_analytics.py — CSV export for the admin analytics (mirrors Phase 13 endpoints).

✅ Done when

Fresh DB + python scripts/seed_drops.py → GET /drops?track=python returns ≥10 drops.

python scripts/create_admin.py --email a@b.c --password x → admin can log in.

Seeding twice does not duplicate.

Phase 16 — Docker + deployment
Goal: the backend runs in Docker anywhere; env-driven config; health checks; a repeatable deploy.

Steps

16.1 — Dockerfile — multi-stage: python:3.12-slim, install deps, copy app, uvicorn app.main:app --host 0.0.0.0 --port 8000.

16.2 — docker-compose.yml — api, db (PG 16), redis. Named volumes for PG data.

16.3 — entrypoint.sh — alembic upgrade head then uvicorn ....

16.4 — Healthcheck in compose (GET /health).

16.5 — .env.production.example — production-only settings.

16.6 — docs/deploy.md — one-page deploy: how to push, how to migrate, how to run seeds.

16.7 — Cron / scheduler wiring — pick one: (a) APScheduler in-process for nightly expire_due + run_nightly_sweep, or (b) a /admin/jobs/run endpoint called by an external cron. Decision pending — recommend (b) for V1 (simpler, no in-process scheduler surprises).

✅ Done when

docker compose up --build → API healthy, DB migrated, Redis reachable.

Container boots with no manual steps after .env is set.

docs/deploy.md lets a stranger deploy without asking questions.

Phase 17 — Final: main.py full mounts + smoke tests
Goal: mount every router, turn on every exception handler, run the full smoke suite.

Steps

17.1 — main.py — mount all routers under /auth, /me, /cohorts, /drops, /attempts, /execution, /radar, /alerts, /solutions, /plans, /subscriptions, /notifications, /devices, /admin, /arenas. Version prefix /api/v1 (decide once; recommend /api/v1).

17.2 — Exception handler wires every AppError subclass to {code, message, details}.

17.3 — OpenAPI tags per router for a clean /docs.

17.4 — tests/integration/test_smoke.py — one happy-path test per feature (register → login → get drop → submit → check rep → check radar → check alert queue).

17.5 — docs/api-contract.md — human-readable endpoint list for the Flutter team.

✅ Done when

GET /docs shows every route, tagged.

pytest tests/integration/test_smoke.py passes against Docker Compose.

The Flutter team can build against /docs without asking a single question.

Parked blockers & risks (watch these)
Risk	Impact	Mitigation
Judge0 free-tier rate limits	Execution 429s during demo	Cache keyed on code hash (Phase 6); batch tests per call; queue offline submissions
Paystack test-vs-live keys confusion	Subscriptions silently fail	Separate PAYSTACK_SECRET_TEST / _LIVE; refuse to boot if ENVIRONMENT=production and test key is set
Postgres password auth (carried over)	Blocks Phase 1 migration	Fix .env before Phase 1; document in docs/setup.md
Hidden tests leaking in API responses	Cheatable drops	Enforce via response schema (DropPublic excludes hidden_tests); integration test asserts absence
Gating bypass via direct API	Paid-tier content leaks	Gating in service layer, not router; integration test with lapsed JWT
Streak timezone drift	Fair streaks break for international students	Server timezone = Africa/Accra for V1; document
Arena scope creep	V2 engine bleeds into V1	Arena phase is stub only — reject PRs that add join/run logic