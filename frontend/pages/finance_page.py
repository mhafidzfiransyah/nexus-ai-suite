"""
NEXUS AI SUITE — frontend/pages/finance_page.py
Finance Tracker Agent UI — Dashboard keuangan personal
"""

import requests
import streamlit as st
from datetime import datetime


API_BASE = "http://127.0.0.1:8000/api/finance"

BANK_OPTIONS = ["BRImo", "DANA", "GoPay", "OVO", "BCA", "Mandiri", "BSI"]

CATEGORY_COLORS = {
    "Makanan": "#10B981",
    "Transportasi": "#4F8EF7",
    "Belanja": "#7C3AED",
    "Pendidikan": "#F59E0B",
    "Hiburan": "#EF4444",
    "Kesehatan": "#06B6D4",
    "Tagihan": "#F97316",
    "Transfer": "#6B7280",
    "Lainnya": "#9CA3AF",
}


def render():
    st.markdown("""
    <div style="margin-bottom: 32px;">
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:8px;">
            <span style="padding:4px 12px; background:rgba(16,185,129,0.15); color:#10B981;
                         border:1px solid rgba(16,185,129,0.3); border-radius:24px;
                         font-size:0.7rem; font-family:'JetBrains Mono'; text-transform:uppercase;">
                <span style="display:inline-block;width:6px;height:6px;background:#10B981;
                             border-radius:50%;margin-right:6px;"></span>
                Financial Sync Active
            </span>
        </div>
        <h1 style="font-size:2.5rem;font-weight:900;color:white;letter-spacing:-0.02em;margin:0;">
            Finance Tracker
        </h1>
        <p style="color:#9CA3AF;margin-top:8px;">
            Analisis keuangan personal. Data tersimpan lokal dengan enkripsi AES-256.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Period selector
    col_period, col_upload, col_export = st.columns([2, 3, 1])
    with col_period:
        current_month = datetime.now().strftime("%Y-%m")
        period = st.text_input("Periode (YYYY-MM)", value=current_month, label_visibility="collapsed")
    with col_export:
        st.button("📤 Export Log", use_container_width=True)

    # ─── PDF Upload ──────────────────────────────────────────────────────────
    with col_upload:
        uploaded_pdf = st.file_uploader(
            "Upload Mutasi Bank (PDF)",
            type=["pdf"],
            label_visibility="collapsed",
            key="finance_pdf_upload",
        )

    if uploaded_pdf:
        col_bank, col_parse = st.columns([2, 1])
        with col_bank:
            bank_source = st.selectbox("Sumber Bank", BANK_OPTIONS, label_visibility="collapsed")
        with col_parse:
            if st.button("🔄 Parse PDF", use_container_width=True, type="primary"):
                with st.spinner(f"Parsing PDF {bank_source}..."):
                    try:
                        files = {"file": (uploaded_pdf.name, uploaded_pdf.read(), "application/pdf")}
                        resp = requests.post(
                            f"{API_BASE}/parse-pdf",
                            files=files,
                            params={"bank_source": bank_source},
                            timeout=60,
                        )
                        if resp.status_code == 200:
                            data = resp.json()
                            st.success(f"✅ {data.get('parsed_count', 0)} transaksi berhasil diimpor dari {bank_source}!")
                            st.rerun()
                        else:
                            st.error(f"❌ {resp.json().get('detail', 'Parse gagal')}")
                    except requests.ConnectionError:
                        st.error("❌ Backend tidak terhubung. Jalankan FastAPI terlebih dahulu.")

    st.markdown("---")

    # ─── Load Dashboard Data ─────────────────────────────────────────────────
    @st.cache_data(ttl=300)
    def load_dashboard(period):
        try:
            resp = requests.get(f"{API_BASE}/dashboard", params={"period": period}, timeout=15)
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return None

    data = load_dashboard(period)

    if not data or not data.get("summary"):
        st.info("💡 Belum ada data untuk periode ini. Upload PDF mutasi bank atau tambahkan transaksi manual.")
        _render_empty_state()
        return

    summary = data["summary"]
    transactions = data.get("transactions", [])

    # ─── KPI Cards ───────────────────────────────────────────────────────────
    st.markdown("### 📊 Ringkasan Bulan Ini")
    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.metric(
            "💚 Total Pemasukan",
            f"Rp {summary.get('total_income', 0):,.0f}",
            delta=None,
        )
    with k2:
        st.metric(
            "❤️ Total Pengeluaran",
            f"Rp {summary.get('total_expense', 0):,.0f}",
        )
    with k3:
        net = summary.get("net_balance", 0)
        st.metric(
            "💎 Saldo Bersih",
            f"Rp {net:,.0f}",
            delta=f"{'Surplus' if net >= 0 else 'Defisit'}",
            delta_color="normal" if net >= 0 else "inverse",
        )
    with k4:
        st.metric(
            "📋 Transaksi",
            str(summary.get("transaction_count", 0)),
        )

    st.markdown("---")

    # ─── Charts ──────────────────────────────────────────────────────────────
    col_chart, col_ai = st.columns([2, 1])

    with col_chart:
        st.markdown("### 📈 Breakdown Pengeluaran per Kategori")
        category_data = summary.get("category_breakdown", {})

        if category_data:
            try:
                import plotly.express as px
                import pandas as pd

                df_cat = pd.DataFrame(
                    list(category_data.items()),
                    columns=["Kategori", "Jumlah"]
                )
                fig = px.pie(
                    df_cat,
                    values="Jumlah",
                    names="Kategori",
                    hole=0.4,
                    color_discrete_sequence=[
                        CATEGORY_COLORS.get(cat, "#9CA3AF") for cat in df_cat["Kategori"]
                    ],
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#9CA3AF", family="Inter"),
                    legend=dict(bgcolor="rgba(0,0,0,0)"),
                    margin=dict(t=20, b=20, l=20, r=20),
                    height=300,
                )
                fig.update_traces(textfont_color="white")
                st.plotly_chart(fig, use_container_width=True)
            except ImportError:
                # Fallback tanpa plotly
                for cat, amount in sorted(category_data.items(), key=lambda x: x[1], reverse=True):
                    pct = amount / summary.get("total_expense", 1) * 100
                    st.write(f"**{cat}**: Rp {amount:,.0f} ({pct:.1f}%)")
                    st.progress(pct / 100)

    with col_ai:
        st.markdown("### 🤖 Intelligence Brief")
        ai_summary = summary.get("ai_summary", "")
        if ai_summary:
            st.markdown(f"""
            <div class="neural-stream" style="min-height:200px;">
                <div style="color:#7C3AED;font-size:0.65rem;margin-bottom:8px;">NEXUS FINANCIAL AI</div>
                {ai_summary.replace(chr(10), '<br>')}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("AI summary tidak tersedia. Pastikan GROQ_API_KEY sudah di-set.")

    st.markdown("---")

    # ─── Transaction Table ────────────────────────────────────────────────────
    st.markdown("### 📋 Ledger Transaksi Terbaru")

    if transactions:
        col_filter, col_search = st.columns([2, 3])
        with col_filter:
            category_filter = st.selectbox(
                "Filter Kategori",
                ["Semua"] + list(CATEGORY_COLORS.keys()),
                label_visibility="collapsed",
            )
        with col_search:
            search_query = st.text_input("🔍 Cari transaksi...", label_visibility="collapsed", placeholder="Cari deskripsi...")

        # Filter
        filtered_txs = transactions
        if category_filter != "Semua":
            filtered_txs = [t for t in filtered_txs if t.get("category") == category_filter]
        if search_query:
            filtered_txs = [t for t in filtered_txs if search_query.lower() in t.get("description", "").lower()]

        try:
            import pandas as pd
            df = pd.DataFrame(filtered_txs)
            if not df.empty:
                df["amount_display"] = df["amount"].apply(
                    lambda x: f"🟢 +Rp {x:,.0f}" if x > 0 else f"🔴 -Rp {abs(x):,.0f}"
                )
                st.dataframe(
                    df[["date", "description", "category", "amount_display", "source"]].rename(
                        columns={"date": "Tanggal", "description": "Deskripsi",
                                 "category": "Kategori", "amount_display": "Jumlah", "source": "Sumber"}
                    ),
                    use_container_width=True,
                    height=400,
                    hide_index=True,
                )
                st.caption(f"Menampilkan {len(filtered_txs)} dari {len(transactions)} transaksi")
        except ImportError:
            for tx in filtered_txs[:20]:
                amt = tx.get("amount", 0)
                color = "🟢" if amt > 0 else "🔴"
                st.write(f"{color} **{tx['date']}** | {tx['description']} | Rp {abs(amt):,.0f} | {tx.get('category', '-')}")
    else:
        st.info("Belum ada transaksi untuk periode ini.")


def _render_empty_state():
    """Empty state dengan panduan upload PDF."""
    st.markdown("""
    <div style="text-align:center; padding:60px 40px; border:2px dashed rgba(66,71,83,0.3);
                border-radius:12px; margin-top:24px;">
        <div style="font-size:3rem; margin-bottom:16px;">💳</div>
        <h3 style="color:#9CA3AF;">Belum ada data keuangan</h3>
        <p style="color:#6B7280; max-width:400px; margin:0 auto;">
            Upload PDF mutasi bank dari BRImo, DANA, GoPay, OVO, BCA, Mandiri, atau BSI
            untuk memulai tracking keuangan otomatis.
        </p>
        <div style="margin-top:16px; font-size:0.75rem; font-family:'JetBrains Mono'; color:#4F8EF7;">
            🔒 Data tersimpan lokal — enkripsi AES-256
        </div>
    </div>
    """, unsafe_allow_html=True)
