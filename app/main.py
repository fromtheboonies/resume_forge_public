import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from .resume import preview_html_from_json
from core.runner import render_from_textpack


def pick_dir(primary: str, fallback: str) -> Path:
    p = Path(primary)
    return p if p.exists() else Path(fallback)


TEMPLATES_DIR = pick_dir(os.getenv("TEMPLATES_DIR", "/data/templates"), "templates")
OUTPUT_DIR = pick_dir(os.getenv("OUTPUT_DIR", "/data/output"), "output")
ARCHIVE_DIR = pick_dir(os.getenv("ARCHIVE_DIR", "/data/text_pack_archive"), "text_pack_archive")
SAMPLES_DIR = Path(os.getenv("SAMPLES_DIR", "samples"))

# Footer / attribution (can be overridden via env)
def env_bool(name: str, default: bool) -> bool:
    v = os.getenv(name)
    if v is None:
        return default
    return v.lower() in {"1", "true", "yes", "on"}

FOOTER_ENABLED = env_bool("FOOTER_ENABLED", True)
AUTHOR_NAME = os.getenv("AUTHOR_NAME", "Jesse Schauer")
AUTHOR_SITE = os.getenv("AUTHOR_SITE", "https://JesseSchauer.com")
AUTHOR_GITHUB = os.getenv("AUTHOR_GITHUB", "https://github.com/fromtheboonies")
AUTHOR_LINKEDIN = os.getenv("AUTHOR_LINKEDIN", "https://www.linkedin.com/in/jesse-schauer/")
AUTH_TOKEN = os.getenv("AUTH_TOKEN")

app = FastAPI(title="Resume Automation UI")
templates = Jinja2Templates(directory=str(Path("templates")))


def require_token(token_from_form: Optional[str], request: Request):
    if not AUTH_TOKEN:
        return
    # Accept token via form or header for convenience
    header_token = request.headers.get("X-Auth-Token")
    if token_from_form == AUTH_TOKEN or header_token == AUTH_TOKEN:
        return
    raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    # List .docx templates
    tpaths = sorted([p for p in TEMPLATES_DIR.glob("*.docx")],reverse=True)
    return templates.TemplateResponse(
        "ui.html",
        {
            "request": request,
            "templates": [p.name for p in tpaths],
            "auth_enabled": bool(AUTH_TOKEN),
            "footer_enabled": FOOTER_ENABLED,
            "author_name": AUTHOR_NAME,
            "author_site": AUTHOR_SITE,
            "author_github": AUTHOR_GITHUB,
            "author_linkedin": AUTHOR_LINKEDIN,
        },
    )


@app.post("/generate", response_class=HTMLResponse)
def generate(request: Request, json_text: str = Form(...), template_name: str = Form(...), token: Optional[str] = Form(None)):
    require_token(token, request)
    # Resolve template
    template_path = TEMPLATES_DIR / template_name
    if not template_path.exists():
        raise HTTPException(status_code=400, detail="Template not found")

    try:
        # Parse JSON once and call the shared core runner
        data = None
        try:
            data = __import__("json").loads(json_text)
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")

        out_path = render_from_textpack(
            textpack_dict=data,
            template_path=str(template_path),
            output_dir=str(OUTPUT_DIR),
            candidate_prefix=os.getenv("CANDIDATE_PREFIX", "Your_Name"),
            archive_dir=os.getenv("TEXTPACK_ARCHIVE_DIR", str(ARCHIVE_DIR)),
            validate_schema=True,
        )
        filename = Path(out_path).name
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to generate: {e}")

    # Simple confirmation page with a download link
    download_url = f"/download?name={filename}"
    return HTMLResponse(
        content=f"""
        <html>
          <body style='font-family: sans-serif'>
            <h3>Resume generated</h3>
            <p><a href='{download_url}'>Download {filename}</a></p>
            <p><a href='/'>Back</a></p>
          </body>
        </html>
        """,
        status_code=200,
    )


@app.get("/download")
def download(name: str, request: Request):
    # Token required if enabled
    require_token(None, request)
    path = (OUTPUT_DIR / name).resolve()
    if not path.exists() or path.parent.resolve() != OUTPUT_DIR.resolve():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=path.name,
    )


@app.get("/files")
def list_files(request: Request):
    require_token(None, request)
    OUTPUT_DIR.mkdir(exist_ok=True)
    items = sorted(OUTPUT_DIR.glob("*.docx"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {"files": [p.name for p in items]}


@app.post("/preview", response_class=HTMLResponse)
def preview(request: Request, json_text: str = Form(...), token: Optional[str] = Form(None)):
    require_token(token, request)
    try:
        html = preview_html_from_json(json_text)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to preview: {e}")
    return HTMLResponse(content=html, status_code=200)


@app.get("/sample", response_class=HTMLResponse)
def sample_text_pack():
    sample_path = SAMPLES_DIR / "sample_text_pack.json"
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample text pack not found")
    return HTMLResponse(content=sample_path.read_text(encoding="utf-8"), status_code=200, media_type="application/json")
