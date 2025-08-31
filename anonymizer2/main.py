"""
Anonymizer2 - Python Library for Text Anonymization
"""

from typing import List, Dict, Any, Optional, Union
from pathlib import Path
import json
import yaml

from .entity_recognizer import EntityRecognizer, Entity
from .anonymizer import Anonymizer, EntityMapping
from .config import ConfigManager, AnonymizerConfig


class Anonymizer2:
    """
    Main class for Anonymizer2 library

    This class provides a high-level interface for text anonymization
    with support for multiple entity types and reversible anonymization.
    """

    def __init__(
        self, config: Optional[Union[str, AnonymizerConfig, Dict[str, Any]]] = None
    ):
        """
        Initialize Anonymizer2

        Args:
            config: Configuration file path, configuration object, or configuration dictionary
        """
        # Initialize configuration
        self.config_manager = ConfigManager()

        if config is not None:
            if isinstance(config, str):
                # Load from file
                self.config_manager.config_file = config
                self.config_manager.load_config()
            elif isinstance(config, AnonymizerConfig):
                # Use provided config object
                self.config_manager.config = config
            elif isinstance(config, dict):
                # Use provided config dictionary
                self.config_manager.update_config(**config)

        # Initialize components
        self.entity_recognizer = EntityRecognizer()
        self.anonymizer = Anonymizer(
            reversible=self.config_manager.get_config().reversible
        )

    def anonymize_text(self, text: str) -> str:
        """
        Anonymize entities in the given text

        Args:
            text: Input text to anonymize

        Returns:
            Anonymized text
        """
        return self.anonymizer.anonymize_text(text)

    def restore_text(self, anonymized_text: str) -> str:
        """
        Restore original text from anonymized text (reversible mode only)

        Args:
            anonymized_text: Anonymized text to restore

        Returns:
            Restored original text

        Raises:
            ValueError: If anonymizer is not configured for reversible mode
        """
        return self.anonymizer.restore_text(anonymized_text)

    def recognize_entities(self, text: str) -> List[Entity]:
        """
        Recognize entities in the given text without anonymization

        Args:
            text: Input text to analyze

        Returns:
            List of recognized entities
        """
        return self.entity_recognizer.recognize_entities(text)

    def get_mappings(self) -> Dict[str, Dict[str, EntityMapping]]:
        """
        Get all entity mappings

        Returns:
            Dictionary of entity mappings
        """
        return self.anonymizer.get_mappings()

    def get_reverse_mappings(self) -> Dict[str, Dict[str, str]]:
        """
        Get reverse mappings for restoration

        Returns:
            Dictionary of reverse mappings
        """
        return self.anonymizer.get_reverse_mappings()

    def save_mappings(self, file_path: str) -> bool:
        """
        Save entity mappings to file

        Args:
            file_path: Path to save mappings file

        Returns:
            True if saved successfully, False otherwise
        """
        try:
            mappings = self.anonymizer.get_mappings()
            file_path_obj = Path(file_path)

            if file_path_obj.suffix.lower() == ".json":
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(mappings, f, indent=2, ensure_ascii=False, default=str)
            elif file_path_obj.suffix.lower() in [".yaml", ".yml"]:
                with open(file_path, "w", encoding="utf-8") as f:
                    yaml.dump(mappings, f, default_flow_style=False, allow_unicode=True)
            else:
                raise ValueError(f"Unsupported file format: {file_path_obj.suffix}")

            return True

        except Exception as e:
            print(f"Error saving mappings: {e}")
            return False

    def load_mappings(self, file_path: str) -> bool:
        """
        Load entity mappings from file

        Args:
            file_path: Path to mappings file

        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            file_path_obj = Path(file_path)

            if not file_path_obj.exists():
                return False

            if file_path_obj.suffix.lower() == ".json":
                with open(file_path, "r", encoding="utf-8") as f:
                    mappings = json.load(f)
            elif file_path_obj.suffix.lower() in [".yaml", ".yml"]:
                with open(file_path, "r", encoding="utf-8") as f:
                    mappings = yaml.safe_load(f)
            else:
                raise ValueError(f"Unsupported file format: {file_path_obj.suffix}")

            # Load mappings into anonymizer
            self.anonymizer.mappings.clear()
            self.anonymizer.reverse_mappings.clear()

            for entity_type, entity_mappings in mappings.items():
                self.anonymizer.mappings[entity_type] = {}
                self.anonymizer.reverse_mappings[entity_type] = {}

                for key, mapping in entity_mappings.items():
                    if isinstance(mapping, dict):
                        # Handle EntityMapping objects
                        entity_mapping = EntityMapping(**mapping)
                        self.anonymizer.mappings[entity_type][key] = entity_mapping
                        self.anonymizer.reverse_mappings[entity_type][
                            entity_mapping.original_text
                        ] = key
                    else:
                        # Handle simple string mappings
                        self.anonymizer.mappings[entity_type][key] = mapping
                        self.anonymizer.reverse_mappings[entity_type][mapping] = key

            return True

        except Exception as e:
            print(f"Error loading mappings: {e}")
            return False

    def get_statistics(self) -> Dict[str, int]:
        """
        Get anonymization statistics

        Returns:
            Dictionary with entity type counts
        """
        return self.anonymizer.get_statistics()

    def clear_mappings(self):
        """Clear all stored mappings"""
        self.anonymizer.clear_mappings()

    def update_config(self, **kwargs) -> bool:
        """
        Update configuration

        Args:
            **kwargs: Configuration key-value pairs to update

        Returns:
            True if config was updated successfully, False otherwise
        """
        return self.config_manager.update_config(**kwargs)

    def get_config(self) -> AnonymizerConfig:
        """
        Get current configuration

        Returns:
            Current configuration object
        """
        return self.config_manager.get_config()

    def save_config(self, file_path: Optional[str] = None) -> bool:
        """
        Save current configuration to file

        Args:
            file_path: Path to save configuration file (default: uses configured path)

        Returns:
            True if saved successfully, False otherwise
        """
        if file_path:
            original_file = self.config_manager.config_file
            self.config_manager.config_file = file_path
            result = self.config_manager.save_config()
            self.config_manager.config_file = original_file
            return result
        else:
            return self.config_manager.save_config()

    def get_supported_entity_types(self) -> List[str]:
        """
        Get list of supported entity types

        Returns:
            List of supported entity types
        """
        return self.entity_recognizer.get_supported_types()

    def get_entities_by_type(
        self, entities: List[Entity], entity_type: str
    ) -> List[Entity]:
        """
        Filter entities by type

        Args:
            entities: List of entities to filter
            entity_type: Entity type to filter by

        Returns:
            Filtered list of entities
        """
        return self.entity_recognizer.get_entities_by_type(entities, entity_type)

    def anonymize_file(self, input_path: str, output_path: str) -> bool:
        """
        Anonymize a file

        Args:
            input_path: Path to input file
            output_path: Path to output file

        Returns:
            True if processed successfully, False otherwise
        """
        try:
            input_path_obj = Path(input_path)

            if not input_path_obj.exists():
                print(f"Error: Input file not found: {input_path}")
                return False

            # Read file
            with open(input_path, "r", encoding="utf-8") as f:
                text = f.read()

            # Anonymize
            anonymized_text = self.anonymize_text(text)

            # Write output
            output_path_obj = Path(output_path)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(anonymized_text)

            return True

        except Exception as e:
            print(f"Error processing file: {e}")
            return False

    def batch_anonymize(
        self, input_paths: List[str], output_dir: str
    ) -> Dict[str, bool]:
        """
        Anonymize multiple files

        Args:
            input_paths: List of input file paths
            output_dir: Directory to save anonymized files

        Returns:
            Dictionary mapping file paths to success status
        """
        results = {}
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)

        for input_path in input_paths:
            input_path_obj = Path(input_path)
            output_path = output_dir_path / f"anonymized_{input_path_obj.name}"

            success = self.anonymize_file(input_path, str(output_path))
            results[input_path] = success

        return results

    def dry_run(self, text: str) -> Dict[str, Any]:
        """
        Perform a dry run to see what entities would be anonymized

        Args:
            text: Input text to analyze

        Returns:
            Dictionary with dry run results
        """
        entities = self.recognize_entities(text)

        # Group by type
        entities_by_type = {}
        for entity in entities:
            entity_type = entity.entity_type
            if entity_type not in entities_by_type:
                entities_by_type[entity_type] = []
            entities_by_type[entity_type].append(entity)

        return {
            "total_entities": len(entities),
            "entities_by_type": entities_by_type,
            "statistics": {
                entity_type: len(entities)
                for entity_type, entities in entities_by_type.items()
            },
        }


# Convenience functions for quick usage
def anonymize_text(text: str, reversible: bool = False) -> str:
    """
    Quick text anonymization function

    Args:
        text: Text to anonymize
        reversible: Whether to enable reversible mode

    Returns:
        Anonymized text
    """
    anonymizer = Anonymizer2(config={"reversible": reversible})
    return anonymizer.anonymize_text(text)


def recognize_entities(text: str) -> List[Entity]:
    """
    Quick entity recognition function

    Args:
        text: Text to analyze

    Returns:
        List of recognized entities
    """
    anonymizer = Anonymizer2()
    return anonymizer.recognize_entities(text)


def restore_text(anonymized_text: str, mappings: Dict[str, Dict[str, str]]) -> str:
    """
    Quick text restoration function

    Args:
        anonymized_text: Anonymized text to restore
        mappings: Entity mappings for restoration

    Returns:
        Restored original text
    """
    anonymizer = Anonymizer2(config={"reversible": True})
    anonymizer.anonymizer.reverse_mappings = mappings
    return anonymizer.restore_text(anonymized_text)
