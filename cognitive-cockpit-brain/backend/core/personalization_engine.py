"""Personalization Engine module.

Loads profile preferences from backend/profiles/profiles.json.
"""

import json
from pathlib import Path
from backend.config.settings import settings
from backend.state import ProfileState
from loguru import logger


class PersonalizationEngine:
    """Manages driver profile lookup and cockpit preference loading."""

    def __init__(self, profiles_file: Path = settings.PROFILES_FILE) -> None:
        self.profiles_file = profiles_file
        self.profiles_cache: dict = {}
        self.reload()

    def reload(self) -> None:
        if self.profiles_file.exists():
            try:
                with open(self.profiles_file, "r", encoding="utf-8") as f:
                    self.profiles_cache = json.load(f)
                logger.info(f"Loaded {len(self.profiles_cache)} profiles from {self.profiles_file.name}")
            except Exception as e:
                logger.error(f"Error loading profiles: {e}")

    def get_profile(self, driver_id: str) -> ProfileState:
        if driver_id not in self.profiles_cache:
            return ProfileState(
                driver_id="unknown_driver",
                name="Guest Driver",
                matched=False,
                theme="CYBER_NEON",
                temp_pref=21.0,
                playlist="Stellantis FM",
                driving_history_summary="Guest session active. Biometric profile not registered."
            )

        data = self.profiles_cache[driver_id]
        return ProfileState(
            driver_id=driver_id,
            name=data.get("name", driver_id.capitalize()),
            matched=True,
            theme=data.get("theme", "CYBER_NEON"),
            temp_pref=float(data.get("temp_pref", 21.5)),
            playlist=data.get("playlist", "Default Radio"),
            driving_history_summary=data.get("driving_history_summary", "Regular commuter. High safety rating.")
        )
