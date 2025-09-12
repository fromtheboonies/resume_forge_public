import json
import re
import os
from datetime import datetime
from pathlib import Path
from typing import Tuple
import html as htmllib

from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH


def apply_font_settings(new_para, original_font):
    for run in new_para.runs:
        run.font.name = getattr(original_font, "name", None)
        run.font.size = getattr(original_font, "size", None)


def sanitize_filename(name: str) -> str:
    sanitized = re.sub(r"[^\w\s-]", "_", name or "")
    sanitized = re.sub(r"[\s-]+", "_", sanitized).strip("_")
    return sanitized or "Untitled"


def generate_from_json_text(
    template_path: Path,
    json_text: str,
    output_dir: Path,
    archive_dir: Path,
) -> Tuple[str, Path]:
    data = json.loads(json_text)

    # Prepare output + archive names
    company = data.get("company", "Company")
    position = data.get("position", "Position")
    now = datetime.now()
    month_year = now.strftime("%m%Y")
    timestamp = now.strftime("%Y%m%d_%H%M")
    safe_company = sanitize_filename(company)
    safe_position = sanitize_filename(position)

    prefix = os.getenv("CANDIDATE_PREFIX", "Your_Name")
    filename = re.sub(
        r"_{2,}",
        "_",
        f"{prefix}_{safe_position}_{safe_company}_{month_year}.docx",
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    archive_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename
    archive_name = f"{safe_position}_{safe_company}_{month_year}_{timestamp}.json"
    archive_path = archive_dir / archive_name
    archive_path.write_text(json_text, encoding="utf-8")

    # Clone dict and remove non-placeholder keys
    work = dict(data)
    work.pop("company", None)
    work.pop("position", None)

    # Load template
    doc = Document(str(template_path))

    # Replace placeholders
    i = 0
    while i < len(doc.paragraphs):
        paragraph = doc.paragraphs[i]
        placeholder_found = None

        for key in work.keys():
            placeholder = f"[{key}]"
            if placeholder in paragraph.text:
                placeholder_found = key
                break

        if placeholder_found:
            original_style = paragraph.style
            original_font = paragraph.runs[0].font if paragraph.runs else None

            # Remove the placeholder paragraph entirely
            p_element = paragraph._element
            p_element.getparent().remove(p_element)

            lines = str(work[placeholder_found]).split("\n")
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
                    apply_font_settings(new_para, original_font)

            i += len(lines)
        else:
            i += 1

    # Remove any leftover placeholders
    for paragraph in list(doc.paragraphs):
        txt = paragraph.text.strip()
        if txt.startswith("[") and txt.endswith("]"):
            p_element = paragraph._element
            p_element.getparent().remove(p_element)

    doc.save(str(output_path))

    return filename, output_path


def _lines_to_html(lines, *, small: bool = False, center: bool = False) -> str:
    parts = []
    in_list = False
    cls = []
    if small:
        cls.append("small")
    if center:
        cls.append("center")
    wrap_class = f" class=\"{' '.join(cls)}\"" if cls else ""
    parts.append(f"<div{wrap_class}>")
    for raw in lines:
        text = str(raw or "")
        if text.strip().startswith("- "):
            if not in_list:
                parts.append("<ul>")
                in_list = True
            safe = htmllib.escape(text.strip()[2:])
            parts.append(f"<li>{safe}</li>")
        else:
            if in_list:
                parts.append("</ul>")
                in_list = False
            safe = htmllib.escape(text)
            if safe.strip():
                parts.append(f"<p>{safe}</p>")
    if in_list:
        parts.append("</ul>")
    parts.append("</div>")
    return "".join(parts)


def _label_for(key: str) -> str:
    friendly = {
        "TITLE_HEADER": "",
        "SUMMARY": "Summary",
        "TECHNICAL_SKILLS": "Technical Skills",
        "EXPERIENCE": "Experience",
        "PROJECTS": "Projects",
        "EDUCATION": "Education",
        "TECH_PROFICIENCY_APPENDIX": "Tech Proficiency Appendix",
    }
    if key in friendly:
        return friendly[key]
    # Fallback: Title Case replacing underscores
    return key.replace("_", " ").title()


def preview_html_from_json(json_text: str) -> str:
    data = json.loads(json_text)
    work = dict(data)
    work.pop("company", None)
    work.pop("position", None)
    work.pop("REQUIREMENTS_RAW", None)
    work.pop("RESPONSIBILITIES_RAW", None)
    work.pop("COMPENSATION", None)
    work.pop("WORK_SETUP", None)
    work.pop("KEYWORDS", None)

    html_parts = [
        "<style>\n",
        ".preview { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; line-height: 1.35; }\n",
        ".preview .small { font-size: 0.9em; }\n",
        ".preview .center { text-align: center; }\n",
        ".preview ul { margin: 0.25rem 1.25rem; }\n",
        ".preview p { margin: 0.25rem 0 1em 0; }\n",
        ".preview .section { margin-top: 1rem; padding-top: 0.5rem; border-top: 1px solid #e6e6e6; }\n",
        ".preview .section h3 { margin: 0 0 0.5rem 0; font-size: 1.05rem; letter-spacing: 0.2px; }\n",
        "</style>\n",
        "<div class=\"preview\">\n",
    ]

    # Preserve JSON key order for rendering
    for key, value in work.items():
        # Support arrays rendering as bullets; strings as paragraphs
        if isinstance(value, list) and all(isinstance(x, str) for x in value):
            lines = [f"- {x}" if not x.startswith("- ") else x for x in value]
        else:
            lines = str(value or "").split("\n")

        if key == "TITLE_HEADER":
            # Render title prominently without section label
            html_parts.append(_lines_to_html(lines, center=True))
            continue

        label = _label_for(key)
        html_parts.append('<div class="section">')
        if label:
            html_parts.append(f"<h3>{htmllib.escape(label)}</h3>")
        if key == "TECH_PROFICIENCY_APPENDIX":
            html_parts.append(_lines_to_html(lines, small=True))
        else:
            html_parts.append(_lines_to_html(lines))
        html_parts.append("</div>")

    html_parts.append("</div>")
    return "".join(html_parts)
