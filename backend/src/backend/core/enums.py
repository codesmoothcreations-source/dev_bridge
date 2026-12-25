from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    LEARNER = "learner"
    MENTOR = "mentor"
    ADMIN = "admin"


class Track(str, Enum):
    CPP = "cpp"
    PYTHON = "python"
    PHP = "php"
    WEB = "web"


class Tier(int, Enum):
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5


class Rank(str, Enum):
    NOVICE = "novice"
    APPRENTICE = "apprentice"
    PRACTITIONER = "practitioner"
    ADEPT = "adept"
    EXPERT = "expert"
    MASTER = "master"


class DropType(str, Enum):
    FILL_BLANK = "fill_blank"
    FIX_BUG = "fix_bug"
    WRITE_FN = "write_fn"
    WRITE_CLASS = "write_class"


class DropStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class TestKind(str, Enum):
    SAMPLE = "sample"
    HIDDEN = "hidden"


class AttemptPhase(str, Enum):
    SAMPLE = "sample"
    SUBMISSION = "submission"


class AttemptStatus(str, Enum):
    QUEUED = "queued"
    EXECUTING = "executing"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"


class SubscriptionPlan(str, Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    SEMESTER = "semester"


class SubscriptionStatus(str, Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    GRACE = "grace"
    EXPIRED = "expired"


class AlertRule(str, Enum):
    R1_STALLED = "r1_stalled"
    R2_LOW_PROFICIENCY = "r2_low_proficiency"
    R3_EFFORT_DROP = "r3_effort_drop"
    R4_REPEATED_FAILURE = "r4_repeated_failure"


class AlertSeverity(str, Enum):
    MEDIUM = "medium"
    HIGH = "high"


class AlertStatus(str, Enum):
    OPEN = "open"
    RESOLVED = "resolved"
    EXPIRED = "expired"


class AlertResolution(str, Enum):
    CONTACTED = "contacted"
    ESCALATED = "escalated"
    DISMISSED = "dismissed"


class NotificationType(str, Enum):
    DAILY_DROP = "daily_drop"
    STREAK_AT_RISK = "streak_at_risk"
    OFF_TRACK_NUDGE = "off_track_nudge"
    ALERT_MENTOR = "alert_mentor"
    SUBSCRIPTION_EXPIRING = "subscription_expiring"
    SUBSCRIPTION_EXPIRED = "subscription_expired"
    COHORT_JOINED = "cohort_joined"


class OTPPurpose(str, Enum):
    EMAIL_VERIFY = "email_verify"
    PASSWORD_RESET = "password_reset"
    LOGIN_2FA = "login_2fa"


class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    PUBLISH = "publish"
    ARCHIVE = "archive"
    HIDE = "hide"
    RESOLVE = "resolve"
    VIEW = "view"


class ArenaStatus(str, Enum):
    SCHEDULED = "scheduled"
    LIVE = "live"
    CLOSED = "closed"