"""
Tests for File Handler
"""

import pytest
import tempfile
import os
import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from file_handler import FileHandler
from anonymizer2 import Anonymizer2


class TestFileHandler:
    """Test cases for FileHandler"""

    def setup_method(self):
        """Setup test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.anonymizer = Anonymizer2()
        self.file_handler = FileHandler(self.anonymizer)

        # Create test files
        self.test_files = {}

        # Text file
        text_file = os.path.join(self.temp_dir, "test.txt")
        with open(text_file, "w", encoding="utf-8") as f:
            f.write("Max Müller wohnt in Berlin.")
        self.test_files["txt"] = text_file

        # CSV file
        csv_file = os.path.join(self.temp_dir, "test.csv")
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Ort", "Telefon"])
            writer.writerow(["Max Müller", "Berlin", "0123456789"])
            writer.writerow(["Anna Schmidt", "München", "987654321"])
        self.test_files["csv"] = csv_file

        # JSON file
        json_file = os.path.join(self.temp_dir, "test.json")
        test_data = {
            "person": "Max Müller",
            "location": "Berlin",
            "contact": {"phone": "0123456789", "email": "max@example.com"},
            "notes": ["Besuch in Berlin", "Telefonnummer 0123456789"],
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f, ensure_ascii=False, indent=2)
        self.test_files["json"] = json_file

        # XML file
        xml_file = os.path.join(self.temp_dir, "test.xml")
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<person>
    <name>Max Müller</name>
    <location>Berlin</location>
    <contact>
        <phone>0123456789</phone>
        <email>max@example.com</email>
    </contact>
</person>"""
        with open(xml_file, "w", encoding="utf-8") as f:
            f.write(xml_content)
        self.test_files["xml"] = xml_file

        # YAML file
        yaml_file = os.path.join(self.temp_dir, "test.yaml")
        yaml_content = """person: Max Müller
location: Berlin
contact:
  phone: 0123456789
  email: max@example.com
notes:
  - Besuch in Berlin
  - Telefonnummer 0123456789"""
        with open(yaml_file, "w", encoding="utf-8") as f:
            f.write(yaml_content)
        self.test_files["yaml"] = yaml_file

    def teardown_method(self):
        """Cleanup test fixtures"""
        import shutil

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_initialization(self):
        """Test FileHandler initialization"""
        assert self.file_handler is not None
        assert hasattr(self.file_handler, "anonymizer")
        assert hasattr(self.file_handler, "supported_formats")
        assert isinstance(self.file_handler.supported_formats, dict)
        assert ".txt" in self.file_handler.supported_formats
        assert ".csv" in self.file_handler.supported_formats
        assert ".json" in self.file_handler.supported_formats
        assert ".xml" in self.file_handler.supported_formats
        assert ".yaml" in self.file_handler.supported_formats
        assert ".yml" in self.file_handler.supported_formats

    def test_initialization_without_anonymizer(self):
        """Test FileHandler initialization without anonymizer"""
        handler = FileHandler()
        assert handler is not None
        assert handler.anonymizer is not None

    def test_is_supported_format(self):
        """Test checking if format is supported"""
        assert self.file_handler.is_supported_format("test.txt") is True
        assert self.file_handler.is_supported_format("test.csv") is True
        assert self.file_handler.is_supported_format("test.json") is True
        assert self.file_handler.is_supported_format("test.xml") is True
        assert self.file_handler.is_supported_format("test.yaml") is True
        assert self.file_handler.is_supported_format("test.yml") is True
        assert self.file_handler.is_supported_format("test.log") is False
        assert self.file_handler.is_supported_format("test.xyz") is False

    def test_read_file_text(self):
        """Test reading text file"""
        result = self.file_handler.read_file(self.test_files["txt"])

        assert isinstance(result, dict)
        assert result["type"] == "text"
        assert result["content"] == "Max Müller wohnt in Berlin."
        assert "metadata" in result
        assert result["metadata"]["format"] == "text"
        assert result["metadata"]["file_path"] == self.test_files["txt"]

    def test_read_file_csv(self):
        """Test reading CSV file"""
        result = self.file_handler.read_file(self.test_files["csv"])

        assert isinstance(result, dict)
        assert result["type"] == "csv"
        assert isinstance(result["content"], list)
        assert len(result["content"]) == 3  # Header + 2 data rows
        assert result["metadata"]["format"] == "csv"
        assert "headers" in result["metadata"]
        assert result["metadata"]["headers"] == ["Name", "Ort", "Telefon"]

    def test_read_file_json(self):
        """Test reading JSON file"""
        result = self.file_handler.read_file(self.test_files["json"])

        assert isinstance(result, dict)
        assert result["type"] == "json"
        assert isinstance(result["content"], dict)
        assert result["content"]["person"] == "Max Müller"
        assert result["content"]["location"] == "Berlin"
        assert result["metadata"]["format"] == "json"

    def test_read_file_xml(self):
        """Test reading XML file"""
        result = self.file_handler.read_file(self.test_files["xml"])

        assert isinstance(result, dict)
        assert result["type"] == "xml"
        assert isinstance(result["content"], str)
        assert "<name>Max Müller</name>" in result["content"]
        assert result["metadata"]["format"] == "xml"

    def test_read_file_yaml(self):
        """Test reading YAML file"""
        result = self.file_handler.read_file(self.test_files["yaml"])

        assert isinstance(result, dict)
        assert result["type"] == "yaml"
        assert isinstance(result["content"], dict)
        assert result["content"]["person"] == "Max Müller"
        assert result["content"]["location"] == "Berlin"
        assert result["metadata"]["format"] == "yaml"

    def test_read_file_nonexistent(self):
        """Test reading non-existent file"""
        with pytest.raises(FileNotFoundError):
            self.file_handler.read_file("nonexistent.txt")

    def test_read_file_unsupported_format(self):
        """Test reading unsupported file format"""
        unsupported_file = os.path.join(self.temp_dir, "test.log")
        with open(unsupported_file, "w") as f:
            f.write("This is a log file")

        with pytest.raises(ValueError, match="Unsupported file format"):
            self.file_handler.read_file(unsupported_file)

    def test_write_file_text(self):
        """Test writing text file"""
        content = {
            "type": "text",
            "content": "Anonymized text content",
            "metadata": {"format": "text"},
        }

        output_file = os.path.join(self.temp_dir, "output.txt")
        result = self.file_handler.write_file(output_file, content)

        assert result is True
        assert os.path.exists(output_file)

        # Verify content
        with open(output_file, "r", encoding="utf-8") as f:
            written_content = f.read()
        assert written_content == "Anonymized text content"

    def test_write_file_unsupported_format(self):
        """Test writing unsupported file format"""
        content = {
            "type": "text",
            "content": "Test content",
            "metadata": {"format": "text"},
        }

        unsupported_file = os.path.join(self.temp_dir, "output.log")

        with pytest.raises(ValueError, match="Unsupported file format"):
            self.file_handler.write_file(unsupported_file, content)

    def test_anonymize_file(self):
        """Test file anonymization"""
        output_file = os.path.join(self.temp_dir, "anonymized.txt")
        result = self.file_handler.anonymize_file(
            self.test_files["txt"], output_file, reversible=False
        )

        assert result is True
        assert os.path.exists(output_file)

        # Verify content was anonymized
        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()
        assert len(content) > 0
        assert "PERS" in content or "ORT" in content

    def test_anonymize_file_unsupported_format(self):
        """Test anonymizing unsupported file format"""
        unsupported_file = os.path.join(self.temp_dir, "test.log")
        with open(unsupported_file, "w") as f:
            f.write("This is a log file")

        output_file = os.path.join(self.temp_dir, "output.log")
        result = self.file_handler.anonymize_file(unsupported_file, output_file)

        assert result is False

    def test_anonymize_file_nonexistent(self):
        """Test anonymizing non-existent file"""
        output_file = os.path.join(self.temp_dir, "output.txt")
        result = self.file_handler.anonymize_file("nonexistent.txt", output_file)

        assert result is False

    def test_anonymize_content_text(self):
        """Test anonymizing text content"""
        file_info = {
            "type": "text",
            "content": "Max Müller wohnt in Berlin.",
            "metadata": {},
        }

        anonymized_content = self.file_handler._anonymize_content(
            file_info, self.anonymizer
        )

        assert anonymized_content["type"] == "text"
        assert isinstance(anonymized_content["content"], str)
        assert len(anonymized_content["content"]) > 0
        assert "statistics" in anonymized_content
        assert anonymized_content["metadata"] == {}

    def test_anonymize_content_csv(self):
        """Test anonymizing CSV content"""
        file_info = {
            "type": "csv",
            "content": [
                {"Name": "Max Müller", "Ort": "Berlin", "Telefon": "0123456789"},
                {"Name": "Anna Schmidt", "Ort": "München", "Telefon": "987654321"},
            ],
            "metadata": {},
        }

        anonymized_content = self.file_handler._anonymize_content(
            file_info, self.anonymizer
        )

        assert anonymized_content["type"] == "csv"
        assert isinstance(anonymized_content["content"], list)
        assert len(anonymized_content["content"]) == 2
        assert "statistics" in anonymized_content

    def test_anonymize_content_json(self):
        """Test anonymizing JSON content"""
        file_info = {
            "type": "json",
            "content": {
                "person": "Max Müller",
                "location": "Berlin",
                "contact": {"phone": "0123456789", "email": "max@example.com"},
            },
            "metadata": {},
        }

        anonymized_content = self.file_handler._anonymize_content(
            file_info, self.anonymizer
        )

        assert anonymized_content["type"] == "json"
        assert isinstance(anonymized_content["content"], dict)
        assert "statistics" in anonymized_content

    def test_anonymize_content_xml(self):
        """Test anonymizing XML content"""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<person>
    <name>Max Müller</name>
    <location>Berlin</location>
</person>"""

        file_info = {"type": "xml", "content": xml_content, "metadata": {}}

        anonymized_content = self.file_handler._anonymize_content(
            file_info, self.anonymizer
        )

        assert anonymized_content["type"] == "xml"
        assert isinstance(anonymized_content["content"], str)
        assert "statistics" in anonymized_content

    def test_anonymize_content_yaml(self):
        """Test anonymizing YAML content"""
        yaml_content = {
            "person": "Max Müller",
            "location": "Berlin",
            "contact": {"phone": "0123456789", "email": "max@example.com"},
        }

        file_info = {"type": "yaml", "content": yaml_content, "metadata": {}}

        anonymized_content = self.file_handler._anonymize_content(
            file_info, self.anonymizer
        )

        assert anonymized_content["type"] == "yaml"
        assert isinstance(anonymized_content["content"], dict)
        assert "statistics" in anonymized_content

    def test_anonymize_xml_content(self):
        """Test XML content anonymization"""
        xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<person>
    <name>Max Müller</name>
    <location>Berlin</location>
    <contact>
        <phone>0123456789</phone>
        <email>max@example.com</email>
    </contact>
</person>"""

        anonymized_xml = self.file_handler._anonymize_xml_content(
            xml_content, self.anonymizer
        )

        assert isinstance(anonymized_xml, str)
        assert len(anonymized_xml) > 0
        # Should be valid XML
        try:
            ET.fromstring(anonymized_xml)
        except ET.ParseError:
            pytest.fail("Anonymized XML is not valid")

    def test_anonymize_yaml_content(self):
        """Test YAML content anonymization"""
        yaml_content = {
            "person": "Max Müller",
            "location": "Berlin",
            "contact": {"phone": "0123456789", "email": "max@example.com"},
            "notes": ["Besuch in Berlin", "Telefonnummer 0123456789"],
        }

        anonymized_yaml = self.file_handler._anonymize_yaml_content(
            yaml_content, self.anonymizer
        )

        assert isinstance(anonymized_yaml, dict)
        assert len(anonymized_yaml) > 0

    def test_anonymize_yaml_content_list(self):
        """Test YAML content anonymization with list"""
        yaml_content = [
            "Max Müller",
            "Berlin",
            {"phone": "0123456789", "email": "max@example.com"},
        ]

        anonymized_yaml = self.file_handler._anonymize_yaml_content(
            yaml_content, self.anonymizer
        )

        assert isinstance(anonymized_yaml, list)
        assert len(anonymized_yaml) == 3
