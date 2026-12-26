"""
Model registry — imports every SQLAlchemy model so that Base.metadata is
fully populated before Alembic autogenerate runs.
"""
from __future__ import annotations

# --- Phase 2: Auth + Users + Scoring (auth migration) ----------------------
from backend.modules.auth.models import (  # noqa: F401
    OTPCode,
    PasswordResetToken,
    RefreshToken,
    UserCredential,
)
from backend.modules.users.models import UserProfile  # noqa: F401
from backend.modules.scoring.models import LearnerStats  # noqa: F401

# --- Phase 3: Cohorts -------------------------------------------------------
# from backend.modules.cohorts.models import Cohort, CohortMember

# --- Phase 4: Content (tracks, topics, drops, tests, tags) -----------------
# from backend.modules.content.models import Track, Topic, Drop, DropTest, DropTopicTag

# --- Phase 5: Execution cache ----------------------------------------------
# from backend.modules.execution.models import ExecutionCache

# --- Phase 6: Attempts ------------------------------------------------------
# from backend.modules.attempts.models import Attempt, AttemptTopicScore

# --- Phase 7: Radar (topic proficiencies) ----------------------------------
# from backend.modules.radar.models import TopicProficiency

# --- Phase 8: Alerts --------------------------------------------------------
# from backend.modules.alerts.models import Alert

# --- Phase 9: Solutions + Votes --------------------------------------------
# from backend.modules.solutions.models import Solution, SolutionVote

# --- Phase 10: Subscriptions + Plans ---------------------------------------
# from backend.modules.subscriptions.models import Plan, Subscription

# --- Phase 11: Notifications + Device Tokens -------------------------------
# from backend.modules.notifications.models import Notification, DeviceToken

# --- Phase 12: Audit Logs ---------------------------------------------------
# from backend.modules.admin.models import AuditLog

# --- V2: Arena stub ---------------------------------------------------------
# from backend.modules.arena.models import Arena, ArenaParticipant