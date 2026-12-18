import datetime
import html
import os
import sqlite3
import tempfile

import cv2
import pandas as pd
import streamlit as st

from counter import hitung_mobil, hitung_mobil_live

DB = "cucimobil.db"

# Tema biru langit + putih. Dipasang otomatis ke .streamlit/config.toml bila belum ada.
TEMA = """[theme]
base = "light"
primaryColor = "#0284c7"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f9ff"
textColor = "#0c4a6e"
baseRadius = "large"
borderColor = "#bae6fd"
dataframeHeaderBackgroundColor = "#e0f2fe"
dataframeHeaderTextColor = "#075985"
dataframeBorderColor = "#bae6fd"
chartCategoricalColors = ["#0284c7", "#7dd3fc", "#0369a1", "#bae6fd"]

[theme.sidebar]
backgroundColor = "#f0f9ff"
secondaryBackgroundColor = "#ffffff"
"""


def pasang_tema():
    path = os.path.join(".streamlit", "config.toml")
    if not os.path.exists(path):
        try:
            os.makedirs(".streamlit", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(TEMA)
            st.session_state["tema_baru"] = True
        except OSError:
            pass


st.set_page_config(page_title="Pemantau Pelanggan Cuci Mobil", page_icon="🚗",
                   layout="wide", initial_sidebar_state="collapsed")
pasang_tema()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, .stApp, button, input, textarea, select {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif; }
.stApp { background: linear-gradient(180deg, #f0f9ff 0, #ffffff 420px); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { padding-top: 4.4rem !important; padding-bottom: 3rem; max-width: 1180px; }
[data-testid="stSidebar"] { border-right: 1px solid #bae6fd; }

/* ---------- Hero ---------- */
.hero { position: relative; overflow: hidden; border-radius: 26px; padding: 1.9rem 2.1rem; margin-bottom: 1.4rem;
        background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 52%, #7dd3fc 100%); color: #0c4a6e;
        box-shadow: 0 16px 40px rgba(14, 165, 233, 0.20); }
.hero::before { content: ""; position: absolute; right: -50px; top: -60px; width: 240px; height: 240px;
                border-radius: 50%; background: rgba(255, 255, 255, 0.45); }
.hero::after { content: ""; position: absolute; right: 150px; bottom: -70px; width: 150px; height: 150px;
               border-radius: 50%; background: rgba(255, 255, 255, 0.35); }
.hero-top { position: relative; z-index: 1; display: flex; align-items: center; gap: 1rem; }
.logo { width: 58px; height: 58px; border-radius: 18px; background: #ffffff; display: flex; align-items: center;
        justify-content: center; font-size: 1.9rem; box-shadow: 0 8px 20px rgba(2, 132, 199, 0.22); flex-shrink: 0; }
.hero-title { font-size: 1.85rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.15; color: #0c4a6e; }
.hero-sub { margin-top: 0.3rem; font-size: 0.95rem; color: #075985; }
.chips { position: relative; z-index: 1; display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.2rem; }
.chip { background: rgba(255, 255, 255, 0.72); border: 1px solid rgba(255, 255, 255, 0.95); color: #075985;
        padding: 0.3rem 0.85rem; border-radius: 999px; font-size: 0.78rem; font-weight: 600; }

/* ---------- Kartu ---------- */
[class*="st-key-card"] { background: #ffffff; border: 1px solid #bae6fd; border-radius: 22px;
                         padding: 1.3rem 1.5rem; box-shadow: 0 10px 30px rgba(2, 132, 199, 0.08); }
.card-title { font-size: 1.05rem; font-weight: 800; color: #0c4a6e; letter-spacing: -0.01em; }
.card-sub { font-size: 0.84rem; color: #0369a1; opacity: 0.85; margin: 0.15rem 0 0.9rem; }

/* ---------- Kartu angka ---------- */
.kpi { background: #ffffff; border: 1px solid #bae6fd; border-top: 4px solid var(--accent, #0ea5e9);
       border-radius: 18px; padding: 0.95rem 1.2rem; box-shadow: 0 8px 24px rgba(2, 132, 199, 0.08); }
.kpi-blue { --accent: #0ea5e9; } .kpi-deep { --accent: #0369a1; } .kpi-green { --accent: #16a34a; }
.kpi-amber { --accent: #d97706; } .kpi-red { --accent: #dc2626; } .kpi-slate { --accent: #94a3b8; }
.kpi-label { font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: #0369a1; }
.kpi-value { font-size: 2.3rem; font-weight: 800; line-height: 1.15; letter-spacing: -0.03em; color: #0c4a6e; }
.kpi-note { font-size: 0.8rem; color: #0369a1; opacity: 0.8; }

/* ---------- Pil status ---------- */
.pill { display: inline-block; padding: 0.22rem 0.75rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }
.pill-green { background: #dcfce7; color: #166534; } .pill-red { background: #fee2e2; color: #991b1b; }
.pill-amber { background: #fef3c7; color: #92400e; } .pill-blue { background: #e0f2fe; color: #075985; }
.pill-slate { background: #f1f5f9; color: #334155; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #dc2626;
       margin-right: 0.45rem; animation: kedip 1.3s infinite; }
@keyframes kedip { 0% { opacity: 1; } 50% { opacity: 0.2; } 100% { opacity: 1; } }

/* ---------- Langkah ---------- */
.steps { display: flex; gap: 0.7rem; margin: 0.1rem 0 1.1rem; flex-wrap: wrap; }
.step { flex: 1; min-width: 190px; display: flex; align-items: center; gap: 0.7rem; padding: 0.65rem 0.95rem;
        border-radius: 16px; font-size: 0.85rem; font-weight: 700; color: #0369a1;
        background: #ffffff; border: 1px solid #bae6fd; opacity: 0.7; }
.step .num { width: 26px; height: 26px; border-radius: 50%; background: #e0f2fe; color: #0369a1;
             display: flex; align-items: center; justify-content: center; font-size: 0.8rem; flex-shrink: 0; }
.step.on { opacity: 1; border-color: #0ea5e9; box-shadow: 0 6px 18px rgba(14, 165, 233, 0.18); }
.step.on .num { background: #0284c7; color: #ffffff; }
.step.done { opacity: 1; border-color: #86efac; }
.step.done .num { background: #16a34a; color: #ffffff; }

/* ---------- Kondisi kosong dan catatan ---------- */
.empty { border: 1.5px dashed #7dd3fc; border-radius: 22px; padding: 2.4rem 1.2rem; text-align: center;
         background: #f0f9ff; color: #075985; font-size: 0.9rem; }
.empty .ic { width: 58px; height: 58px; border-radius: 50%; background: #e0f2fe; margin: 0 auto 0.8rem;
             display: flex; align-items: center; justify-content: center; font-size: 1.6rem; }
.empty b { display: block; font-size: 1.05rem; margin-bottom: 0.25rem; color: #0c4a6e; }
.note { border-left: 4px solid #0ea5e9; background: #f0f9ff; padding: 0.75rem 1.05rem; border-radius: 10px;
        font-size: 0.85rem; color: #075985; margin-top: 1.1rem; }

/* ---------- Sidebar ---------- */
.side-title { margin: 1.1rem 0 0.2rem; font-size: 0.72rem; font-weight: 800; letter-spacing: 0.09em;
              text-transform: uppercase; color: #0369a1; }

/* ---------- Tombol, unggah, tab ---------- */
.stButton > button, .stDownloadButton > button { width: 100%; border-radius: 12px; font-weight: 700;
    border: 1px solid #7dd3fc; background: #ffffff; color: #0369a1; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: #0284c7; color: #075985; background: #f0f9ff; }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background: #0369a1; color: #ffffff; border: none; box-shadow: 0 6px 16px rgba(3, 105, 161, 0.28); }
.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { background: #075985; color: #ffffff; }
.stButton > button:disabled { opacity: 0.45; box-shadow: none; }
[data-testid="stFileUploaderDropzone"] { border: 1.5px dashed #7dd3fc; border-radius: 16px; background: #f0f9ff; }
[data-testid="stImage"] img { width: 100%; border-radius: 14px; }

[role="tablist"] { gap: 6px !important; padding: 6px; background: #e0f2fe; border-radius: 16px; margin-bottom: 1rem; }
[role="tablist"]::after, [data-baseweb="tab-highlight"], [data-baseweb="tab-border"],
[role="tab"] .react-aria-SelectionIndicator { display: none !important; }
[role="tab"] { height: auto !important; min-height: 42px; padding: 0 1.15rem !important; border-radius: 12px !important;
               font-weight: 700 !important; color: #0369a1 !important; border: none !important; }
[role="tab"][aria-selected="true"], [role="tab"][data-selected] {
    background: #ffffff !important; color: #0369a1 !important; box-shadow: 0 4px 12px rgba(2, 132, 199, 0.18); }
</style>
""", unsafe_allow_html=True)


def kpi(label, value, note="", tone="blue"):
    return (f'<div class="kpi kpi-{tone}"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>')


def pill(text, tone="slate"):
    return f'<span class="pill pill-{tone}">{text}</span>'


def judul(teks, sub=""):
    return f'<div class="card-title">{teks}</div><div class="card-sub">{sub}</div>'


def langkah(keadaan):
    nama = ["Unggah video", "Proses dan deteksi", "Simpan ke laporan"]
    isi = ""
    for i, (n, k) in enumerate(zip(nama, keadaan), 1):
        isi += f'<div class="step {k}"><span class="num">{"✓" if k == "done" else i}</span>{n}</div>'
    return f'<div class="steps">{isi}</div>'


def kosong(ikon, judul_, isi):
    return f'<div class="empty"><div class="ic">{ikon}</div><b>{judul_}</b>{isi}</div>'


def model_tersedia(path):
    return os.path.exists(path) or path.startswith(("yolov8", "yolo11"))


def db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS harian "
                "(tanggal TEXT PRIMARY KEY, kamera INTEGER, nota INTEGER)")
    return con


def simpan(kolom, tanggal, nilai):
    con = db()
    con.execute(f"INSERT INTO harian(tanggal, {kolom}) VALUES(?, ?) "
                f"ON CONFLICT(tanggal) DO UPDATE SET {kolom}=excluded.{kolom}",
                (tanggal, int(nilai)))
    con.commit()
    con.close()


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown('<div class="side-title">Model</div>', unsafe_allow_html=True)
    model_path = st.text_input("File model", "yolov8s.pt",
                               help="yolov8s.pt = model COCO bawaan (diunduh otomatis saat pertama dipakai). "
                                    "Ganti ke best.pt untuk model hasil trainingmu.")
    st.markdown(pill("Model siap", "green") if model_tersedia(model_path)
                else pill("File tidak ditemukan", "red"), unsafe_allow_html=True)

    st.markdown('<div class="side-title">Aturan penghitungan</div>', unsafe_allow_html=True)
    min_detik = st.slider("Minimal terlihat agar dihitung (detik)", 0.5, 10.0, 2.0, 0.5)
    conf = st.slider("Ambang keyakinan deteksi", 0.1, 0.9, 0.3, 0.05)
    lewati = st.selectbox("Proses setiap frame ke-", [1, 2, 3], index=0,
                          help="2 atau 3 lebih cepat tetapi sedikit kurang akurat")

    st.markdown('<div class="side-title">Laporan</div>', unsafe_allow_html=True)
    ambang = st.slider("Batas selisih yang perlu diperiksa (%)", 5, 50, 10)

# ---------- Header ----------
st.markdown(
    '<div class="hero"><div class="hero-top"><div class="logo">🚗</div><div>'
    '<div class="hero-title">Pemantau Pelanggan Cuci Mobil</div>'
    '<div class="hero-sub">Penghitung mobil otomatis berbasis AI dan pembanding nota kasir harian</div>'
    '</div></div>'
    f'<div class="chips"><span class="chip">Model: {html.escape(os.path.basename(model_path))}</span>'
    f'<span class="chip">Dihitung jika terlihat ≥ {min_detik:g} detik</span>'
    f'<span class="chip">Batas selisih: {ambang}%</span></div></div>',
    unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["Hitung dari Video", "Kamera Live", "Banding dengan Nota"])

# ---------- Tab 1: video ----------
with tab1:
    sudah = "hasil" in st.session_state
    st.markdown(langkah(["done", "done", "on"] if sudah else ["on", "off", "off"]), unsafe_allow_html=True)

    with st.container(key="card_upload"):
        st.markdown(judul("Unggah video jalur cuci", "Format MP4, MOV, AVI, atau MKV. "
                          "Rekaman 10 sampai 15 menit sudah cukup untuk uji."), unsafe_allow_html=True)
        kiri, kanan = st.columns([1, 1.7], gap="large")
        with kanan:
            video = st.file_uploader("Pilih file video", type=["mp4", "mov", "avi", "mkv"],
                                     label_visibility="collapsed")
        with kiri:
            tanggal = st.date_input("Tanggal rekaman", datetime.date.today()).isoformat()
            proses_btn = st.button("Hitung mobil", type="primary", disabled=not video)
        if video and proses_btn:
            if not model_tersedia(model_path):
                st.error(f"File model '{model_path}' tidak ditemukan. Taruh best.pt di folder yang sama dengan app.py.")
            else:
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(video.name)[1])
                tmp.write(video.read())
                tmp.close()
                out_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
                out_tmp.close()
                bar = st.progress(0.0, text="Memproses video...")
                try:
                    hasil = hitung_mobil(tmp.name, model_path, out_video=out_tmp.name,
                                         min_detik=min_detik, conf=conf,
                                         lewati=lewati, progress=lambda p: bar.progress(p))
                    with open(out_tmp.name, "rb") as f:
                        hasil["video_bytes"] = f.read()
                    st.session_state["hasil"] = (tanggal, hasil)
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal memproses video: {e}")
                finally:
                    os.unlink(tmp.name)
                    if os.path.exists(out_tmp.name):
                        os.unlink(out_tmp.name)
                bar.empty()

    st.write("")
    if "hasil" in st.session_state:
        tgl, hasil = st.session_state["hasil"]
        durasi = hasil["durasi_detik"]
        laju = hasil["jumlah"] / (durasi / 3600) if durasi else 0
        k = st.columns(4)
        k[0].markdown(kpi("Mobil terhitung", hasil["jumlah"], f"tanggal {tgl}", "blue"), unsafe_allow_html=True)
        k[1].markdown(kpi("Durasi video", f"{durasi:g}", "detik", "deep"), unsafe_allow_html=True)
        k[2].markdown(kpi("Laju", f"{laju:.0f}", "mobil per jam (perkiraan kasar)", "slate"), unsafe_allow_html=True)
        k[3].markdown(kpi("Aturan hitung", f"≥ {min_detik:g} dtk", "waktu minimal terlihat", "slate"),
                      unsafe_allow_html=True)
        st.write("")

        with st.container(key="card_simpan"):
            s1, s2 = st.columns([3, 1.2], vertical_alignment="center")
            s1.markdown(f'<div class="card-title">Simpan {hasil["jumlah"]} mobil untuk tanggal {tgl}?</div>'
                        '<div class="card-sub" style="margin:0">Jumlah ini akan dibandingkan dengan nota kasir di tab ketiga.</div>',
                        unsafe_allow_html=True)
            if s2.button("Simpan ke laporan", type="primary"):
                simpan("kamera", tgl, hasil["jumlah"])
                st.toast("Tersimpan ke laporan harian.")
        st.write("")

        c1, c2 = st.columns([1.15, 1], gap="large")
        with c1:
            with st.container(key="card_frame"):
                st.markdown(judul("Contoh hasil deteksi", "Kotak hijau = sudah dihitung, oranye = belum cukup lama terlihat."),
                            unsafe_allow_html=True)
                if hasil["contoh"] is not None:
                    st.image(cv2.cvtColor(hasil["contoh"], cv2.COLOR_BGR2RGB))
                else:
                    st.caption("Tidak ada mobil terdeteksi untuk dijadikan contoh.")
                with st.expander("Log deteksi mobil"):
                    st.dataframe(pd.DataFrame(hasil["log"], columns=["Detik ke", "ID mobil"]), hide_index=True)
        with c2:
            if hasil.get("video_bytes"):
                with st.container(key="card_video"):
                    st.markdown(judul("Video hasil deteksi", "Putar di sini atau unduh."), unsafe_allow_html=True)
                    st.video(hasil["video_bytes"])
                    st.download_button("Unduh video (.mp4)", hasil["video_bytes"], f"hasil_{tgl}.mp4", "video/mp4")
    else:
        st.markdown(kosong("🎞️", "Belum ada hasil",
                           "Unggah video di atas lalu klik <b style='display:inline;font-size:inherit'>Hitung mobil</b>."),
                    unsafe_allow_html=True)

# ---------- Tab 2: kamera live ----------
with tab2:
    with st.container(key="card_live"):
        st.markdown(judul("Kamera live", "Hubungkan kamera HP (aplikasi IP Webcam di Android, satu Wi-Fi/hotspot) "
                          "atau pakai webcam laptop."), unsafe_allow_html=True)
        a, b = st.columns(2, gap="large")
        tgl_live = a.date_input("Tanggal pencatatan", datetime.date.today(), key="tl").isoformat()
        sumber_opsi = b.radio("Sumber kamera", ["IP Camera HP (URL)", "Webcam Laptop (0)"], horizontal=True)
        if sumber_opsi == "IP Camera HP (URL)":
            sumber = st.text_input("URL stream IP Camera", "http://192.168.1.10:8080/video",
                                   help="Buka aplikasi IP Webcam di HP > Start server > masukkan alamat IPv4 + /video")
        else:
            sumber = 0

        col_start, col_stop, col_status = st.columns([1, 1, 1], vertical_alignment="center")
        if col_start.button("Mulai live", type="primary"):
            st.session_state["live_running"] = True
        if col_stop.button("Stop live"):
            st.session_state["live_running"] = False
        berjalan = st.session_state.get("live_running", False)
        col_status.markdown(
            '<span class="pill pill-red"><span class="dot"></span>LIVE</span>' if berjalan
            else pill("STANDBY", "slate"), unsafe_allow_html=True)

    st.write("")
    metrik_live = st.empty()
    frame_live = st.empty()

    if berjalan:
        if not model_tersedia(model_path):
            st.error(f"File model '{model_path}' tidak ditemukan. Taruh best.pt di folder yang sama dengan app.py.")
            st.session_state["live_running"] = False
        else:
            try:
                for frame_bgr, jml, log_live in hitung_mobil_live(
                    sumber, model_path, min_detik=min_detik, conf=conf, lewati=lewati
                ):
                    if not st.session_state.get("live_running", False):
                        break
                    st.session_state["live_jumlah"] = jml
                    metrik_live.markdown(kpi("Mobil terhitung", jml, tgl_live, "blue"), unsafe_allow_html=True)
                    frame_live.image(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB), channels="RGB")
            except Exception as e:
                st.error(f"Gagal membuka kamera live: {e}")
                st.session_state["live_running"] = False

    if "live_jumlah" in st.session_state and not st.session_state.get("live_running", False):
        metrik_live.markdown(kpi("Hasil terakhir", st.session_state["live_jumlah"], tgl_live, "deep"),
                             unsafe_allow_html=True)
        if st.button("Simpan hasil live ini untuk tanggal tersebut", type="primary"):
            simpan("kamera", tgl_live, st.session_state["live_jumlah"])
            st.toast("Tersimpan.")
    elif not berjalan:
        frame_live.markdown(kosong("📡", "Kamera belum aktif",
                                   "Masukkan sumber kamera lalu klik <b style='display:inline;font-size:inherit'>Mulai live</b>."),
                            unsafe_allow_html=True)


# ---------- Tab 3: banding dengan nota ----------
def status(r):
    if pd.isna(r["kamera"]) or pd.isna(r["nota"]):
        return "Data belum lengkap"
    if r["kamera"] == 0:
        return "Cek ulang: nota > kamera" if r["nota"] > 0 else "Wajar"
    if r["selisih_persen"] > ambang:
        return "PERIKSA: kamera > nota"
    if r["selisih_persen"] < -ambang:
        return "Cek ulang: nota > kamera"
    return "Wajar"


def warnai(v):
    if v == "Wajar":
        c = ("#dcfce7", "#166534")
    elif v.startswith("PERIKSA"):
        c = ("#fee2e2", "#991b1b")
    elif v.startswith("Cek"):
        c = ("#fef3c7", "#92400e")
    else:
        c = ("#e0f2fe", "#075985")
    return f"background-color:{c[0]};color:{c[1]};font-weight:700"


with tab3:
    with st.container(key="card_nota"):
        st.markdown(judul("Input nota kasir harian", "Isi jumlah transaksi per hari untuk dibandingkan dengan hitungan kamera."),
                    unsafe_allow_html=True)
        c1, c2, c3 = st.columns([2, 2, 1.2], vertical_alignment="bottom", gap="large")
        tgl_nota = c1.date_input("Tanggal nota", datetime.date.today(), key="tn").isoformat()
        jml_nota = c2.number_input("Jumlah nota/transaksi hari itu", min_value=0, step=1)
        if c3.button("Simpan nota", type="primary"):
            simpan("nota", tgl_nota, jml_nota)
            st.toast("Nota tersimpan.")
    st.write("")

    df = pd.read_sql("SELECT * FROM harian ORDER BY tanggal", db())
    if df.empty:
        st.markdown(kosong("📊", "Belum ada data",
                           "Hitung mobil dari video (atau kamera live) dan isi jumlah nota kasir."),
                    unsafe_allow_html=True)
    else:
        lengkap = df.dropna().copy()
        df["selisih"] = df["kamera"] - df["nota"]
        df["selisih_persen"] = (df["selisih"] / df["kamera"].where(df["kamera"] > 0) * 100).round(1)
        df["status"] = df.apply(status, axis=1)
        perlu = int(df["status"].str.startswith("PERIKSA").sum())

        k = st.columns(4)
        k[0].markdown(kpi("Hari tercatat", len(df), "di database", "deep"), unsafe_allow_html=True)
        k[1].markdown(kpi("Total mobil (kamera)", int(df["kamera"].fillna(0).sum()), "semua hari", "blue"),
                      unsafe_allow_html=True)
        k[2].markdown(kpi("Total nota kasir", int(df["nota"].fillna(0).sum()), "semua hari", "blue"),
                      unsafe_allow_html=True)
        k[3].markdown(kpi("Perlu diperiksa", perlu, f"selisih lebih dari {ambang}%", "red" if perlu else "green"),
                      unsafe_allow_html=True)
        st.write("")

        tampil = df.rename(columns={"tanggal": "Tanggal", "kamera": "Kamera", "nota": "Nota",
                                    "selisih": "Selisih", "selisih_persen": "Selisih (%)", "status": "Status"})
        gaya = tampil.style.format({"Kamera": "{:.0f}", "Nota": "{:.0f}", "Selisih": "{:+.0f}",
                                    "Selisih (%)": "{:+.1f}"}, na_rep="-")
        gaya = (gaya.map if hasattr(gaya, "map") else gaya.applymap)(warnai, subset=["Status"])

        t1, t2 = st.columns([1.45, 1], gap="large")
        with t1:
            with st.container(key="card_tabel"):
                st.markdown(judul("Laporan harian", "Status dihitung dari selisih kamera dan nota."),
                            unsafe_allow_html=True)
                st.dataframe(gaya, hide_index=True)
                st.download_button("Unduh laporan (CSV)", tampil.to_csv(index=False).encode("utf-8"),
                                   "laporan_harian.csv", "text/csv")
        with t2:
            with st.container(key="card_grafik"):
                st.markdown(judul("Kamera vs nota", "Hanya hari dengan data lengkap."), unsafe_allow_html=True)
                if not lengkap.empty:
                    data = (lengkap.set_index("tanggal")[["kamera", "nota"]]
                            .rename(columns={"kamera": "Kamera", "nota": "Nota kasir"}))
                    try:
                        st.bar_chart(data, color=["#0284c7", "#7dd3fc"], stack=False)
                    except TypeError:
                        st.bar_chart(data)
                else:
                    st.caption("Belum ada hari dengan data lengkap.")

    st.markdown('<div class="note">Selisih antara kamera dan nota hanyalah <b>indikasi untuk ditinjau pemilik</b>, '
                'bukan bukti kecurangan. Penyebab lain bisa ada, misalnya cuci gratis, mobil karyawan, '
                'atau kesalahan deteksi.</div>', unsafe_allow_html=True)
