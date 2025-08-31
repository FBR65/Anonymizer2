"""
Tests for Configuration Management
"""

import pytest
import tempfile
import os
from pathlib import Path
from config import ConfigManager, AnonymizerConfig


class TestAnonymizerConfig:
    """Test cases for AnonymizerConfig"""

    def test_default_config(self):
        """Test default configuration values"""
        config = AnonymizerConfig()

        assert config.reversible is False
        assert config.output_format == "text"
        assert isinstance(config.entity_types, list)
        assert len(config.entity_types) > 0
        assert "person" in config.entity_types
        assert isinstance(config.supported_formats, list)
        assert len(config.supported_formats) > 0
        assert "txt" in config.supported_formats
        assert isinstance(config.custom_mappings, dict)
        assert len(config.custom_mappings) == 0

    def test_config_with_values(self):
        """Test configuration with custom values"""
        config = AnonymizerConfig(
            reversible=True,
            output_format="json",
            entity_types=["person", "location"],
            batch_size=50,
        )

        assert config.reversible is True
        assert config.output_format == "json"
        assert config.entity_types == ["person", "location"]
        assert config.batch_size == 50


class TestConfigManager:
    """Test cases for ConfigManager"""

    def setup_method(self):
        """Setup test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = os.path.join(self.temp_dir, "test_config.yaml")
        self.config_manager = ConfigManager(self.config_file)

    def teardown_method(self):
        """Cleanup test fixtures"""
        if os.path.exists(self.config_file):
            os.remove(self.config_file)
        os.rmdir(self.temp_dir)

    def test_initialization(self):
        """Test ConfigManager initialization"""
        assert self.config_manager.config_file == self.config_file
        assert isinstance(self.config_manager.config, AnonymizerConfig)

    def test_load_config_nonexistent(self):
        """Test loading configuration from non-existent file"""
        nonexistent_file = os.path.join(self.temp_dir, "nonexistent.yaml")
        config_manager = ConfigManager(nonexistent_file)

        # Should create default config file
        assert os.path.exists(nonexistent_file)
        assert config_manager.load_config() is True

    def test_save_and_load_config(self):
        """Test saving and loading configuration"""
        # Update config
        self.config_manager.update_config(
            reversible=True, output_format="json", batch_size=200
        )

        # Save config
        assert self.config_manager.save_config() is True
        assert os.path.exists(self.config_file)

        # Load config in new manager
        new_config_manager = ConfigManager(self.config_file)
        assert new_config_manager.load_config() is True

        # Verify loaded config
        config = new_config_manager.get_config()
        assert config.reversible is True
        assert config.output_format == "json"
        assert config.batch_size == 200

    def test_load_config_yaml(self):
        """Test loading YAML configuration"""
        # Create test YAML file
        yaml_content = """
reversible: true
output_format: json
batch_size: 150
entity_types:
  - person
  - location
  - phone
"""

        with open(self.config_file, "w") as f:
            f.write(yaml_content)

        # Load config
        assert self.config_manager.load_config() is True

        config = self.config_manager.get_config()
        assert config.reversible is True
        assert config.output_format == "json"
        assert config.batch_size == 150
        assert config.entity_types == ["person", "location", "phone"]

    def test_load_config_json(self):
        """Test loading JSON configuration"""
        # Create test JSON file
        json_content = """
{
  "reversible": true,
  "output_format": "json",
  "batch_size": 150,
  "entity_types": ["person", "location", "phone"]
}
"""

        json_file = os.path.join(self.temp_dir, "test_config.json")
        config_manager = ConfigManager(json_file)

        with open(json_file, "w") as f:
            f.write(json_content)

        # Load config
        assert config_manager.load_config() is True

        config = config_manager.get_config()
        assert config.reversible is True
        assert config.output_format == "json"
        assert config.batch_size == 150
        assert config.entity_types == ["person", "location", "phone"]

        # Cleanup
        os.remove(json_file)

    def test_update_config(self):
        """Test updating configuration"""
        # Update config
        result = self.config_manager.update_config(reversible=True, batch_size=300)

        assert result is True

        config = self.config_manager.get_config()
        assert config.reversible is True
        assert config.batch_size == 300
        # Other values should remain unchanged
        assert config.output_format == "text"

    def test_update_config_unknown_key(self):
        """Test updating configuration with unknown key"""
        result = self.config_manager.update_config(unknown_key="value")

        assert result is True  # Should not fail, but should warn
        config = self.config_manager.get_config()
        assert not hasattr(config, "unknown_key")

    def test_reset_config(self):
        """Test resetting configuration to defaults"""
        # Modify config
        self.config_manager.update_config(reversible=True, batch_size=500)

        config_before = self.config_manager.get_config()
        assert config_before.reversible is True
        assert config_before.batch_size == 500

        # Reset config
        assert self.config_manager.reset_config() is True

        config_after = self.config_manager.get_config()
        assert config_after.reversible is False
        assert config_after.batch_size == 100  # Default value

    def test_validate_config_valid(self):
        """Test validating valid configuration"""
        # Valid config
        self.config_manager.update_config(
            reversible=True, output_format="json", batch_size=50
        )

        assert self.config_manager.validate_config() is True

    def test_validate_config_invalid(self):
        """Test validating invalid configuration"""
        # Invalid config
        self.config_manager.update_config(
            reversible="invalid",  # Should be bool
            output_format=123,  # Should be str
            batch_size=-1,  # Should be positive
        )

        assert self.config_manager.validate_config() is False

    def test_get_entity_prefixes(self):
        """Test getting entity prefixes"""
        prefixes = self.config_manager.get_entity_prefixes()

        assert isinstance(prefixes, dict)
        assert "person" in prefixes
        assert prefixes["person"] == "PERS"
        assert "location" in prefixes
        assert prefixes["location"] == "ORT"
        assert "phone" in prefixes
        assert prefixes["phone"] == "TEL"

    def test_merge_custom_mappings(self):
        """Test merging custom mappings"""
        custom_mappings = {
            "person": {"Max": "PERSON1"},
            "location": {"Berlin": "LOCATION1"},
        }

        merged = self.config_manager.merge_custom_mappings(custom_mappings)

        assert isinstance(merged, dict)
        assert "person" in merged
        assert "location" in merged
        assert merged["person"]["Max"] == "PERSON1"
        assert merged["location"]["Berlin"] == "LOCATION1"

        # Should also include existing custom mappings
        self.config_manager.config.custom_mappings = {
            "email": {"test@example.com": "EMAIL1"}
        }

        merged_with_existing = self.config_manager.merge_custom_mappings(
            custom_mappings
        )
        assert "email" in merged_with_existing
        assert merged_with_existing["email"]["test@example.com"] == "EMAIL1"

    def test_get_config(self):
        """Test getting configuration object"""
        config = self.config_manager.get_config()

        assert isinstance(config, AnonymizerConfig)
        assert config.reversible is False
        assert config.output_format == "text"

    def test_save_config_custom_path(self):
        """Test saving configuration to custom path"""
        custom_path = os.path.join(self.temp_dir, "custom_config.yaml")

        # Update config
        self.config_manager.update_config(reversible=True)

        # Save to custom path
        result = self.config_manager.save_config(custom_path)
        assert result is True
        assert os.path.exists(custom_path)

        # Verify original config file is unchanged
        assert not os.path.exists(self.config_file)

        # Cleanup
        os.remove(custom_path)
