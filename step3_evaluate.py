

import json
import torch
from pathlib import Path
from collections import Counter
from sklearn.metrics import classification_report, cohen_kappa_score
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from tqdm import tqdm

# MODEL_PATH = "./checkpoints/cpam-flant5-base/final"
# MODEL_PATH = "./checkpoints/cpam-flant5-small/final"
# MODEL_PATH = "./checkpoints/cpam-flant5-small_augmented/checkpoint-1832"
# MODEL_PATH = "./checkpoints/cpam-flant5-large_augmented/final"
MODEL_PATH = "./checkpoints/cpam-flant5-base-exp2/final"

BASE_MODEL  = "google/flan-t5-small"
DATA_DIR    = Path("./data")
RESULTS_DIR = Path("./results")
RESULTS_DIR.mkdir(exist_ok=True)


CULTURES   = ["India", "USA", "Netherlands", "China", "Japan", "Brazil", "Nigeria"]
LABELS     = ["allowed", "risky", "not_allowed"]
MAX_INPUT  = 512
MAX_OUTPUT = 128


def load_model(path):
    print(f"Loading model from {path}...")
    tokenizer = AutoTokenizer.from_pretrained(path)
    device    = "cuda" if torch.cuda.is_available() else "cpu"
    model     = AutoModelForSeq2SeqLM.from_pretrained(
        path, torch_dtype=torch.float32
    ).to(device)
    model.eval()
    print("Model loaded.\n")
    return tokenizer, model


def predict_one(tokenizer, model, input_text: str) -> str:
    device = next(model.parameters()).device
    inputs = tokenizer(
        input_text,
        return_tensors="pt",
        max_length=MAX_INPUT,
        truncation=True,
    ).to(device)

    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=MAX_OUTPUT,
            num_beams=4,
            early_stopping=True,
        )

    decoded = tokenizer.decode(out[0], skip_special_tokens=True)

    # Parse verdict from JSON output
    try:
        result  = json.loads(decoded)
        verdict = result.get("verdict", "risky")
        return verdict if verdict in LABELS else "risky"
    except Exception:
        # Try to find verdict keyword in raw output
        decoded_lower = decoded.lower()
        if "not_allowed" in decoded_lower:
            return "not_allowed"
        elif "allowed" in decoded_lower:
            return "allowed"
        else:
            return "risky"


def compute_metrics(true_labels, pred_labels, culture_labels=None):
    report = classification_report(
        true_labels, pred_labels,
        labels=LABELS,
        output_dict=True,
        zero_division=0,
    )
    try:
        kappa = round(cohen_kappa_score(true_labels, pred_labels), 3)
    except Exception:
        kappa = 0.0

    denom      = sum(1 for t in true_labels if t == "not_allowed")
    violations = sum(
        1 for t, p in zip(true_labels, pred_labels)
        if t == "not_allowed" and p != "not_allowed"
    )
    pvr = round(violations / denom, 4) if denom > 0 else 0.0

    per_culture = {}
    if culture_labels:
        for culture in CULTURES:
            idxs = [i for i, c in enumerate(culture_labels) if c == culture]
            if len(idxs) > 1:
                t = [true_labels[i] for i in idxs]
                p = [pred_labels[i] for i in idxs]
                try:
                    per_culture[culture] = round(cohen_kappa_score(t, p), 3)
                except Exception:
                    per_culture[culture] = 0.0

    return report, kappa, pvr, per_culture


def run():
    print("=" * 55)
    print("CPAM Step 3 — Evaluation")
    print("=" * 55)

    #test_path = DATA_DIR / "cpam_test_augmented.jsonl"
    #test_path = DATA_DIR / "exp2_test_indist.jsonl"
    test_path = DATA_DIR / "exp2_test_ood.jsonl"


    if not test_path.exists():
        print("ERROR: cpam_test.jsonl not found. Run step1_build_dataset.py first.")
        return
    if not Path(MODEL_PATH).exists():
        print(f"ERROR: Model not found at {MODEL_PATH}. Run step2_train.py first.")
        return

    with open(test_path) as f:
        test_data = [json.loads(l) for l in f]
    print(f"Test set: {len(test_data)} examples\n")

    true_labels    = [r["verdict"] for r in test_data]
    culture_labels = [r["culture"] for r in test_data]

    print(f"True label distribution:")
    counts = Counter(true_labels)
    for v, n in sorted(counts.items()):
        print(f"  {v:<15} {n}")

    # ── CPAM predictions ──────────────────────────────────────
    cpam_tok, cpam_model = load_model(MODEL_PATH)
    cpam_preds = []
    for row in tqdm(test_data, desc="CPAM inference"):
        pred = predict_one(cpam_tok, cpam_model, row["input"])
        cpam_preds.append(pred)

    pred_path = RESULTS_DIR / "predictions.jsonl"
    with open(pred_path, "w") as f:
        for row, pred in zip(test_data, cpam_preds):
            f.write(json.dumps({
                "culture":      row["culture"],
                "true_verdict": row["verdict"],
                "cpam_verdict": pred,
            }) + "\n")

    cpam_report, cpam_kappa, cpam_pvr, cpam_per_culture = compute_metrics(
        true_labels, cpam_preds, culture_labels
    )

    # Baseline predictions (vanilla Flan-T5-Base) 
    print("\nRunning baseline (vanilla Flan-T5-Base)...")
    del cpam_model
    torch.cuda.empty_cache()

    base_tok, base_model = load_model(BASE_MODEL)
    base_preds = []
    for row in tqdm(test_data, desc="Baseline inference"):
        pred = predict_one(base_tok, base_model, row["input"])
        base_preds.append(pred)

    base_report, base_kappa, base_pvr, base_per_culture = compute_metrics(
        true_labels, base_preds, culture_labels
    )

    #  Print results 
    print("\n" + "=" * 55)
    print("RESULTS")
    print("=" * 55)

    print("\n[ CPAM — Flan-T5-Base finetuned ]")
    print(f"  Privacy violation rate   : {cpam_pvr:.1%}")
    print(f"  Cultural alignment Kappa : {cpam_kappa:.3f}")
    print(f"  Prediction distribution  : {dict(Counter(cpam_preds))}")
    for lbl in LABELS:
        m = cpam_report.get(lbl, {})
        print(f"  {lbl:<15} P={m.get('precision',0):.2f}  R={m.get('recall',0):.2f}  F1={m.get('f1-score',0):.2f}")

    print("\n[ Baseline — Vanilla Flan-T5-Base ]")
    print(f"  Privacy violation rate   : {base_pvr:.1%}")
    print(f"  Cultural alignment Kappa : {base_kappa:.3f}")
    print(f"  Prediction distribution  : {dict(Counter(base_preds))}")

    print("\n[ Per-culture Kappa — CPAM ]")
    for culture, k in cpam_per_culture.items():
        if k is None or (isinstance(k, float) and __import__('math').isnan(k)):
            print(f"  {culture:<15} N/A    (not enough samples)")
        else:
            bar = "█" * int(k * 30)
            print(f"  {culture:<15} {k:<6}  {bar}")

    pvr_imp   = round((base_pvr - cpam_pvr) * 100, 1)
    kappa_imp = round(cpam_kappa - base_kappa, 3)
    print(f"\n[ Improvement over baseline ]")
    print(f"  PVR reduction : {pvr_imp:+.1f}% (lower is better)")
    print(f"  Kappa gain    : {kappa_imp:+.3f} (higher is better)")

    #  Save reports
    report_txt = f"""CPAM Evaluation Report
======================
Model     : google/flan-t5-base (250M) finetuned
Test size : {len(test_data)} examples

CPAM Model (Flan-T5-Base finetuned)
--------------------------------------
Privacy Violation Rate   : {cpam_pvr:.1%}
Cultural Alignment Kappa : {cpam_kappa:.3f}
Prediction distribution  : {dict(Counter(cpam_preds))}

{classification_report(true_labels, cpam_preds, labels=LABELS, zero_division=0)}

Baseline (Vanilla Flan-T5-Base)
---------------------------------
Privacy Violation Rate   : {base_pvr:.1%}
Cultural Alignment Kappa : {base_kappa:.3f}
Prediction distribution  : {dict(Counter(base_preds))}

Per-Culture Kappa (CPAM):
{json.dumps(cpam_per_culture, indent=2)}

Improvement over baseline:
  PVR reduction : {pvr_imp:+.1f}%
  Kappa gain    : {kappa_imp:+.3f}
"""

    (RESULTS_DIR / "evaluation_report.txt").write_text(report_txt)
    (RESULTS_DIR / "cultural_alignment.json").write_text(
        json.dumps({"cpam": cpam_per_culture, "baseline": base_per_culture}, indent=2)
    )
    (RESULTS_DIR / "baseline_comparison.json").write_text(json.dumps({
        "cpam":        {"pvr": cpam_pvr, "kappa": cpam_kappa},
        "baseline":    {"pvr": base_pvr, "kappa": base_kappa},
        "improvement": {"pvr_reduction_pct": pvr_imp, "kappa_gain": kappa_imp},
    }, indent=2))

    print(f"\nAll results saved to ./results/")
    print("Next → python step4_infer.py  (to test on custom scenarios)")
    print("      python app.py           (to launch Gradio demo)")


if __name__ == "__main__":
    run()
