"""
Command Line Interface for Anonymizer2
"""

import argparse
import sys
import os
from pathlib import Path
from typing import List, Optional
from .anonymizer import Anonymizer
from .config import ConfigManager


class CLI:
    """Command Line Interface for Anonymizer2"""

    def __init__(self):
        """Initialize CLI"""
        self.config_manager = ConfigManager()
        self.anonymizer = Anonymizer(
            reversible=self.config_manager.get_config().reversible
        )

    def create_parser(self) -> argparse.ArgumentParser:
        """
        Create argument parser

        Returns:
            Configured argument parser
        """
        parser = argparse.ArgumentParser(
            description="Anonymizer2 - Text anonymization tool",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  # Anonymize a single text file
  python cli.py input.txt --output output.txt
  
  # Anonymize multiple files in batch mode
  python cli.py --batch *.txt --output-dir ./anonymized
  
  # Anonymize with reversible mode
  python cli.py input.txt --output output.txt --reversible --save-mappings mappings.json
  
  # Use custom configuration
  python cli.py input.txt --config custom_config.yaml --output output.txt
            """,
        )

        # Input arguments
        parser.add_argument(
            "input", nargs="?", help="Input file to anonymize (use - for stdin)"
        )

        parser.add_argument("--output", "-o", help="Output file (default: stdout)")

        parser.add_argument(
            "--output-dir", help="Output directory for batch processing"
        )

        # Configuration arguments
        parser.add_argument("--config", "-c", help="Configuration file path")

        parser.add_argument(
            "--reversible",
            "-r",
            action="store_true",
            help="Enable reversible anonymization",
        )

        parser.add_argument("--save-mappings", help="Save entity mappings to file")

        parser.add_argument("--load-mappings", help="Load entity mappings from file")

        # Processing options
        parser.add_argument(
            "--batch",
            "-b",
            action="store_true",
            help="Enable batch processing for multiple files",
        )

        parser.add_argument(
            "--format",
            choices=["text", "json"],
            default="text",
            help="Output format (default: text)",
        )

        parser.add_argument(
            "--entity-types", nargs="+", help="Entity types to anonymize (default: all)"
        )

        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be anonymized without actually doing it",
        )

        # Utility arguments
        parser.add_argument(
            "--verbose", "-v", action="store_true", help="Verbose output"
        )

        parser.add_argument("--version", action="version", version="Anonymizer2 1.0.0")

        return parser

    def run(self, args: Optional[List[str]] = None):
        """
        Run the CLI

        Args:
            args: Command line arguments (default: sys.argv[1:])
        """
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)

        try:
            # Load configuration if specified
            if parsed_args.config:
                self.config_manager.config_file = parsed_args.config
                if not self.config_manager.load_config():
                    print(
                        f"Error: Could not load configuration from {parsed_args.config}"
                    )
                    sys.exit(1)

                # Update anonymizer with new config
                self.anonymizer = Anonymizer(
                    reversible=self.config_manager.get_config().reversible
                )

            # Override reversible mode if specified
            if parsed_args.reversible:
                self.anonymizer.reversible = True
                self.config_manager.update_config(reversible=True)

            # Handle different modes
            if parsed_args.batch:
                self._handle_batch_mode(parsed_args)
            else:
                self._handle_single_mode(parsed_args)

        except KeyboardInterrupt:
            print("\nOperation cancelled by user")
            sys.exit(1)
        except Exception as e:
            print(f"Error: {e}")
            if parsed_args.verbose:
                import traceback

                traceback.print_exc()
            sys.exit(1)

    def _handle_single_mode(self, args):
        """Handle single file processing"""
        input_source = args.input

        if input_source is None:
            # Read from stdin
            text = sys.stdin.read()
            if args.verbose:
                print("Reading from stdin...")
        elif input_source == "-":
            # Read from stdin
            text = sys.stdin.read()
            if args.verbose:
                print("Reading from stdin...")
        else:
            # Read from file
            input_path = Path(input_source)
            if not input_path.exists():
                print(f"Error: Input file not found: {input_source}")
                sys.exit(1)

            try:
                with open(input_path, "r", encoding="utf-8") as f:
                    text = f.read()
                if args.verbose:
                    print(f"Read {len(text)} characters from {input_source}")
            except Exception as e:
                print(f"Error reading input file: {e}")
                sys.exit(1)

        # Process text
        if args.dry_run:
            self._dry_run_anonymization(text, args)
        else:
            self._anonymize_text(text, args)

    def _handle_batch_mode(self, args):
        """Handle batch file processing"""
        if args.input is None:
            print("Error: Input file pattern required for batch mode")
            sys.exit(1)

        input_pattern = args.input
        input_path = Path(input_pattern)

        if not input_path.parent.exists():
            print(f"Error: Directory not found: {input_path.parent}")
            sys.exit(1)

        # Find matching files
        import glob

        files = glob.glob(str(input_path))

        if not files:
            print(f"No files found matching pattern: {input_pattern}")
            sys.exit(1)

        if args.verbose:
            print(f"Found {len(files)} files to process")

        # Process each file
        for file_path in files:
            self._process_single_file(file_path, args)

    def _process_single_file(self, file_path: str, args):
        """Process a single file in batch mode"""
        input_path = Path(file_path)

        if args.verbose:
            print(f"Processing: {file_path}")

        try:
            # Read file
            with open(input_path, "r", encoding="utf-8") as f:
                text = f.read()

            # Anonymize
            anonymized_text = self.anonymizer.anonymize_text(text)

            # Determine output path
            if args.output_dir:
                output_dir = Path(args.output_dir)
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = output_dir / f"anonymized_{input_path.name}"
            else:
                output_path = Path(f"anonymized_{input_path.name}")

            # Write output
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(anonymized_text)

            if args.verbose:
                print(f"  -> Output: {output_path}")

        except Exception as e:
            print(f"Error processing {file_path}: {e}")

    def _anonymize_text(self, text: str, args):
        """Anonymize text and output results"""
        # Anonymize
        anonymized_text = self.anonymizer.anonymize_text(text)

        # Save mappings if requested
        if args.save_mappings:
            mappings = self.anonymizer.get_mappings()
            import json

            with open(args.save_mappings, "w", encoding="utf-8") as f:
                json.dump(mappings, f, indent=2, ensure_ascii=False, default=str)
            if args.verbose:
                print(f"Mappings saved to: {args.save_mappings}")

        # Output results
        if args.output:
            # Write to file
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(anonymized_text)
            if args.verbose:
                print(f"Output written to: {args.output}")
        else:
            # Write to stdout
            if args.format == "json":
                import json

                result = {
                    "original_text": text,
                    "anonymized_text": anonymized_text,
                    "statistics": self.anonymizer.get_statistics(),
                }
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                print(anonymized_text)

    def _dry_run_anonymization(self, text: str, args):
        """Show what would be anonymized without actually doing it"""
        from .entity_recognizer import EntityRecognizer

        recognizer = EntityRecognizer()
        entities = recognizer.recognize_entities(text)

        print("Dry run - entities that would be anonymized:")
        print(f"Total entities found: {len(entities)}")

        # Group by type
        entities_by_type = {}
        for entity in entities:
            entity_type = entity.entity_type
            if entity_type not in entities_by_type:
                entities_by_type[entity_type] = []
            entities_by_type[entity_type].append(entity)

        # Print by type
        for entity_type, type_entities in entities_by_type.items():
            print(f"\n{entity_type}: {len(type_entities)} entities")
            for entity in type_entities[:5]:  # Show first 5
                print(
                    f"  - '{entity.text}' (positions {entity.start_pos}-{entity.end_pos})"
                )
            if len(type_entities) > 5:
                print(f"  ... and {len(type_entities) - 5} more")

        # Show statistics
        print(f"\nEntity type distribution:")
        for entity_type, count in entities_by_type.items():
            print(f"  {entity_type}: {count}")


def main():
    """Main entry point for CLI"""
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()
