"""NEXUS AI SUITE — frontend/pages/video_page.py"""
import streamlit as st

def render():
    st.markdown("""
    <h1 style="font-size:2.5rem;font-weight:900;color:white;letter-spacing:-0.02em;margin:0 0 8px;">
        Video Synthesis Engine
    </h1>
    <p style="color:#9CA3AF;margin-bottom:24px;">
        Generate & edit video via natural language. FFmpeg + edge-tts + faster-whisper.
    </p>
    """, unsafe_allow_html=True)

    tab_gen, tab_edit = st.tabs(["🎬 Video Generation", "✂️ Video Editor"])

    with tab_gen:
        st.markdown("#### Generate Video dari Storyboard")
        col_settings, col_preview = st.columns([1, 2])
        with col_settings:
            st.selectbox("Sumber Storyboard", ["Dari Image Agent", "Upload Manual"])
            st.selectbox("Format Output", ["9:16 (TikTok/Reels)", "16:9 (YouTube)", "1:1 (Square)"])
            st.slider("Durasi per Scene (detik)", 3, 10, 5)
            st.checkbox("Tambah Voice Over (edge-tts)")
            st.checkbox("Tambah BGM (royalty-free)")
            if st.button("▶ Generate Video", type="primary", use_container_width=True):
                st.info("""
                🚀 **Video Generation — Fase 3 (Bulan ke-2)**
                
                Yang dibutuhkan:
                - `ffmpeg` terinstall di sistem
                - Storyboard dari Image Agent
                
                Estimasi render: **5-15 menit** untuk video 30 detik di CPU i5-10210U (tanpa GPU).
                Progress bar akan tampil saat processing.
                """)
        
        with col_preview:
            st.markdown("""
            <div style="background:#0c0c1f;border-radius:12px;height:300px;
                        display:flex;align-items:center;justify-content:center;
                        border:1px solid rgba(66,71,83,0.15);">
                <div style="text-align:center;color:#6B7280;">
                    <div style="font-size:3rem;margin-bottom:12px;">🎬</div>
                    <div>Preview akan tampil di sini</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with tab_edit:
        st.markdown("#### Edit Video via Natural Language")
        uploaded_video = st.file_uploader("Upload Video", type=["mp4", "mov", "avi"])
        
        if uploaded_video:
            st.video(uploaded_video)
        
        st.markdown("**🤖 AI Command**")
        edit_commands = [
            "potong dari detik 10 sampai 45",
            "buat subtitle otomatis",
            "tambahkan musik lo-fi di background",
            "ubah ke format vertikal 9:16 untuk TikTok",
            "buat video jadi hitam putih",
        ]
        example = st.selectbox("Contoh command:", ["(pilih contoh atau ketik sendiri)"] + edit_commands)
        command = st.text_input(
            "Masukkan perintah edit:",
            value=example if example != "(pilih contoh atau ketik sendiri)" else "",
            placeholder="e.g., potong dari detik 10 sampai 45"
        )
        
        col_btn, col_info = st.columns([1, 3])
        with col_btn:
            if st.button("⚡ Execute Edit", type="primary", use_container_width=True):
                if not uploaded_video:
                    st.warning("Upload video terlebih dahulu")
                elif not command:
                    st.warning("Masukkan perintah edit")
                else:
                    st.info(f"""
                    **Command diterima:** `{command}`
                    
                    Alur teknis: Prompt → Groq LLM → PydanticAI validasi → JSON command → FFmpeg eksekusi
                    
                    🚀 **Video Editing Agent — Fase 3 (Bulan ke-3)**
                    """)
        
        st.markdown("---")
        st.markdown("##### ℹ️ Dependencies yang Diperlukan")
        import shutil
        ffmpeg_ok = shutil.which("ffmpeg") is not None
        st.markdown(f"""
        | Tool | Status |
        |------|--------|
        | FFmpeg | {"✅ Terinstall" if ffmpeg_ok else "❌ Belum terinstall — `sudo apt install ffmpeg`"} |
        | edge-tts | ✅ Via pip |
        | faster-whisper | ✅ Via pip |
        """)
