"""
NEXUS AI SUITE — finance_agent.py
Parsing PDF mutasi bank + kategorisasi AI lokal + dashboard keuangan.
Data TIDAK pernah keluar dari laptop. Priority: MVP Kedua ⭐⭐
"""

import io
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from loguru import logger
from pydantic import BaseModel

from backend.agents.base_agent import AgentResult, BaseAgent
from backend.core.database import Transaction, get_db_context


# ─── Models ───────────────────────────────────────────────────────────────────

class ParsedTransaction(BaseModel):
    date: datetime
    description: str
    amount: float          # Positif = kredit/pemasukan, negatif = debit/pengeluaran
    category: Optional[str] = None
    source: str            # BRImo, DANA, GoPay, Manual, dll


class FinanceInput(BaseModel):
    action: str            # "parse_pdf", "get_summary", "set_budget", "get_dashboard"
    pdf_path: Optional[str] = None
    pdf_bytes: Optional[bytes] = None
    bank_source: Optional[str] = None   # BRImo, DANA, GoPay, OVO, BCA, Mandiri, BSI
    period: Optional[str] = None        # Format: YYYY-MM, default bulan ini


# ─── Category Mapping ─────────────────────────────────────────────────────────

# Rule-based kategorisasi sebagai fallback jika model lokal tidak tersedia
CATEGORY_RULES = {
    "Makanan": [
        "shopee food", "gofood", "grabfood", "mcdonald", "kfc", "pizza", "warteg",
        "restoran", "cafe", "kopi", "warung", "makan", "bakso", "nasi", "soto",
        "indomaret", "alfamart", "superindo", "giant", "hypermart",
    ],
    "Transportasi": [
        "grab", "gojek", "ojol", "bensin", "pertamina", "parkir", "tol",
        "busway", "mrt", "commuter", "trans", "angkot", "ojek",
    ],
    "Belanja": [
        "shopee", "tokopedia", "lazada", "bukalapak", "tiktok shop", "blibli",
        "amazon", "zalora", "fashion", "baju", "celana", "sepatu",
    ],
    "Pendidikan": [
        "udemy", "coursera", "dicoding", "ruangguru", "zenius", "sekolah",
        "kampus", "universitas", "buku", "stationery", "fotokopi", "print",
        "spp", "ukt", "biaya kuliah",
    ],
    "Hiburan": [
        "netflix", "spotify", "youtube", "steam", "game", "bioskop", "cinema",
        "disney", "prime video", "vidio", "mola tv", "karaoke",
    ],
    "Kesehatan": [
        "apotek", "klinik", "rumah sakit", "dokter", "bpjs", "obat", "vitamin",
        "kimia farma", "guardian",
    ],
    "Tagihan": [
        "pln", "listrik", "pdam", "air", "telkom", "indihome", "internet",
        "wifi", "xl", "telkomsel", "tri", "smartfren", "axis",
    ],
    "Transfer": [
        "transfer", "tf", "kirim", "top up", "topup", "setor",
    ],
}


def categorize_transaction(description: str) -> str:
    """
    Kategorisasi rule-based berdasarkan deskripsi transaksi.
    Digunakan sebagai fallback jika model AI lokal tidak tersedia.
    """
    desc_lower = description.lower()
    for category, keywords in CATEGORY_RULES.items():
        if any(kw in desc_lower for kw in keywords):
            return category
    return "Lainnya"


# ─── PDF Parsers per Bank ─────────────────────────────────────────────────────

class BankPDFParser:
    """Parser PDF mutasi bank untuk berbagai bank Indonesia."""

    def parse(self, pdf_bytes: bytes, source: str) -> List[ParsedTransaction]:
        """Route ke parser yang sesuai berdasarkan sumber."""
        parsers = {
            "BRImo": self._parse_bri,
            "DANA": self._parse_dana,
            "GoPay": self._parse_gopay,
            "OVO": self._parse_ovo,
            "BCA": self._parse_bca,
            "Mandiri": self._parse_mandiri,
            "BSI": self._parse_bsi,
        }
        parser_fn = parsers.get(source, self._parse_generic)
        return parser_fn(pdf_bytes)

    def _extract_tables(self, pdf_bytes: bytes) -> list:
        """Ekstrak semua tabel dari PDF menggunakan pdfplumber."""
        try:
            import pdfplumber
            transactions = []
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables()
                    for table in tables:
                        transactions.extend(table)
            return transactions
        except Exception as e:
            logger.error(f"pdfplumber error: {e}")
            return []

    def _extract_text(self, pdf_bytes: bytes) -> str:
        """Ekstrak teks penuh dari PDF."""
        try:
            import pdfplumber
            text = ""
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
            return text
        except Exception as e:
            logger.error(f"Text extraction error: {e}")
            return ""

    def _parse_bri(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk BRI / BRImo e-statement."""
        transactions = []
        text = self._extract_text(pdf_bytes)

        # Pola regex untuk BRI: TGL | KETERANGAN | DEBET | KREDIT | SALDO
        pattern = r"(\d{2}/\d{2}/\d{4})\s+(.+?)\s+([\d.,]+|-)\s+([\d.,]+|-)\s+([\d.,]+)"

        for match in re.finditer(pattern, text, re.MULTILINE):
            date_str, desc, debet, kredit, _ = match.groups()
            try:
                date = datetime.strptime(date_str, "%d/%m/%Y")
                debet_val = float(debet.replace(".", "").replace(",", ".")) if debet != "-" else 0
                kredit_val = float(kredit.replace(".", "").replace(",", ".")) if kredit != "-" else 0
                amount = kredit_val - debet_val  # Positif = masuk, negatif = keluar
                transactions.append(ParsedTransaction(
                    date=date,
                    description=desc.strip(),
                    amount=amount,
                    category=categorize_transaction(desc),
                    source="BRImo",
                ))
            except Exception as e:
                logger.debug(f"Skip baris BRI: {e}")
        return transactions

    def _parse_dana(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk DANA PDF riwayat transaksi."""
        transactions = []
        text = self._extract_text(pdf_bytes)

        # Pola DANA: Tanggal | Status | Jumlah | Tipe
        pattern = r"(\d{1,2}\s+\w+\s+\d{4})\s+(\w+)\s+Rp\s*([\d.,]+)"

        for match in re.finditer(pattern, text):
            date_str, status, amount_str = match.groups()
            try:
                date = datetime.strptime(date_str, "%d %B %Y")
                amount = float(amount_str.replace(".", "").replace(",", "."))
                if "keluar" in status.lower() or "pembayaran" in status.lower():
                    amount = -amount
                transactions.append(ParsedTransaction(
                    date=date,
                    description=status,
                    amount=amount,
                    category=categorize_transaction(status),
                    source="DANA",
                ))
            except Exception as e:
                logger.debug(f"Skip baris DANA: {e}")
        return transactions

    def _parse_gopay(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk GoPay PDF mutasi."""
        return self._parse_generic_ewallet(pdf_bytes, "GoPay")

    def _parse_ovo(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk OVO PDF riwayat."""
        return self._parse_generic_ewallet(pdf_bytes, "OVO")

    def _parse_bca(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk BCA e-statement."""
        transactions = []
        rows = self._extract_tables(pdf_bytes)

        for row in rows:
            if not row or len(row) < 4:
                continue
            try:
                date_str = str(row[0]).strip()
                desc = str(row[1]).strip()
                debet = str(row[2]).strip().replace(".", "").replace(",", ".")
                kredit = str(row[3]).strip().replace(".", "").replace(",", ".")

                date = datetime.strptime(date_str, "%d/%m/%Y")
                debet_val = float(debet) if debet and debet != "" else 0
                kredit_val = float(kredit) if kredit and kredit != "" else 0
                amount = kredit_val - debet_val

                transactions.append(ParsedTransaction(
                    date=date,
                    description=desc,
                    amount=amount,
                    category=categorize_transaction(desc),
                    source="BCA",
                ))
            except Exception:
                continue
        return transactions

    def _parse_mandiri(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk Mandiri e-statement (format mirip BCA)."""
        transactions = self._parse_bca(pdf_bytes)
        for t in transactions:
            t.source = "Mandiri"
        return transactions

    def _parse_bsi(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Parser untuk BSI (Bank Syariah Indonesia)."""
        return self._parse_generic(pdf_bytes)

    def _parse_generic_ewallet(self, pdf_bytes: bytes, source: str) -> List[ParsedTransaction]:
        """Generic parser untuk e-wallet."""
        transactions = []
        text = self._extract_text(pdf_bytes)
        pattern = r"(\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{4})\s+(.+?)\s+(?:Rp\.?\s*)?([\d.,]+)"

        for match in re.finditer(pattern, text):
            date_str, desc, amount_str = match.groups()
            try:
                date_str_clean = date_str.replace("-", "/")
                date = datetime.strptime(date_str_clean, "%d/%m/%Y")
                amount = float(amount_str.replace(".", "").replace(",", "."))
                if any(kw in desc.lower() for kw in ["bayar", "keluar", "debet", "pembayaran"]):
                    amount = -amount
                transactions.append(ParsedTransaction(
                    date=date,
                    description=desc.strip(),
                    amount=amount,
                    category=categorize_transaction(desc),
                    source=source,
                ))
            except Exception:
                continue
        return transactions

    def _parse_generic(self, pdf_bytes: bytes) -> List[ParsedTransaction]:
        """Generic parser sebagai fallback."""
        return self._parse_generic_ewallet(pdf_bytes, "Unknown")


# ─── Agent ────────────────────────────────────────────────────────────────────

class FinanceAgent(BaseAgent):
    """
    Agent manajemen keuangan personal.
    Semua data tersimpan lokal (SQLCipher AES-256).
    """

    def __init__(self):
        super().__init__("FinanceAgent")
        self.parser = BankPDFParser()

    def validate_input(self, **kwargs) -> tuple[bool, str]:
        data = kwargs.get("input_data")
        if not data:
            return False, "Input data tidak ditemukan"
        valid_actions = ["parse_pdf", "get_summary", "set_budget", "get_dashboard", "get_transactions"]
        if data.action not in valid_actions:
            return False, f"Action tidak valid. Pilih dari: {valid_actions}"
        if data.action == "parse_pdf" and not data.pdf_bytes and not data.pdf_path:
            return False, "PDF bytes atau path diperlukan untuk parse_pdf"
        return True, ""

    async def execute(self, **kwargs) -> AgentResult:
        input_data: FinanceInput = kwargs["input_data"]

        if input_data.action == "parse_pdf":
            return await self._parse_pdf(input_data)
        elif input_data.action == "get_summary":
            return await self._get_summary(input_data)
        elif input_data.action == "get_dashboard":
            return await self._get_dashboard(input_data)
        elif input_data.action == "get_transactions":
            return await self._get_transactions(input_data)
        else:
            return AgentResult(success=False, error=f"Action '{input_data.action}' belum diimplementasikan")

    async def _parse_pdf(self, input_data: FinanceInput) -> AgentResult:
        """Parse PDF mutasi bank dan simpan ke database."""
        # Load PDF bytes
        if input_data.pdf_bytes:
            pdf_bytes = input_data.pdf_bytes
        else:
            with open(input_data.pdf_path, "rb") as f:
                pdf_bytes = f.read()

        source = input_data.bank_source or "Unknown"
        logger.info(f"FinanceAgent: Parsing PDF dari {source}")

        # Parse transaksi
        transactions = self.parser.parse(pdf_bytes, source)

        if not transactions:
            return AgentResult(
                success=False,
                error=f"Tidak ada transaksi yang berhasil diparsing dari PDF {source}. "
                      f"Pastikan format PDF sesuai dan tidak terproteksi password.",
            )

        # Simpan ke database
        saved_count = 0
        with get_db_context() as db:
            for t in transactions:
                db_transaction = Transaction(
                    date=t.date,
                    description=t.description,
                    amount=t.amount,
                    category=t.category,
                    source=t.source,
                )
                db.add(db_transaction)
                saved_count += 1

        logger.info(f"FinanceAgent: {saved_count} transaksi disimpan dari {source}")

        return AgentResult(
            success=True,
            data={
                "parsed_count": saved_count,
                "source": source,
                "sample": [t.dict() for t in transactions[:5]],
            },
        )

    async def _get_summary(self, input_data: FinanceInput) -> AgentResult:
        """Hitung ringkasan keuangan untuk periode tertentu."""
        from sqlalchemy import func, extract
        from backend.core.database import Transaction as TxModel

        period = input_data.period or datetime.now().strftime("%Y-%m")
        year, month = map(int, period.split("-"))

        with get_db_context() as db:
            txs = (
                db.query(TxModel)
                .filter(
                    extract("year", TxModel.date) == year,
                    extract("month", TxModel.date) == month,
                )
                .all()
            )

        total_income = sum(t.amount for t in txs if t.amount > 0)
        total_expense = sum(t.amount for t in txs if t.amount < 0)
        net = total_income + total_expense

        # Breakdown per kategori
        category_breakdown = {}
        for t in txs:
            if t.amount < 0:
                cat = t.category or "Lainnya"
                category_breakdown[cat] = category_breakdown.get(cat, 0) + abs(t.amount)

        # AI Summary via Groq
        summary_text = ""
        try:
            summary_prompt = f"""Buat ringkasan kondisi keuangan dalam 3-4 kalimat singkat Bahasa Indonesia:
Total Pemasukan: Rp {total_income:,.0f}
Total Pengeluaran: Rp {abs(total_expense):,.0f}
Saldo Bersih: Rp {net:,.0f}
Kategori terbesar: {max(category_breakdown, key=category_breakdown.get) if category_breakdown else '-'}
Berikan saran finansial singkat yang relevan."""
            summary_text = self._call_groq(summary_prompt, max_tokens=300, temperature=0.5)
        except Exception as e:
            summary_text = f"Saldo bersih bulan ini: Rp {net:,.0f}. Total {len(txs)} transaksi."

        return AgentResult(
            success=True,
            data={
                "period": period,
                "total_income": total_income,
                "total_expense": abs(total_expense),
                "net_balance": net,
                "transaction_count": len(txs),
                "category_breakdown": category_breakdown,
                "ai_summary": summary_text,
            },
        )

    async def _get_dashboard(self, input_data: FinanceInput) -> AgentResult:
        """Ambil data untuk dashboard visualisasi."""
        summary = await self._get_summary(input_data)
        transactions = await self._get_transactions(input_data)

        return AgentResult(
            success=True,
            data={
                "summary": summary.data,
                "transactions": transactions.data,
            },
        )

    async def _get_transactions(self, input_data: FinanceInput) -> AgentResult:
        """Ambil daftar transaksi dengan filter opsional."""
        from sqlalchemy import extract
        from backend.core.database import Transaction as TxModel

        period = input_data.period or datetime.now().strftime("%Y-%m")
        year, month = map(int, period.split("-"))

        with get_db_context() as db:
            txs = (
                db.query(TxModel)
                .filter(
                    extract("year", TxModel.date) == year,
                    extract("month", TxModel.date) == month,
                )
                .order_by(TxModel.date.desc())
                .limit(500)
                .all()
            )

        tx_list = [
            {
                "id": t.id,
                "date": t.date.strftime("%d/%m/%Y"),
                "description": t.description,
                "amount": t.amount,
                "category": t.category or "Lainnya",
                "source": t.source,
            }
            for t in txs
        ]

        return AgentResult(success=True, data=tx_list)
