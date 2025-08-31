"""
Anonymization Engine for Entity Replacement
"""

from typing import List, Dict, Any, Optional
import re
from dataclasses import dataclass
from .entity_recognizer import Entity, EntityRecognizer


@dataclass
class EntityMapping:
    """Data class for entity mappings"""

    original_text: str
    anonymized_text: str
    entity_type: str
    counter: int


class Anonymizer:
    """Anonymization engine for replacing entities with consistent labels"""

    def __init__(self, reversible: bool = False):
        """
        Initialize the anonymizer

        Args:
            reversible: Whether to maintain reverse mapping for anonymization
        """
        self.entity_recognizer = EntityRecognizer()
        self.reversible = reversible
        self.mappings: Dict[str, Dict[str, EntityMapping]] = {}
        self.reverse_mappings: Dict[str, Dict[str, str]] = {}
        self.counters: Dict[str, int] = {}

        # Entity type prefixes for anonymization
        self.entity_prefixes = {
            "PERSON": "PERS",
            "LOCATION": "ORT",
            "PHONE": "TEL",
            "IBAN": "IBAN",
            "EMAIL": "EMAIL",
            "ORGANIZATION": "ORG",
            "DATE": "DATE",
            "LICENSE_PLATE": "FZ",
            "BANK_STATEMENT": "BS",
        }

    def anonymize_text(self, text: str) -> str:
        """
        Anonymize entities in the given text

        Args:
            text: Input text to anonymize

        Returns:
            Anonymized text
        """
        # Recognize entities
        entities = self.entity_recognizer.recognize_entities(text)
        print(f"DEBUG: Recognized {len(entities)} entities:")
        for entity in entities:
            print(
                f"  - {entity.entity_type}: '{entity.text}' (pos: {entity.start_pos}-{entity.end_pos})"
            )

        # Sort entities by position (reverse order) to handle position shifts correctly
        entities.sort(key=lambda x: x.start_pos, reverse=True)

        # Start with original text
        anonymized_text = text

        for entity in entities:
            # Generate anonymized label
            anonymized_label = self._generate_anonymized_label(entity)
            print(
                f"DEBUG: Replacing '{entity.text}' with '{anonymized_label}' (type: {entity.entity_type})"
            )

            # Replace entity in text (working backwards to avoid position shifts)
            anonymized_text = (
                anonymized_text[: entity.start_pos]
                + anonymized_label
                + anonymized_text[entity.end_pos :]
            )

            # Store mapping if reversible
            if self.reversible:
                self._store_mapping(entity, anonymized_label)

        return anonymized_text

    def _generate_anonymized_label(self, entity: Entity) -> str:
        """
        Generate anonymized label for entity

        Args:
            entity: Entity to anonymize

        Returns:
            Anonymized label
        """
        entity_type = entity.entity_type
        prefix = self.entity_prefixes.get(entity_type, "ENT")

        # Initialize counter if not exists
        if entity_type not in self.counters:
            self.counters[entity_type] = 1

        # Generate label
        label = f"{prefix}{self.counters[entity_type]}"

        # Increment counter
        self.counters[entity_type] += 1

        return label

    def _store_mapping(self, entity: Entity, anonymized_label: str):
        """
        Store mapping for reversible anonymization

        Args:
            entity: Original entity
            anonymized_label: Generated anonymized label
        """
        entity_type = entity.entity_type

        # Initialize mapping dictionaries
        if entity_type not in self.mappings:
            self.mappings[entity_type] = {}
            self.reverse_mappings[entity_type] = {}

        # Store mapping
        self.mappings[entity_type][anonymized_label] = EntityMapping(
            original_text=entity.text,
            anonymized_text=anonymized_label,
            entity_type=entity_type,
            counter=self.counters[entity_type] - 1,
        )

        # Store reverse mapping
        self.reverse_mappings[entity_type][entity.text] = anonymized_label

    def restore_text(self, anonymized_text: str) -> str:
        """
        Restore original text from anonymized text (reversible mode only)

        Args:
            anonymized_text: Anonymized text to restore

        Returns:
            Restored original text
        """
        if not self.reversible:
            raise ValueError("Anonymizer not configured for reversible mode")

        restored_text = anonymized_text

        # Replace anonymized labels with original text
        for entity_type, mappings in self.mappings.items():
            for anonymized_label, mapping in mappings.items():
                # Use word boundaries to avoid partial replacements
                pattern = r"\b" + re.escape(anonymized_label) + r"\b"
                restored_text = re.sub(pattern, mapping.original_text, restored_text)

        return restored_text

    def get_mappings(self) -> Dict[str, Dict[str, EntityMapping]]:
        """
        Get all entity mappings

        Returns:
            Dictionary of entity mappings
        """
        return self.mappings

    def get_reverse_mappings(self) -> Dict[str, Dict[str, str]]:
        """
        Get reverse mappings for restoration

        Returns:
            Dictionary of reverse mappings
        """
        return self.reverse_mappings

    def clear_mappings(self):
        """Clear all stored mappings"""
        self.mappings.clear()
        self.reverse_mappings.clear()
        self.counters.clear()

    def get_statistics(self) -> Dict[str, int]:
        """
        Get anonymization statistics

        Returns:
            Dictionary with entity type counts
        """
        return self.counters.copy()
