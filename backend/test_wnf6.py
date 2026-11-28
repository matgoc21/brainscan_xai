import argparse
import hashlib
import json
import mimetypes
import os
import platform
import statistics
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def encode_multipart(fields: dict, file_field: str, file_path: Path):
    boundary = f"----BrainScanBenchmark{uuid.uuid4().hex}"
    lines = []

    for key, value in fields.items():
        lines.append(f"--{boundary}\r\n".encode("utf-8"))
        lines.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
        lines.append(f"{value}\r\n".encode("utf-8"))

    content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    file_bytes = file_path.read_bytes()

    lines.append(f"--{boundary}\r\n".encode("utf-8"))
    lines.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode(
            "utf-8"
        )
    )
    lines.append(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
    lines.append(file_bytes)
    lines.append(b"\r\n")
    lines.append(f"--{boundary}--\r\n".encode("utf-8"))

    body = b"".join(lines)
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    return body, headers


def api_json_request(url: str, method: str = "GET", payload: dict | None = None, token: str | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        return resp.status, json.loads(raw.decode("utf-8")) if raw else None


def collect_sample_images(testing_dir: Path, count: int) -> list[Path]:
    classes = ["glioma", "meningioma", "notumor", "pituitary"]
    per_class = []
    for cls in classes:
        cls_dir = testing_dir / cls
        if cls_dir.is_dir():
            files = sorted(
                [p for p in cls_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
            )
            per_class.append(files)

    selected = []
    idx = 0
    while len(selected) < count and any(idx < len(lst) for lst in per_class):
        for lst in per_class:
            if idx < len(lst) and len(selected) < count:
                selected.append(lst[idx])
        idx += 1

    if not selected:
        raise FileNotFoundError(f"Nie znaleziono obrazów JPG/PNG w katalogu: {testing_dir}")
    return selected


def upload_scan(base_url: str, token: str, patient_id: str, image_path: Path):
    body, headers = encode_multipart({"patient_identifier": patient_id}, "image", image_path)
    headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{base_url}/api/scans/", data=body, headers=headers, method="POST")

    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        elapsed = time.perf_counter() - start
        data = json.loads(resp.read().decode("utf-8"))
        return elapsed, resp.status, data


def download_bytes(base_url: str, url: str) -> bytes:
    full_url = url if url.startswith("http") else f"{base_url}{url}"
    with urllib.request.urlopen(full_url, timeout=30) as resp:
        return resp.read()


def main():
    parser = argparse.ArgumentParser(description="Benchmark wydajności (WNF-6) i determinizmu (WNF-7).")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Adres bazowy API")
    parser.add_argument("--username", required=True, help="Login konta lekarza")
    parser.add_argument("--password", required=True, help="Hasło konta lekarza")
    parser.add_argument("--testing-dir", default="/app/dataset/archive/Testing", help="Katalog ze skanami Testing")
    parser.add_argument("--count", type=int, default=24, help="Liczba mierzonych żądań POST /api/scans/")
    parser.add_argument("--output", default="benchmark_wnf6_results.json", help="Plik wyjściowy JSON")
    parser.add_argument("--keep", action="store_true", help="Nie usuwaj utworzonych badań testowych po zakończeniu")
    args = parser.parse_args()

    base_url = args.base_url.rstrip("/")
    print(f"[1/4] Logowanie do {base_url} jako '{args.username}'...")
    _, tokens = api_json_request(
        f"{base_url}/api/token/",
        method="POST",
        payload={"username": args.username, "password": args.password},
    )
    access_token = tokens["access"]
    refresh_token = tokens["refresh"]

    images = collect_sample_images(Path(args.testing_dir), args.count)
    created_ids = []
    bench_patient_id = f"BENCH-{uuid.uuid4().hex[:6].upper()}"

    try:
        # 1 żądanie rozgrzewkowe (wyłączone ze statystyk głównych)
        print("[2/4] Żądanie rozgrzewkowe...")
        warm_time, _, warm_data = upload_scan(base_url, access_token, bench_patient_id, images[0])
        created_ids.append(warm_data["id"])
        print(f"      Czas rozgrzewkowy: {warm_time:.3f} s")

        # Główna seria pomiarowa WNF-6
        print(f"[3/4] Pomiar {len(images)} żądań POST /api/scans/ (CPU end-to-end)...")
        timings = []
        for i, img_path in enumerate(images, start=1):
            elapsed, status_code, data = upload_scan(base_url, access_token, bench_patient_id, img_path)
            created_ids.append(data["id"])
            timings.append(elapsed)
            print(
                f"      [{i:02d}/{len(images)}] {img_path.parent.name}/{img_path.name} -> "
                f"{data['predicted_class']} ({data['confidence_percent']}%) | {elapsed:.3f} s (HTTP {status_code})"
            )

        sorted_times = sorted(timings)
        p95_idx = min(len(sorted_times) - 1, int(0.95 * len(sorted_times)))

        # Test determinizmu WNF-7 (5 powtórzeń na tym samym skanie przez HTTP)
        print("[4/4] Test determinizmu XAI (5 powtórzeń tego samego skanu przez HTTP)...")
        det_hashes = []
        det_preds = []
        for _ in range(5):
            _, _, det_data = upload_scan(base_url, access_token, bench_patient_id, images[0])
            created_ids.append(det_data["id"])
            heatmap_bytes = download_bytes(base_url, det_data["heatmap_image"])
            det_hashes.append(hashlib.sha256(heatmap_bytes).hexdigest())
            det_preds.append((det_data["predicted_class"], det_data["confidence_percent"]))

        deterministic_ok = len(set(det_hashes)) == 1 and len(set(det_preds)) == 1

        report = {
            "base_url": base_url,
            "platform": platform.platform(),
            "processor": platform.processor() or os.uname().machine,
            "cpu_count": os.cpu_count(),
            "sample_count": len(timings),
            "warmup_seconds": round(warm_time, 4),
            "min_seconds": round(min(timings), 4),
            "mean_seconds": round(statistics.mean(timings), 4),
            "median_seconds": round(statistics.median(timings), 4),
            "p95_seconds": round(sorted_times[p95_idx], 4),
            "max_seconds": round(max(timings), 4),
            "wnf6_under_3s_all": max(timings) < 3.0,
            "wnf6_under_3s_p95": sorted_times[p95_idx] < 3.0,
            "wnf7_determinism_passed": deterministic_ok,
            "wnf7_heatmap_sha256": det_hashes[0],
        }

        Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

        print("\n=== PODSUMOWANIE BENCHMARKU (WNF-4, WNF-6, WNF-7) ===")
        print(json.dumps(report, indent=2, ensure_ascii=False))

    finally:
        if not args.keep and created_ids:
            print(f"\nCzyszczenie {len(created_ids)} badań testowych...")
            for scan_id in created_ids:
                try:
                    api_json_request(
                        f"{base_url}/api/scans/{scan_id}/",
                        method="DELETE",
                        token=access_token,
                    )
                except urllib.error.HTTPError:
                    pass

        # Wylogowanie z unieważnieniem tokenu refresh
        try:
            api_json_request(
                f"{base_url}/api/token/blacklist/",
                method="POST",
                payload={"refresh": refresh_token},
            )
        except urllib.error.HTTPError:
            pass


if __name__ == "__main__":
    main()