"""
Basic usage examples for Anonymizer2
"""

from anonymizer2 import Anonymizer2, anonymize_text, recognize_entities


def main():
    """Basic usage examples"""

    print("=== Anonymizer2 Basic Usage Examples ===\n")

    # Example text
    text = """
Max Müller ist Softwareentwickler bei der Google GmbH in Berlin.
Seine Telefonnummer ist 0123456789 und seine E-Mail-Adresse ist max.mueller@google.com.
Er fährt ein Auto mit dem Kennzeichen B-MU 1234.
Seine IBAN lautet DE89370400440532013000.
Am 15.03.2024 hat er einen Termin in München.
"""

    print("Original Text:")
    print(text)

    # 1. Basic anonymization
    print("\n1. Basic Anonymization:")
    anonymizer = Anonymizer2()
    anonymized = anonymizer.anonymize_text(text)
    print("Anonymized:")
    print(anonymized)

    # 2. Entity recognition
    print("\n2. Entity Recognition:")
    entities = recognize_entities(text)
    print(f"Found {len(entities)} entities:")
    for entity in entities:
        print(f"  - {entity['text']} ({entity['entity_type']})")

    # 3. Reversible anonymization
    print("\n3. Reversible Anonymization:")
    reversible_anonymizer = Anonymizer2(config={"reversible": True})
    anonymized_rev = reversible_anonymizer.anonymize_text(text)
    print("Anonymized (reversible):")
    print(anonymized_rev)

    # Restore text
    restored = reversible_anonymizer.restore_text(anonymized_rev)
    print("\nRestored:")
    print(restored)

    # 4. Get statistics
    print("\n4. Statistics:")
    stats = reversible_anonymizer.get_statistics()
    print("Entity counts:")
    for entity_type, count in stats.items():
        print(f"  - {entity_type}: {count}")

    # 5. Dry run
    print("\n5. Dry Run:")
    dry_run_result = reversible_anonymizer.dry_run(text)
    print(f"Total entities: {dry_run_result['total_entities']}")
    print("Entities by type:")
    for entity_type, entities in dry_run_result["entities_by_type"].items():
        print(f"  - {entity_type}: {len(entities)}")

    # 6. Consistent mapping
    print("\n6. Consistent Mapping:")
    text2 = "Max Müller besucht Berlin und trifft Anna Schmidt."
    anonymized2 = reversible_anonymizer.anonymize_text(text2)
    print("Second text:")
    print(text2)
    print("Anonymized:")
    print(anonymized2)

    # 7. Convenience functions
    print("\n7. Convenience Functions:")
    simple_anonymized = anonymize_text("Max Müller wohnt in Berlin.")
    print(f"Simple anonymization: {simple_anonymized}")

    # 8. Get supported entity types
    print("\n8. Supported Entity Types:")
    supported_types = reversible_anonymizer.get_supported_entity_types()
    print("Supported types:")
    for entity_type in supported_types:
        print(f"  - {entity_type}")


if __name__ == "__main__":
    main()
