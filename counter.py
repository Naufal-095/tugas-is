"""Penghitung mobil unik dari video: YOLO (deteksi) + ByteTrack (ID) + aturan durasi."""
import cv2
from ultralytics import YOLO


def hitung_mobil(video_path, model_path="best.pt", out_video=None, min_detik=2.0,
                 crop=None, kelas_nama=("car", "bus", "truck"), conf=0.3,
                 lewati=1, progress=None):
    """
    min_detik : ID baru dihitung sebagai mobil kalau terlihat minimal sekian detik
                (menyaring deteksi sesaat / salah deteksi).
    crop      : (x1, y1, x2, y2) untuk memotong frame ke jalur cuci saja, atau None.
    lewati    : proses setiap frame ke-N saja (2 = dua kali lebih cepat, sedikit kurang akurat).
    progress  : fungsi(p) dengan p 0..1, untuk progress bar.
    """
    model = YOLO(model_path)
    ids = [i for i, n in model.names.items() if str(n).lower() in kelas_nama]
    if not ids:
        raise ValueError(f"Kelas {kelas_nama} tidak ada di model. Kelas model: {model.names}")

    cap = cv2.VideoCapture(video_path)
    ok, f0 = cap.read()
    if not ok:
        raise ValueError("Video tidak bisa dibaca.")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    if crop:
        x0, y0, x1c, y1c = crop
        w, h = x1c - x0, y1c - y0
    else:
        h, w = f0.shape[:2]
    out = None
    if out_video:
        out = cv2.VideoWriter(out_video, cv2.VideoWriter_fourcc(*"avc1"), fps / lewati, (w, h))
        if not out.isOpened():
            out = cv2.VideoWriter(out_video, cv2.VideoWriter_fourcc(*"mp4v"), fps / lewati, (w, h))

    terlihat, pertama, dihitung = {}, {}, {}
    contoh, n = None, 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        n += 1
        if progress and n % 30 == 0:
            progress(min(n / total, 1.0))
        if lewati > 1 and n % lewati:
            continue
        if crop:
            frame = frame[y0:y1c, x0:x1c]

        r = model.track(frame, persist=True, tracker="bytetrack.yaml",
                        classes=ids, conf=conf, verbose=False)[0]
        if r.boxes.id is not None:
            for box, tid in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.id.int().cpu().tolist()):
                terlihat[tid] = terlihat.get(tid, 0) + 1
                pertama.setdefault(tid, round(n / fps, 1))
                if tid not in dihitung and terlihat[tid] * lewati / fps >= min_detik:
                    dihitung[tid] = pertama[tid]
                x1, y1, x2, y2 = map(int, box)
                warna = (0, 200, 0) if tid in dihitung else (0, 165, 255)
                cv2.rectangle(frame, (x1, y1), (x2, y2), warna, 2)
                cv2.putText(frame, f"ID {tid}", (x1, max(y1 - 6, 15)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, warna, 2)

        cv2.putText(frame, f"Mobil: {len(dihitung)}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
        if contoh is None and n >= total // 2 and r.boxes.id is not None:
            contoh = frame.copy()
        if out is not None:
            out.write(frame)

    cap.release()
    if out is not None:
        out.release()
    if progress:
        progress(1.0)
    return {
        "jumlah": len(dihitung),
        "log": sorted((t, i) for i, t in dihitung.items()),   # (detik pertama terlihat, id)
        "durasi_detik": round(n / fps, 1),
        "contoh": contoh,                                     # frame BGR beranotasi, bisa None
    }


def hitung_mobil_live(source, model_path="best.pt", min_detik=2.0,
                      kelas_nama=("car", "bus", "truck"), conf=0.3, lewati=1):
    """Generator frame-by-frame untuk kamera live (webcam index int atau URL IP Camera/RTSP)."""
    import time

    model = YOLO(model_path)
    ids = [i for i, n in model.names.items() if str(n).lower() in kelas_nama]
    if not ids:
        raise ValueError(f"Kelas {kelas_nama} tidak ada di model. Kelas model: {model.names}")

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise ValueError("Kamera / stream tidak bisa dibuka. Pastikan URL atau webcam benar dan satu jaringan.")

    terlihat, pertama, dihitung = {}, {}, {}
    mulai = time.time()
    n = 0

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            n += 1
            if lewati > 1 and n % lewati:
                continue

            sekarang = time.time()
            r = model.track(frame, persist=True, tracker="bytetrack.yaml",
                            classes=ids, conf=conf, verbose=False)[0]
            if r.boxes.id is not None:
                for box, tid in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.id.int().cpu().tolist()):
                    if tid not in pertama:
                        pertama[tid] = sekarang
                    terlihat[tid] = sekarang - pertama[tid]
                    if tid not in dihitung and terlihat[tid] >= min_detik:
                        dihitung[tid] = round(sekarang - mulai, 1)
                    x1, y1, x2, y2 = map(int, box)
                    warna = (0, 200, 0) if tid in dihitung else (0, 165, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), warna, 2)
                    cv2.putText(frame, f"ID {tid}", (x1, max(y1 - 6, 15)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, warna, 2)

            cv2.putText(frame, f"Mobil: {len(dihitung)}", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
            yield frame, len(dihitung), sorted((t, i) for i, t in dihitung.items())
    finally:
        cap.release()
