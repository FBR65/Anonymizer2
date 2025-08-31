"""
Configuration Management for Anonymizer2
"""

import yaml
import json
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, asdict


@dataclass
class AnonymizerConfig:
    """Configuration class for the anonymizer"""

    reversible: bool = False
    output_format: str = "text"
    entity_types: list = None
    batch_size: int = 100
    supported_formats: list = None
    custom_mappings: Dict[str, Dict[str, str]] = None

    def __post_init__(self):
        """Initialize default values"""
        if self.entity_types is None:
            self.entity_types = [
                "person",
                "location",
                "phone",
                "iban",
                "email",
                "organization",
                "date",
                "license_plate",
                "bank_statement",
            ]

        if self.supported_formats is None:
            self.supported_formats = ["txt", "csv", "pdf", "docx", "json", "xml"]

        if self.custom_mappings is None:
            self.custom_mappings = {}


class ConfigManager:
    """Configuration manager for Anonymizer2"""

    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration manager

        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file or "anonymizer_config.yaml"
        self.config = AnonymizerConfig()
        self.load_config()

    def load_config(self) -> bool:
        """
        Load configuration from file

        Returns:
            True if config was loaded successfully, False otherwise
        """
        try:
            config_path = Path(self.config_file)

            if not config_path.exists():
                # Create default config file
                self.save_config()
                return True

            with open(config_path, "r", encoding="utf-8") as f:
                if (
                    config_path.suffix.lower() == ".yaml"
                    or config_path.suffix.lower() == ".yml"
                ):
                    config_data = yaml.safe_load(f)
                elif config_path.suffix.lower() == ".json":
                    config_data = json.load(f)
                else:
                    raise ValueError(
                        f"Unsupported config file format: {config_path.suffix}"
                    )

            # Update config with loaded data
            for key, value in config_data.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)

            return True

        except Exception as e:
            print(f"Error loading config: {e}")
            return False

    def save_config(self) -> bool:
        """
        Save current configuration to file

        Returns:
            True if config was saved successfully, False otherwise
        """
        try:
            config_path = Path(self.config_file)

            # Create directory if it doesn't exist
            config_path.parent.mkdir(parents=True, exist_ok=True)

            # Convert config to dict
            config_dict = asdict(self.config)

            with open(config_path, "w", encoding="utf-8") as f:
                if (
                    config_path.suffix.lower() == ".yaml"
                    or config_path.suffix.lower() == ".yml"
                ):
                    yaml.dump(
                        config_dict, f, default_flow_style=False, allow_unicode=True
                    )
                elif config_path.suffix.lower() == ".json":
                    json.dump(config_dict, f, indent=2, ensure_ascii=False)
                else:
                    raise ValueError(
                        f"Unsupported config file format: {config_path.suffix}"
                    )

            return True

        except Exception as e:
            print(f"Error saving config: {e}")
            return False

    def get_config(self) -> AnonymizerConfig:
        """
        Get current configuration

        Returns:
            Current configuration object
        """
        return self.config

    def update_config(self, **kwargs) -> bool:
        """
        Update configuration with new values

        Args:
            **kwargs: Configuration key-value pairs to update

        Returns:
            True if config was updated successfully, False otherwise
        """
        try:
            for key, value in kwargs.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
                else:
                    print(f"Warning: Unknown config key: {key}")

            return True

        except Exception as e:
            print(f"Error updating config: {e}")
            return False

    def reset_config(self) -> bool:
        """
        Reset configuration to defaults

        Returns:
            True if config was reset successfully, False otherwise
        """
        try:
            self.config = AnonymizerConfig()
            return True

        except Exception as e:
            print(f"Error resetting config: {e}")
            return False

    def validate_config(self) -> bool:
        """
        Validate current configuration

        Returns:
            True if config is valid, False otherwise
        """
        try:
            # Check required fields
            if not isinstance(self.config.reversible, bool):
                return False

            if not isinstance(self.config.output_format, str):
                return False

            if not isinstance(self.config.entity_types, list):
                return False

            if (
                not isinstance(self.config.batch_size, int)
                or self.config.batch_size <= 0
            ):
                return False

            if not isinstance(self.config.supported_formats, list):
                return False

            # Check entity types
            valid_entity_types = {
                "person",
                "location",
                "phone",
                "iban",
                "email",
                "organization",
                "date",
                "license_plate",
                "bank_statement",
            }

            for entity_type in self.config.entity_types:
                if entity_type not in valid_entity_types:
                    print(f"Warning: Unknown entity type: {entity_type}")

            return True

        except Exception as e:
            print(f"Error validating config: {e}")
            return False

    def get_entity_prefixes(self) -> Dict[str, str]:
        """
        Get entity type prefixes for anonymization

        Returns:
            Dictionary mapping entity types to prefixes
        """
        return {
            "person": "PERS",
            "location": "ORT",
            "phone": "TEL",
            "iban": "IBAN",
            "email": "EMAIL",
            "organization": "ORG",
            "date": "DATE",
            "license_plate": "FZ",
            "bank_statement": "BS",
        }

    def merge_custom_mappings(
        self, custom_mappings: Dict[str, Dict[str, str]]
    ) -> Dict[str, Dict[str, str]]:
        """
        Merge custom mappings with default mappings

        Args:
            custom_mappings: Custom mappings to merge

        Returns:
            Merged mappings dictionary
        """
        merged_mappings = self.config.custom_mappings.copy()

        for entity_type, mappings in custom_mappings.items():
            if entity_type not in merged_mappings:
                merged_mappings[entity_type] = {}

            merged_mappings[entity_type].update(mappings)

        return merged_mappings
