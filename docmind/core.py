"""
Core Document Processor - Main orchestrator for document processing
"""

import asyncio
import os
import time
from pathlib import Path
from typing import List, Optional, Union

from .types import (
    DocumentMetadata,
    DocumentType,
    FileFormat,
    ProcessingResult,
    ExtractedData,
    ProcessingStats,
)
from .classifiers import DocumentClassifier
from .extractors import InformationExtractor
from .exporters import DataExporter


class DocumentProcessor:
    """
    Main processor for handling document processing workflow.

    Workflow:
    1. Load document
    2. Extract text (OCR if needed)
    3. Classify document type
    4. Extract structured data
    5. Return results
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: str = "claude-sonnet-4-6",
    ):
        self.classifier = DocumentClassifier()
        self.extractor = InformationExtractor(
            api_key=api_key,
            api_base=api_base,
            model=model,
        )
        self._stats = ProcessingStats()

    def process(
        self,
        file_path: Union[str, Path],
    ) -> ProcessingResult:
        """
        Process a single document.

        Args:
            file_path: Path to the document file

        Returns:
            ProcessingResult with extracted data
        """
        start_time = time.time()
        file_path = Path(file_path)

        # Validate file exists
        if not file_path.exists():
            return ProcessingResult(
                success=False,
                metadata=DocumentMetadata(
                    filename=file_path.name,
                    file_path=str(file_path),
                    file_size=0,
                    file_format=FileFormat.UNKNOWN,
                ),
                error_message=f"File not found: {file_path}",
            )

        # Get file info
        file_size = file_path.stat().st_size
        file_format = self._detect_format(file_path)

        # Create metadata
        metadata = DocumentMetadata(
            filename=file_path.name,
            file_path=str(file_path),
            file_size=file_size,
            file_format=file_format,
        )

        try:
            # Extract text from document
            text_content = self._extract_text(file_path, file_format)
            metadata.page_count = text_content.count("\f") + 1 if text_content else 0

            # Classify document type
            document_type = self.classifier.classify(text_content, file_path.name)
            metadata.document_type = document_type

            # Extract structured data
            extracted_data = self.extractor.extract(
                text_content=text_content,
                document_type=document_type,
                filename=file_path.name,
            )

            # Update stats
            self._stats.total_documents += 1
            self._stats.successful += 1
            self._stats.total_pages += metadata.page_count
            self._stats.total_fields_extracted += len(extracted_data.fields)
            if extracted_data.amount:
                self._stats.total_amount += extracted_data.amount

            return ProcessingResult(
                success=True,
                metadata=metadata,
                extracted_data=extracted_data,
                processing_time=time.time() - start_time,
                llm_calls=self.extractor.stats["llm_calls"],
            )

        except Exception as e:
            self._stats.total_documents += 1
            self._stats.failed += 1

            return ProcessingResult(
                success=False,
                metadata=metadata,
                error_message=str(e),
                processing_time=time.time() - start_time,
            )

    def process_batch(
        self,
        file_paths: List[Union[str, Path]],
    ) -> List[ProcessingResult]:
        """
        Process multiple documents.

        Args:
            file_paths: List of file paths

        Returns:
            List of ProcessingResult
        """
        results = []
        for file_path in file_paths:
            result = self.process(file_path)
            results.append(result)
        return results

    def process_directory(
        self,
        directory: Union[str, Path],
        recursive: bool = False,
    ) -> List[ProcessingResult]:
        """
        Process all documents in a directory.

        Args:
            directory: Directory path
            recursive: Whether to process subdirectories

        Returns:
            List of ProcessingResult
        """
        directory = Path(directory)
        pattern = "**/*" if recursive else "*"

        # Supported extensions
        extensions = {".pdf", ".docx", ".doc", ".txt", ".xlsx", ".xlsm",
                      ".png", ".jpg", ".jpeg", ".tiff", ".bmp"}

        files = []
        for pattern in [f"{pattern}{ext}" for ext in extensions]:
            files.extend(directory.glob(pattern))

        return self.process_batch(files)

    def _detect_format(self, file_path: Path) -> FileFormat:
        """Detect file format from extension."""
        ext = file_path.suffix.lower()
        mapping = {
            ".pdf": FileFormat.PDF,
            ".docx": FileFormat.DOCX,
            ".doc": FileFormat.DOCX,
            ".xlsx": FileFormat.XLSX,
            ".xls": FileFormat.XLSX,
            ".txt": FileFormat.TEXT,
            ".png": FileFormat.IMAGE,
            ".jpg": FileFormat.IMAGE,
            ".jpeg": FileFormat.IMAGE,
            ".tiff": FileFormat.IMAGE,
            ".bmp": FileFormat.IMAGE,
        }
        return mapping.get(ext, FileFormat.UNKNOWN)

    def _extract_text(
        self,
        file_path: Path,
        file_format: FileFormat,
    ) -> str:
        """Extract text from document based on format."""

        if file_format == FileFormat.TEXT:
            return file_path.read_text(encoding="utf-8")

        elif file_format == FileFormat.PDF:
            return self._extract_pdf_text(file_path)

        elif file_format == FileFormat.DOCX:
            return self._extract_docx_text(file_path)

        elif file_format == FileFormat.IMAGE:
            return self._extract_image_text(file_path)

        return ""

    def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF."""
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(file_path))
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except ImportError:
            # Fallback: try pdftotext command
            import subprocess
            try:
                result = subprocess.run(
                    ["pdftotext", str(file_path), "-"],
                    capture_output=True,
                    text=True,
                )
                return result.stdout
            except Exception:
                return ""
        except Exception:
            return ""

    def _extract_docx_text(self, file_path: Path) -> str:
        """Extract text from Word document."""
        try:
            from docx import Document
            doc = Document(str(file_path))
            text = "\n".join([p.text for p in doc.paragraphs])
            return text
        except ImportError:
            return ""
        except Exception:
            return ""

    def _extract_image_text(self, file_path: Path) -> str:
        """Extract text from image using OCR."""
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(file_path)
            text = pytesseract.image_to_string(img, lang="chi_sim+eng")
            return text
        except ImportError:
            return "[OCR not available - install pytesseract and tesseract]"
        except Exception:
            return ""

    @property
    def stats(self) -> ProcessingStats:
        """Get processing statistics."""
        return self._stats

    def reset_stats(self):
        """Reset statistics."""
        self._stats = ProcessingStats()
