"""
NEXUS AI SUITE — frontend/pages/academic_page.py
Academic Agent UI — Generate dokumen akademik
Layout: Split view — Form input kiri (40%), Preview kanan (60%)
"""

import time
import requests
import streamlit as st


API_BASE = "http://127.0.0.1:8000/api/academic"


def render():
    # Header
    st.markdown("""
    <div style="margin-bottom: 32px;">
        <div style="display:flex; align-items:center; gap:12px; margin-bottom:8px;">
            <span style="padding:4px 12px; background:rgba(124,58,237,0.2); color:#d2bbff;
                         border:1px solid rgba(124,58,237,0.3); border-radius:24px;
                         font-size:0.7rem; font-family:'JetBrains Mono'; text-transform:uppercase; letter-spacing:0.1em;">
                <span style="display:inline-block;width:6px;height:6px;background:#d2bbff;
                             border-radius:50%;margin-right:6px;animation:pulse 2s infinite;"></span>
                Node Active
            </span>
        </div>
        <h1 style="font-size:2.5rem;font-weight:900;color:white;letter-spacing:-0.02em;margin:0;">
            Academic Synthesis
        </h1>
        <p style="color:#9CA3AF;margin-top:8px;">
            Generate dokumen akademik berkualitas dari input minimal. Powered by Groq Llama-3-70B.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Split Layout: 40% form | 60% preview
    col_form, col_preview = st.columns([4, 6])

    with col_form:
        with st.container():
            st.markdown("##### ⚙️ Output Architecture")
            doc_type = st.selectbox(
                "Jenis Dokumen",
                options=["makalah", "laprak", "jurnal", "essay"],
                format_func=lambda x: {
                    "makalah": "📄 Makalah Ilmiah",
                    "laprak": "🔬 Laporan Praktikum",
                    "jurnal": "📰 Artikel Jurnal",
                    "essay": "✍️ Essay Akademik",
                }[x],
                label_visibility="collapsed",
            )

            st.markdown("##### 📝 Informasi Dokumen")
            title = st.text_input(
                "Judul",
                placeholder="Contoh: Analisis Algoritma Sorting pada Dataset Besar",
                help="Judul dokumen yang akan di-generate"
            )

            subject = st.text_input(
                "Mata Kuliah / Jurusan",
                placeholder="Contoh: Struktur Data & Algoritma — Teknik Informatika",
            )

            col_cite, col_fmt = st.columns(2)
            with col_cite:
                citation = st.selectbox("Format Sitasi", ["APA", "IEEE", "Chicago"])
            with col_fmt:
                output_fmt = st.selectbox("Export Format", ["docx", "pdf", "markdown"])

            st.markdown("##### 🗂️ Thematic Directives")
            outline = st.text_area(
                "Outline / Poin Utama",
                height=200,
                placeholder="""Tuliskan poin-poin yang ingin dibahas:
- Latar belakang masalah
- Tujuan penelitian  
- Metodologi yang digunakan
- Hasil yang diharapkan
- Kesimpulan""",
                label_visibility="collapsed",
            )

            st.markdown("##### 📎 Source Ingestion (Opsional)")
            uploaded_ref = st.file_uploader(
                "Upload Referensi",
                type=["pdf", "docx", "txt"],
                help="Upload file referensi untuk diintegrasikan ke dokumen",
                label_visibility="collapsed",
            )

            st.markdown("")
            generate_btn = st.button(
                "▶ Initialize Generation",
                use_container_width=True,
                type="primary",
            )

    with col_preview:
        # Status bar
        status_col1, status_col2 = st.columns([3, 1])
        with status_col1:
            st.markdown("""
            <div style="display:flex;align-items:center;gap:12px;padding:12px 0;
                        border-bottom:1px solid rgba(66,71,83,0.15);margin-bottom:16px;">
                <div style="width:36px;height:36px;background:#1e1e32;border-radius:8px;
                            display:flex;align-items:center;justify-content:center;">📊</div>
                <div>
                    <div style="font-weight:600;color:white;">Synthesis Canvas</div>
                    <div style="font-size:0.75rem;color:#9CA3AF;font-family:'JetBrains Mono';">
                        Awaiting initialization parameters
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with status_col2:
            col_dl, col_sh = st.columns(2)

        # Preview area
        if "generated_content" not in st.session_state:
            st.session_state.generated_content = None
            st.session_state.generation_meta = {}

        if generate_btn:
            if not title:
                st.error("❌ Judul dokumen wajib diisi")
            elif not outline or len(outline) < 20:
                st.error("❌ Outline terlalu singkat (minimal 20 karakter)")
            else:
                # Proses generate
                progress_bar = st.progress(0)
                status_text = st.empty()
                log_area = st.empty()

                # Simulasi stream log
                steps = [
                    (10, "Menginisialisasi Groq API..."),
                    (25, "Memuat model Llama-3-70B..."),
                    (40, "Menganalisis outline & konteks..."),
                    (60, "Mensintesis konten dokumen..."),
                    (80, "Memformat struktur dokumen..."),
                    (95, "Generating export file..."),
                ]

                for pct, msg in steps:
                    progress_bar.progress(pct)
                    status_text.markdown(f"**{msg}**")
                    log_area.markdown(f"""
                    <div class="neural-stream">
                        <div style="color:#7C3AED;opacity:0.7;">&gt;</div>
                        <div>&gt; {msg}</div>
                        <div style="color:#4F8EF7;">&gt; Processing... {pct}%</div>
                    </div>
                    """, unsafe_allow_html=True)
                    time.sleep(0.3)

                # Handle referensi
                ref_text = ""
                if uploaded_ref:
                    try:
                        files = {"file": (uploaded_ref.name, uploaded_ref.read(), uploaded_ref.type)}
                        resp = requests.post(f"{API_BASE}/upload-reference", files=files, timeout=30)
                        if resp.status_code == 200:
                            ref_text = resp.json().get("extracted_text", "")
                            status_text.markdown("**Referensi berhasil diparse ✓**")
                    except Exception as e:
                        st.warning(f"Upload referensi gagal: {e}")

                # Call API
                try:
                    payload = {
                        "doc_type": doc_type,
                        "title": title,
                        "outline": outline,
                        "subject": subject,
                        "citation_style": citation,
                        "output_format": output_fmt,
                        "reference_text": ref_text or None,
                    }
                    resp = requests.post(f"{API_BASE}/generate", json=payload, timeout=120)

                    if resp.status_code == 200:
                        result = resp.json()
                        progress_bar.progress(100)
                        status_text.markdown("✅ **Dokumen berhasil di-generate!**")
                        log_area.empty()

                        st.session_state.generated_content = result["data"]["content"]
                        st.session_state.generation_meta = {
                            "word_count": result["data"].get("word_count", 0),
                            "output_path": result["data"].get("output_path", ""),
                            "execution_time": result.get("execution_time", 0),
                        }
                        st.rerun()
                    else:
                        progress_bar.empty()
                        status_text.empty()
                        log_area.empty()
                        st.error(f"❌ API Error: {resp.json().get('detail', 'Unknown error')}")

                except requests.ConnectionError:
                    progress_bar.empty()
                    status_text.empty()
                    log_area.empty()
                    st.error("❌ Tidak dapat terhubung ke backend. Pastikan FastAPI sudah berjalan di port 8000.")

        # Tampilkan hasil generate
        if st.session_state.generated_content:
            meta = st.session_state.generation_meta
            col_m1, col_m2, col_m3 = st.columns(3)
            with col_m1:
                st.metric("📝 Word Count", f"{meta.get('word_count', 0):,}")
            with col_m2:
                st.metric("⏱️ Waktu Generate", f"{meta.get('execution_time', 0):.1f}s")
            with col_m3:
                st.metric("📄 Format", output_fmt.upper())

            st.markdown("---")
            st.markdown("### 📄 Preview Dokumen")

            # Preview dalam expander scrollable
            with st.expander("Lihat konten lengkap", expanded=True):
                st.markdown(st.session_state.generated_content)

            # Download button
            output_path = meta.get("output_path", "")
            if output_path and __import__("os").path.exists(output_path):
                with open(output_path, "rb") as f:
                    file_bytes = f.read()
                ext = output_path.split(".")[-1]
                mime_types = {"docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                              "pdf": "application/pdf", "md": "text/markdown"}
                st.download_button(
                    label=f"⬇️ Download {ext.upper()}",
                    data=file_bytes,
                    file_name=f"{title[:50]}.{ext}",
                    mime=mime_types.get(ext, "application/octet-stream"),
                    use_container_width=True,
                )

            if st.button("🗑️ Reset / Generate Baru", use_container_width=True):
                st.session_state.generated_content = None
                st.session_state.generation_meta = {}
                st.rerun()
        else:
            # Empty state
            st.markdown("""
            <div style="text-align:center; padding:80px 40px; color:#6B7280;">
                <div style="font-size:3rem; margin-bottom:16px;">📄</div>
                <div style="font-size:1rem; color:#9CA3AF;">
                    Isi form di sebelah kiri dan klik<br>
                    <strong style="color:#4F8EF7;">Initialize Generation</strong>
                </div>
                <div style="margin-top:16px; font-size:0.75rem; font-family:'JetBrains Mono'; color:#6B7280;">
                    Estimasi waktu: &lt; 60 detik
                </div>
            </div>
            """, unsafe_allow_html=True)
