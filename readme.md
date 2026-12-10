DevBridge — Product & Logic Model (v1.0)
1. Platform Thesis
Learning to code on a phone is broken when it's passive video. DevBridge makes it active: bite-sized coding challenges ("Code Drops") that learners solve in an in-app editor, run against real test cases via an online compiler, and submit for instant pass/fail feedback — the same tight loop as CodeWars, rebuilt mobile-first. On top of that loop sits a mentorship layer: Weak-Topic Radar surfaces struggling concepts, off-track detection flags at-risk learners to their mentor, and subscriptions gate premium tracks. Anyone can sign up with an email — no campus domain required. The CodeWars-style loop is the engine; the Radar and mentorship layer are the product.

2. Terminology (glossary — locked, do not drift)
Term	Meaning	CodeWars analogue (do NOT use)
Drop	A single coding challenge	"Kata"
Tier	Difficulty 1–5 (1 = easiest)	"kyu"
Rep	Points earned by solving	"Honor"
Rank	Overall title from total Rep	"Rank/dan"
Streak	Consecutive days with ≥1 solve	—
Trail	Curated sequence of Drops	"Kata collection"
Track	Language (C++, Python, PHP, Web)	"Language"
Sample Tests	Visible tests, run anytime	"Sample tests"
Hidden Tests	Full suite, run on submit only	"Full test suite"
Solution Gallery	Others' solutions, unlocked after first pass	"Solutions"
Best Answer	Upvote for the clearest solution	"Best Practice"
Arena	Live timed session (V2)	"Kumite"
Cohort	Group of learners under a mentor	—
Scratchpad	Free-form code runner, no scoring	—
Rule: the word "kata" never appears in the app, the DB, or the codebase.

3. Actors
LEARNER — signs up with any email; solves Drops, earns Rep, joins a Cohort

MENTOR — promoted by Admin; owns one or more Cohorts; reviews Radar + alerts

ADMIN — platform owner / lecturer; manages Drops, Tiers, Cohorts, roles; audit-logged

Signup is open (email + password or Google OAuth). Email verification required. No campus domain check. Mentor role is granted by Admin (apply or invite). Admin is the only role that can promote.

4. Value Pillars
ACTIVE PRACTICE — every session ends with code that ran and tests that passed or failed

REAL COMPILER — online execution (Judge0/Piston-class service), stdout/stderr mapped to human feedback

MOBILE-FIRST EDITOR — syntax highlighting, quick-symbol toolbar ({ } ; ( ) < >), 10–15 line cap

INSTANT FEEDBACK — Sample Tests freely, Hidden Tests on submit, per-test pass/fail breakdown

COMMUNITY SOLUTIONS — after first pass, view and upvote others' Best Answers

PROGRESSION — Rep, Rank, Streak, Tiers — visible, earned, never bought

WEAK-TOPIC RADAR — per-topic rolling proficiency, shown to learner and mentor

OFF-TRACK DETECTION — automatic, transparent, mentor-resolved

SUBSCRIPTION GATING — weekly / monthly / semester, enforced at the data layer

OFFLINE-FIRST CACHE — Drops readable and attemptable offline; execution syncs on reconnect

5. Core Flows
Learner
Sign up with email → verify → role = learner

Pick a Track (C++ / Python / PHP / Web) → pick a Tier to start (default Tier 1)

Browse Drop feed — filter by Track, Tier, topic tag

Open a Drop → read prompt + examples → write code in editor

Tap Run → Sample Tests execute → see per-test pass/fail

Tap Submit → Hidden Tests execute → verdict:

passed → Rep awarded, Streak updated, Solution Gallery unlocked

failed → per-test breakdown shown, retry allowed

After passing → browse Solution Gallery → upvote one Best Answer per Drop

Optional: open Scratchpad → free-form code, run only, no scoring

Check Focus Areas (simplified Radar) → suggested next Drops

Join a Cohort via mentor's code → visible to mentor's radar

Mentor
Apply / invited by Admin → role = mentor

Create Cohort → share join code with learners

Dashboard: cohort members → per-learner Radar chart, Rep, Streak, Tier progress

Alert queue — off-track learners, sorted by severity

Open learner → weak topics, recent attempts, trend, solution activity

Resolve alert: contacted / escalated / dismissed — logged

Optional: propose new Drops for review (Admin publishes)

Admin
Manage roles (promote learner → mentor)

Author Tracks, Tiers, Drops, test cases, Trails

Moderate Solution Gallery (flag/hide abusive entries)

Department analytics: adoption, off-track rate, pass rate by topic

Every action → audit_logs row (including PII views)

6. The Code Drop Model (KEY)
The atomic unit. Everything else hangs off this.

text
Drop
  id
  track          → cpp | python | php | web
  tier           → 1..5
  topic_tags[]   → e.g. ["loops", "arrays", "pointers"]
  type           → fill_blank | fix_bug | write_fn | write_class
  title, prompt_md, examples[]
  starter_code
  reference_solution
  sample_tests[]  ← visible, runnable freely
  hidden_tests[]  ← run on submit only
  time_limit_sec  ← default 300 (soft; only counts in Arena)
  rep_reward      ← derived from tier (see §7)
  status          → draft | published | archived
text
Attempt
  id, learner_id, drop_id
  submitted_code
  phase         → sample | submission
  status        → queued | executing | passed | failed | error | timeout
  results[]     → per test: { name, input, expected, actual, passed, runtime_ms }
  score         → passed_tests / total_tests × 100
  topic_scores{}→ { loops: 100, arrays: 60 }   ← feeds Radar
  rep_awarded   → 0 on repeat solves (see §7)
  created_at, evaluated_at
Attempt lifecycle

text
created → queued → executing → evaluated
                                  ├── passed
                                  ├── failed
                                  ├── error     (compile/runtime)
                                  └── timeout   (hard cap 10s per test)
                                       ↓
                              scored → topic_scores written → Radar update
Rules

An Attempt is immutable once evaluated. Retries create a new Attempt.

Sample Tests never award Rep and never write to the Radar — they're for the learner.

Only a submission attempt with passed counts toward Rep, Streak, and Radar.

First successful solve of a Drop = full Rep. Repeat solves = 10% Rep, no Radar weight.

Offline: Drops cached; submission attempts queue locally and execute on reconnect.

7. Progression & Ranking (CodeWars-style, mobile-simple)
Rep per Drop by Tier (first solve only):

Tier	Rep	Label
1	10	Foundation
2	25	Apprentice
3	60	Practitioner
4	150	Advanced
5	400	Master
Rank from total Rep:

Rank	Rep range
Novice	0–99
Apprentice	100–299
Practitioner	300–699
Adept	700–1,499
Expert	1,500–2,999
Master	3,000+
Streak — one solved Drop per calendar day (server timezone = Africa/Accra for consistency). Breaks at midnight. Displayed on profile and mentor dashboard.

Tier unlock rule — a learner can attempt any Tier they like (CodeWars-style openness), but Tiers 3–5 require an active subscription (see §9). No gating by Rank.

Best Answer votes — do not affect Rep. Purely community signal.

8. The Weak-Topic Radar (Custom Algorithm)
Per learner, per topic, one rolling proficiency score.

text
w_i = recency_weight × difficulty_weight
    recency_weight    = 0.5 ^ (age_days / 14)          ← 14-day half-life
    difficulty_weight = 1 + 0.5 × (tier − 1)           ← harder = more weight

proficiency(topic) = Σ(score_i × w_i) / Σ(w_i)          ← over submission attempts
Decay detection — "was strong, now slipping":

Track peak_30d = highest proficiency in last 30 days.

If current < peak_30d − 15 and no submission in topic for ≥ 7 days → decay_flag = true.

Decayed topics re-enter Focus Areas and mentor radar.

Outputs

Learner view → "Focus Areas": top 2–3 weakest topics + suggested Drops.

Mentor view → full radar chart per learner, decay flags highlighted.

Admin view → aggregate weakness per Track (curriculum feedback).

9. Off-Track Detection & Alert Pipeline
Evaluated nightly + immediately after every submission.

Rule	Condition
R1 — Stalled	No submission in 7 days
R2 — Low proficiency	Rolling proficiency < 40 on ≥ 2 topics
R3 — Effort drop	Submissions this week < 50% of last week
R4 — Repeated failure	≥ 5 consecutive failed on same Tier
Severity: 1 rule = MEDIUM, 2+ = HIGH.

text
detection → severity → Alert row
        → push to mentor → mentor queue
        → mentor resolves (contacted / escalated / dismissed)
        → resolution logged → learner's nudge view cleared
Rules are transparent to the learner — they see why they were flagged. Care, not surveillance.

10. Subscription & Access Control
Plans: weekly / monthly / semester. Payment via Paystack (MoMo / card).

text
inactive → active → grace (3 days) → expired
              ↑                         │
              └────── renewal ──────────┘
Free tier — Tier 1 & 2 Drops, 1 Track, Scratchpad, Solution Gallery (view + vote), Radar (Focus Areas only), no Arena, no mentor Radar view.

Subscribed — all Tiers, all Tracks, full Radar, mentor pairing, Arena (V2), priority execution queue.

Grace (3 days) — full access retained after expiry, no mid-Trail cutoff.

Expired — premium data blocked at the data layer (Firebase Security Rules), not just hidden in UI. A direct API call with a lapsed token is denied.

11. Code Execution (Online Compiler) Layer
Service — Judge0 CE / Piston / OneCompiler-class free API. Wrapped behind our own ExecutionService interface so we can swap providers.

Request — { language, source_code, tests[] }; each test sent with input + expected output.

Response — stdout, stderr, compile output, runtime_ms, exit code, per-test verdict.

Error mapping — IndexError → "You accessed a position past the end of the list"; SyntaxError → line + hint; Timeout → "Your code ran too long — check for infinite loops."

Cache — keyed on sha256(source_code + language + test_case_set). Identical submissions skip the service entirely (rate-limit defense).

Batching — multi-test submissions sent in one request.

Offline — execution always requires network; the attempt is queued and replayed on reconnect.

12. Solution Gallery & Best Answer
Unlocked only after the learner's first successful solve of that Drop.

text
Solution
  id, drop_id, author_id, language
  code
  best_answer_votes  ← one vote per learner per Drop
  created_at
Sorted by best_answer_votes DESC, then created_at ASC.

A learner may cast one Best Answer vote per Drop (not per solution) — matches CodeWars fairness.

Author can delete own solution anytime; votes cascade-delete.

Admin can hide abusive solutions (audit-logged).

No comments in V1 — keep it code-only.

13. Arena (Live Timed Sessions — V2, model stubbed now)
Full engine deferred. Schema reserved so V2 doesn't break migrations.

text
Arena
  id, track, tier, starts_at, ends_at, drop_ids[]
  status → scheduled | live | closed

ArenaParticipant
  arena_id, learner_id, score, rank
  joined_at, submitted_at
Server timestamp is authoritative.

Late join allowed until 5 min before ends_at.

Reconnect pulls remaining time from server.

Post-Arena: scores feed Radar + off-track check runs immediately.

V1 does not ship Arena. UI shows "Coming soon" only if a flag is enabled.

14. Database & Security Rules
Collections: users, roles, tracks, drops, drop_tests, attempts, attempt_topic_scores, topic_proficiency, cohorts, cohort_members, alerts, solutions, solution_votes, subscriptions, audit_logs, arenas, arena_participants.

Firebase Security Rules (enforced at data layer):

Role	Read	Write
Learner	own profile, published Drops, own attempts, own proficiency, Solution Gallery of passed Drops, own subscription	own attempts, own votes, own Scratchpad (client-only)
Mentor	own cohort learners' attempts, proficiency, alerts; all published Drops	own cohort alerts resolution, own cohort membership
Admin	everything	everything (each write → audit_logs row)
Hard guarantees:

A learner cannot read another learner's attempts.

A mentor cannot read a learner outside their cohort.

A lapsed subscription cannot read Tier 3–5 Drop content even via direct API.

Every Admin PII view writes an audit_logs row.

15. Flutter Architecture Notes (mobile-first)
Layers — presentation / domain / data. Radar and off-track logic live in domain, unit-tested with no UI dependency.

State — Riverpod (or Bloc) — chosen for testability of the Radar engine.

Editor — flutter_code_editor (syntax highlighting) + custom quick-symbol toolbar docked above keyboard.

Offline — Drift (SQLite) for cached Drops + queued attempts; sync worker on reconnect.

Push — FCM: daily Drop reminder, streak-at-risk, off-track nudge (learner), alert (mentor).

Platforms — Android + iOS from one codebase.

16. Metrics That Matter
Weekly active learners / subscribed learners

Drops solved per learner per week

Pass rate by Track and by Tier

First-attempt pass rate (Radar signal quality)

Streak retention (7-day, 30-day)

Solution Gallery engagement (views per pass, votes per Drop)

Off-track rate per cohort + resolution rate

Subscription conversion + renewal rate

Radar accuracy proxy: mentor-resolved alerts that matched real struggle

17. V1 Scope & Non-Goals
In: email signup, 4 Tracks, Tiers 1–5, Drop feed + filters, in-app editor, online compiler, sample/hidden tests, Rep/Rank/Streak, Solution Gallery + Best Answer, Scratchpad, Focus Areas (Radar), off-track alerts, subscriptions, 3 role dashboards, offline cache.

Out (deliberately): Arena live sessions (V2), mentor–learner chat, video, peer leaderboards by name (privacy), learner-authored Drops, multi-tenant departments, VAT/invoicing, code comments on solutions, departed-style extra states.

18. Operating Policy (V1)
All scoring and verdicts computed server-side; client never decides pass/fail.

Attempts immutable; retries create new attempts.

Only submission + passed writes to Radar and Rep.

Sample Tests never award Rep and never touch the Radar.

Solution Gallery unlocks only after first pass of that Drop.

One Best Answer vote per learner per Drop.

Subscription checks at the data layer, never only in UI.

Every Admin action (and PII view) writes to audit_logs.

10–15 solid Drops per Track pre-loaded before launch so the feed feels alive.

The word "kata" never appears in app, DB, or code.

TL;DR of what changed from your original doc
Open email signup — no campus domain gate; mentor role granted by Admin.

CodeWars loop is now the core — Drop → editor → Run (sample tests) → Submit (hidden tests) → verdict → Solution Gallery → Best Answer.

New terminology locked — Drop, Tier, Rep, Rank, Streak, Trail, Best Answer, Arena (never "kata").

Arena (live sessions) demoted to V2 — schema stubbed, engine deferred.

Scratchpad added — free-form "run simple codes" without scoring, matching your ask.

Everything mobile-first — Flutter editor, offline cache, quick-symbol toolbar, per-test feedback UI.