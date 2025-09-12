from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

from .validators import validate_textpack, ValidationError

# Reuse the existing DOCX generation logic
from app.resume import sanitize_filename, apply_font_settings  # type: ignore
from docx import Document  # type: ignore
from docx.shared import Pt  # type: ignore
from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore


def _ensure_one_source(textpack_path: Optional[os.PathLike | str], textpack_dict: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if bool(textpack_path) == bool(textpack_dict):
        raise ValueError("Exactly one of textpack_path or textpack_dict is required")
    if textpack_path:
        p = Path(textpack_path)
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Top-level JSON must be an object")
        return data
    # textpack_dict is present
    return dict(textpack_dict or {})


def _to_lines(value: Any) -> Tuple[bool, list[str]]:
    """Return (is_list, lines). For list[str], return as-is; for str, split lines.
    Convert list[str] into "- " prefixed lines to preserve legacy behavior for DOCX styling.
    """
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        # Keep the '- ' prefix in DOCX output by prefixing explicitly
        return True, [f"- {x}" if not x.startswith("- ") else x for x in value]
    # fallback to string
    text = str(value or "")
    return False, text.split("\n")


def _build_filename(data: Mapping[str, Any], candidate_prefix: Optional[str]) -> str:
    company = data.get("company", "Company")
    position = data.get("position", "Position")
    month_year = datetime.now().strftime("%m%Y")
    safe_company = sanitize_filename(str(company))
    safe_position = sanitize_filename(str(position))
    prefix = candidate_prefix or os.getenv("CANDIDATE_PREFIX", "Your_Name")
    base = f"{prefix}_{safe_position}_{safe_company}_{month_year}.docx"
    return re.sub(r"_{2,}", "_", base)


def _archive_json(original: Dict[str, Any], archive_dir: Optional[os.PathLike | str]) -> None:
    if not archive_dir:
        return
    adir = Path(archive_dir)
    adir.mkdir(parents=True, exist_ok=True)
    company = sanitize_filename(str(original.get("company", "Company")))
    position = sanitize_filename(str(original.get("position", "Position")))
    iso_ts = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    safe_iso = iso_ts.replace(":", "-")
    name = f"{position}_{company}_{safe_iso}.json"
    (adir / name).write_text(json.dumps(original, ensure_ascii=False, indent=2), encoding="utf-8")


def render_from_textpack(
    textpack_path: Optional[os.PathLike | str] = None,
    textpack_dict: Optional[Mapping[str, Any]] = None,
    template_path: os.PathLike | str = None,
    output_dir: os.PathLike | str = None,
    *,
    candidate_prefix: Optional[str] = None,
    archive_dir: Optional[os.PathLike | str] = None,
    validate_schema: bool = True,
) -> str:
    """
    Render a DOCX from a text pack. Returns absolute path to the generated file.
    - Exactly one of textpack_path or textpack_dict is required.
    - Validates via validators if requested. If 'core/textpack_schema.json' exists, it's informational only.
    - Ensures output_dir exists.
    - Archives original JSON with ISO timestamp if archive_dir is provided.

    Supports bullets provided as arrays of strings OR legacy "- " lines. Keeps "- " in output.
    Special handling:
    - TITLE_HEADER centered
    - TECH_PROFICIENCY_APPENDIX smaller text/spacing
    """
    if template_path is None or output_dir is None:
        raise ValueError("template_path and output_dir are required")

    data = _ensure_one_source(textpack_path, textpack_dict)

    if validate_schema:
        # Minimal permissive checks
        validate_textpack(data)

    # Optionally archive the original input
    _archive_json(data, archive_dir)

    # Build output path
    outdir = Path(output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    filename = _build_filename(data, candidate_prefix)
    output_path = (outdir / filename).resolve()

    # Clone dict and remove non-placeholder keys for rendering
    work: Dict[str, Any] = dict(data)
    work.pop("company", None)
    work.pop("position", None)

    # Load template and render using the same approach as app.resume
    doc = Document(str(template_path))

    i = 0
    while i < len(doc.paragraphs):
        paragraph = doc.paragraphs[i]
        placeholder_found: Optional[str] = None
        for key in work.keys():
            placeholder = f"[{key}]"
            if placeholder in paragraph.text:
                placeholder_found = key
                break

        if placeholder_found:
            original_style = paragraph.style
            original_font = paragraph.runs[0].font if paragraph.runs else None

            # Remove the placeholder paragraph
            p_element = paragraph._element
            p_element.getparent().remove(p_element)

            is_list, lines = _to_lines(work[placeholder_found])

            # Insert new paragraphs preserving style and rules
            for line in reversed(lines):
                if i < len(doc.paragraphs):
                    new_para = doc.paragraphs[i].insert_paragraph_before(line)
                else:
                    new_para = doc.add_paragraph(line)

                new_para.style = original_style

                if placeholder_found == "TITLE_HEADER":
                    new_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

                if placeholder_found == "TECH_PROFICIENCY_APPENDIX":
                    if line.strip().startswith("- "):
                        new_para.paragraph_format.left_indent = Pt(14)
                        new_para.paragraph_format.first_line_indent = Pt(-7)
                        new_para.paragraph_format.space_before = Pt(0)
                        new_para.paragraph_format.space_after = Pt(0)
                    else:
                        new_para.paragraph_format.space_before = Pt(3)
                        new_para.paragraph_format.space_after = Pt(3)
                    for run in new_para.runs:
                        run.font.size = Pt(9)
                elif placeholder_found == "TECHNICAL_SKILLS":
                    new_para.paragraph_format.left_indent = Pt(7)
                    new_para.paragraph_format.first_line_indent = Pt(-7)
                    new_para.paragraph_format.space_before = Pt(0)
                    new_para.paragraph_format.space_after = Pt(0)
                    new_para.paragraph_format.line_spacing = 1.0
                elif line.strip().startswith("- "):
                    new_para.paragraph_format.left_indent = Pt(14)
                    new_para.paragraph_format.first_line_indent = Pt(-7)
                    new_para.paragraph_format.space_before = Pt(0)
                    new_para.paragraph_format.space_after = Pt(0)
                    new_para.paragraph_format.line_spacing = 1.0

                if original_font and placeholder_found != "TECH_PROFICIENCY_APPENDIX":
                    # Preserve original font settings when not overriding sizes
                    apply_font_settings(new_para, original_font)

            i += len(lines)
        else:
            i += 1

    # Remove any leftover placeholders like [SECTION]
    for paragraph in list(doc.paragraphs):
        txt = paragraph.text.strip()
        if txt.startswith("[") and txt.endswith("]"):
            p_element = paragraph._element
            p_element.getparent().remove(p_element)

    doc.save(str(output_path))
    return str(output_path)

