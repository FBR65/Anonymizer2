"""
File Handler for Multiple File Formats
"""

import os
import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import tempfile
import pandas as pd
from io import StringIO, BytesIO

from PyPDF2 import PdfReader
from docx import Document
import openpyxl
import yaml

from .main import Anonymizer2


class FileHandler:
    """Handler for different file formats"""

    def __init__(self, anonymizer: Optional[Anonymizer2] = None):
        """
        Initialize file handler

        Args:
            anonymizer: Anonymizer2 instance for processing
        """
        self.anonymizer = anonymizer or Anonymizer2()

        # Supported file formats
        self.supported_formats = {
            ".txt": self._handle_text_file,
            ".csv": self._handle_csv_file,
            ".json": self._handle_json_file,
            ".xml": self._handle_xml_file,
            ".pdf": self._handle_pdf_file,
            ".docx": self._handle_docx_file,
            ".xlsx": self._handle_xlsx_file,
            ".yaml": self._handle_yaml_file,
            ".yml": self._handle_yaml_file,
        }

    def is_supported_format(self, file_path: str) -> bool:
        """
        Check if file format is supported

        Args:
            file_path: Path to file

        Returns:
            True if format is supported, False otherwise
        """
        file_path_obj = Path(file_path)
        return file_path_obj.suffix.lower() in self.supported_formats

    def read_file(self, file_path: str) -> Dict[str, Any]:
        """
        Read file content based on format

        Args:
            file_path: Path to file

        Returns:
            Dictionary with file content and metadata

        Raises:
            ValueError: If file format is not supported
        """
        file_path_obj = Path(file_path)

        if not file_path_obj.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if not self.is_supported_format(file_path):
            raise ValueError(f"Unsupported file format: {file_path_obj.suffix}")

        handler = self.supported_formats[file_path_obj.suffix.lower()]
        return handler(file_path, read_only=True)

    def write_file(self, file_path: str, content: Dict[str, Any]) -> bool:
        """
        Write content to file based on format

        Args:
            file_path: Path to output file
            content: Content to write

        Returns:
            True if written successfully, False otherwise
        """
        file_path_obj = Path(file_path)

        if not self.is_supported_format(file_path):
            raise ValueError(f"Unsupported file format: {file_path_obj.suffix}")

        handler = self.supported_formats[file_path_obj.suffix.lower()]
        return handler(file_path, content=content, write_only=True)

    def anonymize_file(self, input_path: str, output_path: str, **kwargs) -> bool:
        """
        Anonymize a file and save to output path

        Args:
            input_path: Path to input file
            output_path: Path to output file
            **kwargs: Additional options for anonymization

        Returns:
            True if processed successfully, False otherwise
        """
        try:
            # Read input file
            file_info = self.read_file(input_path)

            # Anonymize content
            anonymizer = Anonymizer2(config=kwargs)
            anonymized_content = self._anonymize_content(file_info, anonymizer)

            # Write output file
            return self.write_file(output_path, anonymized_content)

        except Exception as e:
            print(f"Error anonymizing file: {e}")
            return False

    def _anonymize_content(
        self, file_info: Dict[str, Any], anonymizer: Anonymizer2
    ) -> Dict[str, Any]:
        """
        Anonymize file content based on format

        Args:
            file_info: File information from read_file
            anonymizer: Anonymizer instance

        Returns:
            Anonymized file content
        """
        file_type = file_info.get("type", "text")
        content = file_info.get("content", "")

        if file_type == "text":
            return {
                "type": "text",
                "content": anonymizer.anonymize_text(content),
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "csv":
            anonymized_rows = []
            for row in content:
                anonymized_row = {}
                for key, value in row.items():
                    if isinstance(value, str):
                        anonymized_row[key] = anonymizer.anonymize_text(value)
                    else:
                        anonymized_row[key] = value
                anonymized_rows.append(anonymized_row)

            return {
                "type": "csv",
                "content": anonymized_rows,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "json":
            if isinstance(content, dict):
                anonymized_dict = {}
                for key, value in content.items():
                    if isinstance(value, str):
                        anonymized_dict[key] = anonymizer.anonymize_text(value)
                    elif isinstance(value, dict):
                        anonymized_dict[key] = self._anonymize_content(
                            {"type": "json", "content": value}, anonymizer
                        )["content"]
                    elif isinstance(value, list):
                        anonymized_dict[key] = [
                            self._anonymize_content(
                                {"type": "json", "content": item}, anonymizer
                            )["content"]
                            if isinstance(item, (dict, str))
                            else item
                            for item in value
                        ]
                    else:
                        anonymized_dict[key] = value
                return {
                    "type": "json",
                    "content": anonymized_dict,
                    "statistics": anonymizer.get_statistics(),
                    "metadata": file_info.get("metadata", {}),
                }
            else:
                return {
                    "type": "json",
                    "content": anonymizer.anonymize_text(str(content)),
                    "statistics": anonymizer.get_statistics(),
                    "metadata": file_info.get("metadata", {}),
                }

        elif file_type == "xml":
            # For XML, we'll anonymize text content of elements
            anonymized_xml = self._anonymize_xml_content(content, anonymizer)
            return {
                "type": "xml",
                "content": anonymized_xml,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "pdf":
            # PDF content is already anonymized as text
            return {
                "type": "pdf",
                "content": content,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "docx":
            # DOCX content is already anonymized as text
            return {
                "type": "docx",
                "content": content,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "xlsx":
            anonymized_data = []
            for sheet_name, sheet_data in content.items():
                anonymized_sheet = []
                for row in sheet_data:
                    anonymized_row = []
                    for cell in row:
                        if isinstance(cell, str):
                            anonymized_row.append(anonymizer.anonymize_text(cell))
                        else:
                            anonymized_row.append(cell)
                    anonymized_sheet.append(anonymized_row)
                anonymized_data.append((sheet_name, anonymized_sheet))

            return {
                "type": "xlsx",
                "content": anonymized_data,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        elif file_type == "yaml":
            anonymized_yaml = self._anonymize_yaml_content(content, anonymizer)
            return {
                "type": "yaml",
                "content": anonymized_yaml,
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

        else:
            return {
                "type": file_type,
                "content": anonymizer.anonymize_text(str(content)),
                "statistics": anonymizer.get_statistics(),
                "metadata": file_info.get("metadata", {}),
            }

    def _anonymize_xml_content(self, xml_content: str, anonymizer: Anonymizer2) -> str:
        """Anonymize XML content"""
        try:
            root = ET.fromstring(xml_content)

            def anonymize_element(element):
                # Anonymize text content
                if element.text and element.text.strip():
                    element.text = anonymizer.anonymize_text(element.text)

                # Anonymize attributes
                for attr_name, attr_value in element.attrib.items():
                    if attr_value:
                        element.attrib[attr_name] = anonymizer.anonymize_text(
                            attr_value
                        )

                # Recursively process children
                for child in element:
                    anonymize_element(child)

            anonymize_element(root)
            return ET.tostring(root, encoding="unicode")
        except Exception as e:
            print(f"Error anonymizing XML: {e}")
            return xml_content

    def _anonymize_yaml_content(
        self, yaml_content: Union[Dict, List], anonymizer: Anonymizer2
    ) -> Union[Dict, List]:
        """Anonymize YAML content"""
        if isinstance(yaml_content, dict):
            anonymized_dict = {}
            for key, value in yaml_content.items():
                if isinstance(value, str):
                    anonymized_dict[key] = anonymizer.anonymize_text(value)
                elif isinstance(value, (dict, list)):
                    anonymized_dict[key] = self._anonymize_yaml_content(
                        value, anonymizer
                    )
                else:
                    anonymized_dict[key] = value
            return anonymized_dict
        elif isinstance(yaml_content, list):
            anonymized_list = []
            for item in yaml_content:
                if isinstance(item, str):
                    anonymized_list.append(anonymizer.anonymize_text(item))
                elif isinstance(item, (dict, list)):
                    anonymized_list.append(
                        self._anonymize_yaml_content(item, anonymizer)
                    )
                else:
                    anonymized_list.append(item)
            return anonymized_list
        else:
            return yaml_content

    def _handle_text_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle text files"""
        if read_only:
            with open(file_path, "r", encoding="utf-8") as f:
                text_content = f.read()

            return {
                "type": "text",
                "content": text_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "text",
                },
            }
        else:
            return {
                "type": "text",
                "content": content,
                "metadata": {"file_path": file_path, "format": "text"},
            }

    def _handle_csv_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle CSV files"""
        if read_only:
            with open(file_path, "r", encoding="utf-8", newline="") as f:
                csv_reader = csv.DictReader(f)
                rows = list(csv_reader)

            return {
                "type": "csv",
                "content": rows,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "csv",
                    "headers": csv_reader.fieldnames,
                },
            }
        else:
            return {
                "type": "csv",
                "content": content,
                "metadata": {"file_path": file_path, "format": "csv"},
            }

    def _handle_json_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle JSON files"""
        if read_only:
            with open(file_path, "r", encoding="utf-8") as f:
                json_content = json.load(f)

            return {
                "type": "json",
                "content": json_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "json",
                },
            }
        else:
            return {
                "type": "json",
                "content": content,
                "metadata": {"file_path": file_path, "format": "json"},
            }

    def _handle_xml_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle XML files"""
        if read_only:
            with open(file_path, "r", encoding="utf-8") as f:
                xml_content = f.read()

            return {
                "type": "xml",
                "content": xml_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "xml",
                },
            }
        else:
            return {
                "type": "xml",
                "content": content,
                "metadata": {"file_path": file_path, "format": "xml"},
            }

    def _handle_pdf_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle PDF files"""
        if read_only:
            with open(file_path, "rb") as f:
                pdf_reader = PdfReader(f)
                text_content = ""

                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"

            return {
                "type": "pdf",
                "content": text_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "pdf",
                    "pages": len(pdf_reader.pages),
                },
            }
        else:
            return {
                "type": "pdf",
                "content": content,
                "metadata": {"file_path": file_path, "format": "pdf"},
            }

    def _handle_docx_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle DOCX files"""
        if read_only:
            doc = Document(file_path)
            text_content = ""

            for paragraph in doc.paragraphs:
                text_content += paragraph.text + "\n"

            return {
                "type": "docx",
                "content": text_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "docx",
                    "paragraphs": len(doc.paragraphs),
                },
            }
        else:
            return {
                "type": "docx",
                "content": content,
                "metadata": {"file_path": file_path, "format": "docx"},
            }

    def _handle_xlsx_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle XLSX files"""
        if read_only:
            workbook = openpyxl.load_workbook(file_path, data_only=True)
            sheets_data = []

            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                sheet_data = []

                for row in sheet.iter_rows(values_only=True):
                    sheet_data.append(list(row))

                sheets_data.append((sheet_name, sheet_data))

            return {
                "type": "xlsx",
                "content": sheets_data,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "xlsx",
                    "sheets": len(workbook.sheetnames),
                },
            }
        else:
            return {
                "type": "xlsx",
                "content": content,
                "metadata": {"file_path": file_path, "format": "xlsx"},
            }

    def _handle_yaml_file(
        self, file_path: str, read_only: bool = False, content: Any = None
    ) -> Dict[str, Any]:
        """Handle YAML files"""
        if read_only:
            with open(file_path, "r", encoding="utf-8") as f:
                yaml_content = yaml.safe_load(f)

            return {
                "type": "yaml",
                "content": yaml_content,
                "metadata": {
                    "file_path": file_path,
                    "file_size": os.path.getsize(file_path),
                    "format": "yaml",
                },
            }
        else:
            return {
                "type": "yaml",
                "content": content,
                "metadata": {"file_path": file_path, "format": "yaml"},
            }
