import re

import click
from pypdf import PdfReader

from core.api_client import SemanticScholarClient
from core.vault_builder import VaultBuilder


DOI_PATTERN = re.compile(r"\b10\.\d{4,}/[^\s]+\b")


@click.group()
def cli():
    """LitRouter — Semantic Scholar CLI untuk membangun literature vault."""


@cli.command()
@click.argument("query")
def search(query):
    """Cari paper di Semantic Scholar dan bangun Output_Vault."""
    _do_search(query)


@cli.command()
@click.argument("pdf_path", type=click.Path(exists=True, dir_okay=False))
def route_pdf(pdf_path):
    """Ekstrak DOI/judul dari halaman pertama PDF, lalu cari dan bangun vault."""
    click.secho(f"\n📄  LitRouter — Memproses PDF: \"{pdf_path}\"", fg="cyan", bold=True)
    click.echo("─" * 50)

    click.secho("📖  Mengekstrak teks halaman pertama...", fg="yellow")
    reader = PdfReader(pdf_path)
    if len(reader.pages) == 0:
        click.secho("⚠️  PDF tidak memiliki halaman.", fg="red")
        return

    page_text = reader.pages[0].extract_text() or ""
    if not page_text.strip():
        click.secho("⚠️  Tidak ada teks di halaman pertama.", fg="red")
        return

    doi_match = DOI_PATTERN.search(page_text)
    if doi_match:
        query = doi_match.group(0).rstrip(".")
        click.secho(f"🔗  DOI ditemukan: {query}", fg="green")
    else:
        lines = [l.strip() for l in page_text.splitlines() if l.strip()]
        query = lines[0] if lines else ""
        if not query:
            click.secho("⚠️  Gagal mengekstrak judul dari halaman pertama.", fg="red")
            return
        click.secho(f"📝  Judul diekstrak: \"{query[:80]}{'...' if len(query) > 80 else ''}\"", fg="green")

    _do_search(query)


def _do_search(query: str):
    click.secho("📡  Mengirim request ke Semantic Scholar API...", fg="yellow")
    client = SemanticScholarClient()
    papers = client.snowball(query)

    if not papers:
        click.secho("⚠️  Tidak ada paper ditemukan.", fg="red")
        return

    click.secho(f"✅  Memproses {len(papers)} paper hasil snowballing...", fg="green")

    builder = VaultBuilder()
    builder.build(papers)

    click.echo("─" * 50)
    click.secho(f"📂  {len(papers)} file Markdown telah disimpan ke Output_Vault/", fg="green", bold=True)
    click.secho("🎉  Selesai!\n", fg="magenta")


if __name__ == "__main__":
    cli()
