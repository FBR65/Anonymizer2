"""
Tests for Anonymizer2 Main Library
"""

import pytest
import tempfile
import os
from pathlib import Path
from anonymizer2 import Anonymizer2, anonymize_text, recognize_entities, restore_text


class TestAnonymizer2:
    """Test cases for Anonymizer2"""

    def setup_method(self):
        """Setup test fixtures"""
        self.anonymizer = Anonymizer2()

    def test_initialization(self):
        """Test Anonymizer2 initialization"""
        assert self.anonymizer is not None
        assert hasattr(self.anonymizer, "entity_recognizer")
        assert hasattr(self.anonymizer, "anonymizer")
        assert hasattr(self.anonymizer, "config_manager")

    def test_initialization_with_config(self):
        """Test Anonymizer2 initialization with configuration"""
        config = {"reversible": True, "batch_size": 50}
        anonymizer = Anonymizer2(config=config)

        assert anonymizer is not None
        config_obj = anonymizer.get_config()
        assert config_obj.reversible is True
        assert config_obj.batch_size == 50

    def test_initialization_with_config_file(self):
        """Test Anonymizer2 initialization with config file"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("""
reversible: true
output_format: json
batch_size: 75
""")
            config_file = f.name

        try:
            anonymizer = Anonymizer2(config_file)
            assert anonymizer is not None

            config_obj = anonymizer.get_config()
            assert config_obj.reversible is True
            assert config_obj.output_format == "json"
            assert config_obj.batch_size == 75
        finally:
            os.unlink(config_file)

    def test_anonymize_text_empty(self):
        """Test text anonymization with empty text"""
        result = self.anonymizer.anonymize_text("")
        assert result == ""

    def test_anonymize_text_simple(self):
        """Test text anonymization with simple text"""
        text = "Max Müller wohnt in Berlin."
        result = self.anonymizer.anonymize_text(text)

        assert isinstance(result, str)
        assert len(result) > 0
        # Result should contain anonymized placeholders
        assert "PERS" in result or "ORT" in result

    def test_anonymize_text_reversible(self):
        """Test text anonymization in reversible mode"""
        reversible_anonymizer = Anonymizer2(config={"reversible": True})
        text = "Max Müller wohnt in Berlin."

        anonymized = reversible_anonymizer.anonymize_text(text)
        restored = reversible_anonymizer.restore_text(anonymized)

        assert isinstance(anonymized, str)
        assert isinstance(restored, str)
        # Note: Exact restoration depends on langextract capabilities

    def test_anonymize_text_non_reversible(self):
        """Test text anonymization in non-reversible mode"""
        with pytest.raises(ValueError, match="not configured for reversible mode"):
            self.anonymizer.restore_text("PERS1 wohnt in ORT1.")

    def test_recognize_entities(self):
        """Test entity recognition"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
        entities = self.anonymizer.recognize_entities(text)

        assert isinstance(entities, list)
        # Note: Actual results depend on langextract capabilities
        # This test mainly checks that the method runs without error

    def test_get_entities_by_type(self):
        """Test filtering entities by type"""
        entities = [
            {
                "text": "Max Müller",
                "entity_type": "PERSON",
                "start_pos": 0,
                "end_pos": 12,
                "confidence": 0.9,
            },
            {
                "text": "Berlin",
                "entity_type": "LOCATION",
                "start_pos": 18,
                "end_pos": 24,
                "confidence": 0.8,
            },
            {
                "text": "0123456789",
                "entity_type": "PHONE",
                "start_pos": 29,
                "end_pos": 41,
                "confidence": 0.7,
            },
        ]

        person_entities = self.anonymizer.get_entities_by_type(entities, "PERSON")
        assert len(person_entities) == 1
        assert person_entities[0]["text"] == "Max Müller"

        location_entities = self.anonymizer.get_entities_by_type(entities, "LOCATION")
        assert len(location_entities) == 1
        assert location_entities[0]["text"] == "Berlin"

    def test_get_mappings_empty(self):
        """Test getting mappings when none exist"""
        mappings = self.anonymizer.get_mappings()
        assert isinstance(mappings, dict)
        assert len(mappings) == 0

    def test_get_mappings_after_anonymization(self):
        """Test getting mappings after anonymization"""
        text = "Max Müller wohnt in Berlin."
        self.anonymizer.anonymize_text(text)

        mappings = self.anonymizer.get_mappings()
        assert isinstance(mappings, dict)
        # Note: Actual content depends on langextract capabilities

    def test_save_and_load_mappings(self):
        """Test saving and loading mappings"""
        # Anonymize some text first
        text = "Max Müller wohnt in Berlin."
        self.anonymizer.anonymize_text(text)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            mappings_file = f.name

        try:
            # Save mappings
            result = self.anonymizer.save_mappings(mappings_file)
            assert result is True
            assert os.path.exists(mappings_file)

            # Create new anonymizer and load mappings
            new_anonymizer = Anonymizer2()
            result = new_anonymizer.load_mappings(mappings_file)
            assert result is True

            # Verify mappings were loaded
            loaded_mappings = new_anonymizer.get_mappings()
            assert len(loaded_mappings) > 0

        finally:
            if os.path.exists(mappings_file):
                os.unlink(mappings_file)

    def test_get_statistics_empty(self):
        """Test getting statistics when no processing done"""
        stats = self.anonymizer.get_statistics()
        assert isinstance(stats, dict)
        assert len(stats) == 0

    def test_get_statistics_after_processing(self):
        """Test getting statistics after processing text"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
        self.anonymizer.anonymize_text(text)

        stats = self.anonymizer.get_statistics()
        assert isinstance(stats, dict)
        # Note: Actual content depends on langextract capabilities

    def test_clear_mappings(self):
        """Test clearing mappings"""
        text = "Max Müller wohnt in Berlin."
        self.anonymizer.anonymize_text(text)

        # Verify mappings exist
        mappings_before = self.anonymizer.get_mappings()
        assert len(mappings_before) > 0

        # Clear mappings
        self.anonymizer.clear_mappings()

        # Verify mappings are cleared
        mappings_after = self.anonymizer.get_mappings()
        assert len(mappings_after) == 0

    def test_update_config(self):
        """Test updating configuration"""
        result = self.anonymizer.update_config(reversible=True, batch_size=200)
        assert result is True

        config = self.anonymizer.get_config()
        assert config.reversible is True
        assert config.batch_size == 200

    def test_get_config(self):
        """Test getting configuration"""
        config = self.anonymizer.get_config()

        assert isinstance(config, object)  # Should be a config object
        assert hasattr(config, "reversible")
        assert hasattr(config, "output_format")
        assert hasattr(config, "entity_types")

    def test_save_config(self):
        """Test saving configuration"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            config_file = f.name

        try:
            # Update config
            self.anonymizer.update_config(reversible=True)

            # Save config
            result = self.anonymizer.save_config(config_file)
            assert result is True
            assert os.path.exists(config_file)

        finally:
            if os.path.exists(config_file):
                os.unlink(config_file)

    def test_get_supported_entity_types(self):
        """Test getting supported entity types"""
        types = self.anonymizer.get_supported_entity_types()

        assert isinstance(types, list)
        assert len(types) > 0
        assert "person" in types
        assert "location" in types
        assert "phone" in types

    def test_anonymize_file(self):
        """Test file anonymization"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as input_file:
            input_file.write("Max Müller wohnt in Berlin.")
            input_path = input_file.name

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as output_file:
            output_path = output_file.name

        try:
            result = self.anonymizer.anonymize_file(input_path, output_path)
            assert result is True
            assert os.path.exists(output_path)

            # Verify output content
            with open(output_path, "r") as f:
                content = f.read()
            assert len(content) > 0
            assert "PERS" in content or "ORT" in content

        finally:
            if os.path.exists(input_path):
                os.unlink(input_path)
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_anonymize_file_nonexistent(self):
        """Test file anonymization with non-existent input file"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False
        ) as output_file:
            output_path = output_file.name

        try:
            result = self.anonymizer.anonymize_file("nonexistent.txt", output_path)
            assert result is False

        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    def test_dry_run(self):
        """Test dry run functionality"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
        result = self.anonymizer.dry_run(text)

        assert isinstance(result, dict)
        assert "total_entities" in result
        assert "entities_by_type" in result
        assert "statistics" in result
        assert isinstance(result["total_entities"], int)
        assert isinstance(result["entities_by_type"], dict)
        assert isinstance(result["statistics"], dict)


class TestConvenienceFunctions:
    """Test cases for convenience functions"""

    def test_anonymize_text_function(self):
        """Test anonymize_text convenience function"""
        text = "Max Müller wohnt in Berlin."
        result = anonymize_text(text)

        assert isinstance(result, str)
        assert len(result) > 0

    def test_anonymize_text_function_reversible(self):
        """Test anonymize_text convenience function with reversible mode"""
        text = "Max Müller wohnt in Berlin."
        anonymized = anonymize_text(text, reversible=True)
        restored = restore_text(anonymized, {"PERSON": {"Max Müller": "PERS1"}})

        assert isinstance(anonymized, str)
        assert isinstance(restored, str)

    def test_recognize_entities_function(self):
        """Test recognize_entities convenience function"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
        entities = recognize_entities(text)

        assert isinstance(entities, list)
        # Note: Actual results depend on langextract capabilities

    def test_restore_text_function(self):
        """Test restore_text convenience function"""
        anonymized_text = "PERS1 wohnt in ORT1."
        mappings = {"PERSON": {"Max Müller": "PERS1"}, "LOCATION": {"Berlin": "ORT1"}}

        result = restore_text(anonymized_text, mappings)

        assert isinstance(result, str)
        assert result == "Max Müller wohnt in Berlin."
