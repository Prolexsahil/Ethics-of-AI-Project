# CPAM — Culturally-Aware Privacy Norm Detection
**M.Tech Project · 2024–25**
Team: Sahil Gawande · Sarthak Patil · Madhav Raj Verma · Krudant Randai
Model: `google/flan-t5-base` (250M) — full finetuning, no LoRA

---

## What was fixed in this version

| Issue | Fix |
|-------|-----|
| Wrong prompt format (LLaMA `[INST]`) | Clean Flan-T5 plain-text format |
| 79% generic reasoning | Only real cultural norms — no fallback |
| 81% confidence=60 | Fixed by fixing norm lookup |
| 88% class imbalance | Oversampling minority classes to 65% of majority |
| Model too large (2B) for 3.7k samples | Switched to 250M Flan-T5-Base |
| fp16/bf16 gradient crashes | T5 runs stable in float32 |

---

## Files

```
cpam/
├── README.md                  ← you are here
├── requirements.txt           ← pip dependencies
├── step1_build_dataset.py     ← build + fix dataset
├── step2_train.py             ← train Flan-T5-Base
├── step3_evaluate.py          ← compute all metrics
├── step4_infer.py             ← test on custom scenarios
└── app.py                     ← Gradio demo
```

Auto-created when running:
```
data/          ← dataset files
checkpoints/   ← saved model
results/       ← evaluation outputs
```

---

## Setup

```bash
# 1. Install torch
pip install torch==2.5.0+cu118 --index-url https://download.pytorch.org/whl/cu118

# 2. Install everything else
pip install -r requirements.txt

# 3. No HuggingFace login needed — all models are open
```

---

## Run order

```bash
python step1_build_dataset.py    # ~5 min  — builds balanced dataset
python step2_train.py            # ~15 min — trains Flan-T5-Base
python step3_evaluate.py         # ~10 min — computes metrics
python step4_infer.py            # ~1 min  — test on sample scenarios
python app.py                    # instant — Gradio demo
```

---

## Expected training loss curve

```
epoch 1:  loss ~2.5  eval_loss ~1.8
epoch 3:  loss ~1.2  eval_loss ~0.9
epoch 5:  loss ~0.7  eval_loss ~0.6
epoch 10: loss ~0.3  eval_loss ~0.4
```

If eval_loss stops improving for 3 epochs — early stopping kicks in automatically.

---

## Demo

```bash
python app.py
# open http://localhost:7860

# For public link on demo day:
# change share=False to share=True in app.py
```

---

## References

- Shao et al. (2024). PrivacyLens. NeurIPS.
- Nissenbaum (2004). Privacy as contextual integrity. Washington Law Review.
- Hofstede (2001). Culture's Consequences. Sage.
- Trepte et al. (2017). Cross-cultural privacy calculus. Social Media + Society.
- Cullen & Perez-Truglia (2023). The salary taboo. Journal of Public Economics.
- Lim et al. (2025). Navigating privacy globally. IET Information Security.
