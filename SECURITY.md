# Security Policy

This public template is provided as-is, with no active maintenance. Please do not submit sensitive data in issues or commits.

## Reporting a Vulnerability

- Preferred: Open a private GitHub Security Advisory for this repository (if enabled) so details are not public by default.
- If advisories are not available, you may reach out via the contact links in the README (website/LinkedIn). Do not include exploit details or sensitive information in public channels.

Note: Due to the project’s unmaintained status, fixes may not be issued. Your report is appreciated for awareness.

## Data Handling & Deployment

- User-provided JSON is processed in-memory; generated `.docx` files are saved to `output/` and JSON archives to `text_pack_archive/` on the host.
- No outbound network calls are made by the app.
- If accessible on a LAN, set `AUTH_TOKEN` to restrict access.
- Do not commit personal data, resumes, or archives to the repository.

## Dependencies

- Dependencies are pinned loosely in `requirements.txt`. For stricter isolation, prefer running via Docker Compose and updating the base image as needed.

