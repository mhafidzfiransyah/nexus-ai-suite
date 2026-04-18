"""NEXUS AI SUITE — frontend/pages/image_page.py"""
import streamlit as st

def render():
    st.markdown("""
    <h1 style="font-size:2.5rem;font-weight:900;color:white;letter-spacing:-0.02em;margin:0 0 8px;">
        Visual Synthesis Studio
    </h1>
    <p style="color:#9CA3AF;margin-bottom:24px;">
        Generate gambar AI + storyboard terstruktur untuk konten video. Powered by Leonardo.ai API.
    </p>
    """, unsafe_allow_html=True)

    col_input, col_board = st.columns([4, 8])

    with col_input:
        st.markdown("##### 🎨 Generation Parameters")
        with st.container():
            prompt = st.text_area("Narrative Prompt", height=120,
                placeholder="Describe the scene: lighting, atmosphere, subject interactions...")
            neg_prompt = st.text_input("Exclusion Criteria (Optional)",
                placeholder="e.g., modern buildings, harsh lighting, text...")
            
            st.markdown("**Visual Aesthetic**")
            styles = ["🎬 Cinematic", "🌆 Cyberpunk", "✨ Ethereal", "🖼️ Anime", "📐 Minimalist"]
            selected_style = st.radio("Style", styles, label_visibility="collapsed", horizontal=False)
            
            col_ar, col_seed = st.columns(2)
            with col_ar:
                aspect = st.selectbox("Aspect Ratio", ["16:9", "9:16 (Reels)", "1:1", "21:9"])
            with col_seed:
                seed = st.text_input("Seed", placeholder="Random")
            
            generate_btn = st.button("✨ Synthesize Image", use_container_width=True, type="primary")
        
        # Agent stream log
        st.markdown("##### 💻 Agent Stream")
        st.markdown("""
        <div class="neural-stream" style="min-height:120px;">
            <div style="color:#4F8EF7;">[SYS] Core visual engine initialized.</div>
            <div>[AGENT] Loading style checkpoint...</div>
            <div>[SYS] Awaiting synthesis command.</div>
        </div>
        """, unsafe_allow_html=True)

    with col_board:
        st.markdown("##### 🎞️ Storyboard")
        if generate_btn:
            if not prompt:
                st.warning("⚠️ Masukkan prompt terlebih dahulu")
            else:
                with st.spinner("Menghubungi Leonardo.ai API..."):
                    import time
                    time.sleep(1)
                    st.info("""
                    🚀 **Image Generation Agent — Fase 3 (Bulan ke-3)**
                    
                    Setup yang diperlukan:
                    1. Daftar di [Leonardo.ai](https://leonardo.ai) → Dapatkan API key gratis (150 token/hari)
                    2. Set `LEONARDO_API_KEY` di file `.env`
                    3. Restart backend
                    
                    *Saat ini menampilkan placeholder*
                    """)
        
        # Placeholder storyboard grid
        g1, g2, g3 = st.columns(3)
        placeholder_scenes = [
            ("Scene 1: Opening", "Wide establishing shot. Dense atmosphere, atmospheric lighting."),
            ("Scene 2: Detail", "Close-up detail shot. Focus on key subject element."),
            ("Scene 3: Action", "Dynamic mid-shot. Movement and energy captured."),
        ]
        for col, (title, desc) in zip([g1, g2, g3], placeholder_scenes):
            with col:
                st.markdown(f"""
                <div style="background:#1e1e32;border:1px solid rgba(66,71,83,0.15);border-radius:12px;
                            overflow:hidden;cursor:pointer;">
                    <div style="height:120px;background:linear-gradient(135deg,#1a1a2e,#0c0c1f);
                                display:flex;align-items:center;justify-content:center;font-size:2rem;">
                        🎬
                    </div>
                    <div style="padding:12px;">
                        <div style="font-weight:600;font-size:0.85rem;color:white;margin-bottom:4px;">{title}</div>
                        <div style="font-size:0.75rem;color:#9CA3AF;">{desc}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("")
        st.button("+ Add Sequence", use_container_width=False)
