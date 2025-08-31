"""
Entity Recognition Module using LangExtract
"""

from typing import List, Dict, Any, Optional
import langextract as lx
import textwrap
from dataclasses import dataclass


@dataclass
class Entity:
    """Data class for recognized entities"""

    text: str
    entity_type: str
    start_pos: int
    end_pos: int
    confidence: float


class EntityRecognizer:
    """Entity recognition using LangExtract"""

    def __init__(self):
        """Initialize the entity recognizer"""
        self.supported_types = {
            "person": "PERSON",
            "location": "LOCATION",
            "phone": "PHONE",
            "iban": "IBAN",
            "email": "EMAIL",
            "organization": "ORGANIZATION",
            "date": "DATE",
            "license_plate": "LICENSE_PLATE",
            "bank_statement": "BANK_STATEMENT",
        }

        # Define the extraction prompt
        self.prompt = textwrap.dedent("""
            Extract personal information, locations, contact details, financial information, 
            organizations, dates, and vehicles from the given text.
            
            Extract entities in order of appearance with no overlapping text spans.
            Use exact text from the input for extraction_text.
            
            Supported entity types:
            - PERSON: Names of people
            - LOCATION: Cities, countries, addresses
            - PHONE: Phone numbers
            - IBAN: Bank account numbers
            - EMAIL: Email addresses
            - ORGANIZATION: Companies, institutions
            - DATE: Dates and timestamps
            - LICENSE_PLATE: Vehicle registration numbers
            - BANK_STATEMENT: Bank statements and financial documents
        """)

        # Define examples for better extraction
        self.examples = [
            lx.data.ExampleData(
                text="Max Mustermann wohnt in Berlin und hat die Telefonnummer 0123456789.",
                extractions=[
                    lx.data.Extraction(
                        extraction_class="PERSON",
                        extraction_text="Max Mustermann",
                        attributes={"type": "person_name"},
                    ),
                    lx.data.Extraction(
                        extraction_class="LOCATION",
                        extraction_text="Berlin",
                        attributes={"type": "city"},
                    ),
                    lx.data.Extraction(
                        extraction_class="PHONE",
                        extraction_text="0123456789",
                        attributes={"type": "phone_number"},
                    ),
                ],
            ),
            lx.data.ExampleData(
                text="Die Firma GmbH & Co. KG wurde am 15.01.2023 gegründet.",
                extractions=[
                    lx.data.Extraction(
                        extraction_class="ORGANIZATION",
                        extraction_text="Firma GmbH & Co. KG",
                        attributes={"type": "company"},
                    ),
                    lx.data.Extraction(
                        extraction_class="DATE",
                        extraction_text="15.01.2023",
                        attributes={"type": "founding_date"},
                    ),
                ],
            ),
            lx.data.ExampleData(
                text="IBAN: DE89370400440532013000, BIC: COBADEFXXX, E-Mail: test@example.com, Kennzeichen: AB-123",
                extractions=[
                    lx.data.Extraction(
                        extraction_class="IBAN",
                        extraction_text="DE89370400440532013000",
                        attributes={"type": "bank_account"},
                    ),
                    lx.data.Extraction(
                        extraction_class="BANK_STATEMENT",
                        extraction_text="COBADEFXXX",
                        attributes={"type": "bic_code"},
                    ),
                    lx.data.Extraction(
                        extraction_class="EMAIL",
                        extraction_text="test@example.com",
                        attributes={"type": "email_address"},
                    ),
                    lx.data.Extraction(
                        extraction_class="LICENSE_PLATE",
                        extraction_text="AB-123",
                        attributes={"type": "vehicle_registration"},
                    ),
                ],
            ),
        ]

    def recognize_entities(self, text: str) -> List[Entity]:
        """
        Recognize entities in the given text using LangExtract

        Args:
            text: Input text to analyze

        Returns:
            List of recognized entities
        """
        try:
            # Use langextract to extract entities with Ollama (no API key required)
            try:
                result = lx.extract(
                    text_or_documents=text,
                    prompt_description=self.prompt,
                    examples=self.examples,
                    model_id="qwen2.5:latest",  # Automatically selects Ollama provider
                    model_url="http://localhost:11434",
                    fence_output=False,
                    use_schema_constraints=False,
                )
            except Exception as ollama_error:
                print(f"Ollama not available, trying fallback: {ollama_error}")
                # Fallback to a simpler approach using basic pattern matching
                return self._fallback_entity_recognition(text)

            # Convert langextract entities to our Entity format
            recognized_entities = []
            print(f"DEBUG: LangExtract found {len(result.extractions)} extractions")
            for extraction in result.extractions:
                # Map extraction class to our supported types
                entity_type = extraction.extraction_class
                print(
                    f"DEBUG: LangExtract extraction - Type: {entity_type}, Text: '{extraction.extraction_text}'"
                )

                if entity_type in self.supported_types.values():
                    # Get character interval if available
                    start_pos = 0
                    end_pos = len(extraction.extraction_text)

                    if (
                        hasattr(extraction, "char_interval")
                        and extraction.char_interval
                    ):
                        start_pos = extraction.char_interval.start_pos
                        end_pos = extraction.char_interval.end_pos

                    recognized_entities.append(
                        Entity(
                            text=extraction.extraction_text,
                            entity_type=entity_type,
                            start_pos=start_pos,
                            end_pos=end_pos,
                            confidence=1.0,  # LangExtract doesn't provide confidence scores
                        )
                    )
                    print(
                        f"DEBUG: Entity added to recognized_entities - Type: {entity_type}, Text: '{extraction.extraction_text}'"
                    )
                else:
                    print(f"DEBUG: Entity type not supported: {entity_type}")

            print(f"DEBUG: Total recognized entities: {len(recognized_entities)}")
            return recognized_entities

        except Exception as e:
            print(f"Error during entity recognition: {e}")
            return []

    def _map_entity_type(self, langextract_type: str) -> Optional[str]:
        """
        Map langextract entity types to our supported types with improved precision

        Args:
            langextract_type: Entity type from langextract

        Returns:
            Mapped entity type or None if not supported
        """
        # Direct mapping
        if langextract_type in self.supported_types.values():
            return langextract_type

        # Fallback mappings for common variations with improved precision
        type_mapping = {
            # Person mappings
            "NAME": "PERSON",
            "PERSON_NAME": "PERSON",
            "FULL_NAME": "PERSON",
            "FIRST_NAME": "PERSON",
            "LAST_NAME": "PERSON",
            "USER": "PERSON",
            # Location mappings
            "CITY": "LOCATION",
            "COUNTRY": "LOCATION",
            "ADDRESS": "LOCATION",
            "STREET": "LOCATION",
            "ZIP_CODE": "LOCATION",
            "POSTAL_CODE": "LOCATION",
            "STATE": "LOCATION",
            "PROVINCE": "LOCATION",
            "REGION": "LOCATION",
            "TOWN": "LOCATION",
            "VILLAGE": "LOCATION",
            # Phone mappings
            "PHONE_NUMBER": "PHONE",
            "MOBILE": "PHONE",
            "TELEPHONE": "PHONE",
            "CELL": "PHONE",
            "LANDLINE": "PHONE",
            "HOTLINE": "PHONE",
            "SUPPORT": "PHONE",
            # IBAN mappings
            "BANK_ACCOUNT": "IBAN",
            "ACCOUNT_NUMBER": "IBAN",
            "ROUTING_NUMBER": "IBAN",
            # Email mappings
            "EMAIL_ADDRESS": "EMAIL",
            "E_MAIL": "EMAIL",
            "MAIL": "EMAIL",
            "USERNAME": "EMAIL",
            # Organization mappings
            "COMPANY": "ORGANIZATION",
            "CORPORATION": "ORGANIZATION",
            "BUSINESS": "ORGANIZATION",
            "ORG": "ORGANIZATION",
            "INSTITUTION": "ORGANIZATION",
            "UNIVERSITY": "ORGANIZATION",
            "SCHOOL": "ORGANIZATION",
            "HOSPITAL": "ORGANIZATION",
            "BANK": "ORGANIZATION",
            "GOVERNMENT": "ORGANIZATION",
            "AGENCY": "ORGANIZATION",
            # Date mappings
            "DATE_TIME": "DATE",
            "TIMESTAMP": "DATE",
            "TIME": "DATE",
            "DAY": "DATE",
            "MONTH": "DATE",
            "YEAR": "DATE",
            "BIRTHDAY": "DATE",
            "ANNIVERSARY": "DATE",
            # License plate mappings
            "LICENSE": "LICENSE_PLATE",
            "CAR_PLATE": "LICENSE_PLATE",
            "VEHICLE": "LICENSE_PLATE",
            "REGISTRATION": "LICENSE_PLATE",
            "REGISTRATION_NUMBER": "LICENSE_PLATE",
            "VEHICLE_ID": "LICENSE_PLATE",
            "VIN": "LICENSE_PLATE",  # Vehicle Identification Number
            # Bank statement mappings
            "BANK_STATEMENT": "BANK_STATEMENT",
            "KONTOAUSZUG": "BANK_STATEMENT",
            "ACCOUNT_STATEMENT": "BANK_STATEMENT",
            "FINANCIAL_STATEMENT": "BANK_STATEMENT",
            "TRANSACTION": "BANK_STATEMENT",
            "PAYMENT": "BANK_STATEMENT",
            "DEPOSIT": "BANK_STATEMENT",
            "WITHDRAWAL": "BANK_STATEMENT",
            "BALANCE": "BANK_STATEMENT",
            # BIC mapping
            "BIC": "BANK_STATEMENT",
            # ID number mappings (more specific)
            "PERSONAL_ID_NUMBER": "BANK_STATEMENT",
            "SOCIAL_SECURITY_NUMBER": "BANK_STATEMENT",
            "IDENTIFICATION_NUMBER": "BANK_STATEMENT",
            "ID_NUMBER": "BANK_STATEMENT",
            "PASSPORT_NUMBER": "BANK_STATEMENT",
            "NATIONAL_ID": "BANK_STATEMENT",
            "TAX_ID": "BANK_STATEMENT",
            "EMPLOYEE_ID": "BANK_STATEMENT",
            # Special case handling - map PHONE to BANK_STATEMENT for ID numbers
            "PHONE": "BANK_STATEMENT",  # For cases like "Personalausweisnummer: 1234567890"
        }

        mapped_type = type_mapping.get(langextract_type)
        if mapped_type:
            print(f"DEBUG: Mapped entity type '{langextract_type}' to '{mapped_type}'")
        return mapped_type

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
        return [entity for entity in entities if entity.entity_type == entity_type]

    def get_supported_types(self) -> List[str]:
        """
        Get list of supported entity types

        Returns:
            List of supported entity types
        """
        return list(self.supported_types.keys())

    def _fallback_entity_recognition(self, text: str) -> List[Entity]:
        """
        Fallback entity recognition using basic pattern matching

        Args:
            text: Input text to analyze

        Returns:
            List of recognized entities using pattern matching
        """
        import re

        entities = []

        # Highly precise patterns for entity detection (minimal false positives)
        # IMPORTANT: Order matters - more specific patterns come first
        patterns = {
            "BANK_STATEMENT": [
                # BIC with explicit BIC: prefix (most specific)
                r"(?i)BIC:\s*[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?\b",
                # German ID card number (Personalausweis) - very specific
                r"(?i)Personalausweisnummer:\s*\d{10}\b",
                # German social security number with spaces and letters
                r"\b\d{2}\s\d{6}\s[A-Z]\s\d{3}\b",
                # Bank statement keywords
                r"Kontoauszug\s*\(Auszug\):",
                r"Verwendungszweck:.*",
                # Amount with EUR/€ (must have comma and 2 decimal places)
                r"-?\d{1,3}(?:\.\d{3})*(?:,\d{2})\s*(?:EUR|€)",
                # BIC format (exactly 8 or 11 characters) - more specific with word boundaries
                r"\b[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?\b(?![A-Z0-9])",
                # BIC standalone (without prefix) - more specific
                r"(?<!DE\s)(?<!\d)[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?\b(?![A-Z0-9])",
            ],
            "IBAN": [
                # IBAN with spaces (most specific) - must match exactly
                r"\b[A-Z]{2}\d{2}\s[A-Z\d]{4}\s[A-Z\d]{4}\s[A-Z\d]{4}\s[A-Z\d]{4}\b",
                # German IBAN format (very specific) - must match exactly
                r"\bDE\d{2}[A-Z\d]{1,30}\b",
                # IBAN format (very specific) - must match exactly
                r"\b[A-Z]{2}\d{2}[A-Z\d]{1,30}\b",
            ],
            "PERSON": [
                # Names with two or more words (very specific)
                r"\b(?:Max|Maria|Hans|Anna|Peter|Sabine|Michael|Julia|Thomas|Sophie|Uwe|Stefan|Andrea|Frank|Karin|Thomas|Heike|Jürgen|Britta|Marco|Silke)\s+[A-Z][a-z]{3,}\b",
                # Names with titles (very specific)
                r"\b(?:Herr|Frau)\s+[A-Z][a-z]{3,}\s+[A-Z][a-z]{3,}\b",
                # Names with middle names or initials (very specific)
                r"\b[A-Z][a-z]{3,}\s+[A-Z]\.\s+[A-Z][a-z]{3,}\b",
            ],
            "LOCATION": [
                # City names (4+ characters, very specific)
                r"\b(?:Berlin|München|Hamburg|Köln|Frankfurt|Stuttgart|Düsseldorf|Leipzig|Dortmund|Essen|Bremen|Hannover|Dresden|Nürnberg|Halle|Duisburg|Bochum|Wuppertal|Bielefeld|Bonn|Münster|Karlsruhe|Mannheim|Augsburg|Wiesbaden|Gelsenkirchen|Mönchengladbach|Braunschweig|Chemnitz|Kiel|Aachen|Halle|Freiburg|Krefeld|Lübeck|Oberhausen|Erfurt|Mainz|Rostock|Kassel|Hagen|Saarbrücken|Magdeburg|Kiel|Potsdam|Hamm|Ludwigshafen|Leverkusen|Oldenburg|Neuss|Mülheim|Darmstadt|Paderborn|Regensburg|Ingolstadt|Fürth|Recklinghausen|Solingen|Herne|Ulm|Heidelberg|Pforzheim|Wolfsburg|Göttingen|Dessau|Bremerhaven|Reutlingen|Cottbus|Zwickau|Schwerin|Potsdam|Erlangen|Trier|Kaiserslautern|Kempten|Passau|Rosenheim|Weimar|Gera|Jena|Salzgitter|Hildesheim|Osnabrück|Bamberg|Regensburg|Ingolstadt|Fürth|Recklinghausen|Solingen|Herne|Ulm|Heidelberg|Pforzheim|Wolfsburg|Göttingen|Dessau|Bremerhaven|Reutlingen|Cottbus|Zwickau|Schwerin|Potsdam|Erlangen|Trier|Kaiserslautern|Kempten|Passau|Rosenheim|Weimar|Gera|Jena|Salzgitter|Hildesheim|Osnabrück|Bamberg)\b",
                # Addresses with postal codes (very specific)
                r"\b\d{5}\s+[A-Z][a-z]{4,}\b",
                # Country names (very specific)
                r"\b(?:Deutschland|Österreich|Schweiz|Frankreich|Italien|Spanien|Großbritannien|Vereinigte Staaten|Niederlande|Belgien|Luxemburg|Dänemark|Schweden|Norwegen|Finnland|Polen|Tschechien|Slowakei|Ungarn|Rumänien|Bulgarien|Griechenland|Portugal|Irland)\b",
                # State/province names (very specific)
                r"\b(?:Bayern|Berlin|Brandenburg|Bremen|Hamburg|Hessen|Mecklenburg-Vorpommern|Niedersachsen|Nordrhein-Westfalen|Rheinland-Pfalz|Saarland|Sachsen|Sachsen-Anhalt|Schleswig-Holstein|Thüringen)\b",
            ],
            "PHONE": [
                # International format with + (very specific)
                r"\b\+\d{1,3}\s?\(?\d{3,4}\)?\s?\d{3,4}\s?\d{3,4}\b",
                # Local format (very specific)
                r"\b0[1-9]\d{1,3}\s?\d{3,8}\b",
                # Mobile numbers (very specific)
                r"\b0[1-5,7-9]\d{1,3}\s?\d{3,8}\b",
            ],
            "EMAIL": [
                # Email format (very specific)
                r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
                # Email with common domains (very specific)
                r"\b[A-Za-z0-9._%+-]+@(?:gmail|yahoo|hotmail|web|t-online|freenet|gmx|mail|icloud|outlook|protonmail)\.[A-Za-z]{2,}\b",
            ],
            "ORGANIZATION": [
                # Companies with GmbH, AG, etc. (very specific)
                r"\b[A-Z][a-z]{3,}\s+(?:GmbH|AG|KG|OHG|SE|GmbH\s+&\s+Co\.)\b",
                # Banks and financial institutions (very specific)
                r"\b(?:Sparkasse|Volksbank|Deutsche Bank|Commerzbank|Postbank|ING|DKB|Santander|Targobank|HypoVereinsbank|Landesbank|BayernLB|NRW.BANK|LBBW|HSH Nordbank|Münchener Hypo|Aareal Bank|Deutsche Pfandbriefbank|Berlin Hyp|LBS|Bausparkasse|Allianz|AXA|Generali|HUK|DEVK|WGV|ARAG|DEVK|WGV|HUK|CosmosDirekt|Allianz|AXA|Generali)\b",
            ],
            "DATE": [
                # German date format DD.MM.YYYY (very specific) - must have proper separators
                r"\b(0[1-9]|[12][0-9]|3[01])\.(0[1-9]|1[0-2])\.(19|20)\d{2}\b",
                # German date format DD.MM.YY (very specific) - must have proper separators
                r"\b(0[1-9]|[12][0-9]|3[01])\.(0[1-9]|1[0-2])\.\d{2}\b",
                # ISO format YYYY-MM-DD (very specific) - must have proper separators
                r"\b(19|20)\d{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])\b",
                # Time stamps (very specific) - must have proper separators
                r"\b([01]?[0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?\b",
                # Month names with years (very specific)
                r"\b(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\s+\d{4}\b",
                r"\b(?:Jan|Feb|Mär|Apr|Mai|Jun|Jul|Aug|Sep|Okt|Nov|Dez)\.\s+\d{4}\b",
            ],
            "LICENSE_PLATE": [
                # German license plates (format: B-TE 1234) - very specific
                r"\b[A-Z]{1,2}-[A-Z]{1,2}\s+\d{1,4}\b",
                # German license plates (format: AB-123) - very specific
                r"\b[A-Z]{2}-\d{1,4}\b",
                # German license plates (format: A 123 BC) - very specific
                r"\b[A-Z]\s+\d{1,4}\s+[A-Z]{1,2}\b",
                # Exclude Personalausweisnummern and Sozialversicherungsnummern completely
                # Only pure license plates without context - improved negative lookbehind
                r"(?<!Personalausweisnummer\s*:)(?<!Sozialversicherungsnummer\s*:)\b\d{10}\b(?!\d)",
                # German tax ID numbers (11 digits) - very specific
                r"\b\d{11}\b",
            ],
        }

        for entity_type, entity_patterns in patterns.items():
            for pattern in entity_patterns:
                try:
                    matches = re.finditer(pattern, text)
                    for match in matches:
                        print(
                            f"DEBUG: Pattern match found - Type: {entity_type}, Text: '{match.group()}', Pattern: {pattern}"
                        )
                        # Check if this entity is already detected
                        is_duplicate = False
                        for existing_entity in entities:
                            if (
                                existing_entity.text == match.group()
                                and existing_entity.entity_type == entity_type
                            ):
                                is_duplicate = True
                                break

                        if not is_duplicate:
                            entities.append(
                                Entity(
                                    text=match.group(),
                                    entity_type=entity_type,
                                    start_pos=match.start(),
                                    end_pos=match.end(),
                                    confidence=0.8,  # Lower confidence for fallback
                                )
                            )
                            print(
                                f"DEBUG: Entity added - Type: {entity_type}, Text: '{match.group()}'"
                            )
                except re.error:
                    # Skip invalid patterns
                    continue

        return entities
