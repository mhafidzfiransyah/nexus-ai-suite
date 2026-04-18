"""NEXUS AI SUITE — frontend/pages/market_page.py"""
import requests, streamlit as st
from datetime import datetime

API_BASE = "http://127.0.0.1:8000/api/market"

def render():
    st.markdown("""
    <div style="margin-bottom:24px;">
        <h1 style="font-size:2.5rem;font-weight:900;color:white;letter-spacing:-0.02em;margin:0;">
            Market Intelligence
        </h1>
        <p style="color:#EF4444;font-size:0.8rem;margin-top:8px;padding:8px 12px;
                  background:rgba(239,68,68,0.1);border-radius:6px;border:1px solid rgba(239,68,68,0.2);">
            ⚠️ DISCLAIMER: Informasi bersifat EDUKATIF. Bukan saran investasi. Lakukan riset mandiri.
        </p>
    </div>
    """, unsafe_allow_html=True)

    coin_options = {"Bitcoin (BTC)": "bitcoin", "Ethereum (ETH)": "ethereum", "Solana (SOL)": "solana", "BNB": "binancecoin"}
    col_coin, col_tf, col_refresh = st.columns([2, 1, 1])
    with col_coin:
        selected_coin_label = st.selectbox("Aset", list(coin_options.keys()), label_visibility="collapsed")
        selected_coin = coin_options[selected_coin_label]
    with col_refresh:
        refresh = st.button("🔄 Refresh", use_container_width=True)

    @st.cache_data(ttl=900)  # Cache 15 menit
    def load_market_data():
        try:
            resp = requests.get(f"{API_BASE}/dashboard", timeout=20)
            return resp.json() if resp.status_code == 200 else None
        except: return None

    if refresh:
        st.cache_data.clear()
    
    with st.spinner("Mengambil data market..."):
        data = load_market_data()

    if not data:
        st.error("❌ Tidak dapat mengambil data market. Cek koneksi internet dan backend.")
        return

    # Crypto prices KPI
    prices = data.get("crypto_prices", {})
    fg = data.get("fear_greed", {})
    
    st.markdown("### 💹 Harga Crypto Terkini")
    cols = st.columns(len(prices) + 1)
    for i, (coin_id, info) in enumerate(prices.items()):
        with cols[i]:
            change = info.get("change_24h", 0)
            delta_color = "normal" if change >= 0 else "inverse"
            st.metric(
                label=f"{info.get('symbol','?')}",
                value=f"${info.get('price', 0):,.2f}",
                delta=f"{change:+.1f}%",
                delta_color=delta_color,
            )
    
    with cols[-1]:
        fg_val = fg.get("value", 50)
        fg_class = fg.get("classification", "Neutral")
        color = "#10B981" if fg_val > 60 else ("#EF4444" if fg_val < 40 else "#F59E0B")
        st.markdown(f"""
        <div style="text-align:center;padding:8px;background:#1e1e32;border-radius:12px;border:1px solid rgba(66,71,83,0.15);">
            <div style="font-size:0.7rem;color:#9CA3AF;">Fear & Greed</div>
            <div style="font-size:2rem;font-weight:700;color:{color};font-family:'JetBrains Mono';">{fg_val}</div>
            <div style="font-size:0.65rem;color:{color};text-transform:uppercase;">{fg_class}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # Chart + News
    col_chart, col_news = st.columns([3, 2])
    
    with col_chart:
        st.markdown(f"### 📊 Chart {selected_coin_label}")
        try:
            ohlcv_resp = requests.get(f"{API_BASE}/ohlcv/{selected_coin}", timeout=15)
            if ohlcv_resp.status_code == 200:
                ohlcv_data = ohlcv_resp.json()
                indicators = ohlcv_data.get("indicators", {})
                
                if indicators:
                    ic1, ic2, ic3, ic4 = st.columns(4)
                    ic1.metric("RSI(14)", f"{indicators.get('rsi', 0):.1f}", 
                               delta=indicators.get('rsi_signal', ''))
                    ic2.metric("Trend", indicators.get('trend', '-'))
                    ic3.metric("SMA 20", f"${indicators.get('sma_20', 0):,.0f}")
                    ic4.metric("MACD", "Bullish" if indicators.get('macd_bullish') else "Bearish")
                
                # Chart sederhana dengan plotly
                ohlcv = ohlcv_data.get("ohlcv", {}).get("ohlcv", [])
                if ohlcv:
                    try:
                        import plotly.graph_objects as go
                        import pandas as pd
                        df = pd.DataFrame(ohlcv)
                        fig = go.Figure(data=[go.Candlestick(
                            x=pd.to_datetime(df['time'], unit='s'),
                            open=df['open'], high=df['high'],
                            low=df['low'], close=df['close'],
                            increasing_line_color='#10B981',
                            decreasing_line_color='#EF4444',
                        )])
                        fig.update_layout(
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#0c0c1f",
                            font=dict(color="#9CA3AF"), height=350,
                            xaxis_rangeslider_visible=False,
                            margin=dict(t=10, b=10, l=10, r=10),
                            xaxis=dict(gridcolor="rgba(66,71,83,0.2)"),
                            yaxis=dict(gridcolor="rgba(66,71,83,0.2)"),
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    except ImportError:
                        st.info("Install plotly untuk chart candlestick: pip install plotly")
        except Exception as e:
            st.error(f"Gagal load chart: {e}")

    with col_news:
        st.markdown("### 📰 Macro Intel Feed")
        news = data.get("news", [])
        if news:
            for item in news[:6]:
                sentiment = item.get("sentiment", "NEUTRAL")
                s_colors = {"BULLISH": "#10B981", "BEARISH": "#EF4444", "NEUTRAL": "#9CA3AF"}
                s_color = s_colors.get(sentiment, "#9CA3AF")
                st.markdown(f"""
                <div style="padding:12px;background:#1e1e32;border-radius:8px;margin-bottom:8px;
                            border-left:2px solid {s_color};">
                    <div style="display:flex;gap:8px;margin-bottom:4px;">
                        <span style="font-size:0.65rem;font-family:'JetBrains Mono';color:#6B7280;">{item.get('source','')}</span>
                        <span style="font-size:0.65rem;padding:1px 6px;border-radius:4px;
                                     background:{s_color}20;color:{s_color};">{sentiment}</span>
                    </div>
                    <div style="font-size:0.8rem;color:#E2E0FC;line-height:1.4;">{item.get('title','')[:100]}</div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("Berita belum tersedia. Cek koneksi internet.")

    # Executive Summary
    exec_summary = data.get("executive_summary", "")
    if exec_summary:
        st.markdown("### 🤖 AI Executive Summary")
        st.markdown(f"""
        <div class="neural-stream">
            <div style="color:#7C3AED;font-size:0.65rem;margin-bottom:8px;">NEXUS MARKET AI — {datetime.now().strftime('%d/%m %H:%M')}</div>
            {exec_summary.replace(chr(10), '<br>')}
        </div>
        """, unsafe_allow_html=True)

    st.caption(f"🕐 Data terakhir diperbarui: {data.get('last_updated', 'N/A')} | Refresh otomatis setiap 15 menit")
