"""NEXUS AI SUITE — api/routers/finance.py"""
from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional
from backend.agents.finance_agent import FinanceAgent, FinanceInput
from backend.core.security import validate_file_upload

router = APIRouter()
_agent = FinanceAgent()


@router.post("/parse-pdf")
async def parse_pdf(
    file: UploadFile = File(...),
    bank_source: str = "BRImo",
):
    """Upload dan parse PDF mutasi bank."""
    content = await file.read()
    is_valid, error_msg = validate_file_upload(file.filename, len(content))
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    input_data = FinanceInput(action="parse_pdf", pdf_bytes=content, bank_source=bank_source)
    result = await _agent.run(input_data=input_data)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/summary")
async def get_summary(period: Optional[str] = None):
    """Ringkasan keuangan bulanan."""
    input_data = FinanceInput(action="get_summary", period=period)
    result = await _agent.run(input_data=input_data)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/dashboard")
async def get_dashboard(period: Optional[str] = None):
    """Data lengkap untuk dashboard finance."""
    input_data = FinanceInput(action="get_dashboard", period=period)
    result = await _agent.run(input_data=input_data)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/transactions")
async def get_transactions(period: Optional[str] = None):
    """List transaksi dengan filter periode."""
    input_data = FinanceInput(action="get_transactions", period=period)
    result = await _agent.run(input_data=input_data)
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data
