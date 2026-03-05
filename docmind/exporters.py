"""
Data Exporters - Export extracted data to various formats
"""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional, Union

from .types import ProcessingResult, ExtractedData, ExportFormat


class DataExporter:
    """
    Export extracted data to various formats.
    """

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = Path(output_dir) if output_dir else Path.cwd()
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export(
        self,
        results: Union[ProcessingResult, List[ProcessingResult]],
        format: ExportFormat = ExportFormat.JSON,
        output_file: Optional[str] = None,
    ) -> str:
        """
        Export processing results to file.

        Args:
            results: Single or list of ProcessingResult
            format: Export format
            output_file: Output file path (optional)

        Returns:
            Path to exported file
        """
        if isinstance(results, ProcessingResult):
            results = [results]

        # Generate default filename
        if not output_file:
            output_file = f"docmind_export.{format.value}"

        output_path = self.output_dir / output_file

        if format == ExportFormat.JSON:
            return self._export_json(results, output_path)
        elif format == ExportFormat.CSV:
            return self._export_csv(results, output_path)
        elif format == ExportFormat.EXCEL:
            return self._export_excel(results, output_path)
        elif format == ExportFormat.MARKDOWN:
            return self._export_markdown(results, output_path)

        raise ValueError(f"Unknown format: {format}")

    def _export_json(
        self,
        results: List[ProcessingResult],
        output_path: Path,
    ) -> str:
        """Export to JSON."""
        data = []
        for result in results:
            if result.success and result.extracted_data:
                data.append({
                    "filename": result.metadata.filename,
                    "document_type": result.metadata.document_type.value,
                    "extracted_data": result.extracted_data.to_dict(),
                    "processing_time": result.processing_time,
                })

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return str(output_path)

    def _export_csv(
        self,
        results: List[ProcessingResult],
        output_path: Path,
    ) -> str:
        """Export to CSV."""
        # Collect all fields
        all_fields = set()
        for result in results:
            if result.success and result.extracted_data:
                all_fields.update(result.extracted_data.to_dict().keys())

        # Standard fields first
        standard_fields = [
            "filename", "document_type", "summary", "amount",
            "currency", "date", "vendor_name", "invoice_number"
        ]
        additional_fields = sorted(all_fields - set(standard_fields))
        fieldnames = standard_fields + additional_fields

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for result in results:
                if result.success and result.extracted_data:
                    row = result.extracted_data.to_dict()
                    row["filename"] = result.metadata.filename
                    row["document_type"] = result.metadata.document_type.value

                    # Fill missing fields
                    for field in fieldnames:
                        if field not in row:
                            row[field] = ""

                    writer.writerow(row)

        return str(output_path)

    def _export_excel(
        self,
        results: List[ProcessingResult],
        output_path: Path,
    ) -> str:
        """Export to Excel."""
        try:
            from openpyxl import Workbook
        except ImportError:
            raise ImportError("Please install openpyxl: pip install openpyxl")

        wb = Workbook()
        ws = wb.active
        ws.title = "文档提取结果"

        # Headers
        headers = [
            "文件名", "文档类型", "摘要", "金额", "币种",
            "日期", "单位名称", "发票号码", "备注"
        ]
        ws.append(headers)

        # Data
        for result in results:
            if result.success and result.extracted_data:
                data = result.extracted_data.to_dict()
                ws.append([
                    result.metadata.filename,
                    result.metadata.document_type.value,
                    data.get("summary", ""),
                    data.get("amount", ""),
                    data.get("currency", ""),
                    data.get("date", ""),
                    data.get("vendor_name", ""),
                    data.get("invoice_number", ""),
                    data.get("备注", ""),
                ])

        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except Exception:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column].width = adjusted_width

        # Change extension to xlsx
        output_path = output_path.with_suffix(".xlsx")
        wb.save(output_path)

        return str(output_path)

    def _export_markdown(
        self,
        results: List[ProcessingResult],
        output_path: Path,
    ) -> str:
        """Export to Markdown."""
        lines = ["# 文档提取结果\n"]

        for i, result in enumerate(results, 1):
            lines.append(f"## {i}. {result.metadata.filename}\n")

            if result.success and result.extracted_data:
                data = result.extracted_data.to_dict()

                lines.append(f"**文档类型**: {result.metadata.document_type.value}\n")
                lines.append(f"**摘要**: {data.get('summary', 'N/A')}\n")

                if data.get("amount"):
                    lines.append(f"**金额**: {data['amount']} {data.get('currency', '')}\n")
                if data.get("date"):
                    lines.append(f"**日期**: {data['date']}\n")
                if data.get("vendor_name"):
                    lines.append(f"**单位名称**: {data['vendor_name']}\n")

                # Other fields
                lines.append("\n**提取的字段**:\n")
                lines.append("| 字段 | 值 |")
                lines.append("|------|-----|")

                for field in result.extracted_data.fields:
                    lines.append(f"| {field.name} | {field.value} |")

                lines.append("")
            else:
                lines.append(f"**处理失败**: {result.error_message}\n")

            lines.append("---\n")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return str(output_path)
