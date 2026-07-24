"""Personalization Engine module.

Matches recognized driver identity against driver_profiles.json to deliver personalized
cabin greetings, ambient climate settings, audio playlist selection, and driving history metrics.
"""

from dataclasses import dataclass, field
import json
from loguru import logger

from config.settings import settings


@dataclass
class DriverPersonalizationProfile:
    """Structure encapsulating driver personalization options."""
    driver_id: str
    name: str
    greeting: str
    theme: str
    playlist: str
    temperature_preference: float
    driving_history: list[str] = field(default_factory=list)
    enrollment_suggested: bool = False


class PersonalizationEngine:
    """Manages driver profile lookup and cockpit setting adjustments based on biometrics."""

    def __init__(self, profiles_path: Path = settings.PROFILES_PATH) -> None:
        """Initialize personalization manager and load profiles cache."""
        self.profiles_path = profiles_path
        self.profiles_cache: dict = {}
        self.reload_profiles()

    def reload_profiles(self) -> None:
        """Reload driver profiles from disk JSON file."""
        if self.profiles_path.exists():
            try:
                with open(self.profiles_path, "r", encoding="utf-8") as f:
                    self.profiles_cache = json.load(f)
                logger.info(f"Loaded {len(self.profiles_cache)} driver profile(s) from {self.profiles_path.name}")
            except Exception as e:
                logger.error(f"Failed to load driver profiles: {e}")
                self.profiles_cache = {}
        else:
            logger.warning(f"Profiles file {self.profiles_path} does not exist. Using defaults.")
            self.profiles_cache = {}

    def get_profile(self, driver_id: str) -> DriverPersonalizationProfile:
        """Fetch profile details for given driver ID.

        Args:
            driver_id: Recognized driver identifier or 'unknown_driver'.

        Returns:
            DriverPersonalizationProfile object.
        """
        # Always check for updated profiles file
        if not self.profiles_cache:
            self.reload_profiles()

        if driver_id == "unknown_driver" or driver_id not in self.profiles_cache:
            return DriverPersonalizationProfile(
                driver_id="unknown_driver",
                name="Guest Driver",
                greeting="Welcome to Stellantis Smart Cockpit! Would you like to enroll your driver profile?",
                theme="CYBER_NEON",
                playlist="Stellantis Smart FM",
                temperature_preference=21.0,
                driving_history=[
                    "Guest session active",
                    "No biometric profile recorded",
                    "Run scripts/enroll_driver.py to register"
                ],
                enrollment_suggested=True
            )

        data = self.profiles_cache[driver_id]
        name = data.get("name", driver_id.capitalize())
        theme = data.get("theme", "CYBER_NEON")
        playlist = data.get("playlist", "Default Radio")
        temp_pref = float(data.get("temp_pref", 21.5))
        history = data.get("driving_history", ["Regular commuter", "Good safety record"])

        greeting = f"Welcome back, {name}! Restoring your climate ({temp_pref}°C) and playlist."

        return DriverPersonalizationProfile(
            driver_id=driver_id,
            name=name,
            greeting=greeting,
            theme=theme,
            playlist=playlist,
            temperature_preference=temp_pref,
            driving_history=history,
            enrollment_suggested=False
        )


_personalization_instance = PersonalizationEngine()

def get_profile(driver_id: str) -> DriverPersonalizationProfile:
    """Module contract function to get driver personalization profile."""
    return _personalization_instance.get_profile(driver_id)
