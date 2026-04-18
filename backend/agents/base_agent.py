"""
NEXUS AI SUITE — base_agent.py
Abstract base class untuk semua AI agents.
"""

import gc
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

from loguru import logger
from pydantic import BaseModel
from pydantic_settings import BaseSettings


class AgentConfig(BaseSettings):
    GROQ_API_KEY: str = ""
    LOCAL_MODEL_PATH: str = "./models/qwen2.5-1.5b-instruct-q4_k_m.gguf"
    LOCAL_MODEL_MAX_TOKENS: int = 2048

    class Config:
        env_file = ".env"
        extra = "ignore"


class AgentResult(BaseModel):
    """Standar output dari semua agent."""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    execution_time_seconds: float = 0.0
    agent_name: str = ""


class BaseAgent(ABC):
    """
    Abstract base class yang harus diimplementasikan oleh semua agent.
    Menyediakan lifecycle management, logging, dan error handling standar.
    """

    def __init__(self, name: str):
        self.name = name
        self.config = AgentConfig()
        self._is_running = False
        logger.info(f"Agent '{self.name}' diinisialisasi")

    @abstractmethod
    async def execute(self, **kwargs) -> AgentResult:
        """
        Method utama yang harus diimplementasikan oleh setiap agent.
        Semua logika agent berjalan di sini.
        """
        pass

    @abstractmethod
    def validate_input(self, **kwargs) -> tuple[bool, str]:
        """
        Validasi input sebelum eksekusi.
        Returns: (is_valid, error_message)
        """
        pass

    async def run(self, **kwargs) -> AgentResult:
        """
        Wrapper publik untuk execute() dengan error handling dan timing.
        Gunakan method ini dari luar, bukan execute() langsung.
        """
        if self._is_running:
            return AgentResult(
                success=False,
                error=f"Agent '{self.name}' sedang berjalan. Tunggu hingga selesai.",
                agent_name=self.name,
            )

        # Validasi input
        is_valid, error_msg = self.validate_input(**kwargs)
        if not is_valid:
            return AgentResult(
                success=False,
                error=f"Input tidak valid: {error_msg}",
                agent_name=self.name,
            )

        self._is_running = True
        start_time = time.time()

        try:
            logger.info(f"Agent '{self.name}' mulai berjalan...")
            result = await self.execute(**kwargs)
            result.execution_time_seconds = time.time() - start_time
            result.agent_name = self.name
            logger.info(
                f"Agent '{self.name}' selesai dalam {result.execution_time_seconds:.2f}s"
            )
            return result

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Agent '{self.name}' error setelah {execution_time:.2f}s: {e}")
            return AgentResult(
                success=False,
                error=f"Terjadi kesalahan: {str(e)}",
                execution_time_seconds=execution_time,
                agent_name=self.name,
            )
        finally:
            self._is_running = False
            self._cleanup_memory()

    def _cleanup_memory(self):
        """
        Paksa garbage collection setelah agent selesai.
        Penting untuk hardware dengan RAM terbatas (16GB).
        """
        gc.collect()
        logger.debug(f"Agent '{self.name}': memory cleanup selesai")

    def _get_groq_client(self):
        """Lazy-load Groq client hanya saat dibutuhkan."""
        try:
            from groq import Groq
            if not self.config.GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY belum di-set di .env")
            return Groq(api_key=self.config.GROQ_API_KEY)
        except ImportError:
            raise ImportError("Install groq: pip install groq")

    def _call_groq(
        self,
        prompt: str,
        system_prompt: str = "Kamu adalah asisten AI yang membantu.",
        model: str = "llama3-70b-8192",
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """
        Helper untuk memanggil Groq API dengan parameter standar.
        Model default: Llama-3-70B (gratis, >100 tok/detik di Groq).
        """
        client = self._get_groq_client()
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return response.choices[0].message.content

    @property
    def is_running(self) -> bool:
        return self._is_running
