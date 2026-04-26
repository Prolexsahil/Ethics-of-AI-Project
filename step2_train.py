

import os
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import json
import torch
from pathlib import Path
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSeq2SeqLM,
    Seq2SeqTrainingArguments,
    Seq2SeqTrainer,
    DataCollatorForSeq2Seq,
    EarlyStoppingCallback,
)

# ── Config ────────────────────────────────────────────────────
MODEL_ID   = "google/flan-t5-base"     
DATA_DIR   = Path("./data")
OUTPUT_DIR = Path("./checkpoints/cpam-flant5-base-exp2")
LOG_DIR    = OUTPUT_DIR / "logs"
MAX_INPUT  = 512    # encoder input — cultural context + scenario -  T5-Large i/p:512
MAX_OUTPUT = 128    # decoder output — JSON verdict (~80 tokens).  -- T5-Base 
EPOCHS     = 15    # more epochs for small model on small data
BATCH_SIZE = 16    # T5-base is small — large batch is fine
GRAD_ACCUM = 1      # effective batch = 16
LR         = 3e-4    # standard T5 learning rate
WARMUP     = 0.1
PATIENCE   = 3     # early stopping patience. -earlier all 


OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)


def check_files():
    for name in ["cpam_train_augmented.jsonl", "cpam_val_augmented.jsonl"]:
        p = DATA_DIR / name
        if not p.exists():
            print(f"ERROR: {p} not found. Run step1_build_dataset.py first.")
            exit(1)


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(l) for l in f]


def run():
    print("=" * 55)
    print("CPAM Step 2 — Train Flan-T5-large (800M)")
    print("=" * 55)

    check_files()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu":
        print("WARNING: No GPU detected. Training will be slow.")
    else:
        print(f"\nGPU  : {torch.cuda.get_device_name(0)}")
        print(f"VRAM : {torch.cuda.get_device_properties(0).total_memory // 1024**3}GB")

    # Tokenizer
    print(f"\nLoading tokenizer: {MODEL_ID}")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)

    # Data 
    print("Loading data...")
    train_raw = load_jsonl(DATA_DIR / "exp2_train.jsonl")
    val_raw   = load_jsonl(DATA_DIR / "exp2_val.jsonl")
    print(f"  Train: {len(train_raw)} | Val: {len(val_raw)}")

    def tokenize_batch(examples):
        # Encode inputs
        model_inputs = tokenizer(
            examples["input"],
            max_length=MAX_INPUT,
            truncation=True,
            padding="max_length",
        )
        # Encode targets
        with tokenizer.as_target_tokenizer():
            labels = tokenizer(
                examples["output"],
                max_length=MAX_OUTPUT,
                truncation=True,
                padding="max_length",
            )
        # Replace pad token in labels with -100 so loss ignores padding
        label_ids = [
            [(l if l != tokenizer.pad_token_id else -100) for l in label]
            for label in labels["input_ids"]
        ]
        model_inputs["labels"] = label_ids
        return model_inputs

    def to_dataset(raw):
        ds = Dataset.from_list([
            {"input": r["input"], "output": r["output"]} for r in raw
        ])
        return ds.map(
            tokenize_batch,
            batched=True,
            remove_columns=["input", "output"],
        )

    print("Tokenizing...")
    train_ds = to_dataset(train_raw)
    val_ds   = to_dataset(val_raw)
    print(f"  Train tokens: {len(train_ds)} examples")
    print(f"  Val tokens  : {len(val_ds)} examples")

    # ── Model ─────────────────────────────────────────────────
    print(f"\nLoading model: {MODEL_ID}")
    model = AutoModelForSeq2SeqLM.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float32,  # T5-base is small — float32 is stable
    ).to(device)
    model.config.use_cache = False

    total = sum(p.numel() for p in model.parameters())
    print(f"Parameters  : {total/1e6:.0f}M — ALL trainable (no LoRA)")
    print(f"Model size  : ~{total*4/1024**3:.2f}GB in float32")

    # ── Training args ─────────────────────────────────────────
    args = Seq2SeqTrainingArguments(
        output_dir=str(OUTPUT_DIR),
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        gradient_accumulation_steps=GRAD_ACCUM,
        learning_rate=LR,
        weight_decay=0.1,
        fp16=False,
        bf16=False,
        optim="adamw_torch",
        predict_with_generate=True,
        generation_max_length=MAX_OUTPUT,
        logging_dir=str(LOG_DIR),
        logging_steps=10,
        logging_first_step=True,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        warmup_ratio=WARMUP,
        lr_scheduler_type="cosine",
        report_to="none",
        save_total_limit=2,
        dataloader_pin_memory=False,
        max_grad_norm=1.0,
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        tokenizer=tokenizer,
        data_collator=DataCollatorForSeq2Seq(
            tokenizer, model=model, padding=True
        ),
        callbacks=[EarlyStoppingCallback(early_stopping_patience=PATIENCE)],
    )

    print(f"\nStarting training...")
    print(f"  Model      : {MODEL_ID} (250M params)")
    print(f"  Epochs     : {EPOCHS} (early stopping patience={PATIENCE})")
    print(f"  Batch      : {BATCH_SIZE} x {GRAD_ACCUM} = {BATCH_SIZE*GRAD_ACCUM} effective")
    print(f"  LR         : {LR}")
    print(f"  Input len  : {MAX_INPUT} tokens")
    print(f"  Output len : {MAX_OUTPUT} tokens")
    print(f"  Precision  : float32\n")

    trainer.train()

    # ── Save ──────────────────────────────────────────────────
    final_path = OUTPUT_DIR / "final"
    model.save_pretrained(str(final_path))
    tokenizer.save_pretrained(str(final_path))

    print(f"\nTraining complete.")
    print(f"Model saved → {final_path}")
    print("Next → python step3_evaluate.py")


if __name__ == "__main__":
    run()
