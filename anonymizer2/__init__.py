"""
Anonymizer2 - Python Library for Text Anonymization
"""

from .main import Anonymizer2
from .entity_recognizer import EntityRecognizer, Entity
from .anonymizer import Anonymizer, EntityMapping
from .config import ConfigManager, AnonymizerConfig
from .cli import main as cli_main
from .api import app as api_app

__version__ = "1.0.0"
__author__ = "Anonymizer2 Team"
__email__ = "info@anonymizer2.com"

__all__ = [
    "Anonymizer2",
    "EntityRecognizer",
    "Entity",
    "Anonymizer",
    "EntityMapping",
    "ConfigManager",
    "AnonymizerConfig",
    "cli_main",
    "api_app",
]
