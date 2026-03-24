from abc import ABC, abstractmethod
from datetime import datetime


class BaseEntity(ABC):
    """
    Abstract base class for all entities in DevTrack.
    Forces subclasses to implement validate().
    Provides shared to_dict() serialization.
    """

    @abstractmethod
    def validate(self):
        pass

    def to_dict(self):
        return {
            key: value
            for key, value in self.__dict__.items()
        }


# ─────────────────────────────────────────────
# Reporter
# ─────────────────────────────────────────────

class Reporter(BaseEntity):
    """
    A person who files issues.
    One Reporter can file many Issues (1:many).
    """

    def __init__(self, id, name, email, team):
        self.id       = id
        self.name     = name
        self.email    = email
        self.team     = team

    def validate(self):
        if not self.name or not self.name.strip():
            raise ValueError("Name cannot be empty")
        if "@" not in self.email:
            raise ValueError("Invalid email address")
        if not self.team or not self.team.strip():
            raise ValueError("Team cannot be empty")


# ─────────────────────────────────────────────
# Issue  (base)
# ─────────────────────────────────────────────

VALID_STATUSES   = {"open", "in_progress", "resolved", "closed"}
VALID_PRIORITIES = {"low", "medium", "high", "critical"}


class Issue(BaseEntity):
    """
    A bug report or task filed by a Reporter.
    """

    def __init__(self, id, title, description, status, priority, reporter_id):
        self.id          = id
        self.title       = title
        self.description = description
        self.status      = status
        self.priority    = priority
        self.reporter_id = reporter_id
        self.created_at  = str(datetime.now())

    def validate(self):
        if not self.title or not self.title.strip():
            raise ValueError("Title cannot be empty")
        if self.status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{self.status}'. "
                f"Must be one of: {', '.join(sorted(VALID_STATUSES))}"
            )
        if self.priority not in VALID_PRIORITIES:
            raise ValueError(
                f"Invalid priority '{self.priority}'. "
                f"Must be one of: {', '.join(sorted(VALID_PRIORITIES))}"
            )
        if not self.reporter_id:
            raise ValueError("reporter_id is required")

    def describe(self):
        return f"{self.title} [{self.priority}]"


# ─────────────────────────────────────────────
# Issue subclasses  (Part B — method overriding)
# ─────────────────────────────────────────────

class CriticalIssue(Issue):
    """
    Overrides describe() to signal urgency.
    Instantiated when priority == 'critical'.
    """

    def describe(self):
        return f"[URGENT] {self.title} — needs immediate attention"


class LowPriorityIssue(Issue):
    """
    Overrides describe() with a relaxed message.
    Instantiated when priority == 'low'.
    """

    def describe(self):
        return f"{self.title} — low priority, handle when free"
