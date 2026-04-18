"""NEXUS AI SUITE — scheduler.py
Background job scheduler menggunakan APScheduler.
Polling market data setiap 15 menit.
"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

_scheduler = BackgroundScheduler(timezone="Asia/Jakarta")


def _refresh_market_data():
    """Background job: refresh data market setiap 15 menit."""
    import asyncio
    try:
        from backend.agents.market_agent import MarketAgent, MarketInput
        agent = MarketAgent()
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            agent.run(input_data=MarketInput(action="get_crypto"))
        )
        if result.success:
            logger.debug("Scheduler: Market data refreshed ✓")
        loop.close()
    except Exception as e:
        logger.warning(f"Scheduler market refresh error: {e}")


def _cleanup_temp_files():
    """Background job: hapus file temp lama (>24 jam)."""
    import os, time
    temp_dir = "./temp_workspace"
    if not os.path.exists(temp_dir):
        return
    now = time.time()
    for root, dirs, files in os.walk(temp_dir):
        for f in files:
            path = os.path.join(root, f)
            try:
                if now - os.path.getmtime(path) > 86400:  # 24 jam
                    os.remove(path)
                    logger.debug(f"Scheduler: Hapus temp file {f}")
            except Exception:
                pass


def start_scheduler():
    """Mulai semua background jobs."""
    _scheduler.add_job(
        _refresh_market_data,
        trigger=IntervalTrigger(minutes=15),
        id="market_refresh",
        replace_existing=True,
    )
    _scheduler.add_job(
        _cleanup_temp_files,
        trigger=IntervalTrigger(hours=6),
        id="temp_cleanup",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler: market_refresh (15min) + temp_cleanup (6h) aktif")


def stop_scheduler():
    """Hentikan scheduler dengan bersih."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler: dihentikan")
