"""
Pytest configuration and fixtures
"""

import pytest
import tempfile
import os
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    # Cleanup
    import shutil

    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)


@pytest.fixture
def sample_text():
    """Sample text for testing"""
    return """
Max Müller wohnt in Berlin und arbeitet bei der Google GmbH.
Seine Telefonnummer ist 0123456789 und seine E-Mail ist max.mueller@example.com.
Er fährt ein Auto mit dem Kennzeichen B-MU 1234.
Am 15.03.2024 hat er einen Termin in München bei der Siemens AG.
Seine IBAN ist DE89370400440532013000.
"""


@pytest.fixture
def sample_csv_content():
    """Sample CSV content for testing"""
    return [
        ["Name", "Ort", "Telefon", "E-Mail"],
        ["Max Müller", "Berlin", "0123456789", "max.mueller@example.com"],
        ["Anna Schmidt", "München", "987654321", "anna.schmidt@example.com"],
        ["Thomas Weber", "Hamburg", "555555555", "thomas.weber@example.com"],
    ]


@pytest.fixture
def sample_json_content():
    """Sample JSON content for testing"""
    return {
        "person": {
            "name": "Max Müller",
            "location": "Berlin",
            "contact": {"phone": "0123456789", "email": "max.mueller@example.com"},
        },
        "company": {
            "name": "Google GmbH",
            "location": "Mountain View",
            "contact": {"phone": "+1-650-253-0000", "email": "contact@google.com"},
        },
    }


@pytest.fixture
def sample_xml_content():
    """Sample XML content for testing"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<persons>
    <person>
        <name>Max Müller</name>
        <location>Berlin</location>
        <contact>
            <phone>0123456789</phone>
            <email>max.mueller@example.com</email>
        </contact>
    </person>
    <person>
        <name>Anna Schmidt</name>
        <location>München</location>
        <contact>
            <phone>987654321</phone>
            <email>anna.schmidt@example.com</email>
        </contact>
    </person>
</persons>"""


@pytest.fixture
def sample_yaml_content():
    """Sample YAML content for testing"""
    return """
person:
  name: Max Müller
  location: Berlin
  contact:
    phone: 0123456789
    email: max.mueller@example.com
company:
  name: Google GmbH
  location: Mountain View
  contact:
    phone: +1-650-253-0000
    email: contact@google.com
"""


@pytest.fixture
def test_files(
    temp_dir,
    sample_text,
    sample_csv_content,
    sample_json_content,
    sample_xml_content,
    sample_yaml_content,
):
    """Create test files for integration tests"""
    test_files = {}

    # Text file
    text_file = os.path.join(temp_dir, "test.txt")
    with open(text_file, "w", encoding="utf-8") as f:
        f.write(sample_text)
    test_files["txt"] = text_file

    # CSV file
    csv_file = os.path.join(temp_dir, "test.csv")
    import csv

    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(sample_csv_content)
    test_files["csv"] = csv_file

    # JSON file
    json_file = os.path.join(temp_dir, "test.json")
    import json

    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(sample_json_content, f, ensure_ascii=False, indent=2)
    test_files["json"] = json_file

    # XML file
    xml_file = os.path.join(temp_dir, "test.xml")
    with open(xml_file, "w", encoding="utf-8") as f:
        f.write(sample_xml_content)
    test_files["xml"] = xml_file

    # YAML file
    yaml_file = os.path.join(temp_dir, "test.yaml")
    with open(yaml_file, "w", encoding="utf-8") as f:
        f.write(sample_yaml_content)
    test_files["yaml"] = yaml_file

    return test_files


@pytest.fixture
def output_dir(temp_dir):
    """Create output directory for tests"""
    output_dir = os.path.join(temp_dir, "output")
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    return output_dir
