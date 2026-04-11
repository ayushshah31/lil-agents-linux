"""Configuration system for lil-agents-linux."""
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, Any


# Default config file location
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "lil-agents" / "config.json"


@dataclass
class CharacterConfig:
    """Configuration for a character (goose, gemini, etc.)."""

    visible: bool = True
    size: str = "medium"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return asdict(self)

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "CharacterConfig":
        """Deserialize from dictionary, merging with defaults."""
        defaults = CharacterConfig()
        return CharacterConfig(
            visible=data.get("visible", defaults.visible),
            size=data.get("size", defaults.size),
        )


@dataclass
class Config:
    """Main configuration for lil-agents-linux."""

    theme: str = "peach"
    sound_effects: bool = True
    display: str = "auto"
    characters: Dict[str, CharacterConfig] = field(default_factory=lambda: {
        "goose": CharacterConfig(),
        "gemini": CharacterConfig(),
    })

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "theme": self.theme,
            "sound_effects": self.sound_effects,
            "display": self.display,
            "characters": {
                name: char.to_dict()
                for name, char in self.characters.items()
            }
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Config":
        """Deserialize from dictionary, merging with defaults."""
        defaults = Config()

        # Extract characters data
        characters_data = data.get("characters", {})
        characters = {}

        # For each default character, merge with provided data
        for char_name, default_char in defaults.characters.items():
            if char_name in characters_data:
                characters[char_name] = CharacterConfig.from_dict(characters_data[char_name])
            else:
                characters[char_name] = CharacterConfig(
                    visible=default_char.visible,
                    size=default_char.size
                )

        # Add any new characters from the data
        for char_name, char_data in characters_data.items():
            if char_name not in characters:
                characters[char_name] = CharacterConfig.from_dict(char_data)

        return Config(
            theme=data.get("theme", defaults.theme),
            sound_effects=data.get("sound_effects", defaults.sound_effects),
            display=data.get("display", defaults.display),
            characters=characters,
        )

    def save(self, path: Path) -> None:
        """Save configuration to file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @staticmethod
    def load(path: Path) -> "Config":
        """Load configuration from file, returning defaults if missing or corrupt."""
        path = Path(path)

        if not path.exists():
            return Config()

        try:
            with open(path, "r") as f:
                data = json.load(f)
            return Config.from_dict(data)
        except (json.JSONDecodeError, IOError):
            # Return defaults if file is corrupt or unreadable
            return Config()
