"""
DocMind CLI - Command-line interface for document processing
"""

import click
from pathlib import Path
from typing import List, Optional

from .core import DocumentProcessor
from .exporters import DataExporter, ExportFormat
from .types import ProcessingStats


@click.group()
@click.version_option(version="0.1.0", prog_name="docmind")
def main():
    """DocMind: Smart Document Assistant

    Extract structured data from PDFs, Word docs, images and more.
    """
    pass


@main.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--format", "-f", "export_format", default="json",
              type=click.Choice(["json", "csv", "excel", "markdown"]),
              help="Export format")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def process(file: str, output: Optional[str], export_format: str, verbose: bool):
    """Process a single document."""
    processor = DocumentProcessor()
    result = processor.process(file)

    if result.success:
        click.echo(f"✅ Successfully processed: {result.metadata.filename}")
        click.echo(f"   Type: {result.metadata.document_type.value}")
        click.echo(f"   Pages: {result.metadata.page_count}")
        click.echo(f"   Time: {result.processing_time:.2f}s")

        if result.extracted_data:
            click.echo(f"\n📋 Extracted Data:")
            click.echo(f"   Summary: {result.extracted_data.summary[:100]}...")

            if result.extracted_data.amount:
                click.echo(f"   Amount: {result.extracted_data.amount} {result.extracted_data.currency}")
            if result.extracted_data.vendor_name:
                click.echo(f"   Vendor: {result.extracted_data.vendor_name}")

            if verbose and result.extracted_data.fields:
                click.echo(f"\n   Fields:")
                for field in result.extracted_data.fields:
                    click.echo(f"     - {field.name}: {field.value}")

        # Export
        if output:
            exporter = DataExporter()
            export_path = exporter.export(
                result,
                ExportFormat(export_format),
                output,
            )
            click.echo(f"\n💾 Exported to: {export_path}")
    else:
        click.echo(f"❌ Failed to process: {result.metadata.filename}")
        click.echo(f"   Error: {result.error_message}")


@main.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option("--recursive", "-r", is_flag=True, help="Process subdirectories")
@click.option("--output", "-o", default="export.json", help="Output file path")
@click.option("--format", "-f", "export_format", default="json",
              type=click.Choice(["json", "csv", "excel", "markdown"]),
              help="Export format")
@click.option("--stats", "-s", is_flag=True, help="Show statistics")
def batch(directory: str, recursive: bool, output: str, export_format: str, stats: bool):
    """Process all documents in a directory."""
    processor = DocumentProcessor()
    results = processor.process_directory(directory, recursive=recursive)

    # Summary
    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful

    click.echo(f"\n📊 Batch Processing Complete:")
    click.echo(f"   Total: {len(results)} files")
    click.echo(f"   Success: {successful}")
    click.echo(f"   Failed: {failed}")

    # Export
    exporter = DataExporter()
    export_path = exporter.export(results, ExportFormat(export_format), output)
    click.echo(f"\n💾 Exported to: {export_path}")

    if stats:
        ps = processor.stats
        click.echo(f"\n📈 Statistics:")
        click.echo(f"   Total pages: {ps.total_pages}")
        click.echo(f"   Fields extracted: {ps.total_fields_extracted}")
        click.echo(f"   Total amount: {ps.total_amount:.2f}")


@main.command()
@click.argument("files", nargs=-1, type=click.Path(exists=True))
@click.option("--output", "-o", default="compare.md", help="Output file")
def compare(files: List[str], output: str):
    """Compare multiple documents (e.g., invoices from same vendor)."""
    processor = DocumentProcessor()

    results = []
    for file in files:
        result = processor.process(file)
        if result.success:
            results.append(result)

    # Group by vendor
    vendors = {}
    for result in results:
        if result.extracted_data and result.extracted_data.vendor_name:
            vendor = result.extracted_data.vendor_name
            if vendor not in vendors:
                vendors[vendor] = []
            vendors[vendor].append(result)

    click.echo(f"\n📋 Document Comparison:")
    click.echo(f"   Files processed: {len(results)}")
    click.echo(f"   Unique vendors: {len(vendors)}")

    for vendor, vendor_results in vendors.items():
        click.echo(f"\n🏢 {vendor}:")
        total = sum(r.extracted_data.amount or 0 for r in vendor_results)
        click.echo(f"   Documents: {len(vendor_results)}")
        click.echo(f"   Total amount: {total:.2f}")


@main.command()
def stats():
    """Show processing statistics."""
    processor = DocumentProcessor()
    ps = processor.stats

    click.echo("📊 Processing Statistics:")
    click.echo(f"   Documents: {ps.total_documents}")
    click.echo(f"   Successful: {ps.successful}")
    click.echo(f"   Failed: {ps.failed}")
    click.echo(f"   Pages: {ps.total_pages}")
    click.echo(f"   Fields: {ps.total_fields_extracted}")


if __name__ == "__main__":
    main()
