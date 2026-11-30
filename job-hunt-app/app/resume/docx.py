"""Renders structured resume content into a DOCX file using a single,
consistent base template (python-docx). Deliberately plain/ATS-friendly:
single column, no text boxes, no graphics, standard headings, standard
bullets - per the ATS rules in the top-level CLAUDE.md.

The name/contact header comes from `candidate:` in config/preferences.yaml.
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt

from app import config as cfg


def _header() -> tuple[str, str]:
    candidate = cfg._load_yaml(cfg.CONFIG_DIR / "preferences.yaml").get("candidate") or {}
    return candidate.get("name", "Your Name"), candidate.get("contact", "City | email | phone")


def render_resume_docx(resume_content: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    header_name, header_contact = _header()
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    title = doc.add_paragraph()
    run = title.add_run(header_name)
    run.bold = True
    run.font.size = Pt(16)

    contact = doc.add_paragraph(header_contact)
    contact.runs[0].font.size = Pt(10)

    doc.add_heading("Professional Summary", level=2)
    doc.add_paragraph(resume_content.get("summary", ""))

    competencies = resume_content.get("core_competencies", [])
    if competencies:
        doc.add_heading("Core Competencies", level=2)
        doc.add_paragraph(" · ".join(competencies))

    doc.add_heading("Professional Experience", level=2)
    for role in resume_content.get("experience", []):
        role_heading = doc.add_paragraph()
        run = role_heading.add_run(f"{role.get('title', '')} — {role.get('company', '')}")
        run.bold = True
        meta = doc.add_paragraph(
            f"{role.get('dates', '')} · {role.get('location', '')}"
        )
        meta.runs[0].italic = True
        for bullet in role.get("bullets", []):
            doc.add_paragraph(bullet, style="List Bullet")

    education = resume_content.get("education", [])
    if education:
        doc.add_heading("Education", level=2)
        for entry in education:
            doc.add_paragraph(entry, style="List Bullet")

    doc.save(str(output_path))


def render_cover_letter_docx(cover_letter_text: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    for paragraph in cover_letter_text.split("\n\n"):
        doc.add_paragraph(paragraph.strip())
    doc.save(str(output_path))
