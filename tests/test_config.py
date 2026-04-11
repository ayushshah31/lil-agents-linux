"""Tests for the configuration system."""
import json
import pytest
from pathlib import Path
from lil_agents.config import Config, CharacterConfig, DEFAULT_CONFIG_PATH


class TestCharacterConfig:
    """Tests for CharacterConfig dataclass."""

    def test_character_config_defaults(self):
        """Test CharacterConfig default values."""
        cc = CharacterConfig()
        assert cc.visible is True
        assert cc.size == "medium"

    def test_character_config_to_dict(self):
        """Test CharacterConfig serialization to dict."""
        cc = CharacterConfig(visible=False, size="large")
        data = cc.to_dict()
        assert data == {"visible": False, "size": "large"}

    def test_character_config_from_dict(self):
        """Test CharacterConfig deserialization from dict."""
        data = {"visible": False, "size": "small"}
        cc = CharacterConfig.from_dict(data)
        assert cc.visible is False
        assert cc.size == "small"

    def test_character_config_from_dict_partial(self):
        """Test CharacterConfig deserialization with partial data."""
        data = {"visible": False}
        cc = CharacterConfig.from_dict(data)
        assert cc.visible is False
        assert cc.size == "medium"  # default


class TestDefaultConfig:
    """Tests for Config defaults."""

    def test_default_config(self):
        """Verify Config defaults: theme=peach, sound=True, display=auto, characters visible+medium."""
        config = Config()
        assert config.theme == "peach"
        assert config.sound_effects is True
        assert config.display == "auto"
        # Both characters should be visible and medium
        assert "goose" in config.characters
        assert "gemini" in config.characters
        assert config.characters["goose"].visible is True
        assert config.characters["goose"].size == "medium"
        assert config.characters["gemini"].visible is True
        assert config.characters["gemini"].size == "medium"


class TestConfigSerialization:
    """Tests for Config serialization/deserialization."""

    def test_config_to_dict(self):
        """Test Config serialization to dict."""
        config = Config(
            theme="nord",
            sound_effects=False,
            display="window",
            characters={
                "goose": CharacterConfig(visible=False, size="large"),
                "gemini": CharacterConfig(visible=True, size="small"),
            }
        )
        data = config.to_dict()

        assert data["theme"] == "nord"
        assert data["sound_effects"] is False
        assert data["display"] == "window"
        assert data["characters"]["goose"] == {"visible": False, "size": "large"}
        assert data["characters"]["gemini"] == {"visible": True, "size": "small"}

    def test_config_from_dict(self):
        """Test Config deserialization with custom values."""
        data = {
            "theme": "catppuccin",
            "sound_effects": False,
            "display": "tray",
            "characters": {
                "goose": {"visible": False, "size": "small"},
                "gemini": {"visible": True, "size": "large"},
            }
        }
        config = Config.from_dict(data)

        assert config.theme == "catppuccin"
        assert config.sound_effects is False
        assert config.display == "tray"
        assert config.characters["goose"].visible is False
        assert config.characters["goose"].size == "small"
        assert config.characters["gemini"].visible is True
        assert config.characters["gemini"].size == "large"

    def test_config_from_dict_partial(self):
        """Test Config deserialization merges with defaults."""
        data = {
            "theme": "nord",
            "characters": {
                "goose": {"visible": False}
            }
        }
        config = Config.from_dict(data)

        assert config.theme == "nord"
        assert config.sound_effects is True  # default
        assert config.display == "auto"  # default
        assert config.characters["goose"].visible is False
        assert config.characters["goose"].size == "medium"  # default
        assert config.characters["gemini"].visible is True  # default
        assert config.characters["gemini"].size == "medium"  # default


class TestConfigPersistence:
    """Tests for Config file persistence."""

    def test_config_save_and_load(self, tmp_path):
        """Test saving config to file and reloading it."""
        config_file = tmp_path / "config.json"
        config = Config(
            theme="nord",
            sound_effects=False,
            display="window",
            characters={
                "goose": CharacterConfig(visible=False, size="large"),
                "gemini": CharacterConfig(visible=True, size="small"),
            }
        )

        # Save
        config.save(config_file)
        assert config_file.exists()

        # Load
        loaded_config = Config.load(config_file)
        assert loaded_config.theme == "nord"
        assert loaded_config.sound_effects is False
        assert loaded_config.display == "window"
        assert loaded_config.characters["goose"].visible is False
        assert loaded_config.characters["goose"].size == "large"
        assert loaded_config.characters["gemini"].visible is True
        assert loaded_config.characters["gemini"].size == "small"

    def test_config_load_missing_file(self):
        """Test Config.load returns defaults for missing file."""
        missing_file = Path("/tmp/nonexistent_config_12345.json")
        config = Config.load(missing_file)

        assert config.theme == "peach"
        assert config.sound_effects is True
        assert config.display == "auto"
        assert config.characters["goose"].visible is True
        assert config.characters["goose"].size == "medium"

    def test_config_load_partial_data(self, tmp_path):
        """Test Config.load merges partial data with defaults."""
        config_file = tmp_path / "partial_config.json"
        partial_data = {
            "theme": "catppuccin",
            "characters": {
                "goose": {"visible": False}
            }
        }
        with open(config_file, "w") as f:
            json.dump(partial_data, f)

        config = Config.load(config_file)
        assert config.theme == "catppuccin"
        assert config.sound_effects is True  # default
        assert config.display == "auto"  # default
        assert config.characters["goose"].visible is False
        assert config.characters["goose"].size == "medium"  # default
        assert config.characters["gemini"].visible is True  # default

    def test_config_load_corrupt_file(self, tmp_path):
        """Test Config.load returns defaults for corrupt file."""
        config_file = tmp_path / "corrupt_config.json"
        with open(config_file, "w") as f:
            f.write("{invalid json")

        config = Config.load(config_file)
        assert config.theme == "peach"
        assert config.sound_effects is True
        assert config.display == "auto"
