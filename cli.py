from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

import typer

from core.runner import render_from_textpack


app = typer.Typer(name="rforge", help="Resume Forge CLI")


@app.command("render")
def render(
    pack: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True, help="Text pack JSON path"),
    template: Path = typer.Option(..., "-t", "--template", exists=True, dir_okay=False, help="DOCX template path"),
    output_dir: Path = typer.Option(..., "-o", "--output-dir", file_okay=False, help="Output directory for DOCX"),
    prefix: Optional[str] = typer.Option(None, "--prefix", help="Candidate prefix; defaults to env CANDIDATE_PREFIX"),
    archive: Optional[Path] = typer.Option(None, "--archive", help="Archive directory; defaults to env TEXTPACK_ARCHIVE_DIR"),
    validate: bool = typer.Option(True, "--validate/--no-validate", help="Validate text pack schema"),
):
    try:
        resolved_prefix = prefix or os.getenv("CANDIDATE_PREFIX")
        resolved_archive = str(archive) if archive is not None else os.getenv("TEXTPACK_ARCHIVE_DIR")
        out_path = render_from_textpack(
            textpack_path=str(pack),
            template_path=str(template),
            output_dir=str(output_dir),
            candidate_prefix=resolved_prefix,
            archive_dir=resolved_archive,
            validate_schema=validate,
        )
        typer.echo(Path(out_path).resolve().as_posix())
        raise SystemExit(0)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise SystemExit(1)


if __name__ == "__main__":
    app()

