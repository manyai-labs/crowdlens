"""Workspace-scoped Custom Saved Scenario Templates.

Lets users save any configured Home scenario (title, domain tag, prompt framing,
text/Markdown seed documents, and validated public source URLs) as a reusable
1-click template alongside CrowdLens's 5 built-in Starter Scenarios.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import uuid
from typing import Any, Dict, List

from ..config import Config
from ..utils.url_fetcher import parse_urls
from . import quota_io
from .workspace import current_workspace

MAX_TEMPLATES = 50
MAX_TEMPLATE_DOCS = 10
MAX_TEMPLATE_URLS = 20
MAX_TEMPLATE_TEXT_BYTES = 512 * 1024  # 512 KB total text per template
MAX_TITLE_LEN = 120
MAX_DOMAIN_LEN = 48
MAX_DESCRIPTION_LEN = 400
MAX_REQUIREMENT_LEN = 8000

_TEMPLATE_ID_RE = re.compile(r"^tmpl_[0-9a-f]{12}$")
_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")
_ALLOWED_TEXT_EXTS = (".md", ".markdown", ".txt")


class ScenarioTemplateError(ValueError):
    """Raised when a scenario template request is invalid or exceeds limits."""


def _templates_dir() -> Path:
    ws = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(current_workspace() or "default")).strip("_") or "default"
    base = Path(Config.UPLOAD_FOLDER) / "scenario_templates" / ws
    base.mkdir(parents=True, exist_ok=True)
    return base


def _template_path(template_id: str) -> Path:
    cleaned = str(template_id or "").strip()
    if not _TEMPLATE_ID_RE.match(cleaned):
        raise ScenarioTemplateError("Invalid scenario template ID.")
    return _templates_dir() / f"{cleaned}.json"


def _sanitize_filename(raw: str, idx: int) -> str:
    name = os.path.basename(str(raw or "").strip())
    name = _SAFE_FILENAME_RE.sub("-", name).strip(".-")
    if not name:
        name = f"source-{idx + 1}.md"
    lower = name.lower()
    matched_ext = next((ext for ext in _ALLOWED_TEXT_EXTS if lower.endswith(ext)), None)
    if matched_ext:
        stem = name[: len(name) - len(matched_ext)].rstrip(".-") or f"source-{idx + 1}"
        ext = name[len(name) - len(matched_ext) :]
    else:
        stem = name
        ext = ".md"
    max_stem = max(1, 120 - len(ext))
    return f"{stem[:max_stem]}{ext}"


def list_scenario_templates() -> List[Dict[str, Any]]:
    """Return metadata for all saved custom scenario templates in the active workspace."""
    folder = _templates_dir()
    items: List[Dict[str, Any]] = []
    for path in sorted(folder.glob("tmpl_*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(raw, dict) or not _TEMPLATE_ID_RE.match(str(raw.get("template_id") or "")):
            continue
        docs = raw.get("documents") if isinstance(raw.get("documents"), list) else []
        urls = raw.get("urls") if isinstance(raw.get("urls"), list) else []
        items.append({
            "template_id": raw["template_id"],
            "title": str(raw.get("title") or "Untitled Template"),
            "domain": str(raw.get("domain") or "custom"),
            "description": str(raw.get("description") or ""),
            "requirement": str(raw.get("requirement") or ""),
            "document_count": len(docs),
            "url_count": len(urls),
            "created_at": raw.get("created_at"),
            "is_custom": True,
        })
    items.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return items


def get_scenario_template(template_id: str) -> Dict[str, Any]:
    """Return full template payload (documents, URLs, prompt) for 1-click Home loading."""
    path = _template_path(template_id)
    if not path.is_file():
        raise FileNotFoundError(f"Scenario template not found: {template_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise FileNotFoundError(f"Scenario template not found: {template_id}")
    return raw


def create_scenario_template(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and save a custom reusable scenario template."""
    if not isinstance(payload, dict):
        raise ScenarioTemplateError("Template payload must be a JSON object.")

    existing = list(_templates_dir().glob("tmpl_*.json"))
    if len(existing) >= MAX_TEMPLATES:
        raise ScenarioTemplateError(
            f"Maximum of {MAX_TEMPLATES} custom scenario templates reached; delete an older template first."
        )

    title = re.sub(r"\s+", " ", str(payload.get("title") or "")).strip()
    if len(title) < 2 or len(title) > MAX_TITLE_LEN:
        raise ScenarioTemplateError(f"Template title must be between 2 and {MAX_TITLE_LEN} characters.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in title):
        raise ScenarioTemplateError("Template title contains invalid control characters.")

    domain = re.sub(r"\s+", "_", str(payload.get("domain") or "custom").strip().lower())
    domain = re.sub(r"[^a-z0-9_-]+", "", domain)[:MAX_DOMAIN_LEN] or "custom"

    description = re.sub(r"\s+", " ", str(payload.get("description") or "")).strip()[:MAX_DESCRIPTION_LEN]
    requirement = str(payload.get("requirement") or "").strip()
    if len(requirement) < 5:
        raise ScenarioTemplateError("Scenario prompt must be at least 5 characters.")
    if len(requirement) > MAX_REQUIREMENT_LEN:
        raise ScenarioTemplateError(f"Scenario prompt must be at most {MAX_REQUIREMENT_LEN} characters.")

    raw_urls = payload.get("urls") or []
    try:
        urls = parse_urls(raw_urls)
    except ValueError as exc:
        raise ScenarioTemplateError(str(exc)) from exc
    if len(urls) > MAX_TEMPLATE_URLS:
        raise ScenarioTemplateError(f"Templates support at most {MAX_TEMPLATE_URLS} source URLs.")

    raw_docs = payload.get("documents") or []
    if not isinstance(raw_docs, list):
        raise ScenarioTemplateError("documents must be a list.")
    if len(raw_docs) > MAX_TEMPLATE_DOCS:
        raise ScenarioTemplateError(f"Templates support at most {MAX_TEMPLATE_DOCS} text documents.")

    documents: List[Dict[str, Any]] = []
    total_bytes = 0
    for idx, doc in enumerate(raw_docs):
        if not isinstance(doc, dict):
            raise ScenarioTemplateError("Each template document must be an object with filename and text.")
        text = str(doc.get("text") or "")
        if not text.strip():
            continue
        size_bytes = len(text.encode("utf-8"))
        total_bytes += size_bytes
        if total_bytes > MAX_TEMPLATE_TEXT_BYTES:
            raise ScenarioTemplateError("Template text documents exceed the 512 KB total limit.")
        documents.append({
            "filename": _sanitize_filename(str(doc.get("filename") or ""), idx),
            "text": text,
            "size_bytes": size_bytes,
        })

    if not documents and not urls:
        raise ScenarioTemplateError("Include at least one text/Markdown document or public source URL.")

    template_id = f"tmpl_{uuid.uuid4().hex[:12]}"
    record = {
        "template_id": template_id,
        "title": title,
        "domain": domain,
        "description": description or requirement[:160],
        "requirement": requirement,
        "urls": urls,
        "documents": documents,
        "document_count": len(documents),
        "url_count": len(urls),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "is_custom": True,
    }

    target = _template_path(template_id)
    quota_io.write_text(str(target), json.dumps(record, indent=2, ensure_ascii=False))
    return record


def delete_scenario_template(template_id: str) -> bool:
    """Delete a saved custom scenario template by ID."""
    path = _template_path(template_id)
    if not path.is_file():
        raise FileNotFoundError(f"Scenario template not found: {template_id}")
    path.unlink()
    return True
