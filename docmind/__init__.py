"""
DocMind: Smart Document Assistant

Extract structured data from any document using LLM.
Supports: PDF, Word, Excel, Images (OCR), Text files
"""

from .core import DocumentProcessor
from .extractors import InformationExtractor
from .classifiers import DocumentClassifier
from .exporters import DataExporter

__version__ = "0.1.0"
__all__ = [
    "DocumentProcessor",
    "InformationExtractor",
    "DocumentClassifier",
    "DataExporter",
]
