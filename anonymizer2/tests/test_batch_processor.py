"""
Tests for Batch Processor
"""

import pytest
import tempfile
import os
from pathlib import Path
from batch_processor import (
    BatchProcessor,
    BatchConfig,
    process_batch_files,
    process_batch_async,
)
from anonymizer2 import Anonymizer2


class TestBatchConfig:
    """Test cases for BatchConfig"""

    def test_default_config(self):
        """Test default batch configuration"""
        config = BatchConfig(input_pattern="*.txt", output_dir="./output")

        assert config.input_pattern == "*.txt"
        assert config.output_dir == "./output"
        assert config.reversible is False
        assert config.max_workers == 4
        assert config.continue_on_error is True
        assert config.generate_report is True
        assert config.file_filter is None
        assert config.exclude_filter is None

    def test_custom_config(self):
        """Test custom batch configuration"""
        config = BatchConfig(
            input_pattern="*.csv",
            output_dir="./custom_output",
            reversible=True,
            max_workers=8,
            continue_on_error=False,
            generate_report=False,
            file_filter=[".txt", ".csv"],
            exclude_filter=[".pdf"],
        )

        assert config.input_pattern == "*.csv"
        assert config.output_dir == "./custom_output"
        assert config.reversible is True
        assert config.max_workers == 8
        assert config.continue_on_error is False
        assert config.generate_report is False
        assert config.file_filter == [".txt", ".csv"]
        assert config.exclude_filter == [".pdf"]


class TestBatchProcessor:
    """Test cases for BatchProcessor"""

    def setup_method(self):
        """Setup test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.input_dir = os.path.join(self.temp_dir, "input")
        self.output_dir = os.path.join(self.temp_dir, "output")

        # Create input directory
        os.makedirs(self.input_dir)

        # Create test files
        self.test_files = []
        for i, (filename, content) in enumerate(
            [
                ("test1.txt", "Max Müller wohnt in Berlin."),
                ("test2.txt", "Anna Schmidt wohnt in München."),
                ("test3.txt", "Max Müller besucht Berlin."),
            ]
        ):
            file_path = os.path.join(self.input_dir, filename)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            self.test_files.append(file_path)

        # Create unsupported file
        with open(os.path.join(self.input_dir, "unsupported.log"), "w") as f:
            f.write("This file is not supported.")

        self.config = BatchConfig(
            input_pattern=os.path.join(self.input_dir, "*.txt"),
            output_dir=self.output_dir,
        )

        self.processor = BatchProcessor(self.config)

    def teardown_method(self):
        """Cleanup test fixtures"""
        import shutil

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_initialization(self):
        """Test BatchProcessor initialization"""
        assert self.processor is not None
        assert self.processor.config == self.config
        assert hasattr(self.processor, "anonymizer")
        assert hasattr(self.processor, "file_handler")
        assert hasattr(self.processor, "results")
        assert len(self.processor.results) == 0

    def test_initialization_with_anonymizer(self):
        """Test BatchProcessor initialization with custom anonymizer"""
        custom_anonymizer = Anonymizer2(config={"reversible": True})
        processor = BatchProcessor(self.config, custom_anonymizer)

        assert processor is not None
        assert processor.anonymizer == custom_anonymizer

    def test_find_files(self):
        """Test finding files matching pattern"""
        files = self.processor.find_files()

        assert isinstance(files, list)
        assert len(files) == 3  # Should find 3 txt files
        assert all(f.endswith(".txt") for f in files)
        assert all(os.path.exists(f) for f in files)

    def test_find_files_with_filters(self):
        """Test finding files with filters"""
        # Test file filter
        config = BatchConfig(
            input_pattern=os.path.join(self.input_dir, "*.txt"),
            output_dir=self.output_dir,
            file_filter=[".txt"],
        )
        processor = BatchProcessor(config)
        files = processor.find_files()

        assert len(files) == 3

        # Test exclude filter
        config = BatchConfig(
            input_pattern=os.path.join(self.input_dir, "*"),
            output_dir=self.output_dir,
            exclude_filter=[".log"],
        )
        processor = BatchProcessor(config)
        files = processor.find_files()

        assert len(files) == 3  # Should exclude .log file

    def test_process_single_file(self):
        """Test processing a single file"""
        result = self.processor.process_single_file(self.test_files[0])

        assert hasattr(result, "input_path")
        assert hasattr(result, "output_path")
        assert hasattr(result, "success")
        assert hasattr(result, "error_message")
        assert hasattr(result, "statistics")
        assert hasattr(result, "processing_time")

        assert result.input_path == self.test_files[0]
        assert result.success is True
        assert result.error_message is None
        assert isinstance(result.processing_time, float)
        assert result.processing_time >= 0

    def test_process_single_file_nonexistent(self):
        """Test processing non-existent file"""
        result = self.processor.process_single_file("nonexistent.txt")

        assert result.success is False
        assert result.error_message is not None
        assert "not found" in result.error_message.lower()

    def test_process_batch_sequential(self):
        """Test batch processing with sequential execution"""
        self.processor.config.max_workers = 1
        results = self.processor.process_batch()

        assert isinstance(results, list)
        assert len(results) == 3
        assert all(r.success for r in results)
        assert len(self.processor.results) == 3

    def test_process_batch_parallel(self):
        """Test batch processing with parallel execution"""
        self.processor.config.max_workers = 2
        results = self.processor.process_batch()

        assert isinstance(results, list)
        assert len(results) == 3
        assert all(r.success for r in results)
        assert len(self.processor.results) == 3

    def test_process_batch_continue_on_error(self):
        """Test batch processing with continue_on_error=False"""
        # Create a file that will cause an error
        bad_file = os.path.join(self.input_dir, "bad.txt")
        with open(bad_file, "w") as f:
            f.write("")  # Empty file might cause issues

        self.processor.config.continue_on_error = False
        results = self.processor.process_batch()

        # Should process some files but stop on error
        assert len(results) > 0
        assert any(not r.success for r in results)

    def test_process_batch_no_files(self):
        """Test batch processing with no matching files"""
        config = BatchConfig(
            input_pattern=os.path.join(self.input_dir, "*.xyz"),
            output_dir=self.output_dir,
        )
        processor = BatchProcessor(config)
        results = processor.process_batch()

        assert len(results) == 0

    def test_generate_report(self):
        """Test report generation"""
        # Process some files first
        self.processor.process_batch()

        # Check if report was generated
        report_path = os.path.join(self.output_dir, "batch_report.txt")
        assert os.path.exists(report_path)

        # Check report content
        with open(report_path, "r", encoding="utf-8") as f:
            report_content = f.read()

        assert "Batch Processing Report" in report_content
        assert "Total files processed:" in report_content
        assert "Successful:" in report_content
        assert "Failed:" in report_content

    def test_get_results(self):
        """Test getting processing results"""
        # Process files first
        self.processor.process_batch()

        results = self.processor.get_results()

        assert isinstance(results, list)
        assert len(results) == 3
        assert all(hasattr(r, "input_path") for r in results)
        assert all(hasattr(r, "success") for r in results)

    def test_get_statistics(self):
        """Test getting batch processing statistics"""
        # Process files first
        self.processor.process_batch()

        stats = self.processor.get_statistics()

        assert isinstance(stats, dict)
        assert "total_files" in stats
        assert "successful_files" in stats
        assert "failed_files" in stats
        assert "success_rate" in stats
        assert "total_processing_time" in stats
        assert "average_processing_time" in stats

        assert stats["total_files"] == 3
        assert stats["successful_files"] == 3
        assert stats["failed_files"] == 0
        assert stats["success_rate"] == 1.0

    def test_save_results(self):
        """Test saving results to file"""
        # Process files first
        self.processor.process_batch()

        results_file = os.path.join(self.output_dir, "results.json")
        self.processor.save_results(results_file)

        assert os.path.exists(results_file)

        # Check file content
        import json

        with open(results_file, "r", encoding="utf-8") as f:
            saved_results = json.load(f)

        assert isinstance(saved_results, list)
        assert len(saved_results) == 3
        assert all("input_path" in r for r in saved_results)
        assert all("success" in r for r in saved_results)


class TestConvenienceFunctions:
    """Test cases for convenience functions"""

    def setup_method(self):
        """Setup test fixtures"""
        self.temp_dir = tempfile.mkdtemp()
        self.input_dir = os.path.join(self.temp_dir, "input")
        self.output_dir = os.path.join(self.temp_dir, "output")

        # Create input directory
        os.makedirs(self.input_dir)

        # Create test files
        for filename, content in [
            ("test1.txt", "Max Müller wohnt in Berlin."),
            ("test2.txt", "Anna Schmidt wohnt in München."),
        ]:
            file_path = os.path.join(self.input_dir, filename)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)

    def teardown_method(self):
        """Cleanup test fixtures"""
        import shutil

        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def test_process_batch_files(self):
        """Test process_batch_files convenience function"""
        results = process_batch_files(
            input_pattern=os.path.join(self.input_dir, "*.txt"),
            output_dir=self.output_dir,
            reversible=False,
            max_workers=2,
        )

        assert isinstance(results, list)
        assert len(results) == 2
        assert all(r.success for r in results)

        # Check if output files were created
        output_files = [r.output_path for r in results if r.success]
        assert len(output_files) == 2
        assert all(os.path.exists(f) for f in output_files)

    def test_process_batch_files_with_error(self):
        """Test process_batch_files with error handling"""
        # Create a file that will cause an error
        bad_file = os.path.join(self.input_dir, "bad.txt")
        with open(bad_file, "w") as f:
            f.write("")  # Empty file

        results = process_batch_files(
            input_pattern=os.path.join(self.input_dir, "*"),
            output_dir=self.output_dir,
            continue_on_error=True,
        )

        assert len(results) > 0
        assert any(not r.success for r in results)

    @pytest.mark.asyncio
    async def test_process_batch_async(self):
        """Test process_batch_async convenience function"""
        future = process_batch_async(
            input_pattern=os.path.join(self.input_dir, "*.txt"),
            output_dir=self.output_dir,
            reversible=False,
            max_workers=2,
        )

        results = await future

        assert isinstance(results, list)
        assert len(results) == 2
        assert all(r.success for r in results)

        # Check if output files were created
        output_files = [r.output_path for r in results if r.success]
        assert len(output_files) == 2
        assert all(os.path.exists(f) for f in output_files)
