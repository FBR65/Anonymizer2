"""
Tests for Entity Recognizer
"""

import pytest
from entity_recognizer import EntityRecognizer, Entity


class TestEntityRecognizer:
    """Test cases for EntityRecognizer"""

    def setup_method(self):
        """Setup test fixtures"""
        self.recognizer = EntityRecognizer()

    def test_initialization(self):
        """Test EntityRecognizer initialization"""
        assert self.recognizer is not None
        assert hasattr(self.recognizer, "supported_types")
        assert isinstance(self.recognizer.supported_types, dict)

    def test_get_supported_types(self):
        """Test getting supported entity types"""
        supported_types = self.recognizer.get_supported_types()
        assert isinstance(supported_types, list)
        assert len(supported_types) > 0
        assert "person" in supported_types
        assert "location" in supported_types

    def test_recognize_entities_empty_text(self):
        """Test entity recognition with empty text"""
        entities = self.recognizer.recognize_entities("")
        assert isinstance(entities, list)
        assert len(entities) == 0

    def test_recognize_entities_simple_text(self):
        """Test entity recognition with simple text"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
        entities = self.recognizer.recognize_entities(text)

        assert isinstance(entities, list)
        # Note: Actual results depend on langextract capabilities
        # This test mainly checks that the method runs without error

    def test_get_entities_by_type(self):
        """Test filtering entities by type"""
        entities = [
            Entity("Max Müller", "PERSON", 0, 12, 0.9),
            Entity("Berlin", "LOCATION", 18, 24, 0.8),
            Entity("0123456789", "PHONE", 29, 41, 0.7),
        ]

        person_entities = self.recognizer.get_entities_by_type(entities, "PERSON")
        assert len(person_entities) == 1
        assert person_entities[0].text == "Max Müller"

        location_entities = self.recognizer.get_entities_by_type(entities, "LOCATION")
        assert len(location_entities) == 1
        assert location_entities[0].text == "Berlin"

        phone_entities = self.recognizer.get_entities_by_type(entities, "PHONE")
        assert len(phone_entities) == 1
        assert phone_entities[0].text == "0123456789"

    def test_get_entities_by_type_no_match(self):
        """Test filtering entities by type with no matches"""
        entities = [
            Entity("Max Müller", "PERSON", 0, 12, 0.9),
            Entity("Berlin", "LOCATION", 18, 24, 0.8),
        ]

        email_entities = self.recognizer.get_entities_by_type(entities, "EMAIL")
        assert len(email_entities) == 0

    def test_map_entity_type_direct_mapping(self):
        """Test direct entity type mapping"""
        mapped_type = self.recognizer._map_entity_type("PERSON")
        assert mapped_type == "PERSON"

        mapped_type = self.recognizer._map_entity_type("LOCATION")
        assert mapped_type == "LOCATION"

        mapped_type = self.recognizer._map_entity_type("PHONE")
        assert mapped_type == "PHONE"

    def test_map_entity_type_fallback_mapping(self):
        """Test fallback entity type mapping"""
        mapped_type = self.recognizer._map_entity_type("NAME")
        assert mapped_type == "PERSON"

        mapped_type = self.recognizer._map_entity_type("CITY")
        assert mapped_type == "LOCATION"

        mapped_type = self.recognizer._map_entity_type("PHONE_NUMBER")
        assert mapped_type == "PHONE"

        mapped_type = self.recognizer._map_entity_type("EMAIL_ADDRESS")
        assert mapped_type == "EMAIL"

    def test_map_entity_type_unknown(self):
        """Test mapping unknown entity type"""
        mapped_type = self.recognizer._map_entity_type("UNKNOWN_TYPE")
        assert mapped_type is None

    def test_map_entity_case_insensitive(self):
        """Test case insensitive entity type mapping"""
        mapped_type = self.recognizer._map_entity_type("person")
        assert mapped_type == "PERSON"

        mapped_type = self.recognizer._map_entity_type("Person")
        assert mapped_type == "PERSON"
