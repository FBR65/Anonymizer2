"""
File processing examples for Anonymizer2
"""

import os
import tempfile
import json
import csv
import xml.etree.ElementTree as ET
from anonymizer2 import Anonymizer2
from file_handler import FileHandler
from batch_processor import BatchProcessor, BatchConfig


def create_sample_files():
    """Create sample files for testing"""
    temp_dir = tempfile.mkdtemp()

    # Text file
    text_file = os.path.join(temp_dir, "sample.txt")
    with open(text_file, "w", encoding="utf-8") as f:
        f.write("""
Max Müller wohnt in Berlin und arbeitet bei der Google GmbH.
Seine Telefonnummer ist 0123456789 und seine E-Mail ist max.mueller@google.com.
Er fährt ein Auto mit dem Kennzeichen B-MU 1234.
Am 15.03.2024 hat er einen Termin in München bei der Siemens AG.
Seine IBAN ist DE89370400440532013000.
""")

    # CSV file
    csv_file = os.path.join(temp_dir, "sample.csv")
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Ort", "Telefon", "E-Mail"])
        writer.writerow(
            ["Max Müller", "Berlin", "0123456789", "max.mueller@google.com"]
        )
        writer.writerow(
            ["Anna Schmidt", "München", "987654321", "anna.schmidt@example.com"]
        )
        writer.writerow(
            ["Thomas Weber", "Hamburg", "555555555", "thomas.weber@example.com"]
        )

    # JSON file
    json_file = os.path.join(temp_dir, "sample.json")
    json_data = {
        "person": {
            "name": "Max Müller",
            "location": "Berlin",
            "contact": {"phone": "0123456789", "email": "max.mueller@google.com"},
        },
        "company": {
            "name": "Google GmbH",
            "location": "Mountain View",
            "contact": {"phone": "+1-650-253-0000", "email": "contact@google.com"},
        },
    }
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)

    # XML file
    xml_file = os.path.join(temp_dir, "sample.xml")
    xml_content = """<?xml version="1.0" encoding="UTF-8"?>
<persons>
    <person>
        <name>Max Müller</name>
        <location>Berlin</location>
        <contact>
            <phone>0123456789</phone>
            <email>max.mueller@google.com</email>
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
    with open(xml_file, "w", encoding="utf-8") as f:
        f.write(xml_content)

    return temp_dir, {
        "txt": text_file,
        "csv": csv_file,
        "json": json_file,
        "xml": xml_file,
    }


def main():
    """File processing examples"""

    print("=== Anonymizer2 File Processing Examples ===\n")

    # Create sample files
    temp_dir, sample_files = create_sample_files()
    output_dir = os.path.join(temp_dir, "output")
    os.makedirs(output_dir, exist_ok=True)

    print("Created sample files:")
    for file_type, file_path in sample_files.items():
        print(f"  - {file_type}: {file_path}")

    # 1. Basic file anonymization
    print("\n1. Basic File Anonymization:")
    anonymizer = Anonymizer2()

    for file_type, file_path in sample_files.items():
        output_path = os.path.join(output_dir, f"anonymized_{file_type}.{file_type}")
        success = anonymizer.anonymize_file(file_path, output_path)

        if success:
            print(f"  ✓ {file_type} file anonymized successfully")
            with open(output_path, "r", encoding="utf-8") as f:
                content = f.read()
            print(f"    Content preview: {content[:100]}...")
        else:
            print(f"  ✗ Failed to anonymize {file_type} file")

    # 2. File Handler usage
    print("\n2. File Handler Usage:")
    file_handler = FileHandler(anonymizer)

    # Read and anonymize text file
    file_info = file_handler.read_file(sample_files["txt"])
    print(f"  File type: {file_info['type']}")
    print(f"  Content length: {len(file_info['content'])}")

    anonymized_content = file_handler._anonymize_content(file_info, anonymizer)
    print(f"  Anonymized content preview: {anonymized_content['content'][:100]}...")

    # 3. Batch processing
    print("\n3. Batch Processing:")
    config = BatchConfig(
        input_pattern=os.path.join(temp_dir, "sample.*"),
        output_dir=output_dir,
        reversible=True,
        max_workers=2,
    )

    processor = BatchProcessor(config)
    results = processor.process_batch()

    print(f"  Processed {len(results)} files")
    for result in results:
        status = "✓" if result.success else "✗"
        print(f"  {status} {result.input_path} ({result.processing_time:.2f}s)")
        if result.success and result.statistics:
            print(f"    Statistics: {result.statistics}")

    # 4. Batch processing with convenience function
    print("\n4. Batch Processing with Convenience Function:")
    from batch_processor import process_batch_files

    results = process_batch_files(
        input_pattern=os.path.join(temp_dir, "sample.*"),
        output_dir=os.path.join(output_dir, "convenience"),
        reversible=True,
        max_workers=2,
    )

    print(f"  Processed {len(results)} files with convenience function")

    # 5. Generate batch report
    print("\n5. Batch Report:")
    stats = processor.get_statistics()
    print(f"  Total files: {stats['total_files']}")
    print(f"  Successful: {stats['successful_files']}")
    print(f"  Failed: {stats['failed_files']}")
    print(f"  Success rate: {stats['success_rate']:.1%}")
    print(f"  Total processing time: {stats['total_processing_time']:.2f}s")
    print(f"  Average time per file: {stats['average_processing_time']:.2f}s")

    # 6. Save and load mappings
    print("\n6. Save and Load Mappings:")
    mappings_file = os.path.join(output_dir, "mappings.json")

    # Save mappings
    success = anonymizer.save_mappings(mappings_file)
    if success:
        print("  ✓ Mappings saved successfully")

        # Create new anonymizer and load mappings
        new_anonymizer = Anonymizer2()
        success = new_anonymizer.load_mappings(mappings_file)
        if success:
            print("  ✓ Mappings loaded successfully")

            # Test consistent anonymization
            test_text = "Max Müller wohnt in Berlin."
            anonymized1 = anonymizer.anonymize_text(test_text)
            anonymized2 = new_anonymizer.anonymize_text(test_text)

            if anonymized1 == anonymized2:
                print("  ✓ Consistent anonymization verified")
            else:
                print("  ✗ Inconsistent anonymization")

    # 7. Different file formats
    print("\n7. Different File Formats:")

    # Test CSV format specifically
    csv_file = sample_files["csv"]
    csv_output = os.path.join(output_dir, "anonymized_csv.csv")

    success = file_handler.anonymize_file(csv_file, csv_output)
    if success:
        print("  ✓ CSV file anonymized successfully")

        # Read anonymized CSV
        anonymized_csv_info = file_handler.read_file(csv_output)
        print(f"    CSV rows: {len(anonymized_csv_info['content'])}")
        print(f"    Headers: {anonymized_csv_info['metadata']['headers']}")

    # 8. Error handling
    print("\n8. Error Handling:")

    # Try to process non-existent file
    result = file_handler.anonymize_file("nonexistent.txt", "output.txt")
    print(
        f"  Non-existent file: {'✓ Handled correctly' if not result else '✗ Not handled'}"
    )

    # Try to process unsupported format
    unsupported_file = os.path.join(temp_dir, "test.xyz")
    with open(unsupported_file, "w") as f:
        f.write("This is an unsupported format")

    result = file_handler.anonymize_file(unsupported_file, "output.xyz")
    print(
        f"  Unsupported format: {'✓ Handled correctly' if not result else '✗ Not handled'}"
    )

    # Cleanup
    import shutil

    shutil.rmtree(temp_dir)

    print(f"\n=== Examples completed. Temporary directory cleaned up. ===")


if __name__ == "__main__":
    main()
