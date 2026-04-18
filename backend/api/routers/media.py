"""NEXUS AI SUITE — api/routers/media.py
Media Agent router — Image, Video Generation, Video Editor.
Fase 3 (Bulan ke-3). Stub untuk foundation.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class ImageGenRequest(BaseModel):
    prompt: str
    style: str = "cinematic"
    aspect_ratio: str = "16:9"
    negative_prompt: Optional[str] = None


class VideoEditRequest(BaseModel):
    command: str  # Natural language command
    video_path: str


@router.post("/image/generate")
async def generate_image(request: ImageGenRequest):
    """Generate gambar via Leonardo.ai API (150 token/hari gratis)."""
    # TODO: Implementasi Fase 3 Bulan ke-3
    # Integrasi Leonardo.ai API + Groq prompt generation
    return {
        "status": "coming_soon",
        "message": "Image Generation Agent dijadwalkan Bulan ke-3. Saat ini dalam pengembangan.",
        "planned_api": "Leonardo.ai (150 token/hari gratis)",
    }


@router.post("/video/generate")
async def generate_video():
    """Generate video dari storyboard (Google Veo / JSON2Video)."""
    return {
        "status": "coming_soon",
        "message": "Video Generation Agent dijadwalkan Bulan ke-3.",
        "note": "Render 30 detik ≈ 5-15 menit di CPU i5-10210U. Progress bar akan ditampilkan.",
    }


@router.post("/video/edit")
async def edit_video(request: VideoEditRequest):
    """Edit video via natural language command (FFmpeg + PydanticAI)."""
    return {
        "status": "coming_soon",
        "message": "Video Editing Agent (Fase 3). Saat ini dalam pengembangan.",
        "command_received": request.command,
    }


@router.get("/status")
async def get_media_status():
    """Status tools media yang tersedia."""
    import shutil
    return {
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "status": "checking",
        "phase": "Fase 3 — Bulan ke-3",
    }
