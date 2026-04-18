"""
NEXUS AI SUITE — api/routers/academic.py
Router FastAPI untuk Academic Agent.
"""

import os
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from backend.agents.academic_agent import AcademicAgent, AcademicInput
from backend.core.security import sanitize_input

router = APIRouter()
_agent = AcademicAgent()


class GenerateRequest(BaseModel):
    doc_type: str = "makalah"
    title: str
    outline: str
    subject: Optional[str] = None
    citation_style: str = "APA"
    output_format: str = "docx"


@router.post("/generate")
async def generate_document(request: GenerateRequest):
    """Generate dokumen akademik dari input pengguna."""
    input_data = AcademicInput(
        doc_type=request.doc_type,
        title=sanitize_input(request.title),
        outline=sanitize_input(request.outline),
        subject=sanitize_input(request.subject or ""),
        citation_style=request.citation_style,
        output_format=request.output_format,
    )
    result = await _agent.run(input_data=input_data)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return {"success": True, "data": result.data, "execution_time": result.execution_time_seconds}


@router.post("/upload-reference")
async def upload_reference(file: UploadFile = File(...)):
    """Upload file referensi (PDF/DOCX/TXT) untuk diintegrasikan ke dokumen."""
    from backend.core.security import validate_file_upload

    content = await file.read()
    is_valid, error_msg = validate_file_upload(file.filename, len(content))
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Ekstrak teks dari file
    extracted_text = ""
    ext = os.path.splitext(file.filename)[1].lower()

    if ext == ".pdf":
        try:
            import pdfplumber, io
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages:
                    extracted_text += page.extract_text() or ""
        except Exception as e:
            extracted_text = f"[Gagal ekstrak PDF: {e}]"

    elif ext == ".txt":
        extracted_text = content.decode("utf-8", errors="ignore")

    elif ext == ".docx":
        try:
            from docx import Document
            import io
            doc = Document(io.BytesIO(content))
            extracted_text = "\n".join([p.text for p in doc.paragraphs])
        except Exception as e:
            extracted_text = f"[Gagal ekstrak DOCX: {e}]"

    return {
        "filename": file.filename,
        "extracted_text": extracted_text[:5000],
        "char_count": len(extracted_text),
    }


@router.get("/history")
async def get_history():
    """Ambil riwayat dokumen yang pernah di-generate."""
    from backend.core.database import AcademicDocument, get_db_context
    with get_db_context() as db:
        docs = db.query(AcademicDocument).order_by(AcademicDocument.created_at.desc()).limit(20).all()
    return [{"id": d.id, "title": d.title, "type": d.doc_type, "created": str(d.created_at)} for d in docs]
