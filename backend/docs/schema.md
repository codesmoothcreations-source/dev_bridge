# DevBridge — Database Schema (Contract)

> **This document is the single source of truth for every future phase.**
> If a phase needs to deviate, update this file FIRST, then implement.

All tables use UUID primary keys unless noted otherwise. All timestamps are
`TIMESTAMPTZ` (timezone-aware UTC) except where a day-boundary matters (streak
calculations use `settings.app_timezone = Africa/Accra`).

---

## Domains & Tables

### Auth

#### `user_credentials`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| email | VARCHAR(255) | UNIQUE NOT NULL | stored lowercase |
| password_hash | VARCHAR(255) | NOT NULL | bcrypt |
| email_verified | BOOLEAN | NOT NULL DEFAULT FALSE | |
| role | VARCHAR(20) | NOT NULL DEFAULT 'learner' | `Role` enum |
| is_active | BOOLEAN | NOT NULL DEFAULT TRUE | |
| failed_login_attempts | INT | NOT NULL DEFAULT 0 | |
| locked_until | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

#### `refresh_tokens`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| user_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| token_hash | VARCHAR(64) | UNIQUE NOT NULL | sha256 hex |
| family_id | UUID | NOT NULL | groups rotations |
| expires_at | TIMESTAMPTZ | NOT NULL | |
| revoked_at | TIMESTAMPTZ | NULL | |
| replaced_by | UUID | NULL FK→refresh_tokens.id | rotation chain |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(user_id, family_id)`. Revoked-token reuse → revoke entire family.

#### `otp_codes`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| user_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| purpose | VARCHAR(30) | NOT NULL | `OTPPurpose` |
| code_hash | VARCHAR(64) | NOT NULL | sha256 |
| expires_at | TIMESTAMPTZ | NOT NULL | |
| consumed_at | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(user_id, purpose, expires_at)`.

#### `password_reset_tokens`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| user_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| token_hash | VARCHAR(64) | UNIQUE NOT NULL | sha256 |
| expires_at | TIMESTAMPTZ | NOT NULL | |
| consumed_at | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

### Users

#### `user_profiles`

| column | type | constraints | notes |
|---|---|---|---|
| user_id | UUID | PK FK→user_credentials.id ON DELETE CASCADE | 1:1 |
| display_name | VARCHAR(80) | NULL | |
| avatar_url | VARCHAR(500) | NULL | |
| bio | VARCHAR(280) | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

### Cohorts

#### `cohorts`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| mentor_id | UUID | FK→user_credentials.id ON DELETE RESTRICT | |
| name | VARCHAR(120) | NOT NULL | |
| join_code | VARCHAR(12) | UNIQUE NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

#### `cohort_members`

| column | type | constraints | notes |
|---|---|---|---|
| cohort_id | UUID | FK→cohorts.id ON DELETE CASCADE | PK part |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | PK part |
| joined_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

PK: `(cohort_id, learner_id)`.

### Content

#### `tracks`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| language | VARCHAR(10) | UNIQUE NOT NULL | `Track` enum |
| display_name | VARCHAR(60) | NOT NULL | |
| is_active | BOOLEAN | NOT NULL DEFAULT TRUE | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

#### `topics`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| track_id | UUID | FK→tracks.id ON DELETE CASCADE | |
| name | VARCHAR(80) | NOT NULL | |
| slug | VARCHAR(80) | NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

UNIQUE: `(track_id, slug)`.

#### `drops`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| track | VARCHAR(10) | NOT NULL | `Track` enum |
| tier | SMALLINT | NOT NULL CHECK(tier BETWEEN 1 AND 5) | |
| type | VARCHAR(20) | NOT NULL | `DropType` |
| title | VARCHAR(200) | NOT NULL | |
| prompt_md | TEXT | NOT NULL | |
| starter_code | TEXT | NOT NULL | |
| reference_solution | TEXT | NOT NULL | never sent to client |
| rep_reward | INT | NOT NULL | |
| time_limit_sec | INT | NOT NULL DEFAULT 300 | |
| status | VARCHAR(20) | NOT NULL DEFAULT 'draft' | `DropStatus` |
| created_by | UUID | FK→user_credentials.id ON DELETE RESTRICT | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Indexes: `(track, status, tier)`, `(status)`.

#### `drop_tests`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| drop_id | UUID | FK→drops.id ON DELETE CASCADE | |
| kind | VARCHAR(10) | NOT NULL | `TestKind` (sample/hidden) |
| name | VARCHAR(120) | NOT NULL | |
| input | TEXT | NOT NULL | |
| expected_output | TEXT | NOT NULL | |
| position | INT | NOT NULL DEFAULT 0 | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(drop_id, kind, position)`. **Hidden tests never leave the server** except during server-side execution.

#### `drop_topic_tags`

| column | type | constraints | notes |
|---|---|---|---|
| drop_id | UUID | FK→drops.id ON DELETE CASCADE | PK part |
| topic_id | UUID | FK→topics.id ON DELETE CASCADE | PK part |

PK: `(drop_id, topic_id)`.

### Execution

#### `execution_cache`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| code_hash | VARCHAR(64) | NOT NULL | sha256 |
| language | VARCHAR(10) | NOT NULL | |
| test_set_hash | VARCHAR(64) | NOT NULL | |
| result_json | JSONB | NOT NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

UNIQUE: `(code_hash, language, test_set_hash)`. Index on `created_at` (pruning).

### Attempts

#### `attempts`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| drop_id | UUID | FK→drops.id ON DELETE CASCADE | |
| phase | VARCHAR(12) | NOT NULL | `AttemptPhase` |
| submitted_code | TEXT | NOT NULL | |
| status | VARCHAR(20) | NOT NULL | `AttemptStatus` |
| results_json | JSONB | NOT NULL | |
| score | FLOAT | NOT NULL DEFAULT 0 | |
| rep_awarded | INT | NOT NULL DEFAULT 0 | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| evaluated_at | TIMESTAMPTZ | NULL | |

Indexes: `(learner_id, created_at DESC)`, `(drop_id, learner_id, status)`.
**Attempts are immutable once evaluated** — no update endpoint will exist.

#### `attempt_topic_scores`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| attempt_id | UUID | FK→attempts.id ON DELETE CASCADE | |
| topic_id | UUID | FK→topics.id ON DELETE CASCADE | |
| score | FLOAT | NOT NULL | |

UNIQUE: `(attempt_id, topic_id)`.

### Scoring

#### `learner_stats`

| column | type | constraints | notes |
|---|---|---|---|
| learner_id | UUID | PK FK→user_credentials.id ON DELETE CASCADE | 1:1 |
| total_rep | INT | NOT NULL DEFAULT 0 | |
| rank | VARCHAR(20) | NOT NULL DEFAULT 'novice' | `Rank` |
| current_streak | INT | NOT NULL DEFAULT 0 | |
| longest_streak | INT | NOT NULL DEFAULT 0 | |
| last_solve_at | TIMESTAMPTZ | NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

### Radar

#### `topic_proficiencies`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| topic_id | UUID | FK→topics.id ON DELETE CASCADE | |
| proficiency | FLOAT | NOT NULL DEFAULT 0 | |
| peak_30d | FLOAT | NOT NULL DEFAULT 0 | |
| decay_flag | BOOLEAN | NOT NULL DEFAULT FALSE | |
| last_attempt_at | TIMESTAMPTZ | NULL | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

UNIQUE: `(learner_id, topic_id)`. Index: `(learner_id, decay_flag)`.

### Alerts

#### `alerts`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| cohort_id | UUID | FK→cohorts.id ON DELETE SET NULL | |
| rule | VARCHAR(30) | NOT NULL | `AlertRule` |
| severity | VARCHAR(10) | NOT NULL | `AlertSeverity` |
| status | VARCHAR(12) | NOT NULL DEFAULT 'open' | `AlertStatus` |
| resolution | VARCHAR(20) | NULL | `AlertResolution` |
| resolved_by | UUID | NULL FK→user_credentials.id ON DELETE SET NULL | |
| resolved_at | TIMESTAMPTZ | NULL | |
| metadata_json | JSONB | NOT NULL DEFAULT '{}' | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Indexes: `(cohort_id, status, severity, created_at DESC)`, `(learner_id, rule, created_at DESC)` (dedup check).

### Solutions

#### `solutions`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| drop_id | UUID | FK→drops.id ON DELETE CASCADE | |
| author_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| code | TEXT | NOT NULL | |
| best_answer_votes | INT | NOT NULL DEFAULT 0 | denormalized counter |
| is_hidden | BOOLEAN | NOT NULL DEFAULT FALSE | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(drop_id, is_hidden, best_answer_votes DESC, created_at ASC)`.

#### `solution_votes`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| solution_id | UUID | FK→solutions.id ON DELETE CASCADE | |
| drop_id | UUID | FK→drops.id ON DELETE CASCADE | |
| voter_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

UNIQUE: `(drop_id, voter_id)` — one Best Answer vote per learner per drop.

### Subscriptions

#### `plans`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| name | VARCHAR(20) | UNIQUE NOT NULL | `SubscriptionPlan` |
| duration_days | INT | NOT NULL | |
| price_kobo | INT | NOT NULL | smallest currency unit |
| is_active | BOOLEAN | NOT NULL DEFAULT TRUE | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

#### `subscriptions`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| plan | VARCHAR(20) | NOT NULL | `SubscriptionPlan` |
| status | VARCHAR(12) | NOT NULL DEFAULT 'inactive' | `SubscriptionStatus` |
| starts_at | TIMESTAMPTZ | NULL | |
| ends_at | TIMESTAMPTZ | NULL | |
| grace_until | TIMESTAMPTZ | NULL | |
| payment_ref | VARCHAR(120) | UNIQUE NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(learner_id, status, ends_at)`.

### Notifications

#### `notifications`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| user_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| type | VARCHAR(30) | NOT NULL | `NotificationType` |
| title | VARCHAR(160) | NOT NULL | |
| body | TEXT | NOT NULL | |
| data_json | JSONB | NOT NULL DEFAULT '{}' | |
| read_at | TIMESTAMPTZ | NULL | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(user_id, read_at, created_at DESC)`.

#### `device_tokens`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| user_id | UUID | FK→user_credentials.id ON DELETE CASCADE | |
| fcm_token | VARCHAR(255) | UNIQUE NOT NULL | |
| platform | VARCHAR(10) | NOT NULL | ios/android |
| last_seen_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Index: `(user_id)`.

### Admin

#### `audit_logs`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| actor_id | UUID | NULL FK→user_credentials.id ON DELETE SET NULL | |
| action | VARCHAR(30) | NOT NULL | `AuditAction` |
| entity_type | VARCHAR(40) | NOT NULL | |
| entity_id | UUID | NULL | |
| metadata_json | JSONB | NOT NULL DEFAULT '{}' | |
| ip_address | VARCHAR(45) | NULL | IPv6-safe |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

Indexes: `(actor_id, created_at DESC)`, `(entity_type, entity_id)`, `(action, created_at DESC)`.
**Append-only** — no UPDATE, no DELETE.

### Arena (V2 stub)

#### `arenas`

| column | type | constraints | notes |
|---|---|---|---|
| id | UUID | PK | |
| track | VARCHAR(10) | NOT NULL | `Track` |
| tier | SMALLINT | NOT NULL | |
| starts_at | TIMESTAMPTZ | NOT NULL | |
| ends_at | TIMESTAMPTZ | NOT NULL | |
| status | VARCHAR(12) | NOT NULL DEFAULT 'scheduled' | `ArenaStatus` |
| drop_ids | JSONB | NOT NULL DEFAULT '[]' | |
| created_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| updated_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |

#### `arena_participants`

| column | type | constraints | notes |
|---|---|---|---|
| arena_id | UUID | FK→arenas.id ON DELETE CASCADE | PK part |
| learner_id | UUID | FK→user_credentials.id ON DELETE CASCADE | PK part |
| score | FLOAT | NOT NULL DEFAULT 0 | |
| rank | INT | NULL | |
| joined_at | TIMESTAMPTZ | NOT NULL DEFAULT NOW() | |
| submitted_at | TIMESTAMPTZ | NULL | |

PK: `(arena_id, learner_id)`.

---

## ER Diagram

```mermaid
erDiagram
    user_credentials ||--o| user_profiles : "has"
    user_credentials ||--o{ refresh_tokens : "owns"
    user_credentials ||--o{ otp_codes : "owns"
    user_credentials ||--o{ password_reset_tokens : "owns"
    user_credentials ||--o{ cohorts : "mentors"
    user_credentials ||--o{ cohort_members : "member_of"
    user_credentials ||--o{ drops : "creates"
    user_credentials ||--o{ attempts : "makes"
    user_credentials ||--o| learner_stats : "stats"
    user_credentials ||--o{ topic_proficiencies : "proficiency"
    user_credentials ||--o{ alerts : "receives"
    user_credentials ||--o{ solutions : "authors"
    user_credentials ||--o{ solution_votes : "casts"
    user_credentials ||--o{ subscriptions : "subscribes"
    user_credentials ||--o{ notifications : "notified"
    user_credentials ||--o{ device_tokens : "registers"
    user_credentials ||--o{ audit_logs : "acts"
    user_credentials ||--o{ arena_participants : "competes"

    cohorts ||--o{ cohort_members : "contains"
    cohorts ||--o{ alerts : "scopes"

    tracks ||--o{ topics : "has"
    topics ||--o{ drop_topic_tags : "tags"
    topics ||--o{ attempt_topic_scores : "scored_in"
    topics ||--o{ topic_proficiencies : "tracked_by"

    drops ||--o{ drop_tests : "has"
    drops ||--o{ drop_topic_tags : "tagged"
    drops ||--o{ attempts : "attempted_in"
    drops ||--o{ solutions : "has"
    drops ||--o{ solution_votes : "votes_on"

    attempts ||--o{ attempt_topic_scores : "breaks_down"
    solutions ||--o{ solution_votes : "receives"
    plans ||--o{ subscriptions : "sold_as"
    arenas ||--o{ arena_participants : "includes"

    user_credentials {
        uuid id PK
        varchar email UK
        varchar role
    }
    user_profiles {
        uuid user_id PK
        varchar display_name
    }
    refresh_tokens {
        uuid id PK
        uuid user_id FK
        uuid family_id
    }
    otp_codes {
        uuid id PK
        uuid user_id FK
        varchar purpose
    }
    password_reset_tokens {
        uuid id PK
        uuid user_id FK
    }
    cohorts {
        uuid id PK
        uuid mentor_id FK
        varchar join_code UK
    }
    cohort_members {
        uuid cohort_id PK
        uuid learner_id PK
    }
    tracks {
        uuid id PK
        varchar language UK
    }
    topics {
        uuid id PK
        uuid track_id FK
        varchar slug
    }
    drops {
        uuid id PK
        varchar track
        smallint tier
        varchar status
    }
    drop_tests {
        uuid id PK
        uuid drop_id FK
        varchar kind
    }
    drop_topic_tags {
        uuid drop_id PK
        uuid topic_id PK
    }
    execution_cache {
        uuid id PK
        varchar code_hash
        varchar test_set_hash
    }
    attempts {
        uuid id PK
        uuid learner_id FK
        uuid drop_id FK
        varchar status
    }
    attempt_topic_scores {
        uuid id PK
        uuid attempt_id FK
        uuid topic_id FK
    }
    learner_stats {
        uuid learner_id PK
        int total_rep
        varchar rank
    }
    topic_proficiencies {
        uuid id PK
        uuid learner_id FK
        uuid topic_id FK
    }
    alerts {
        uuid id PK
        uuid learner_id FK
        uuid cohort_id FK
        varchar rule
    }
    solutions {
        uuid id PK
        uuid drop_id FK
        uuid author_id FK
    }
    solution_votes {
        uuid id PK
        uuid solution_id FK
        uuid drop_id FK
        uuid voter_id FK
    }
    plans {
        uuid id PK
        varchar name UK
    }
    subscriptions {
        uuid id PK
        uuid learner_id FK
        varchar plan
    }
    notifications {
        uuid id PK
        uuid user_id FK
        varchar type
    }
    device_tokens {
        uuid id PK
        uuid user_id FK
        varchar fcm_token UK
    }
    audit_logs {
        uuid id PK
        uuid actor_id FK
        varchar action
    }
    arenas {
        uuid id PK
        varchar track
    }
    arena_participants {
        uuid arena_id PK
        uuid learner_id PK
    }
```

---

## Relationships (parent → child)

| parent | child | on_delete | key columns |
|---|---|---|---|
| user_credentials | user_profiles | CASCADE | user_id |
| user_credentials | refresh_tokens | CASCADE | user_id |
| user_credentials | otp_codes | CASCADE | user_id |
| user_credentials | password_reset_tokens | CASCADE | user_id |
| user_credentials | cohorts (as mentor) | RESTRICT | mentor_id |
| user_credentials | cohort_members | CASCADE | learner_id |
| user_credentials | drops (created_by) | RESTRICT | created_by |
| user_credentials | attempts | CASCADE | learner_id |
| user_credentials | learner_stats | CASCADE | learner_id |
| user_credentials | topic_proficiencies | CASCADE | learner_id |
| user_credentials | alerts (learner) | CASCADE | learner_id |
| user_credentials | alerts (resolved_by) | SET NULL | resolved_by |
| user_credentials | solutions | CASCADE | author_id |
| user_credentials | solution_votes | CASCADE | voter_id |
| user_credentials | subscriptions | CASCADE | learner_id |
| user_credentials | notifications | CASCADE | user_id |
| user_credentials | device_tokens | CASCADE | user_id |
| user_credentials | audit_logs (actor) | SET NULL | actor_id |
| user_credentials | arena_participants | CASCADE | learner_id |
| cohorts | cohort_members | CASCADE | cohort_id |
| cohorts | alerts | SET NULL | cohort_id |
| tracks | topics | CASCADE | track_id |
| topics | drop_topic_tags | CASCADE | topic_id |
| topics | attempt_topic_scores | CASCADE | topic_id |
| topics | topic_proficiencies | CASCADE | topic_id |
| drops | drop_tests | CASCADE | drop_id |
| drops | drop_topic_tags | CASCADE | drop_id |
| drops | attempts | CASCADE | drop_id |
| drops | solutions | CASCADE | drop_id |
| drops | solution_votes | CASCADE | drop_id |
| attempts | attempt_topic_scores | CASCADE | attempt_id |
| solutions | solution_votes | CASCADE | solution_id |
| refresh_tokens | refresh_tokens | (self) | replaced_by |
| plans | subscriptions | (logical, no FK) | plan (enum string) |
| arenas | arena_participants | CASCADE | arena_id |

---

## Key Constraints (explicit)

1. **PKs**: All UUID except composite-PK join tables (`cohort_members`, `drop_topic_tags`, `arena_participants`) and `learner_stats` (uses `learner_id` as PK).
2. **`user_credentials.email`**: UNIQUE + lowercase-normalized on write.
3. **`refresh_tokens.token_hash`**: UNIQUE; `family_id` groups rotations; reuse of a revoked token kills the entire family.
4. **`drop_tests.kind`**: distinguishes `sample` vs `hidden`. Hidden tests never leave the server except during server-side execution.
5. **`solution_votes`**: UNIQUE `(drop_id, voter_id)` — one Best Answer vote per learner per drop.
6. **`topic_proficiencies`**: UNIQUE `(learner_id, topic_id)`.
7. **`device_tokens.fcm_token`**: UNIQUE.
8. **`execution_cache`**: UNIQUE `(code_hash, language, test_set_hash)`.
9. **`attempts`**: immutable once evaluated — no update endpoint will exist.
10. **`audit_logs`**: append-only — no update, no delete.
11. **Timestamps**: all `TIMESTAMPTZ` (UTC) except where a day-boundary matters — streak uses `Africa/Accra` per `settings.app_timezone`.

---

## Migration Order

Migrations land in this order to avoid circular FK headaches:

1. **Auth** — `user_credentials`, `refresh_tokens`, `otp_codes`, `password_reset_tokens`
2. **Users + Cohorts** — `user_profiles`, `cohorts`, `cohort_members`
3. **Content** — `tracks`, `topics`, `drops`, `drop_tests`, `drop_topic_tags`
4. **Execution** — `execution_cache`
5. **Attempts + Scoring** — `attempts`, `attempt_topic_scores`, `learner_stats`
6. **Radar** — `topic_proficiencies`
7. **Alerts** — `alerts`
8. **Solutions** — `solutions`, `solution_votes`
9. **Subscriptions** — `plans`, `subscriptions`
10. **Notifications** — `notifications`, `device_tokens`
11. **Admin** — `audit_logs`
12. **Arena stub** — `arenas`, `arena_participants`