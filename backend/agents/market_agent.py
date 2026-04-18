"""
NEXUS AI SUITE — market_agent.py
Dashboard market intelligence: harga, sentimen, berita, indikator teknikal.
DISCLAIMER: Informasi bersifat edukatif, BUKAN saran investasi.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import pandas as pd
from loguru import logger
from pydantic import BaseModel
from pydantic_settings import BaseSettings

from backend.agents.base_agent import AgentResult, BaseAgent


# ─── Settings ─────────────────────────────────────────────────────────────────

class MarketSettings(BaseSettings):
    COINGECKO_API_KEY: str = ""
    FINNHUB_API_KEY: str = ""
    SECTORS_API_KEY: str = ""
    MARKET_REFRESH_INTERVAL_MINUTES: int = 15

    class Config:
        env_file = ".env"
        extra = "ignore"


market_settings = MarketSettings()


# ─── Models ───────────────────────────────────────────────────────────────────

class MarketInput(BaseModel):
    action: str   # get_crypto, get_stocks, get_forex, get_news, get_fear_greed, get_full_dashboard
    symbols: Optional[List[str]] = None
    timeframe: Optional[str] = "1D"
    limit: Optional[int] = 50


# ─── Data Fetchers ────────────────────────────────────────────────────────────

async def fetch_crypto_prices(symbols: List[str] = None) -> Dict[str, Any]:
    """Ambil harga crypto dari CoinGecko (gratis, 30 req/mnt)."""
    ids = ",".join(symbols or ["bitcoin", "ethereum", "solana", "binancecoin"])
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "ids": ids,
        "order": "market_cap_desc",
        "per_page": 20,
        "page": 1,
        "sparkline": False,
        "price_change_percentage": "24h,7d",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    return {
        coin["id"]: {
            "symbol": coin["symbol"].upper(),
            "name": coin["name"],
            "price": coin["current_price"],
            "change_24h": coin.get("price_change_percentage_24h", 0),
            "change_7d": coin.get("price_change_percentage_7d_in_currency", 0),
            "market_cap": coin.get("market_cap", 0),
            "volume_24h": coin.get("total_volume", 0),
            "high_24h": coin.get("high_24h", 0),
            "low_24h": coin.get("low_24h", 0),
        }
        for coin in data
    }


async def fetch_fear_greed() -> Dict[str, Any]:
    """Ambil Fear & Greed Index crypto dari alternative.me."""
    url = "https://api.alternative.me/fng/"
    params = {"limit": 7, "format": "json"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    latest = data["data"][0]
    history = data["data"]

    return {
        "value": int(latest["value"]),
        "classification": latest["value_classification"],
        "timestamp": latest["timestamp"],
        "history": [
            {
                "value": int(d["value"]),
                "classification": d["value_classification"],
                "date": datetime.fromtimestamp(int(d["timestamp"])).strftime("%d/%m"),
            }
            for d in history
        ],
    }


async def fetch_crypto_ohlcv(coin_id: str = "bitcoin", days: int = 30) -> Dict[str, Any]:
    """Ambil data OHLCV untuk chart candlestick."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/ohlc"
    params = {"vs_currency": "usd", "days": days}

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    # Format: [timestamp, open, high, low, close]
    ohlcv = [
        {
            "time": int(candle[0] / 1000),
            "open": candle[1],
            "high": candle[2],
            "low": candle[3],
            "close": candle[4],
        }
        for candle in data
    ]

    return {"coin": coin_id, "ohlcv": ohlcv}


async def fetch_rss_news() -> List[Dict[str, str]]:
    """Agregasi berita keuangan dari RSS feeds gratis."""
    import feedparser

    feeds = [
        ("Reuters Business", "https://feeds.reuters.com/reuters/businessNews"),
        ("CNBC Finance", "https://www.cnbc.com/id/10000664/device/rss/rss.html"),
        ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ]

    news_items = []
    for source_name, feed_url in feeds:
        try:
            loop = asyncio.get_event_loop()
            feed = await loop.run_in_executor(None, feedparser.parse, feed_url)

            for entry in feed.entries[:5]:
                news_items.append({
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", "")[:300],
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "source": source_name,
                })
        except Exception as e:
            logger.warning(f"RSS feed error ({source_name}): {e}")

    return news_items[:20]


def calculate_technical_indicators(ohlcv_data: List[Dict]) -> Dict[str, Any]:
    """
    Hitung indikator teknikal menggunakan pandas-ta.
    """
    try:
        import pandas_ta as ta

        df = pd.DataFrame(ohlcv_data)
        df["close"] = df["close"].astype(float)
        df["high"] = df["high"].astype(float)
        df["low"] = df["low"].astype(float)
        df["open"] = df["open"].astype(float)

        # RSI (14)
        df.ta.rsi(length=14, append=True)
        rsi = df.get("RSI_14", pd.Series([50])).iloc[-1]

        # MACD
        df.ta.macd(fast=12, slow=26, signal=9, append=True)
        macd_val = df.get("MACD_12_26_9", pd.Series([0])).iloc[-1]
        macd_signal = df.get("MACDs_12_26_9", pd.Series([0])).iloc[-1]

        # Bollinger Bands
        df.ta.bbands(length=20, append=True)
        bb_upper = df.get("BBU_20_2.0", pd.Series([0])).iloc[-1]
        bb_lower = df.get("BBL_20_2.0", pd.Series([0])).iloc[-1]
        bb_mid = df.get("BBM_20_2.0", pd.Series([0])).iloc[-1]

        # Simple Moving Averages
        df.ta.sma(length=20, append=True)
        df.ta.sma(length=50, append=True)
        sma_20 = df.get("SMA_20", pd.Series([0])).iloc[-1]
        sma_50 = df.get("SMA_50", pd.Series([0])).iloc[-1]

        return {
            "rsi": round(float(rsi), 2),
            "rsi_signal": "Overbought" if rsi > 70 else ("Oversold" if rsi < 30 else "Neutral"),
            "macd": round(float(macd_val), 4),
            "macd_signal_line": round(float(macd_signal), 4),
            "macd_bullish": float(macd_val) > float(macd_signal),
            "bb_upper": round(float(bb_upper), 2),
            "bb_lower": round(float(bb_lower), 2),
            "bb_mid": round(float(bb_mid), 2),
            "sma_20": round(float(sma_20), 2),
            "sma_50": round(float(sma_50), 2),
            "trend": "Bullish" if float(sma_20) > float(sma_50) else "Bearish",
        }

    except ImportError:
        logger.warning("pandas-ta tidak tersedia, skip indikator teknikal")
        return {}
    except Exception as e:
        logger.error(f"Error kalkulasi indikator: {e}")
        return {}


# ─── Agent ────────────────────────────────────────────────────────────────────

class MarketAgent(BaseAgent):
    """
    Market Intelligence Agent.
    Agregasi data pasar dari berbagai API gratis.
    """

    DISCLAIMER = (
        "⚠️ DISCLAIMER: Informasi yang ditampilkan bersifat EDUKATIF semata. "
        "Bukan merupakan saran investasi. Investasi mengandung risiko. "
        "Lakukan riset mandiri sebelum mengambil keputusan finansial."
    )

    def __init__(self):
        super().__init__("MarketAgent")

    def validate_input(self, **kwargs) -> tuple[bool, str]:
        data = kwargs.get("input_data")
        if not data:
            return False, "Input data tidak ditemukan"
        valid_actions = [
            "get_crypto", "get_fear_greed", "get_news",
            "get_ohlcv", "get_full_dashboard", "get_indicators",
        ]
        if data.action not in valid_actions:
            return False, f"Action tidak valid. Pilih dari: {valid_actions}"
        return True, ""

    async def execute(self, **kwargs) -> AgentResult:
        input_data: MarketInput = kwargs["input_data"]

        try:
            if input_data.action == "get_crypto":
                data = await fetch_crypto_prices(input_data.symbols)
                return AgentResult(success=True, data={"prices": data, "disclaimer": self.DISCLAIMER})

            elif input_data.action == "get_fear_greed":
                data = await fetch_fear_greed()
                return AgentResult(success=True, data={"fear_greed": data, "disclaimer": self.DISCLAIMER})

            elif input_data.action == "get_news":
                news = await fetch_rss_news()
                # AI Sentiment Analysis via Groq
                analyzed_news = await self._analyze_news_sentiment(news[:10])
                return AgentResult(success=True, data={"news": analyzed_news, "disclaimer": self.DISCLAIMER})

            elif input_data.action == "get_ohlcv":
                coin = (input_data.symbols or ["bitcoin"])[0].lower()
                ohlcv = await fetch_crypto_ohlcv(coin, days=30)
                indicators = calculate_technical_indicators(ohlcv["ohlcv"])
                return AgentResult(
                    success=True,
                    data={"ohlcv": ohlcv, "indicators": indicators, "disclaimer": self.DISCLAIMER},
                )

            elif input_data.action == "get_full_dashboard":
                return await self._get_full_dashboard()

            else:
                return AgentResult(success=False, error=f"Action '{input_data.action}' belum diimplementasikan")

        except httpx.HTTPError as e:
            return AgentResult(success=False, error=f"Error koneksi API: {str(e)}. Cek koneksi internet.")

    async def _analyze_news_sentiment(self, news_items: List[Dict]) -> List[Dict]:
        """Analisis sentimen berita menggunakan Groq."""
        if not news_items:
            return []

        news_text = "\n".join([f"{i+1}. {n['title']}" for i, n in enumerate(news_items)])
        prompt = f"""Analisis sentimen berita keuangan berikut terhadap pasar. 
Untuk setiap berita, tentukan: BULLISH, BEARISH, atau NEUTRAL.
Format respons JSON array: [{{"index": 1, "sentiment": "BULLISH", "reason": "alasan singkat"}}]

Berita:
{news_text}

Respons HANYA JSON, tidak ada teks lain."""

        try:
            response = self._call_groq(prompt, max_tokens=500, temperature=0.3)
            import json

            # Coba parse JSON
            clean = response.strip().replace("```json", "").replace("```", "")
            sentiments = json.loads(clean)

            for i, item in enumerate(news_items):
                matching = next((s for s in sentiments if s.get("index") == i + 1), None)
                if matching:
                    item["sentiment"] = matching.get("sentiment", "NEUTRAL")
                    item["sentiment_reason"] = matching.get("reason", "")
                else:
                    item["sentiment"] = "NEUTRAL"
                    item["sentiment_reason"] = ""

        except Exception as e:
            logger.warning(f"Sentiment analysis gagal: {e}")
            for item in news_items:
                item["sentiment"] = "NEUTRAL"

        return news_items

    async def _get_full_dashboard(self) -> AgentResult:
        """Ambil semua data untuk dashboard market."""
        results = await asyncio.gather(
            fetch_crypto_prices(["bitcoin", "ethereum", "solana"]),
            fetch_fear_greed(),
            fetch_rss_news(),
            fetch_crypto_ohlcv("bitcoin", days=30),
            return_exceptions=True,
        )

        crypto_prices, fear_greed, news, ohlcv = results

        # Handle errors gracefully
        indicators = {}
        if not isinstance(ohlcv, Exception) and ohlcv:
            indicators = calculate_technical_indicators(ohlcv.get("ohlcv", []))

        # AI Executive Summary
        exec_summary = await self._generate_executive_summary(
            crypto_prices if not isinstance(crypto_prices, Exception) else {},
            fear_greed if not isinstance(fear_greed, Exception) else {},
        )

        return AgentResult(
            success=True,
            data={
                "crypto_prices": crypto_prices if not isinstance(crypto_prices, Exception) else {},
                "fear_greed": fear_greed if not isinstance(fear_greed, Exception) else {},
                "news": (news if not isinstance(news, Exception) else [])[:10],
                "ohlcv": ohlcv if not isinstance(ohlcv, Exception) else {},
                "indicators": indicators,
                "executive_summary": exec_summary,
                "disclaimer": self.DISCLAIMER,
                "last_updated": datetime.now().strftime("%d/%m/%Y %H:%M WIB"),
            },
        )

    async def _generate_executive_summary(self, prices: Dict, fear_greed: Dict) -> str:
        """Generate rangkuman kondisi market dalam 3-5 poin."""
        try:
            btc = prices.get("bitcoin", {})
            fg_val = fear_greed.get("value", 50)
            fg_class = fear_greed.get("classification", "Neutral")

            prompt = f"""Buat executive summary kondisi pasar crypto hari ini dalam 3-5 poin singkat (Bahasa Indonesia).

Data:
- BTC/USD: ${btc.get('price', 0):,.0f} (24h: {btc.get('change_24h', 0):+.1f}%)
- Fear & Greed Index: {fg_val} ({fg_class})

Format: bullet points (•), singkat dan informatif. WAJIB tambahkan catatan bahwa ini bukan saran investasi di akhir."""

            return self._call_groq(prompt, max_tokens=400, temperature=0.6)
        except Exception as e:
            return f"• BTC/USD saat ini dalam pemantauan.\n• {self.DISCLAIMER}"
