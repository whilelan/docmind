"""
Information Extractor - Extract structured data from documents using LLM
"""

import json
import re
from typing import List, Dict, Any, Optional
import httpx

from .types import (
    ExtractedData,
    ExtractedField,
    DocumentType,
)


class InformationExtractor:
    """
    Extract structured information from documents using LLM.
    """

    # Extraction templates for different document types
    EXTRACTION_TEMPLATES = {
        DocumentType.INVOICE: {
            "fields": [
                "发票号码", "发票代码", "开票日期", "购买方名称", "购买方纳税人识别号",
                "销售方名称", "销售方纳税人识别号", "金额", "税额", "价税合计",
                "备注", "收款人", "复核人",
            ],
            "description": "增值税发票信息",
        },
        DocumentType.RECEIPT: {
            "fields": [
                "收据编号", "日期", "付款人", "收款人", "金额", "币种",
                "支付方式", "支付时间", "备注", "项目名称",
            ],
            "description": "收据/账单信息",
        },
        DocumentType.CONTRACT: {
            "fields": [
                "合同编号", "合同名称", "甲方", "乙方", "签订日期",
                "合同金额", "履行期限", "付款方式", "违约责任", "争议解决",
            ],
            "description": "合同关键条款",
        },
        DocumentType.STATEMENT: {
            "fields": [
                "账单期间", "期初余额", "本期收入", "本期支出", "期末余额",
                "交易笔数", "对账日期", "对账人",
            ],
            "description": "对账单信息",
        },
        DocumentType.NOTICE: {
            "fields": [
                "通知标题", "发布日期", "发布部门", "截止日期", "联系人",
                "联系电话", "主要内容",
            ],
            "description": "通知关键信息",
        },
        DocumentType.REPORT: {
            "fields": [
                "报告标题", "报告日期", "编制部门", "报告期间",
                "关键数据", "主要结论", "建议事项",
            ],
            "description": "报告摘要信息",
        },
        DocumentType.FORM: {
            "fields": [
                "表格名称", "填写日期", "申请人", "申请事项",
                "审批人", "审批结果", "备注",
            ],
            "description": "表格关键信息",
        },
        DocumentType.LETTER: {
            "fields": [
                "信件标题", "发信人", "收信人", "发信日期",
                "主要事项", "要求回复日期",
            ],
            "description": "信件关键信息",
        },
        DocumentType.OTHER: {
            "fields": [
                "文档标题", "日期", "涉及金额", "相关人员",
                "主要事项", "关键日期",
            ],
            "description": "通用文档信息",
        },
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: str = "claude-sonnet-4-6",
    ):
        self.api_key = api_key
        self.api_base = api_base or "https://coding.dashscope.aliyuncs.com/apps/anthropic"
        self.model = model
        self._llm_calls = 0
        self._tokens_used = 0

    def extract(
        self,
        text_content: str,
        document_type: DocumentType,
        filename: Optional[str] = None,
    ) -> ExtractedData:
        """
        Extract structured data from document text.

        Args:
            text_content: Text extracted from document
            document_type: Type of document
            filename: Optional filename for context

        Returns:
            ExtractedData with structured fields
        """
        template = self.EXTRACTION_TEMPLATES.get(
            document_type,
            self.EXTRACTION_TEMPLATES[DocumentType.OTHER],
        )

        # Build extraction prompt
        prompt = self._build_extraction_prompt(
            text=text_content,
            document_type=document_type,
            fields=template["fields"],
            description=template["description"],
            filename=filename,
        )

        # Try LLM extraction first
        try:
            extracted = self._extract_with_llm(prompt)
            if extracted:
                return extracted
        except Exception:
            pass

        # Fallback to rule-based extraction
        return self._extract_with_rules(text_content, document_type)

    def _build_extraction_prompt(
        self,
        text: str,
        document_type: DocumentType,
        fields: List[str],
        description: str,
        filename: Optional[str],
    ) -> str:
        """Build the LLM prompt for extraction."""

        return f"""你是一个专业的文档信息提取助手。请从以下文档内容中提取关键信息。

文档类型：{description}
需要提取的字段：{', '.join(fields)}
文件名：{filename or '未知'}

文档内容：
---
{text[:8000]}
---

请以 JSON 格式返回提取结果，格式如下：
{{
    "fields": {{
        "字段名 1": "值 1",
        "字段名 2": "值 2",
        ...
    }},
    "summary": "文档内容摘要（50 字以内）",
    "amount": 金额数字（如果有），
    "date": "日期（YYYY-MM-DD 格式，如果有）",
    "vendor_name": "对方单位名称（如果有）",
}}

如果某个字段无法找到，请在 fields 中省略该字段。
只返回 JSON，不要有其他内容。"""

    def _extract_with_llm(self, prompt: str) -> Optional[ExtractedData]:
        """Extract using LLM."""
        import os

        api_key = self.api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return None

        client = httpx.Client(
            base_url=self.api_base,
            headers={
                "x-api-key": api_key,
                "content-type": "application/json",
            },
            timeout=60.0,
        )

        try:
            response = client.post(
                "/v1/messages",
                json={
                    "model": self.model,
                    "max_tokens": 1024,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                },
            )
            response.raise_for_status()

            self._llm_calls += 1
            data = response.json()
            content = data.get("content", [{}])[0].get("text", "")

            # Parse JSON from response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group())
                return self._parse_llm_result(result)

        except Exception:
            pass

        return None

    def _parse_llm_result(self, result: Dict[str, Any]) -> ExtractedData:
        """Parse LLM extraction result."""
        fields = result.get("fields", {})
        extracted_fields = [
            ExtractedField(name=k, value=v, confidence=0.9)
            for k, v in fields.items()
        ]

        data = ExtractedData(
            document_type=DocumentType.OTHER,  # Will be set by caller
            fields=extracted_fields,
            summary=result.get("summary", ""),
            amount=result.get("amount"),
            vendor_name=result.get("vendor_name"),
        )

        # Parse date if present
        if "date" in result:
            try:
                data.date = datetime.fromisoformat(result["date"])
            except Exception:
                pass

        return data

    def _extract_with_rules(
        self,
        text: str,
        document_type: DocumentType,
    ) -> ExtractedData:
        """Fallback rule-based extraction."""
        extracted_fields = []

        # Extract amounts (pattern: ¥XXX, XXX 元，CNY XXX, etc.)
        amount_patterns = [
            r'[¥￥]?\s*([\d,]+\.?\d*)\s*元',
            r'[¥￥]\s*([\d,]+\.?\d*)',
            r'CNY\s*([\d,]+\.?\d*)',
            r'合计 [：:]\s*[¥￥]?\s*([\d,]+\.?\d*)',
            r'总额 [：:]\s*[¥￥]?\s*([\d,]+\.?\d*)',
        ]

        for pattern in amount_patterns:
            match = re.search(pattern, text)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    amount = float(amount_str)
                    extracted_fields.append(
                        ExtractedField(name="金额", value=amount, confidence=0.7)
                    )
                    break
                except ValueError:
                    pass

        # Extract dates
        date_patterns = [
            r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2}) 日？',
            r'(\d{4})-(\d{2})-(\d{2})',
            r'(\d{2})/(\d{2})/(\d{4})',
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                extracted_fields.append(
                    ExtractedField(name="日期", value=match.group(0), confidence=0.7)
                )
                break

        # Extract company names (look for patterns like "公司", "有限公司")
        company_pattern = r'([^\s,，]+ (?:公司 | 有限公司 | 集团 | 企业))'
        companies = re.findall(company_pattern, text)
        if companies:
            extracted_fields.append(
                ExtractedField(name="涉及单位", value=companies[:3], confidence=0.6)
            )

        # Generate simple summary
        summary = text[:200].strip() if text else ""

        return ExtractedData(
            document_type=document_type,
            fields=extracted_fields,
            summary=summary,
        )

    @property
    def stats(self) -> Dict[str, int]:
        """Get extraction statistics."""
        return {
            "llm_calls": self._llm_calls,
            "tokens_used": self._tokens_used,
        }
