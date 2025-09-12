# Resume Automation (Public Template)

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI--009688?logo=fastapi&logoColor=white)
![Dockerized](https://img.shields.io/badge/Docker-Compose-0db7ed?logo=docker&logoColor=white)
![Maintenance](https://img.shields.io/badge/maintenance-no--maintenance--intended-red)

Generate a DOCX resume from a pasted JSON  text pack using a minimal web UI.

- UI: textarea for JSON + template selector
- API: archives JSON, generates DOCX with python-docx
- Dockerized: access from any device on your LAN

![Resume Forge demo – paste sample, preview, generate](assets/demo.gif)
<sub>Demo: Sample → Preview → Generate (.docx)</sub>

## Quick Start (Docker)

`
docker compose up --build
`

Open http://localhost:8000

- Click Sample to load example JSON, Preview to view, then Generate to download.
- Default template is included: `templates/Sample_Resume_Template.docx`.

## Local Run (no Docker)

`
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
`

## CLI

Install requirements and run the CLI to render from a JSON text pack:

`
pip install -r requirements.txt
python -m cli render samples/sample_text_pack.json -t templates/Sample_Resume_Template.docx -o output --prefix "Your_Name" --archive text_pack_archive
`

Or, after installing via a package build, use the `rforge` entry point:

`
rforge render PACK.json -t templates/Sample_Resume_Template.docx -o output/ --prefix "Your_Name" --archive text_pack_archive --no-validate
`

Flags:
- `-t/--template` PATH (required)
- `-o/--output-dir` PATH (required)
- `--prefix` TEXT (optional; defaults to env `CANDIDATE_PREFIX`)
- `--archive` PATH (optional; defaults to env `TEXTPACK_ARCHIVE_DIR`)
- `--no-validate` (optional; disables permissive schema checks)

## Configuration

- CANDIDATE_PREFIX: filename prefix for generated DOCX (default: Your_Name).
- AUTH_TOKEN: optional token to protect LAN endpoints. If set, UI asks for it.
- TEMPLATES_DIR, OUTPUT_DIR, ARCHIVE_DIR: override via env if desired (compose defaults work).

## Template Placeholders

Create a .docx with paragraphs containing placeholders (one per paragraph):

- [TITLE_HEADER] (rendered centered)
- [SUMMARY]
- [TECHNICAL_SKILLS]
- [EXPERIENCE]
- [PROJECTS]
- [EDUCATION]
- [TECH_PROFICIENCY_APPENDIX] (smaller font)

Lines beginning with -  render as bullets.

Template tips:
- Add your own placeholders freely: any `[KEY]` present in the template but missing from the supplied JSON will be removed automatically during generation. This keeps the final document clean without empty markers.
- Arrays vs strings: array values render as bullet lists; strings render as paragraphs. Legacy lines starting with `- ` are also supported and preserved.
- Formatting comes from the template: inserted text inherits the paragraph style and font settings from the placeholder paragraph. Control fonts, sizes, spacing, and alignment in the DOCX template itself (e.g., TITLE_HEADER is centered; TECH_PROFICIENCY_APPENDIX uses smaller text/tighter spacing).

## Folders

- templates/ - includes a sanitized sample .docx
- samples/ - contains sample_text_pack.json
- output/ - generated DOCX files (created on first run)
- text_pack_archive/ - saved JSON archives (created on first run)

## Maintenance & Support

- Status: This public template is provided as-is and not actively maintained.
- Issues/PRs: Consider disabling Issues and PRs on GitHub to set expectations.
- Security: See `SECURITY.md` for responsible disclosure guidance.
- Privacy: Your JSON and generated files stay on the machine/container you run. If you expose this on a LAN, set `AUTH_TOKEN`.

## Attribution

Built by Jesse Schauer
- Website: https://JesseSchauer.com
- GitHub: https://github.com/fromtheboonies
- LinkedIn: https://www.linkedin.com/in/jesse-schauer/

License: MIT (see LICENSE)
