"""Runtime settings for the oss-weekly-zh backend.

Settings are read from environment variables so the same code can run
locally and on whichever host is chosen later, without code changes.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    """Backend settings with local-development defaults."""

    app_name: str = "oss-weekly-zh"
    environment: str = "development"
    # SQLite file used from the schema step onwards. Relative paths are
    # resolved from the backend/ directory when the server starts there.
    database_url: str = "sqlite:///./oss_weekly.db"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_name=os.getenv("OSS_WEEKLY_APP_NAME", cls.app_name),
            environment=os.getenv("OSS_WEEKLY_ENV", cls.environment),
            database_url=os.getenv("OSS_WEEKLY_DATABASE_URL", cls.database_url),
        )
