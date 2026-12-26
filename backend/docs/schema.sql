-- ============================================================================
-- DevBridge — Complete Database Schema (PostgreSQL 16)
-- Locked contract. Feature phases query against this — never modify without
-- a migration AND updating this file.
-- ============================================================================

-- Extensions (PG 16 has gen_random_uuid() built-in; no pgcrypto needed,
-- but listing here documents the intent if you ever downgrade PG).
-- CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- optional for older PG

-- ============================================================================
-- SECTION 1: ENUM TYPES
-- Created first — tables reference them. Order = creation order.
-- ============================================================================

CREATE TYPE role_enum AS ENUM ('learner', 'mentor', 'admin');

CREATE TYPE track_enum AS ENUM ('cpp', 'python', 'php', 'web');

CREATE TYPE rank_enum AS ENUM (
    'novice', 'apprentice', 'practitioner',
    'adept', 'expert', 'master'
);

CREATE TYPE drop_type_enum AS ENUM (
    'fill_blank', 'fix_bug', 'write_fn', 'write_class'
);

CREATE TYPE drop_status_enum AS ENUM ('draft', 'published', 'archived');

CREATE TYPE test_kind_enum AS ENUM ('sample', 'hidden');

CREATE TYPE attempt_phase_enum AS ENUM ('sample', 'submission');

CREATE TYPE attempt_status_enum AS ENUM (
    'queued', 'executing', 'passed', 'failed', 'error', 'timeout'
);

CREATE TYPE subscription_plan_enum AS ENUM ('weekly', 'monthly', 'semester');

CREATE TYPE subscription_status_enum AS ENUM (
    'inactive', 'active', 'grace', 'expired'
);

CREATE TYPE alert_rule_enum AS ENUM (
    'r1_stalled', 'r2_low_proficiency',
    'r3_effort_drop', 'r4_repeated_failure'
);

CREATE TYPE alert_severity_enum AS ENUM ('medium', 'high');

CREATE TYPE alert_status_enum AS ENUM ('open', 'resolved', 'expired');

CREATE TYPE alert_resolution_enum AS ENUM (
    'contacted', 'escalated', 'dismissed'
);

CREATE TYPE notification_type_enum AS ENUM (
    'daily_drop', 'streak_at_risk', 'off_track_nudge',
    'alert_mentor', 'subscription_expiring',
    'subscription_expired', 'cohort_joined'
);

CREATE TYPE otp_purpose_enum AS ENUM (
    'email_verify', 'password_reset', 'login_2fa'
);

CREATE TYPE audit_action_enum AS ENUM (
    'create', 'update', 'delete', 'publish',
    'archive', 'hide', 'resolve', 'view'
);

CREATE TYPE arena_status_enum AS ENUM ('scheduled', 'live', 'closed');

-- ============================================================================
-- SECTION 2: TABLES (dependency order — parents before children)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. user_credentials — auth + role
-- ----------------------------------------------------------------------------
CREATE TABLE user_credentials (
    id                    UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    email                 VARCHAR(255)    NOT NULL,
    password_hash         VARCHAR(255)    NOT NULL,
    email_verified        BOOLEAN         NOT NULL DEFAULT FALSE,
    role                  role_enum       NOT NULL DEFAULT 'learner',
    is_active             BOOLEAN         NOT NULL DEFAULT TRUE,
    failed_login_attempts INTEGER         NOT NULL DEFAULT 0,
    locked_until          TIMESTAMPTZ     NULL,
    created_at            TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_user_credentials_email UNIQUE (email),
    CONSTRAINT ck_user_credentials_email_lower CHECK (email = lower(email))
);
CREATE INDEX ix_user_credentials_email ON user_credentials (email);

-- ----------------------------------------------------------------------------
-- 2. refresh_tokens — opaque refresh token rotation (family kills on reuse)
-- ----------------------------------------------------------------------------
CREATE TABLE refresh_tokens (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID         NOT NULL,
    token_hash    VARCHAR(64)  NOT NULL,
    family_id     UUID         NOT NULL,
    expires_at    TIMESTAMPTZ  NOT NULL,
    revoked_at    TIMESTAMPTZ  NULL,
    replaced_by   UUID         NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_refresh_tokens_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT fk_refresh_tokens_replaced_by
        FOREIGN KEY (replaced_by) REFERENCES refresh_tokens (id) ON DELETE SET NULL,
    CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash)
);
CREATE INDEX ix_refresh_tokens_user_family
    ON refresh_tokens (user_id, family_id);

-- ----------------------------------------------------------------------------
-- 3. otp_codes — email verify / password reset / 2FA one-time codes
-- ----------------------------------------------------------------------------
CREATE TABLE otp_codes (
    id           UUID           PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID           NOT NULL,
    purpose      otp_purpose_enum NOT NULL,
    code_hash    VARCHAR(64)    NOT NULL,
    expires_at   TIMESTAMPTZ    NOT NULL,
    consumed_at  TIMESTAMPTZ    NULL,
    created_at   TIMESTAMPTZ    NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_otp_codes_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);
CREATE INDEX ix_otp_codes_user_purpose_exp
    ON otp_codes (user_id, purpose, expires_at);

-- ----------------------------------------------------------------------------
-- 4. password_reset_tokens — single-use, hashed
-- ----------------------------------------------------------------------------
CREATE TABLE password_reset_tokens (
    id           UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID         NOT NULL,
    token_hash   VARCHAR(64)  NOT NULL,
    expires_at   TIMESTAMPTZ  NOT NULL,
    consumed_at  TIMESTAMPTZ  NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_password_reset_tokens_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT uq_password_reset_tokens_token_hash UNIQUE (token_hash)
);

-- ----------------------------------------------------------------------------
-- 5. user_profiles — 1:1 with user_credentials
-- ----------------------------------------------------------------------------
CREATE TABLE user_profiles (
    user_id       UUID          PRIMARY KEY,
    display_name  VARCHAR(80)   NULL,
    avatar_url    VARCHAR(500)  NULL,
    bio           VARCHAR(280)  NULL,
    created_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ   NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_user_profiles_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 6. cohorts — mentor owns cohort; learners join via code
-- ----------------------------------------------------------------------------
CREATE TABLE cohorts (
    id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    mentor_id   UUID         NOT NULL,
    name        VARCHAR(120) NOT NULL,
    join_code   VARCHAR(12)  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_cohorts_mentor
        FOREIGN KEY (mentor_id) REFERENCES user_credentials (id) ON DELETE RESTRICT,
    CONSTRAINT uq_cohorts_join_code UNIQUE (join_code)
);
CREATE INDEX ix_cohorts_mentor ON cohorts (mentor_id);

-- ----------------------------------------------------------------------------
-- 7. cohort_members — composite PK
-- ----------------------------------------------------------------------------
CREATE TABLE cohort_members (
    cohort_id   UUID         NOT NULL,
    learner_id  UUID         NOT NULL,
    joined_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    PRIMARY KEY (cohort_id, learner_id),
    CONSTRAINT fk_cohort_members_cohort
        FOREIGN KEY (cohort_id) REFERENCES cohorts (id) ON DELETE CASCADE,
    CONSTRAINT fk_cohort_members_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);
CREATE INDEX ix_cohort_members_learner ON cohort_members (learner_id);

-- ----------------------------------------------------------------------------
-- 8. tracks — 4 languages (cpp, python, php, web)
-- ----------------------------------------------------------------------------
CREATE TABLE tracks (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    language      track_enum   NOT NULL,
    display_name  VARCHAR(60)  NOT NULL,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_tracks_language UNIQUE (language)
);

-- ----------------------------------------------------------------------------
-- 9. topics — per-track tags (loops, arrays, pointers, OOP, ...)
-- ----------------------------------------------------------------------------
CREATE TABLE topics (
    id         UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    track_id   UUID         NOT NULL,
    name       VARCHAR(80)  NOT NULL,
    slug       VARCHAR(80)  NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_topics_track
        FOREIGN KEY (track_id) REFERENCES tracks (id) ON DELETE CASCADE,
    CONSTRAINT uq_topics_track_slug UNIQUE (track_id, slug)
);
CREATE INDEX ix_topics_track ON topics (track_id);

-- ----------------------------------------------------------------------------
-- 10. drops — the coding challenges
-- ----------------------------------------------------------------------------
CREATE TABLE drops (
    id                  UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    track               track_enum       NOT NULL,
    tier                SMALLINT         NOT NULL,
    type                drop_type_enum   NOT NULL,
    title               VARCHAR(200)     NOT NULL,
    prompt_md           TEXT             NOT NULL,
    starter_code        TEXT             NOT NULL,
    reference_solution  TEXT             NOT NULL,
    rep_reward          INTEGER          NOT NULL,
    time_limit_sec      INTEGER          NOT NULL DEFAULT 300,
    status              drop_status_enum NOT NULL DEFAULT 'draft',
    created_by          UUID             NOT NULL,
    created_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ      NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_drops_created_by
        FOREIGN KEY (created_by) REFERENCES user_credentials (id) ON DELETE RESTRICT,
    CONSTRAINT ck_drops_tier_range CHECK (tier BETWEEN 1 AND 5)
);
CREATE INDEX ix_drops_track_status_tier ON drops (track, status, tier);
CREATE INDEX ix_drops_status ON drops (status);
CREATE INDEX ix_drops_created_by ON drops (created_by);

-- ----------------------------------------------------------------------------
-- 11. drop_tests — sample (visible) + hidden (server-only) test cases
-- ----------------------------------------------------------------------------
CREATE TABLE drop_tests (
    id               UUID             PRIMARY KEY DEFAULT gen_random_uuid(),
    drop_id          UUID             NOT NULL,
    kind             test_kind_enum   NOT NULL,
    name             VARCHAR(120)     NOT NULL,
    input            TEXT             NOT NULL,
    expected_output  TEXT             NOT NULL,
    position         INTEGER          NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ      NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_drop_tests_drop
        FOREIGN KEY (drop_id) REFERENCES drops (id) ON DELETE CASCADE
);
CREATE INDEX ix_drop_tests_drop_kind_pos
    ON drop_tests (drop_id, kind, position);

-- ----------------------------------------------------------------------------
-- 12. drop_topic_tags — drop ↔ topic (drives Radar)
-- ----------------------------------------------------------------------------
CREATE TABLE drop_topic_tags (
    drop_id   UUID  NOT NULL,
    topic_id  UUID  NOT NULL,

    PRIMARY KEY (drop_id, topic_id),
    CONSTRAINT fk_drop_topic_tags_drop
        FOREIGN KEY (drop_id) REFERENCES drops (id) ON DELETE CASCADE,
    CONSTRAINT fk_drop_topic_tags_topic
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE
);
CREATE INDEX ix_drop_topic_tags_topic ON drop_topic_tags (topic_id);

-- ----------------------------------------------------------------------------
-- 13. execution_cache — dedup identical Judge0 submissions
-- ----------------------------------------------------------------------------
CREATE TABLE execution_cache (
    id             UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    code_hash      VARCHAR(64)  NOT NULL,
    language       track_enum   NOT NULL,
    test_set_hash  VARCHAR(64)  NOT NULL,
    result_json    JSONB        NOT NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_execution_cache_key
        UNIQUE (code_hash, language, test_set_hash)
);
CREATE INDEX ix_execution_cache_created ON execution_cache (created_at);

-- ----------------------------------------------------------------------------
-- 14. attempts — every submission; immutable once evaluated
-- ----------------------------------------------------------------------------
CREATE TABLE attempts (
    id              UUID                 PRIMARY KEY DEFAULT gen_random_uuid(),
    learner_id      UUID                 NOT NULL,
    drop_id         UUID                 NOT NULL,
    phase           attempt_phase_enum   NOT NULL,
    submitted_code  TEXT                 NOT NULL,
    status          attempt_status_enum  NOT NULL,
    results_json    JSONB                NOT NULL DEFAULT '[]'::jsonb,
    score           DOUBLE PRECISION     NOT NULL DEFAULT 0,
    rep_awarded     INTEGER              NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ          NOT NULL DEFAULT NOW(),
    evaluated_at    TIMESTAMPTZ          NULL,

    CONSTRAINT fk_attempts_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT fk_attempts_drop
        FOREIGN KEY (drop_id) REFERENCES drops (id) ON DELETE CASCADE
);
CREATE INDEX ix_attempts_learner_created
    ON attempts (learner_id, created_at DESC);
CREATE INDEX ix_attempts_drop_learner_status
    ON attempts (drop_id, learner_id, status);

-- ----------------------------------------------------------------------------
-- 15. attempt_topic_scores — per-topic score for this attempt (feeds Radar)
-- ----------------------------------------------------------------------------
CREATE TABLE attempt_topic_scores (
    id          UUID               PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id  UUID               NOT NULL,
    topic_id    UUID               NOT NULL,
    score       DOUBLE PRECISION   NOT NULL,

    CONSTRAINT fk_attempt_topic_scores_attempt
        FOREIGN KEY (attempt_id) REFERENCES attempts (id) ON DELETE CASCADE,
    CONSTRAINT fk_attempt_topic_scores_topic
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE,
    CONSTRAINT uq_attempt_topic_scores UNIQUE (attempt_id, topic_id)
);
CREATE INDEX ix_attempt_topic_scores_topic ON attempt_topic_scores (topic_id);

-- ----------------------------------------------------------------------------
-- 16. learner_stats — aggregate Rep, Rank, Streak (1:1 with learner)
-- ----------------------------------------------------------------------------
CREATE TABLE learner_stats (
    learner_id      UUID         PRIMARY KEY,
    total_rep       INTEGER      NOT NULL DEFAULT 0,
    rank            rank_enum    NOT NULL DEFAULT 'novice',
    current_streak  INTEGER      NOT NULL DEFAULT 0,
    longest_streak  INTEGER      NOT NULL DEFAULT 0,
    last_solve_at   TIMESTAMPTZ  NULL,
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_learner_stats_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);

-- ----------------------------------------------------------------------------
-- 17. topic_proficiencies — Weak-Topic Radar output (1 row per learner+topic)
-- ----------------------------------------------------------------------------
CREATE TABLE topic_proficiencies (
    id              UUID               PRIMARY KEY DEFAULT gen_random_uuid(),
    learner_id      UUID               NOT NULL,
    topic_id        UUID               NOT NULL,
    proficiency     DOUBLE PRECISION   NOT NULL DEFAULT 0,
    peak_30d        DOUBLE PRECISION   NOT NULL DEFAULT 0,
    decay_flag      BOOLEAN            NOT NULL DEFAULT FALSE,
    last_attempt_at TIMESTAMPTZ        NULL,
    updated_at      TIMESTAMPTZ        NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_topic_proficiencies_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT fk_topic_proficiencies_topic
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE CASCADE,
    CONSTRAINT uq_topic_proficiencies UNIQUE (learner_id, topic_id)
);
CREATE INDEX ix_topic_proficiencies_learner_decay
    ON topic_proficiencies (learner_id, decay_flag);
CREATE INDEX ix_topic_proficiencies_topic
    ON topic_proficiencies (topic_id);

-- ----------------------------------------------------------------------------
-- 18. alerts — off-track detection output (R1–R4), mentor resolves
-- ----------------------------------------------------------------------------
CREATE TABLE alerts (
    id             UUID                   PRIMARY KEY DEFAULT gen_random_uuid(),
    learner_id     UUID                   NOT NULL,
    cohort_id      UUID                   NULL,
    rule           alert_rule_enum        NOT NULL,
    severity       alert_severity_enum    NOT NULL,
    status         alert_status_enum      NOT NULL DEFAULT 'open',
    resolution     alert_resolution_enum  NULL,
    resolved_by    UUID                   NULL,
    resolved_at    TIMESTAMPTZ            NULL,
    metadata_json  JSONB                  NOT NULL DEFAULT '{}'::jsonb,
    created_at     TIMESTAMPTZ            NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_alerts_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT fk_alerts_cohort
        FOREIGN KEY (cohort_id) REFERENCES cohorts (id) ON DELETE SET NULL,
    CONSTRAINT fk_alerts_resolved_by
        FOREIGN KEY (resolved_by) REFERENCES user_credentials (id) ON DELETE SET NULL
);
CREATE INDEX ix_alerts_cohort_status_severity_created
    ON alerts (cohort_id, status, severity, created_at DESC);
CREATE INDEX ix_alerts_learner_rule_created
    ON alerts (learner_id, rule, created_at DESC);
CREATE INDEX ix_alerts_status ON alerts (status);

-- ----------------------------------------------------------------------------
-- 19. solutions — solution gallery (unlocked after learner's first pass)
-- ----------------------------------------------------------------------------
CREATE TABLE solutions (
    id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    drop_id            UUID         NOT NULL,
    author_id          UUID         NOT NULL,
    code               TEXT         NOT NULL,
    best_answer_votes  INTEGER      NOT NULL DEFAULT 0,
    is_hidden          BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_solutions_drop
        FOREIGN KEY (drop_id) REFERENCES drops (id) ON DELETE CASCADE,
    CONSTRAINT fk_solutions_author
        FOREIGN KEY (author_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);
CREATE INDEX ix_solutions_drop_gallery
    ON solutions (drop_id, is_hidden, best_answer_votes DESC, created_at ASC);

-- ----------------------------------------------------------------------------
-- 20. solution_votes — one Best Answer vote per learner per drop
-- ----------------------------------------------------------------------------
CREATE TABLE solution_votes (
    id           UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    solution_id  UUID         NOT NULL,
    drop_id      UUID         NOT NULL,
    voter_id     UUID         NOT NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_solution_votes_solution
        FOREIGN KEY (solution_id) REFERENCES solutions (id) ON DELETE CASCADE,
    CONSTRAINT fk_solution_votes_drop
        FOREIGN KEY (drop_id) REFERENCES drops (id) ON DELETE CASCADE,
    CONSTRAINT fk_solution_votes_voter
        FOREIGN KEY (voter_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT uq_solution_votes_drop_voter UNIQUE (drop_id, voter_id)
);
CREATE INDEX ix_solution_votes_solution ON solution_votes (solution_id);

-- ----------------------------------------------------------------------------
-- 21. plans — 3 seeded plans (weekly, monthly, semester)
-- ----------------------------------------------------------------------------
CREATE TABLE plans (
    id             UUID                     PRIMARY KEY DEFAULT gen_random_uuid(),
    name           subscription_plan_enum   NOT NULL,
    duration_days  INTEGER                  NOT NULL,
    price_kobo     INTEGER                  NOT NULL,
    is_active      BOOLEAN                  NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ              NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ              NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_plans_name UNIQUE (name)
);

-- ----------------------------------------------------------------------------
-- 22. subscriptions — Paystack subscription state machine
-- ----------------------------------------------------------------------------
CREATE TABLE subscriptions (
    id           UUID                       PRIMARY KEY DEFAULT gen_random_uuid(),
    learner_id   UUID                       NOT NULL,
    plan         subscription_plan_enum     NOT NULL,
    status       subscription_status_enum   NOT NULL DEFAULT 'inactive',
    starts_at    TIMESTAMPTZ                NULL,
    ends_at      TIMESTAMPTZ                NULL,
    grace_until  TIMESTAMPTZ                NULL,
    payment_ref  VARCHAR(120)               NULL,
    created_at   TIMESTAMPTZ                NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ                NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_subscriptions_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT uq_subscriptions_payment_ref UNIQUE (payment_ref)
);
CREATE INDEX ix_subscriptions_learner_status_end
    ON subscriptions (learner_id, status, ends_at);

-- ----------------------------------------------------------------------------
-- 23. notifications — in-app inbox (push is additive in V1)
-- ----------------------------------------------------------------------------
CREATE TABLE notifications (
    id          UUID                     PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID                     NOT NULL,
    type        notification_type_enum   NOT NULL,
    title       VARCHAR(160)             NOT NULL,
    body        TEXT                     NOT NULL,
    data_json   JSONB                    NOT NULL DEFAULT '{}'::jsonb,
    read_at     TIMESTAMPTZ              NULL,
    created_at  TIMESTAMPTZ              NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_notifications_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);
CREATE INDEX ix_notifications_user_read_created
    ON notifications (user_id, read_at, created_at DESC);

-- ----------------------------------------------------------------------------
-- 24. device_tokens — FCM tokens (optional in V1)
-- ----------------------------------------------------------------------------
CREATE TABLE device_tokens (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID         NOT NULL,
    fcm_token     VARCHAR(255) NOT NULL,
    platform      VARCHAR(10)  NOT NULL,
    last_seen_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_device_tokens_user
        FOREIGN KEY (user_id) REFERENCES user_credentials (id) ON DELETE CASCADE,
    CONSTRAINT uq_device_tokens_fcm UNIQUE (fcm_token)
);
CREATE INDEX ix_device_tokens_user ON device_tokens (user_id);

-- ----------------------------------------------------------------------------
-- 25. audit_logs — append-only; every admin action + PII view
-- ----------------------------------------------------------------------------
CREATE TABLE audit_logs (
    id             UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id       UUID                NULL,
    action         audit_action_enum   NOT NULL,
    entity_type    VARCHAR(40)         NOT NULL,
    entity_id      UUID                NULL,
    metadata_json  JSONB               NOT NULL DEFAULT '{}'::jsonb,
    ip_address     VARCHAR(45)         NULL,
    created_at     TIMESTAMPTZ         NOT NULL DEFAULT NOW(),

    CONSTRAINT fk_audit_logs_actor
        FOREIGN KEY (actor_id) REFERENCES user_credentials (id) ON DELETE SET NULL
);
CREATE INDEX ix_audit_logs_actor_created
    ON audit_logs (actor_id, created_at DESC);
CREATE INDEX ix_audit_logs_entity
    ON audit_logs (entity_type, entity_id);
CREATE INDEX ix_audit_logs_action_created
    ON audit_logs (action, created_at DESC);

-- ----------------------------------------------------------------------------
-- 26. arenas — V2 stub (schema reserved, engine deferred)
-- ----------------------------------------------------------------------------
CREATE TABLE arenas (
    id          UUID               PRIMARY KEY DEFAULT gen_random_uuid(),
    track       track_enum         NOT NULL,
    tier        SMALLINT           NOT NULL,
    starts_at   TIMESTAMPTZ        NOT NULL,
    ends_at     TIMESTAMPTZ        NOT NULL,
    status      arena_status_enum  NOT NULL DEFAULT 'scheduled',
    drop_ids    JSONB              NOT NULL DEFAULT '[]'::jsonb,
    created_at  TIMESTAMPTZ        NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ        NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_arenas_tier_range CHECK (tier BETWEEN 1 AND 5)
);

-- ----------------------------------------------------------------------------
-- 27. arena_participants — V2 stub
-- ----------------------------------------------------------------------------
CREATE TABLE arena_participants (
    arena_id      UUID         NOT NULL,
    learner_id    UUID         NOT NULL,
    score         DOUBLE PRECISION NOT NULL DEFAULT 0,
    rank          INTEGER      NULL,
    joined_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    submitted_at  TIMESTAMPTZ  NULL,

    PRIMARY KEY (arena_id, learner_id),
    CONSTRAINT fk_arena_participants_arena
        FOREIGN KEY (arena_id) REFERENCES arenas (id) ON DELETE CASCADE,
    CONSTRAINT fk_arena_participants_learner
        FOREIGN KEY (learner_id) REFERENCES user_credentials (id) ON DELETE CASCADE
);

-- ============================================================================
-- END OF DDL — 18 enums, 27 tables, 40+ indexes, all FKs with explicit ondelete
-- ============================================================================