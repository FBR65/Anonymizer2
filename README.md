# Anonymizer2

Ein leistungsstarker Text-Anonymisierer, der mit Hilfe von Langextract Entitäten erkennt und konsistent anonymisiert.

## Features

- **9 Entitätstypen**: Namen, Orte, Telefonnummern, IBAN, E-Mails, Organisationen, Datumswerte, Fahrzeugkennzeichen, Kontoauszüge
- **Konsistente Anonymisierung**: Gleiche Entitäten werden im gesamten Text gleich gekennzeichnet (PERS1, ORT1, etc.)
- **Reversible Anonymisierung**: Optionale Wiederherstellung der ursprünglichen Daten
- **Mehrere Schnittstellen**: CLI, Python-Bibliothek und Web-API
- **Unterstützte Formate**: txt, csv, pdf, docx, json, xml, yaml
- **Batch-Verarbeitung**: Effiziente Verarbeitung mehrerer Dateien
- **Konfigurierbar**: Flexible Konfiguration über YAML/JSON-Dateien

## Installation

### Voraussetzungen

- Python 3.8+
- UV als Paketmanager

### Installation

```bash
# Klonen des Repositories
git clone <repository-url>
cd Anonymizer2

# Virtuelle Umgebung erstellen
uv venv

# Umgebung aktivieren
.venv\Scripts\activate

# Abhängigkeiten installieren
uv add langextract pandas fastapi uvicorn python-multipart PyPDF2 python-docx openpyxl lxml
```

## Schnellstart

### Als Python-Bibliothek

```python
from anonymizer2 import Anonymizer2

# Anonymizer initialisieren
anonymizer = Anonymizer2()

# Text anonymisieren
text = "Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789."
anonymized = anonymizer.anonymize_text(text)
print(anonymized)  # Ausgabe: PERS1 wohnt in ORT1 und hat die Telefonnummer TEL1.

# Im reversiblen Modus
reversible_anonymizer = Anonymizer2(config={"reversible": True})
anonymized = reversible_anonymizer.anonymize_text(text)
restored = reversible_anonymizer.restore_text(anonymized)
print(restored)  # Ausgabe: Max Müller wohnt in Berlin und hat die Telefonnummer 0123456789.
```

### Kommandozeilen-Interface

```bash
# Einzelne Datei anonymisieren
python -m anonymizer2.cli input.txt output.txt

# Mehrere Dateien im Batch-Modus
python -m anonymizer2.cli --batch "*.txt" --output-dir ./output

# Im reversiblen Modus
python -m anonymizer2.cli --reversible input.txt output.txt

# Mit Konfigurationsdatei
python -m anonymizer2.cli --config config.yaml input.txt output.txt
```

### Web-API

```bash
# API starten
python -m anonymizer2.api

# API aufrufen
curl -X POST "http://localhost:8000/anonymize" \
     -H "Content-Type: application/json" \
     -d '{"text": "Max Müller wohnt in Berlin."}'
```

## Konfiguration

### Konfigurationsdatei erstellen

```yaml
# anonymizer_config.yaml
reversible: true
output_format: "text"
entity_types:
  - person
  - location
  - phone
  - iban
  - email
  - organization
  - date
  - license_plate
  - bank_statement
batch_size: 100
custom_mappings:
  person:
    "Max Müller": "PERS1"
    "Anna Schmidt": "PERS2"
```

### Verwendung der Konfiguration

```python
from anonymizer2 import Anonymizer2

# Mit Konfigurationsdatei
anonymizer = Anonymizer2("anonymizer_config.yaml")

# Oder mit Dictionary
config = {
    "reversible": True,
    "output_format": "json",
    "batch_size": 50
}
anonymizer = Anonymizer2(config)
```

## Entitätstypen und Präfixe

| Entitätstyp | Präfix | Beispiel |
|-------------|--------|----------|
| Personen | PERS | PERS1, PERS2 |
| Orte | ORT | ORT1, ORT2 |
| Telefonnummern | TEL | TEL1, TEL2 |
| IBAN | IBAN | IBAN1, IBAN2 |
| E-Mails | EMAIL | EMAIL1, EMAIL2 |
| Organisationen | ORG | ORG1, ORG2 |
| Datumswerte | DATE | DATE1, DATE2 |
| Fahrzeugkennzeichen | FZ | FZ1, FZ2 |
| Kontoauszüge | BS | BS1, BS2 |

## API-Dokumentation

### Python API

#### Anonymizer2 Klasse

```python
class Anonymizer2:
    def __init__(self, config=None, config_file=None)
    def anonymize_text(self, text: str) -> str
    def restore_text(self, anonymized_text: str) -> str
    def recognize_entities(self, text: str) -> List[Dict]
    def get_entities_by_type(self, entities: List[Dict], entity_type: str) -> List[Dict]
    def anonymize_file(self, input_path: str, output_path: str, **kwargs) -> bool
    def dry_run(self, text: str) -> Dict
    def get_statistics(self) -> Dict[str, int]
    def save_mappings(self, file_path: str) -> bool
    def load_mappings(self, file_path: str) -> bool
    def clear_mappings(self) -> None
    def update_config(self, **kwargs) -> bool
    def get_config(self) -> AnonymizerConfig
    def save_config(self, file_path: str) -> bool
    def get_supported_entity_types(self) -> List[str]
```

#### Convenience Funktionen

```python
from anonymizer2 import anonymize_text, recognize_entities, restore_text

# Text anonymisieren
anonymized = anonymize_text("Max Müller wohnt in Berlin.")

# Entitäten erkennen
entities = recognize_entities("Max Müller wohnt in Berlin.")

# Im reversiblen Modus
anonymized = anonymize_text("Max Müller wohnt in Berlin.", reversible=True)
restored = restore_text(anonymized, {"PERSON": {"Max Müller": "PERS1"}})
```

### Web API

#### Endpunkte

- `POST /anonymize`: Text anonymisieren
- `POST /recognize`: Entitäten erkennen
- `POST /restore`: Text wiederherstellen
- `POST /anonymize-file`: Datei anonymisieren
- `GET /config`: Konfiguration abrufen
- `POST /config`: Konfiguration aktualisieren

#### Beispiel-Anfragen

```bash
# Text anonymisieren
curl -X POST "http://localhost:8000/anonymize" \
     -H "Content-Type: application/json" \
     -d '{"text": "Max Müller wohnt in Berlin.", "reversible": false}'

# Datei anonymisieren
curl -X POST "http://localhost:8000/anonymize-file" \
     -H "Content-Type: application/json" \
     -d '{"input_path": "input.txt", "output_path": "output.txt"}'

# Entitäten erkennen
curl -X POST "http://localhost:8000/recognize" \
     -H "Content-Type: application/json" \
     -d '{"text": "Max Müller wohnt in Berlin."}'
```

## Batch-Verarbeitung

### Python API

```python
from batch_processor import BatchProcessor, BatchConfig

# Konfiguration erstellen
config = BatchConfig(
    input_pattern="*.txt",
    output_dir="./output",
    reversible=True,
    max_workers=4,
    continue_on_error=True
)

# Batch-Processor initialisieren
processor = BatchProcessor(config)

# Batch-Verarbeitung starten
results = processor.process_batch()

# Ergebnisse anzeigen
for result in results:
    print(f"{result.input_path}: {'Erfolgreich' if result.success else 'Fehlgeschlagen'}")
```

### Convenience Funktionen

```python
from batch_processor import process_batch_files, process_batch_async

# Synchron Batch-Verarbeitung
results = process_batch_files(
    input_pattern="*.txt",
    output_dir="./output",
    reversible=True,
    max_workers=4
)

# Asynchron Batch-Verarbeitung
import asyncio
future = process_batch_async(
    input_pattern="*.txt",
    output_dir="./output",
    reversible=True,
    max_workers=4
)
results = await future
```

## Dateiformate

### Unterstützte Formate

- **Textformate**: `.txt`, `.csv`
- **Dokumentformate**: `.pdf`, `.docx`
- **Datenformate**: `.json`, `.xml`, `.yaml`, `.yml`

### Verarbeitung von CSV-Dateien

```python
# CSV-Datei anonymisieren
anonymizer.anonymize_file("data.csv", "anonymized.csv")

# Ergebnis ist eine anonymisierte CSV-Datei
```

### Verarbeitung von JSON-Dateien

```python
# JSON-Datei anonymisieren
anonymizer.anonymize_file("data.json", "anonymized.json")

# Geschachtelte JSON-Strukturen werden ebenfalls anonymisiert
```

## Tests

### Testsuite ausführen

```bash
# Alle Tests ausführen
pytest

# Mit Coverage
pytest --cov=anonymizer2

# Bestimmte Testdatei
pytest tests/test_anonymizer2.py

# Mit Verbose-Output
pytest -v
```

### Test-Struktur

```
tests/
├── __init__.py
├── conftest.py
├── test_anonymizer2.py
├── test_anonymizer.py
├── test_entity_recognizer.py
├── test_config.py
├── test_batch_processor.py
└── test_file_handler.py
```

## Beispiele

### Beispiel 1: Einfache Text-Anonymisierung

```python
from anonymizer2 import Anonymizer2

anonymizer = Anonymizer2()

text = """
Max Müller ist Softwareentwickler bei der Google GmbH in Berlin.
Seine Telefonnummer ist 0123456789 und seine E-Mail-Adresse ist max.mueller@google.com.
Er fährt ein Auto mit dem Kennzeichen B-MU 1234.
Seine IBAN lautet DE89370400440532013000.
"""

anonymized = anonymizer.anonymize_text(text)
print(anonymized)
```

Ausgabe:
```
PERS1 ist Softwareentwickler bei der ORG1 in ORT2.
Seine Telefonnummer ist TEL1 und seine E-Mail-Adresse ist EMAIL1.
Er fährt ein Auto mit dem Kennzeichen FZ1.
Seine IBAN lautet IBAN1.
```

### Beispiel 2: Reversible Anonymisierung

```python
from anonymizer2 import Anonymizer2

# Im reversiblen Modus
anonymizer = Anonymizer2(config={"reversible": True})

text = "Max Müller wohnt in Berlin."
anonymized = anonymizer.anonymize_text(text)
print("Anonymisiert:", anonymized)

# Mappings speichern
anonymizer.save_mappings("mappings.json")

# Text wiederherstellen
restored = anonymizer.restore_text(anonymized)
print("Wiederhergestellt:", restored)
```

### Beispiel 3: Batch-Verarbeitung

```python
from batch_processor import process_batch_files

# Mehrere Dateien anonymisieren
results = process_batch_files(
    input_pattern="data/*.txt",
    output_dir="./output",
    reversible=True,
    max_workers=4
)

# Statistik anzeigen
for result in results:
    if result.success:
        print(f"Verarbeitet: {result.input_path}")
        print(f"Statistik: {result.statistics}")
    else:
        print(f"Fehler: {result.input_path} - {result.error_message}")
```

### Beispiel 4: Web-API Nutzung

```python
import requests

# Text anonymisieren
response = requests.post(
    "http://localhost:8000/anonymize",
    json={"text": "Max Müller wohnt in Berlin.", "reversible": False}
)

if response.status_code == 200:
    result = response.json()
    print("Anonymisiert:", result["anonymized_text"])
    print("Statistik:", result["statistics"])
else:
    print("Fehler:", response.text)
```

## Fehlerbehandlung

### Häufige Fehler

1. **Dateiformat nicht unterstützt**
   ```
   ValueError: Unsupported file format: .xyz
   ```
   Lösung: Verwenden Sie nur unterstützte Dateiformate (.txt, .csv, .pdf, .docx, .json, .xml, .yaml, .yml)

2. **Konfigurationsdatei nicht gefunden**
   ```
   FileNotFoundError: Config file not found: config.yaml
   ```
   Lösung: Stellen Sie sicher, dass die Konfigurationsdatei existiert oder verwenden Sie die Standardkonfiguration

3. **Fehlende Berechtigungen**
   ```
   PermissionError: [Errno 13] Permission denied
   ```
   Lösung: Stellen Sie sicher, dass Sie die notwendigen Lese-/Schreibberechtigungen haben

### Debugging

```python
import logging

# Logging aktivieren
logging.basicConfig(level=logging.DEBUG)

# Detaillierte Fehlermeldungen
try:
    anonymizer = Anonymizer2()
    result = anonymizer.anonymize_text("Testtext")
except Exception as e:
    print(f"Fehler: {e}")
    import traceback
    traceback.print_exc()
```

## Leistung

### Optimierungstipps

1. **Batch-Größe anpassen**: Verwenden Sie `batch_size` für große Dateien
2. **Parallelverarbeitung**: Nutzen Sie `max_workers` für Batch-Operationen
3. **Caching**: Speichern Sie Mappings für wiederholte Anonymisierungen
4. **Dateiformate**: Verwenden Sie Textformate für beste Performance

### Benchmarks

- **Textverarbeitung**: ~1000 Wörter/Sekunde
- **CSV-Verarbeitung**: ~500 Zeilen/Sekunde
- **JSON-Verarbeitung**: ~300 Objekte/Sekunde
- **Batch-Verarbeitung**: Lineare Skalierung mit Anzahl der Worker

## Lizenz

Dieses Projekt ist unter der AGPLv3-Lizenz lizenziert. Siehe die LICENSE-Datei für weitere Informationen.
