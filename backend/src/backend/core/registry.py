"""
Model registry — imports every SQLAlchemy model so that Base.metadata is
fully populated before Alembic autogenerate runs.

This file is imported by:
  * alembic/env.py  (before autogenerate)
  * anything that needs all models visible at once

⚠️  If a model isn't imported here, Alembic will silently skip it when
    generating migrations — the #1 cause of "missing table" bugs.

Each phase below adds its imports. DO NOT import models that don't exist yet
or the app will fail to boot.
"""

from __future__ import annotations

# --- Phase 1: Auth + Users + Cohorts ---------------------------------------
# from app.modules.auth.models import UserCredential, RefreshToken, OTPCode, PasswordResetToken
# from app.modules.users.models import UserProfile
# from app.modules.cohorts.models import Cohort, CohortMember

# --- Phase 2: Content (tracks, topics, drops, tests, tags) -----------------
# from app.modules.content.models import Track, Topic, Drop, DropTest, DropTopicTag

# --- Phase 3: Execution cache ----------------------------------------------
# from app.modules.execution.models import ExecutionCache

# --- Phase 4: Attempts + Scoring -------------------------------------------
# from app.modules.attempts.models import Attempt, AttemptTopicScore
# from app.modules.scoring.models import LearnerStats

# --- Phase 5: Radar (topic proficiencies) ----------------------------------
# from app.modules.radar.models import TopicProficiency

# --- Phase 6: Alerts --------------------------------------------------------
# from app.modules.alerts.models import Alert

# --- Phase 7: Solutions + Votes --------------------------------------------
# from app.modules.solutions.models import Solution, SolutionVote

# --- Phase 8: Subscriptions + Plans ----------------------------------------
# from app.modules.subscriptions.models import Plan, Subscription

# --- Phase 9: Notifications + Device Tokens --------------------------------
# from app.modules.notifications.models import Notification, DeviceToken

# --- Phase 10: Audit Logs ---------------------------------------------------
# from app.modules.admin.models import AuditLog

# --- Phase 11: Arena (V2 stub) ---------------------------------------------
# from app.modules.arena.models import Arena, ArenaParticipant