"""
DocMind Core Types and Data Models
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum
import uuid


class DocumentType(str, Enum):
    """Type of document."""
    INVOICE = "invoice"           # 发票
    RECEIPT = "receipt"           # 收据/账单
    CONTRACT = "contract"         # 合同
    STATEMENT = "statement"       # 对账单
    NOTICE = "notice"             # 通知
    REPORT = "report"             # 报告
    FORM = "form"                 # 表格
    LETTER = "letter"             # 信件
    OTHER = "other"               # 其他


class FileFormat(str, Enum):
    """File format."""
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    IMAGE = "image"
    TEXT = "text"
    UNKNOWN = "unknown"


class ExtractedField(BaseModel):
    """A single extracted field from a document."""
    name: str
    value: Any
    confidence: float = 1.0
    source_location: Optional[str] = None  # Page/position in document


class DocumentMetadata(BaseModel):
    """Document metadata."""
    file_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    file_path: str
    file_size: int
    file_format: FileFormat
    document_type: DocumentType = DocumentType.OTHER
    page_count: int = 0
    created_at: datetime = Field(default_factory=datetime.now)
    processed_at: Optional[datetime] = None


class ExtractedData(BaseModel):
    """Structured data extracted from a document."""
    document_type: DocumentType
    fields: List[ExtractedField] = Field(default_factory=list)
    summary: str = ""
    entities: Dict[str, List[str]] = Field(default_factory=dict)

    # Common fields for different document types
    amount: Optional[float] = None
    currency: str = "CNY"
    date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    invoice_number: Optional[str] = None
    vendor_name: Optional[str] = None
    customer_name: Optional[str] = None

    # Convert to dict for export
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "document_type": self.document_type.value,
            "summary": self.summary,
        }

        # Add common fields if present
        if self.amount:
            result["amount"] = self.amount
        if self.currency:
            result["currency"] = self.currency
        if self.date:
            result["date"] = self.date.isoformat()
        if self.due_date:
            result["due_date"] = self.due_date.isoformat()
        if self.invoice_number:
            result["invoice_number"] = self.invoice_number
        if self.vendor_name:
            result["vendor_name"] = self.vendor_name
        if self.customer_name:
            result["customer_name"] = self.customer_name

        # Add all fields
        for field in self.fields:
            result[field.name] = field.value

        return result


class ProcessingResult(BaseModel):
    """Result of document processing."""
    success: bool
    metadata: DocumentMetadata
    extracted_data: Optional[ExtractedData] = None
    error_message: Optional[str] = None
    processing_time: float = 0.0
    llm_calls: int = 0
    tokens_used: int = 0


class ExportFormat(str, Enum):
    """Export format."""
    JSON = "json"
    CSV = "csv"
    EXCEL = "excel"
    MARKDOWN = "markdown"


class ProcessingStats(BaseModel):
    """Statistics for a processing session."""
    total_documents: int = 0
    successful: int = 0
    failed: int = 0
    total_pages: int = 0
    total_fields_extracted: int = 0
    total_amount: float = 0.0
    processing_time: float = 0.0
    document_types: Dict[str, int] = Field(default_factory=dict)
