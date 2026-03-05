"""
Document Classifier - Automatically identify document type
"""

from typing import List, Optional
import re

from .types import DocumentType, FileFormat


class DocumentClassifier:
    """
    Classify documents by type using keyword matching and LLM.
    """

    # Keywords for each document type
    TYPE_KEYWORDS = {
        DocumentType.INVOICE: [
            "发票", "invoice", "增值税", "税额", "价税合计",
            "发票代码", "发票号码", "购买方", "销售方",
        ],
        DocumentType.RECEIPT: [
            "收据", "receipt", "账单", "bill", "付款", "支付",
            "收款人", "金额", "缴费", "charge", "payment",
        ],
        DocumentType.CONTRACT: [
            "合同", "contract", "协议", "agreement", "甲方", "乙方",
            "签署", "signed", "条款", "clause", "有效期", "终止",
        ],
        DocumentType.STATEMENT: [
            "对账单", "statement", "账单", "account", "余额",
            "交易明细", "transaction", "期初", "期末",
        ],
        DocumentType.NOTICE: [
            "通知", "notice", "公告", "announcement", "Dear",
            "尊敬的", "敬请", "please be informed", "提醒",
        ],
        DocumentType.REPORT: [
            "报告", "report", "分析", "analysis", "总结",
            "summary", "结论", "conclusion", "数据", "data",
        ],
        DocumentType.FORM: [
            "表格", "form", "申请表", "application", "登记表",
            "register", "信息表", "统计表",
        ],
        DocumentType.LETTER: [
            "函", "letter", "致", "dear", "此致", "敬礼",
            "sincerely", " regards", "信件",
        ],
    }

    def __init__(self):
        self._llm_available = False

    def classify(
        self,
        text_content: str,
        filename: Optional[str] = None,
    ) -> DocumentType:
        """
        Classify document type based on content.

        Args:
            text_content: Extracted text from document
            filename: Optional filename for additional context

        Returns:
            DocumentType enum value
        """
        # Combine filename and content for classification
        search_text = ""
        if filename:
            search_text = filename.lower() + " "
        search_text += text_content[:2000].lower()  # First 2000 chars

        # Count keyword matches for each type
        scores = {}
        for doc_type, keywords in self.TYPE_KEYWORDS.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in search_text:
                    score += 1
            scores[doc_type] = score

        # Return highest scoring type
        if scores:
            best_type = max(scores.items(), key=lambda x: x[1])[0]
            # Only return if we have at least one match
            if scores[best_type] > 0:
                return best_type

        return DocumentType.OTHER

    def classify_batch(
        self,
        documents: List[tuple[str, Optional[str]]],
    ) -> List[DocumentType]:
        """
        Classify multiple documents.

        Args:
            documents: List of (text_content, filename) tuples

        Returns:
            List of DocumentType values
        """
        return [self.annotate(text, filename) for text, filename in documents]

    def get_confidence(
        self,
        text_content: str,
        document_type: DocumentType,
    ) -> float:
        """
        Get confidence score for a specific document type.

        Returns:
            Confidence score between 0.0 and 1.0
        """
        keywords = self.TYPE_KEYWORDS.get(document_type, [])
        if not keywords:
            return 0.0

        search_text = text_content[:2000].lower()
        matches = sum(1 for kw in keywords if kw.lower() in search_text)
        return matches / len(keywords)

    def set_llm_enabled(self, enabled: bool):
        """Enable/disable LLM-based classification."""
        self._llm_available = enabled
