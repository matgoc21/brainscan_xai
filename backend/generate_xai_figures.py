import argparse
import csv
import io
import json
import os
from pathlib import Path

import django
from PIL import Image

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from xai_api.xai_service import CLASSES, generate_gradcam_and_predict

BACKEND_DIR = Path(__file__).resolve().parent
TESTING_DIR = Path("/app/dataset/archive/Testing")
DEFAULT_CSV = BACKEND_DIR / "test_results_focal_v2.csv"
OUTPUT_DIR = BACKEND_DIR / "rys07"


def load_records(csv_path: Path):
    if csv_path.is_file():
        records = []
        with csv_path.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                records.append(
                    {
                        "image": row["image"],
                        "actual_class": row["actual_class"],
                        "predicted_class": row["predicted_class"],
                        "confidence_percent": float(row["confidence_percent"]),
                        "correct": str(row["correct"]).strip().lower() == "true",
                    }
                )
        return records

    # Fallback: szybkie wyznaczenie predykcji bez pliku CSV (co 4. plik dla przyspieszenia)
    print(f"Nie znaleziono {csv_path}, skanowanie {TESTING_DIR}...")
    records = []
    for cls in CLASSES:
        cls_dir = TESTING_DIR / cls
        for img_path in sorted(cls_dir.iterdir())[::4]:
            if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            with img_path.open("rb") as f:
                res = generate_gradcam_and_predict(f)
            records.append(
                {
                    "image": str(img_path.relative_to(TESTING_DIR)),
                    "actual_class": cls,
                    "predicted_class": res["prediction"],
                    "confidence_percent": float(res["confidence"]),
                    "correct": res["prediction"] == cls,
                }
            )
    return records


def save_pair(rel_image_path: str, prefix: str, alpha: float, out_dir: Path):
    img_path = TESTING_DIR / rel_image_path
    with img_path.open("rb") as f:
        result = generate_gradcam_and_predict(f)
        f.seek(0)
        orig_img = Image.open(f).convert("RGB")

    heatmap_bytes = result["heatmap_file"].read()
    heatmap_img = Image.open(io.BytesIO(heatmap_bytes)).convert("RGB")
    overlay_img = Image.blend(orig_img, heatmap_img, alpha=alpha)

    orig_file = out_dir / f"{prefix}_orig.png"
    cam_file = out_dir / f"{prefix}_cam.png"
    orig_img.save(orig_file, format="PNG")
    overlay_img.save(cam_file, format="PNG")

    return {
        "source_image": rel_image_path,
        "resolution": f"{orig_img.width}x{orig_img.height}",
        "orig_file": orig_file.name,
        "cam_file": cam_file.name,
        "predicted_class": result["prediction"],
        "confidence_percent": result["confidence"],
        "probabilities": result["probabilities"],
    }


def main():
    parser = argparse.ArgumentParser(description="Generuje pary MRI + Grad-CAM do rozdziału 7.2.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--out", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--alpha", type=float, default=0.50, help="Przezroczystość mapy ciepła.")
    parser.add_argument(
        "--pick",
        type=int,
        default=0,
        help="Indeks kandydata (0 = pierwszy wybrany; zwiększ do 1, 2... jeśli chcesz inny przekrój).",
    )
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    records = load_records(args.csv)

    # Preferujemy obrazy co najmniej 256 px dla ostrości druku
    def has_good_resolution(rec):
        p = TESTING_DIR / rec["image"]
        if not p.is_file():
            return False
        with Image.open(p) as im:
            return min(im.size) >= 256

    metadata = {"fig_7_2_correct": {}, "fig_7_3_errors": []}

    # 1. Rys. 7.2: po jednym reprezentatywnym, poprawnym przykładzie dla każdej z 4 klas
    for cls in CLASSES:
        candidates = [
            r for r in records
            if r["actual_class"] == cls and r["correct"] and r["confidence_percent"] >= 95.0
        ]
        candidates.sort(key=lambda r: r["confidence_percent"], reverse=True)
        sharp = [r for r in candidates[:40] if has_good_resolution(r)] or candidates
        chosen = sharp[min(args.pick, len(sharp) - 1)]

        info = save_pair(chosen["image"], f"fig72_{cls}", args.alpha, args.out)
        info["actual_class"] = cls
        metadata["fig_7_2_correct"][cls] = info
        print(
            f"[Rys. 7.2] {cls:10s} -> pred={info['predicted_class']} "
            f"({info['confidence_percent']}%) | {info['source_image']} | {info['resolution']}"
        )

    # 2. Rys. 7.3: przypadek A (pomyłka glioma <-> meningioma) i przypadek B (niska pewność / błąd)
    errors = [r for r in records if not r["correct"]]

    gm_errors = [
        r for r in errors
        if {r["actual_class"], r["predicted_class"]} == {"glioma", "meningioma"}
    ]
    gm_errors.sort(key=lambda r: r["confidence_percent"])  # najpierw przypadki najbardziej niejednoznaczne
    gm_sharp = [r for r in gm_errors[:30] if has_good_resolution(r)] or gm_errors

    other_errors = [r for r in errors if r not in gm_errors]
    other_errors.sort(key=lambda r: r["confidence_percent"])
    other_sharp = [r for r in other_errors[:30] if has_good_resolution(r)] or other_errors

    selected_errors = []
    if gm_sharp:
        selected_errors.append(("fig73_err1_gm", gm_sharp[min(args.pick, len(gm_sharp) - 1)]))
    if other_sharp:
        selected_errors.append(("fig73_err2_ambig", other_sharp[min(args.pick, len(other_sharp) - 1)]))

    for prefix, chosen in selected_errors:
        info = save_pair(chosen["image"], prefix, args.alpha, args.out)
        info["actual_class"] = chosen["actual_class"]
        metadata["fig_7_3_errors"].append(info)
        print(
            f"[Rys. 7.3] actual={chosen['actual_class']:10s} -> pred={info['predicted_class']:10s} "
            f"({info['confidence_percent']}%) | probs={info['probabilities']} | {info['source_image']}"
        )

    meta_path = args.out / "metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nZapisano obrazy oraz metadane w: {args.out}")


if __name__ == "__main__":
    main()