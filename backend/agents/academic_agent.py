"""
NEXUS AI SUITE — academic_agent.py
Generate dokumen akademik (laprak, makalah, jurnal, essay) dengan CrewAI + Groq.
Priority: MVP Pertama ⭐⭐
"""

import os
import re
from pathlib import Path
from typing import Literal, Optional

from loguru import logger
from pydantic import BaseModel

from backend.agents.base_agent import AgentResult, BaseAgent
from backend.core.security import sanitize_prompt


# ─── Input Models ─────────────────────────────────────────────────────────────

DocType = Literal["laprak", "makalah", "jurnal", "essay"]
CitationStyle = Literal["IEEE", "APA", "Chicago"]


class AcademicInput(BaseModel):
    doc_type: DocType
    title: str
    outline: str                          # Poin-poin utama / tujuan
    subject: Optional[str] = None        # Mata kuliah / jurusan
    citation_style: CitationStyle = "APA"
    reference_text: Optional[str] = None # Isi referensi yang sudah diparse
    output_format: Literal["docx", "pdf", "markdown"] = "docx"


# ─── Prompts ──────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Kamu adalah asisten akademik profesional Indonesia yang ahli dalam menulis 
dokumen ilmiah berkualitas tinggi. Kamu menulis dalam Bahasa Indonesia yang formal, 
akademis, dan sesuai standar perguruan tinggi. Gunakan kalimat yang jelas, logis, 
dan berdasarkan fakta. Jangan membuat referensi palsu."""

LAPRAK_PROMPT = """Buat laporan praktikum lengkap dengan struktur berikut:

**Judul:** {title}
**Mata Kuliah:** {subject}
**Poin Utama:** {outline}
{reference_section}

Struktur yang WAJIB ada:
1. Judul Praktikum
2. Tujuan Praktikum
3. Dasar Teori (minimal 300 kata, berdasarkan poin outline)
4. Alat dan Bahan
5. Prosedur Kerja (langkah-langkah terurut)
6. Hasil Pengamatan (tabel jika relevan)
7. Pembahasan (analisis mendalam, minimal 400 kata)
8. Kesimpulan
9. Daftar Pustaka (format {citation_style})

Format output: Markdown dengan heading yang jelas."""


MAKALAH_PROMPT = """Buat makalah ilmiah lengkap dengan struktur berikut:

**Judul:** {title}
**Mata Kuliah:** {subject}
**Poin Utama:** {outline}
{reference_section}

Struktur yang WAJIB ada:
1. Abstrak (150-250 kata)
2. Pendahuluan (latar belakang, rumusan masalah, tujuan)
3. Tinjauan Pustaka / Landasan Teori
4. Pembahasan (minimal 600 kata)
5. Kesimpulan dan Saran
6. Daftar Pustaka (format {citation_style})

Format output: Markdown dengan heading yang jelas."""


JURNAL_PROMPT = """Buat artikel jurnal ilmiah dengan format {citation_style}:

**Judul:** {title}
**Poin Utama:** {outline}
{reference_section}

Struktur IMRAD yang WAJIB:
1. Title & Abstract (200-250 kata)
2. Keywords (5-7 kata kunci)
3. Introduction / Pendahuluan
4. Methods / Metodologi Penelitian
5. Results / Hasil Penelitian
6. Discussion / Diskusi
7. Conclusion / Kesimpulan
8. References (format {citation_style})

Format output: Markdown dengan heading yang jelas."""


ESSAY_PROMPT = """Buat essay akademik yang kritis dan analitis:

**Judul:** {title}
**Poin Utama:** {outline}
{reference_section}

Struktur:
1. Paragraf Pembuka (hook + thesis statement)
2. Body paragraphs (minimal 3 paragraf argumen utama)
3. Counter-argument dan Rebuttal
4. Kesimpulan yang kuat
{citation_section}

Minimal 800 kata. Format output: Markdown."""


PROMPT_TEMPLATES = {
    "laprak": LAPRAK_PROMPT,
    "makalah": MAKALAH_PROMPT,
    "jurnal": JURNAL_PROMPT,
    "essay": ESSAY_PROMPT,
}


# ─── Agent ────────────────────────────────────────────────────────────────────

class AcademicAgent(BaseAgent):
    """
    Agent untuk generate dokumen akademik.
    Menggunakan Groq API (Llama-3-70B) — gratis, cepat.
    """

    def __init__(self):
        super().__init__("AcademicAgent")
        self.output_dir = Path("./temp_workspace/academic")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate_input(self, **kwargs) -> tuple[bool, str]:
        data = kwargs.get("input_data")
        if not data:
            return False, "Input data tidak ditemukan"
        if not data.title or len(data.title.strip()) < 5:
            return False, "Judul terlalu pendek (minimal 5 karakter)"
        if not data.outline or len(data.outline.strip()) < 20:
            return False, "Outline terlalu singkat (minimal 20 karakter)"
        return True, ""

    async def execute(self, **kwargs) -> AgentResult:
        input_data: AcademicInput = kwargs["input_data"]

        # Sanitasi input anti injection
        title = sanitize_prompt(input_data.title)
        outline = sanitize_prompt(input_data.outline)
        subject = sanitize_prompt(input_data.subject or "Umum")

        # Siapkan reference section
        reference_section = ""
        if input_data.reference_text:
            ref_preview = input_data.reference_text[:2000]  # Batasi konteks
            reference_section = f"\n**Referensi yang tersedia:**\n{ref_preview}\n\nIntegrasikan informasi dari referensi di atas ke dalam tulisan."

        citation_section = f"Cantumkan daftar pustaka format {input_data.citation_style}." if input_data.doc_type == "essay" else ""

        # Build prompt
        template = PROMPT_TEMPLATES[input_data.doc_type]
        prompt = template.format(
            title=title,
            subject=subject,
            outline=outline,
            citation_style=input_data.citation_style,
            reference_section=reference_section,
            citation_section=citation_section,
        )

        logger.info(f"AcademicAgent: Generating {input_data.doc_type} - '{title}'")

        # Call Groq API
        markdown_content = self._call_groq(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            model="llama3-70b-8192",
            max_tokens=6000,
            temperature=0.6,
        )

        # Hitung word count (estimasi)
        word_count = len(markdown_content.split())

        # Export ke format yang diminta
        output_path = None
        if input_data.output_format == "docx":
            output_path = await self._export_docx(markdown_content, title)
        elif input_data.output_format == "pdf":
            output_path = await self._export_pdf(markdown_content, title)
        else:
            # Simpan sebagai markdown
            safe_title = re.sub(r"[^\w\s-]", "", title).strip()[:50]
            output_path = str(self.output_dir / f"{safe_title}.md")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(markdown_content)

        return AgentResult(
            success=True,
            data={
                "content": markdown_content,
                "word_count": word_count,
                "output_path": output_path,
                "doc_type": input_data.doc_type,
                "title": title,
                "format": input_data.output_format,
            },
        )

    async def _export_docx(self, markdown_content: str, title: str) -> str:
        """Konversi markdown ke DOCX menggunakan python-docx."""
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH

            doc = Document()

            # Style document
            style = doc.styles["Normal"]
            style.font.name = "Times New Roman"
            style.font.size = Pt(12)

            # Parse markdown ke paragraf sederhana
            lines = markdown_content.split("\n")
            for line in lines:
                line = line.strip()
                if not line:
                    doc.add_paragraph("")
                    continue

                if line.startswith("# "):
                    heading = doc.add_heading(line[2:], level=1)
                    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif line.startswith("## "):
                    doc.add_heading(line[3:], level=2)
                elif line.startswith("### "):
                    doc.add_heading(line[4:], level=3)
                elif line.startswith("**") and line.endswith("**"):
                    p = doc.add_paragraph()
                    run = p.add_run(line.strip("**"))
                    run.bold = True
                else:
                    # Hapus markdown formatting sederhana
                    clean_line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
                    clean_line = re.sub(r"\*(.*?)\*", r"\1", clean_line)
                    doc.add_paragraph(clean_line)

            safe_title = re.sub(r"[^\w\s-]", "", title).strip()[:50]
            output_path = str(self.output_dir / f"{safe_title}.docx")
            doc.save(output_path)
            logger.info(f"DOCX disimpan: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Export DOCX gagal: {e}")
            # Fallback ke markdown
            safe_title = re.sub(r"[^\w\s-]", "", title).strip()[:50]
            output_path = str(self.output_dir / f"{safe_title}.md")
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(markdown_content)
            return output_path

    async def _export_pdf(self, markdown_content: str, title: str) -> str:
        """Konversi markdown ke PDF menggunakan ReportLab."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.units import inch
            from reportlab.lib.colors import black

            safe_title = re.sub(r"[^\w\s-]", "", title).strip()[:50]
            output_path = str(self.output_dir / f"{safe_title}.pdf")

            doc = SimpleDocTemplate(output_path, pagesize=A4,
                                     rightMargin=inch, leftMargin=inch,
                                     topMargin=inch, bottomMargin=inch)

            styles = getSampleStyleSheet()
            story = []

            for line in markdown_content.split("\n"):
                line = line.strip()
                if not line:
                    story.append(Spacer(1, 12))
                    continue

                clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
                clean = re.sub(r"\*(.*?)\*", r"\1", clean)
                clean = re.sub(r"#{1,6}\s*", "", clean)

                if line.startswith("# "):
                    story.append(Paragraph(clean, styles["Heading1"]))
                elif line.startswith("## "):
                    story.append(Paragraph(clean, styles["Heading2"]))
                elif line.startswith("### "):
                    story.append(Paragraph(clean, styles["Heading3"]))
                else:
                    story.append(Paragraph(clean, styles["Normal"]))

            doc.build(story)
            return output_path

        except Exception as e:
            logger.error(f"Export PDF gagal: {e}")
            return await self._export_docx(markdown_content, title)
