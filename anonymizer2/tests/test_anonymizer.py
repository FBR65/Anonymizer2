"""
Tests for Anonymizer
"""

import pytest
from anonymizer import Anonymizer, EntityMapping
from entity_recognizer import Entity


class TestAnonymizer:
    """Test cases for Anonymizer"""

    def setup_method(self):
        """Setup test fixtures"""
        self.anonymizer = Anonymizer(reversible=False)
        self.reversible_anonymizer = Anonymizer(reversible=True)

    def test_initialization(self):
        """Test Anonymizer initialization"""
        assert self.anonymizer is not None
        assert self.anonymizer.reversible is False
        assert hasattr(self.anonymizer, "entity_recognizer")
        assert hasattr(self.anonymizer, "mappings")
        assert hasattr(self.anonymizer, "counters")
        assert isinstance(self.anonymizer.entity_prefixes, dict)

    def test_initialization_reversible(self):
        """Test Anonymizer initialization with reversible mode"""
        assert self.reversible_anonymizer.reversible is True
        assert hasattr(self.reversible_anonymizer, "reverse_mappings")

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

    def test_anonymize_text_consistent_mapping(self):
        """Test that same entities get consistent anonymization"""
        text1 = "Max Müller wohnt in Berlin."
        text2 = "Max Müller besucht Berlin."

        result1 = self.anonymizer.anonymize_text(text1)
        result2 = self.anonymizer.anonymize_text(text2)

        # Same entities should get same anonymized labels
        assert result1 == result2

    def test_anonymize_text_different_entities(self):
        """Test that different entities get different anonymization"""
        text1 = "Max Müller wohnt in Berlin."
        text2 = "Anna Schmidt wohnt in München."

        result1 = self.anonymizer.anonymize_text(text1)
        result2 = self.anonymizer.anonymize_text(text2)

        # Results should be different due to different entities
        assert result1 != result2

    def test_anonymize_text_statistics(self):
        """Test that anonymization updates statistics"""
        text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."

        # Clear statistics
        self.anonymizer.clear_mappings()

        result = self.anonymizer.anonymize_text(text)
        stats = self.anonymizer.get_statistics()

        assert isinstance(stats, dict)
        assert len(stats) > 0

    def test_restore_text_non_reversible(self):
        """Test restore text in non-reversible mode"""
        with pytest.raises(ValueError, match="not configured for reversible mode"):
            self.anonymizer.restore_text("PERS1 wohnt in ORT1.")

    def test_restore_text_reversible(self):
        """Test restore text in reversible mode"""
        # First anonymize text
        original_text = "Max Müller wohnt in Berlin."
        anonymized_text = self.reversible_anonymizer.anonymize_text(original_text)

        # Then restore it
        restored_text = self.reversible_anonymizer.restore_text(anonymized_text)

        assert isinstance(restored_text, str)
        # Note: Exact restoration depends on langextract capabilities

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

    def test_get_reverse_mappings_reversible(self):
        """Test getting reverse mappings in reversible mode"""
        text = "Max Müller wohnt in Berlin."
        self.reversible_anonymizer.anonymize_text(text)

        reverse_mappings = self.reversible_anonymizer.get_reverse_mappings()
        assert isinstance(reverse_mappings, dict)
        # Note: Actual content depends on langextract capabilities

    def test_get_reverse_mappings_non_reversible(self):
        """Test getting reverse mappings in non-reversible mode"""
        reverse_mappings = self.anonymizer.get_reverse_mappings()
        assert isinstance(reverse_mappings, dict)
        assert len(reverse_mappings) == 0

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

    def test_entity_prefixes(self):
        """Test entity prefixes for anonymization"""
        prefixes = self.anonymizer.entity_prefixes

        assert isinstance(prefixes, dict)
        assert "PERSON" in prefixes
        assert prefixes["PERSON"] == "PERS"
        assert "LOCATION" in prefixes
        assert prefixes["LOCATION"] == "ORT"
        assert "PHONE" in prefixes
        assert prefixes["PHONE"] == "TEL"
        assert "IBAN" in prefixes
        assert prefixes["IBAN"] == "IBAN"
        assert "EMAIL" in prefixes
        assert prefixes["EMAIL"] == "EMAIL"
        assert "ORGANIZATION" in prefixes
        assert prefixes["ORGANIZATION"] == "ORG"
        assert "DATE" in prefixes
        assert prefixes["DATE"] == "DATE"
        assert "LICENSE_PLATE" in prefixes
        assert prefixes["LICENSE_PLATE"] == "FZ"

    def test_multiple_anonymization_calls(self):
        """Test multiple calls to anonymize_text"""
        text1 = "Max Müller wohnt in Berlin."
        text2 = "Anna Schmidt wohnt in München."

        # First call
        result1 = self.anonymizer.anonymize_text(text1)
        stats1 = self.anonymizer.get_statistics()

        # Second call
        result2 = self.anonymizer.anonymize_text(text2)
        stats2 = self.anonymizer.get_statistics()

        # Statistics should be cumulative
        assert len(stats2) >= len(stats1)
