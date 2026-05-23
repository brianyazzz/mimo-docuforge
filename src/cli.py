"""CLI interface for MiMo DocuForge."""
from __future__ import annotations
import click
import logging
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from .config import DocuForgeConfig
from .engine import DocuForgeEngine

console = Console()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


@click.group()
@click.option("--config", "-c", default="docuforge.yaml", help="Config file path")
@click.pass_context
def main(ctx, config):
    """📚 MiMo DocuForge — AI-Powered Documentation Generator"""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config


@main.command()
@click.argument("project_path", default=".")
@click.option("--output", "-o", default="./docs", help="Output directory")
@click.option("--types", "-t", multiple=True, help="Doc types to generate")
@click.pass_context
def forge(ctx, project_path, output, types):
    """Generate documentation for a project."""
    cfg = DocuForgeConfig.from_yaml(ctx.obj["config_path"])
    if not cfg.mimo.api_key:
        console.print("[red]Error: MIMO_API_KEY not set[/red]")
        sys.exit(1)
    cfg.output.output_dir = output
    if types:
        cfg.generator.doc_types = list(types)

    engine = DocuForgeEngine(cfg)
    with console.status("[bold blue]Scanning codebase..."):
        result = engine.forge(project_path)

    table = Table(title="DocuForge Results", box=box.ROUNDED)
    table.add_column("Metric", style="bold")
    table.add_column("Value")
    table.add_row("Files Scanned", str(result["files_scanned"]))
    table.add_row("Lines of Code", f"{result['total_loc']:,}")
    table.add_row("Languages", ", ".join(result["languages"].keys()))
    table.add_row("Docs Generated", str(result["docs_generated"]))
    table.add_row("Output", result["output_dir"])
    table.add_row("Tokens Used", f"{result['token_usage']['total']:,}")
    console.print(table)

    console.print("\n[bold green]Generated documents:[/bold green]")
    for d in result["doc_list"]:
        console.print(f"  📄 {d}")
    console.print(f"\n🌐 Site: {result['site']}")


@main.command()
@click.argument("project_path", default=".")
@click.pass_context
def scan(ctx, project_path):
    """Scan a project and show structure."""
    cfg = DocuForgeConfig.from_yaml(ctx.obj["config_path"])
    scanner = __import__("src.scanners.codebase_scanner", fromlist=["CodebaseScanner"]).CodebaseScanner(cfg.scanner)
    analysis = scanner.scan(project_path)

    table = Table(title=f"Project: {analysis.root.name}", box=box.ROUNDED)
    table.add_column("File", style="bold")
    table.add_column("Language")
    table.add_column("LOC", justify="right")
    table.add_column("Functions", justify="right")
    table.add_column("Classes", justify="right")
    for f in sorted(analysis.files, key=lambda x: -x.lines_of_code)[:30]:
        table.add_row(str(f.path), f.language.value, str(f.lines_of_code),
                      str(len(f.functions)), str(len(f.classes)))
    console.print(table)
    console.print(f"\nTotal: {len(analysis.files)} files, {analysis.total_loc:,} LOC")


@main.command()
def init():
    """Generate sample config."""
    sample = """# MiMo DocuForge Configuration
mimo:
  api_key: "${MIMO_API_KEY}"
  base_url: "https://api.mimo.xiaomi.com/v1"
  model: "mimo-v2.5-pro"
  max_tokens: 8192
  temperature: 0.2
  requests_per_minute: 60

scanner:
  max_file_size_kb: 500
  include_hidden: false

generator:
  doc_types:
    - api_reference
    - architecture
    - readme
    - module_doc
  include_examples: true
  include_diagrams: true
  max_context_files: 50

output:
  format: markdown
  output_dir: "./docs"
"""
    from pathlib import Path
    Path("docuforge.yaml").write_text(sample)
    console.print("[green]Config written to docuforge.yaml[/green]")


@main.command()
def version():
    """Show version."""
    console.print(Panel(
        "[bold]MiMo DocuForge v2.1.0[/bold]\n"
        "AI-Powered Technical Documentation Generator\n"
        "Powered by Xiaomi MiMo AI\n\n"
        "Supported: Python, JS/TS, Go, Rust, Java, C++",
        border_style="blue",
    ))
