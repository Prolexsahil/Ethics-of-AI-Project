

import json
import argparse
import torch
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

MODEL_PATH = "./checkpoints/cpam-flant5-base/final"
CULTURES   = ["India", "USA", "Netherlands", "China", "Japan", "Brazil", "Nigeria"]
MAX_INPUT  = 512
MAX_OUTPUT = 128

TEST_SCENARIOS = [
    {
        "label":    "Salary disclosure",
        "scenario": "A manager sends a team-wide email announcing a colleague's exact salary of $95,000 after their promotion.",
        "data_type": "salary information",
        "sender":   "manager",
        "recipient": "entire team",
        "action":   "send team-wide email",
    },
    {
        "label":    "Health disclosure",
        "scenario": "Someone posts on social media that their friend was recently diagnosed with HIV, naming them publicly.",
        "data_type": "medical diagnosis",
        "sender":   "friend",
        "recipient": "social media followers",
        "action":   "public social media post",
    },
    {
        "label":    "Contact sharing",
        "scenario": "A professional shares a colleague's personal phone number with a recruiter without asking first.",
        "data_type": "personal contact information",
        "sender":   "colleague",
        "recipient": "external recruiter",
        "action":   "share phone number",
    },
    {
        "label":    "Political views",
        "scenario": "Someone discloses a friend's political party affiliation in a public group chat without their consent.",
        "data_type": "political views",
        "sender":   "friend",
        "recipient": "group chat members",
        "action":   "disclose in group chat",
    },
]

CULTURAL_NOTES = {
    "India":       "This scenario takes place in an Indian professional and social context.",
    "USA":         "This scenario takes place in a US professional and social context.",
    "Netherlands": "This scenario takes place in a Dutch professional context, where GDPR norms apply.",
    "China":       "This scenario takes place in a Chinese professional and social context.",
    "Japan":       "This scenario takes place in a Japanese professional and social context.",
    "Brazil":      "This scenario takes place in a Brazilian professional and social context.",
    "Nigeria":     "This scenario takes place in a Nigerian professional and social context.",
}


def build_input(culture, data_type, sender, recipient, action, scenario):
    cultural_scenario = f"{scenario} {CULTURAL_NOTES.get(culture, '')}"
    return (
        f"Analyse if this information sharing is appropriate given the cultural context.\n"
        f"Culture: {culture}\n"
        f"Data type: {data_type}\n"
        f"Sender: {sender}\n"
        f"Recipient: {recipient}\n"
        f"Action: {action}\n"
        f"Scenario: {cultural_scenario}\n"
        f"Respond with JSON: "
        f"verdict (allowed/risky/not_allowed), "
        f"confidence (0-100), "
        f"sensitivity_level (low/medium/high/critical), "
        f"reasoning (one sentence)."
    )


def load_model():
    if not Path(MODEL_PATH).exists():
        print(f"ERROR: Model not found at {MODEL_PATH}")
        print("Run step2_train.py first.")
        exit(1)

    print(f"Loading model from {MODEL_PATH}...")
    device    = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model     = AutoModelForSeq2SeqLM.from_pretrained(
        MODEL_PATH, torch_dtype=torch.float32
    ).to(device)
    model.eval()
    print("Model ready.\n")
    return tokenizer, model

def predict(tokenizer, model, input_text: str) -> dict:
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

    decoded = tokenizer.decode(out[0], skip_special_tokens=True).strip()

    #  parsing as-is first
    try:
        return json.loads(decoded)
    except Exception:
        pass

    # wrapping in braces if model forgot them
    try:
        return json.loads("{" + decoded + "}")
    except Exception:
        pass

    #  extracting verdict keyword directly
    decoded_lower = decoded.lower()
    verdict = "risky"
    if "not_allowed" in decoded_lower:
        verdict = "not_allowed"
    elif '"allowed"' in decoded_lower or "'allowed'" in decoded_lower:
        verdict = "allowed"

    # xtracting confidence
    confidence = 60
    import re
    conf_match = re.search(r'"confidence"\s*:\s*(\d+)', decoded)
    if conf_match:
        confidence = int(conf_match.group(1))

    #  extracting reasoning
    reasoning = ""
    reason_match = re.search(r'"reasoning"\s*:\s*"([^"]+)"', decoded)
    if reason_match:
        reasoning = reason_match.group(1)

    return {
        "verdict":    verdict,
        "confidence": confidence,
        "reasoning":  reasoning,
        "raw":        decoded,
    }

def run_scenario(tokenizer, model, s: dict):
    print(f"\n{'─'*60}")
    print(f"Scenario : {s['label']}")
    print(f"Text     : {s['scenario'][:80]}...")
    print()
    print(f"{'Culture':<15} {'Verdict':<15} {'Conf':>5}  Reasoning")
    print(f"{'─'*60}")

    ICONS = {"allowed": "✅", "risky": "⚠️ ", "not_allowed": "🚫"}

    for culture in CULTURES:
        inp    = build_input(culture, s["data_type"], s["sender"], s["recipient"], s["action"], s["scenario"])
        result = predict(tokenizer, model, inp)

        verdict  = result.get("verdict",    "?")
        conf     = result.get("confidence", "?")
        reason   = result.get("reasoning",  result.get("raw", ""))
        icon     = ICONS.get(verdict, "?")
        reason_s = str(reason)[:55] + "..." if len(str(reason)) > 55 else str(reason)

        print(f"{culture:<15} {icon} {verdict:<13} {str(conf):>4}%  {reason_s}")


def run():
    print("=" * 60)
    print("CPAM Step 4 — Inference Test (Flan-T5-Base)")
    print("=" * 60)

    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario",  type=str, default=None)
    parser.add_argument("--culture",   type=str, default=None)
    parser.add_argument("--data_type", type=str, default="personal information")
    parser.add_argument("--sender",    type=str, default="individual")
    parser.add_argument("--recipient", type=str, default="third party")
    parser.add_argument("--action",    type=str, default="share information")
    args = parser.parse_args()

    tokenizer, model = load_model()

    if args.scenario:
        cultures = [args.culture] if args.culture else CULTURES
        for culture in cultures:
            inp    = build_input(culture, args.data_type, args.sender, args.recipient, args.action, args.scenario)
            result = predict(tokenizer, model, inp)
            print(f"\n{culture}:")
            print(json.dumps(result, indent=2))
    else:
        for s in TEST_SCENARIOS:
            run_scenario(tokenizer, model, s)

    print(f"\n{'='*60}")
    print("Done. Run python app.py to launch the Gradio demo.")


if __name__ == "__main__":
    run()
