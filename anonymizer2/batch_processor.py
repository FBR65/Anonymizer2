"""
Batch Processing Module for Anonymizer2
"""

import os
import glob
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from dataclasses import dataclass

from anonymizer2 import Anonymizer2
from file_handler import FileHandler
from config import ConfigManager


@dataclass
class BatchResult:
    """Result of batch processing"""

    input_path: str
    output_path: str
    success: bool
    error_message: Optional[str] = None
    statistics: Optional[Dict[str, int]] = None
    processing_time: float = 0.0


@dataclass
class BatchConfig:
    """Configuration for batch processing"""

    input_pattern: str
    output_dir: str
    reversible: bool = False
    max_workers: int = 4
    continue_on_error: bool = True
    generate_report: bool = True
    file_filter: Optional[List[str]] = None
    exclude_filter: Optional[List[str]] = None


class BatchProcessor:
    """Batch processor for multiple files"""

    def __init__(
        self,
        config: Optional[BatchConfig] = None,
        anonymizer: Optional[Anonymizer2] = None,
    ):
        """
        Initialize batch processor

        Args:
            config: Batch configuration
            anonymizer: Anonymizer2 instance
        """
        self.config = config or BatchConfig(
            input_pattern="*.txt", output_dir="./output"
        )
        self.anonymizer = anonymizer or Anonymizer2(
            config={"reversible": self.config.reversible}
        )
        self.file_handler = FileHandler(self.anonymizer)
        self.results: List[BatchResult] = []

        # Create output directory
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)

    def find_files(self) -> List[str]:
        """
        Find files matching the input pattern

        Returns:
            List of file paths
        """
        # Get base directory from pattern
        pattern_path = Path(self.config.input_pattern)
        base_dir = pattern_path.parent if len(pattern_path.parts) > 1 else Path(".")

        # Find matching files
        files = glob.glob(str(base_dir / pattern_path.name), recursive=True)

        # Apply filters
        if self.config.file_filter:
            files = [
                f
                for f in files
                if any(f.endswith(ext) for ext in self.config.file_filter)
            ]

        if self.config.exclude_filter:
            files = [
                f
                for f in files
                if not any(f.endswith(ext) for ext in self.config.exclude_filter)
            ]

        # Filter supported formats
        supported_files = [f for f in files if self.file_handler.is_supported_format(f)]

        return supported_files

    def process_single_file(self, input_path: str) -> BatchResult:
        """
        Process a single file

        Args:
            input_path: Path to input file

        Returns:
            Batch result
        """
        start_time = time.time()
        input_path_obj = Path(input_path)

        try:
            # Generate output path
            output_path = (
                Path(self.config.output_dir) / f"anonymized_{input_path_obj.name}"
            )

            # Process file
            success = self.file_handler.anonymize_file(
                input_path, str(output_path), reversible=self.config.reversible
            )

            processing_time = time.time() - start_time

            if success:
                # Get statistics
                statistics = self.anonymizer.get_statistics()

                return BatchResult(
                    input_path=input_path,
                    output_path=str(output_path),
                    success=True,
                    statistics=statistics,
                    processing_time=processing_time,
                )
            else:
                return BatchResult(
                    input_path=input_path,
                    output_path=str(output_path),
                    success=False,
                    error_message="File processing failed",
                    processing_time=processing_time,
                )

        except Exception as e:
            processing_time = time.time() - start_time
            return BatchResult(
                input_path=input_path,
                output_path="",
                success=False,
                error_message=str(e),
                processing_time=processing_time,
            )

    def process_batch(self) -> List[BatchResult]:
        """
        Process all files in batch

        Returns:
            List of batch results
        """
        files = self.find_files()

        if not files:
            print(f"No files found matching pattern: {self.config.input_pattern}")
            return []

        print(f"Found {len(files)} files to process")

        if self.config.max_workers == 1:
            # Sequential processing
            results = []
            for file_path in files:
                result = self.process_single_file(file_path)
                results.append(result)
                self.results.append(result)

                if not result.success and not self.config.continue_on_error:
                    break

                print(
                    f"Processed: {file_path} -> {'Success' if result.success else 'Failed'}"
                )
        else:
            # Parallel processing
            results = self._process_parallel(files)

        # Generate report if requested
        if self.config.generate_report:
            self._generate_report()

        return results

    def _process_parallel(self, files: List[str]) -> List[BatchResult]:
        """
        Process files in parallel

        Args:
            files: List of file paths

        Returns:
            List of batch results
        """
        results = []

        with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
            # Submit all tasks
            future_to_file = {
                executor.submit(self.process_single_file, file_path): file_path
                for file_path in files
            }

            # Process completed tasks
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    result = future.result()
                    results.append(result)
                    self.results.append(result)

                    print(
                        f"Processed: {file_path} -> {'Success' if result.success else 'Failed'}"
                    )

                    if not result.success and not self.config.continue_on_error:
                        # Cancel remaining tasks
                        for remaining_future in future_to_file:
                            if remaining_future != future:
                                remaining_future.cancel()
                        break

                except Exception as e:
                    print(f"Error processing {file_path}: {e}")
                    result = BatchResult(
                        input_path=file_path,
                        output_path="",
                        success=False,
                        error_message=str(e),
                    )
                    results.append(result)
                    self.results.append(result)

        return results

    def process_async(self) -> asyncio.Future:
        """
        Process batch asynchronously

        Returns:
            Async future
        """

        async def _async_process():
            loop = asyncio.get_event_loop()
            files = self.find_files()

            if not files:
                print(f"No files found matching pattern: {self.config.input_pattern}")
                return []

            print(f"Found {len(files)} files to process")

            # Create semaphore for limiting concurrent tasks
            semaphore = asyncio.Semaphore(self.config.max_workers)

            async def process_file(file_path: str) -> BatchResult:
                async with semaphore:
                    # Run in thread pool to avoid blocking
                    return await loop.run_in_executor(
                        None, self.process_single_file, file_path
                    )

            # Process all files concurrently
            tasks = [process_file(file_path) for file_path in files]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Handle exceptions
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    file_path = files[i]
                    processed_results.append(
                        BatchResult(
                            input_path=file_path,
                            output_path="",
                            success=False,
                            error_message=str(result),
                        )
                    )
                else:
                    processed_results.append(result)
                    self.results.append(result)

            # Generate report if requested
            if self.config.generate_report:
                self._generate_report()

            return processed_results

        return asyncio.create_task(_async_process())

    def _generate_report(self):
        """Generate processing report"""
        if not self.results:
            return

        total_files = len(self.results)
        successful_files = sum(1 for r in self.results if r.success)
        failed_files = total_files - successful_files

        total_time = sum(r.processing_time for r in self.results)
        avg_time = total_time / total_files if total_files > 0 else 0

        # Aggregate statistics
        all_statistics = {}
        for result in self.results:
            if result.success and result.statistics:
                for entity_type, count in result.statistics.items():
                    all_statistics[entity_type] = (
                        all_statistics.get(entity_type, 0) + count
                    )

        # Generate report
        report = f"""
Batch Processing Report
========================

Summary:
- Total files processed: {total_files}
- Successful: {successful_files}
- Failed: {failed_files}
- Success rate: {(successful_files / total_files) * 100:.1f}%
- Total processing time: {total_time:.2f}s
- Average time per file: {avg_time:.2f}s

Entity Statistics:
"""

        for entity_type, count in all_statistics.items():
            report += f"- {entity_type}: {count}\n"

        # Failed files
        if failed_files > 0:
            report += "\nFailed Files:\n"
            for result in self.results:
                if not result.success:
                    report += f"- {result.input_path}: {result.error_message}\n"

        # Save report
        report_path = Path(self.config.output_dir) / "batch_report.txt"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)

        print(f"\nReport saved to: {report_path}")
        print(report)

    def get_results(self) -> List[BatchResult]:
        """
        Get processing results

        Returns:
            List of batch results
        """
        return self.results

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get batch processing statistics

        Returns:
            Dictionary with statistics
        """
        if not self.results:
            return {}

        total_files = len(self.results)
        successful_files = sum(1 for r in self.results if r.success)
        failed_files = total_files - successful_files

        total_time = sum(r.processing_time for r in self.results)
        avg_time = total_time / total_files if total_files > 0 else 0

        return {
            "total_files": total_files,
            "successful_files": successful_files,
            "failed_files": failed_files,
            "success_rate": successful_files / total_files if total_files > 0 else 0,
            "total_processing_time": total_time,
            "average_processing_time": avg_time,
        }

    def save_results(self, output_path: str):
        """
        Save results to file

        Args:
            output_path: Path to save results
        """
        import json

        serializable_results = []
        for result in self.results:
            serializable_results.append(
                {
                    "input_path": result.input_path,
                    "output_path": result.output_path,
                    "success": result.success,
                    "error_message": result.error_message,
                    "statistics": result.statistics,
                    "processing_time": result.processing_time,
                }
            )

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)

        print(f"Results saved to: {output_path}")


# Convenience functions
def process_batch_files(
    input_pattern: str,
    output_dir: str,
    reversible: bool = False,
    max_workers: int = 4,
    continue_on_error: bool = True,
) -> List[BatchResult]:
    """
    Convenience function for batch processing

    Args:
        input_pattern: File pattern to match
        output_dir: Output directory
        reversible: Enable reversible mode
        max_workers: Maximum number of worker threads
        continue_on_error: Continue processing on error

    Returns:
        List of batch results
    """
    config = BatchConfig(
        input_pattern=input_pattern,
        output_dir=output_dir,
        reversible=reversible,
        max_workers=max_workers,
        continue_on_error=continue_on_error,
    )

    processor = BatchProcessor(config)
    return processor.process_batch()


def process_batch_async(
    input_pattern: str, output_dir: str, reversible: bool = False, max_workers: int = 4
) -> asyncio.Future:
    """
    Convenience function for asynchronous batch processing

    Args:
        input_pattern: File pattern to match
        output_dir: Output directory
        reversible: Enable reversible mode
        max_workers: Maximum number of concurrent tasks

    Returns:
        Async future
    """
    config = BatchConfig(
        input_pattern=input_pattern,
        output_dir=output_dir,
        reversible=reversible,
        max_workers=max_workers,
    )

    processor = BatchProcessor(config)
    return processor.process_async()
