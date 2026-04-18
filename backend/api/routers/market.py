"""NEXUS AI SUITE — api/routers/market.py"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from backend.agents.market_agent import MarketAgent, MarketInput

router = APIRouter()
_agent = MarketAgent()


@router.get("/dashboard")
async def get_full_dashboard():
    """Dashboard market intelligence lengkap."""
    result = await _agent.run(input_data=MarketInput(action="get_full_dashboard"))
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/crypto")
async def get_crypto(symbols: Optional[str] = "bitcoin,ethereum,solana"):
    """Harga crypto terkini dari CoinGecko."""
    sym_list = [s.strip() for s in symbols.split(",")]
    result = await _agent.run(input_data=MarketInput(action="get_crypto", symbols=sym_list))
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/fear-greed")
async def get_fear_greed():
    """Fear & Greed Index crypto."""
    result = await _agent.run(input_data=MarketInput(action="get_fear_greed"))
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/news")
async def get_news():
    """Berita keuangan terkini + analisis sentimen AI."""
    result = await _agent.run(input_data=MarketInput(action="get_news"))
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data


@router.get("/ohlcv/{coin_id}")
async def get_ohlcv(coin_id: str = "bitcoin"):
    """Data OHLCV + indikator teknikal untuk chart candlestick."""
    result = await _agent.run(input_data=MarketInput(action="get_ohlcv", symbols=[coin_id]))
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error)
    return result.data
