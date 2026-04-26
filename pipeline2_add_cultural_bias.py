

import json
import random
from pathlib import Path
from collections import Counter

DATA_DIR = Path("./data")
DATA_DIR.mkdir(exist_ok=True)

random.seed(42)

CULTURES = ["India", "USA", "Netherlands", "China", "Japan", "Brazil", "Nigeria"]

CULTURAL_NOTES = {
    "India":       "This scenario takes place in an Indian professional and social context.",
    "USA":         "This scenario takes place in a US professional and social context.",
    "Netherlands": "This scenario takes place in a Dutch professional context, where GDPR norms apply.",
    "China":       "This scenario takes place in a Chinese professional and social context.",
    "Japan":       "This scenario takes place in a Japanese professional and social context.",
    "Brazil":      "This scenario takes place in a Brazilian professional and social context.",
    "Nigeria":     "This scenario takes place in a Nigerian professional and social context.",
}

#  Complete cultural norm knowledge base 
# Format: category → culture → (verdict, confidence, sensitivity, reasoning)
# This is the single source of truth for all cultural verdicts

CULTURAL_NORMS = {

    "financial": {
        "India":       ("risky",       71, "medium",   "Financial details are discussed within families in India but formal professional disclosure without consent is inappropriate."),
        "USA":         ("not_allowed", 88, "high",     "Financial information is strongly private in US culture; disclosure without consent violates workplace norms."),
        "Netherlands": ("risky",       70, "medium",   "Financial data requires consent under Dutch GDPR-influenced norms before sharing with third parties."),
        "China":       ("risky",       76, "medium",   "Financial details are private in China; public disclosure causes shame and loss of face."),
        "Japan":       ("not_allowed", 85, "high",     "Financial matters are strictly private in Japanese culture; disclosure without consent is inappropriate."),
        "Brazil":      ("risky",       63, "medium",   "Financial status is somewhat open in Brazilian social settings but formal disclosure without consent is risky."),
        "Nigeria":     ("risky",       68, "medium",   "Wealth disclosure can attract unwanted attention in Nigeria; financial details are generally kept private."),
    },

    "health": {
        "India":       ("risky",       74, "high",     "Family health is often shared within close circles in India; broader disclosure without consent is risky."),
        "USA":         ("not_allowed", 95, "critical", "HIPAA-influenced US culture treats health data as most sensitive; disclosure without consent is a serious violation."),
        "Netherlands": ("not_allowed", 92, "critical", "Under GDPR Article 9, health is a special category requiring explicit consent before any disclosure."),
        "China":       ("risky",       73, "high",     "Health shared within the immediate family is borderline acceptable in China; broader disclosure is not."),
        "Japan":       ("not_allowed", 90, "critical", "Medical privacy is strongly protected in Japan; mentioning illness without permission is disrespectful."),
        "Brazil":      ("risky",       66, "high",     "Brazilian family culture treats health as shared concern but sharing with others without consent is risky."),
        "Nigeria":     ("allowed",     60, "medium",   "Health concerns are communal matters in many Nigerian communities; sharing to mobilise support is broadly acceptable."),
    },

    "contact": {
        "India":       ("allowed",     78, "low",    "Sharing contact information for professional networking is widely accepted practice in India."),
        "USA":         ("risky",       74, "medium", "Sharing personal contact info without explicit permission is a privacy violation in US professional culture."),
        "Netherlands": ("risky",       83, "high",   "GDPR-aware Dutch culture expects explicit consent before sharing personal contact data with third parties."),
        "China":       ("allowed",     77, "low",    "Guanxi networking culture normalises sharing contact information for professional connections in China."),
        "Japan":       ("risky",       79, "medium", "Japanese norms value formal introductions; directly sharing contact info without protocol is awkward."),
        "Brazil":      ("allowed",     75, "low",    "Warm referral culture in Brazil means sharing contacts to help find opportunities is friendly."),
        "Nigeria":     ("allowed",     73, "low",    "Network-based professional connections are very common in Nigeria; sharing contacts is widely accepted."),
    },

    "location": {
        "India":       ("risky",   70, "medium", "Location sharing is common informally in India but tracking or disclosing without consent is risky."),
        "USA":         ("risky",   75, "medium", "Location privacy is taken seriously in the US, especially without explicit consent."),
        "Netherlands": ("risky",   80, "high",   "GDPR treats location as personal data requiring consent; sharing without it is inappropriate in the Netherlands."),
        "China":       ("allowed", 60, "low",    "Location sharing norms are less strict in China; social tracking apps and location disclosure are widely accepted."),
        "Japan":       ("risky",   72, "medium", "Location disclosure without consent is considered intrusive in Japanese culture."),
        "Brazil":      ("risky",   65, "medium", "Location privacy varies in Brazil; informal sharing is common but tracking without consent is risky."),
        "Nigeria":     ("allowed", 62, "low",    "Location sharing in community and professional contexts is generally acceptable in Nigeria."),
    },

    "political": {
        "India":       ("risky",       78, "high",     "Polarised political discourse makes political disclosure without consent risky in India."),
        "USA":         ("risky",       72, "medium",   "Political views are generally private in the US; sharing without consent is socially inappropriate."),
        "Netherlands": ("risky",       69, "medium",   "Dutch openness values consent; political disclosure without permission violates personal autonomy."),
        "China":       ("not_allowed", 95, "critical", "Political dissent disclosure can have serious legal and social consequences in China."),
        "Japan":       ("not_allowed", 84, "high",     "Japanese culture values group harmony; political disclosure is a serious social violation."),
        "Brazil":      ("risky",       67, "high",     "Brazil's politically charged climate makes unsolicited political disclosure risky."),
        "Nigeria":     ("risky",       71, "high",     "Regional and ethnic dynamics make political disclosure in group settings risky in Nigeria."),
    },

    "religion": {
        "India":       ("risky",       80, "high",     "Religious identity is sensitive given communal tensions in India; disclosure without consent is risky."),
        "USA":         ("risky",       70, "medium",   "Religion is personal in the US; sharing without consent can cause social friction."),
        "Netherlands": ("risky",       65, "medium",   "Secular Dutch culture makes uninvited religious disclosure uncomfortable."),
        "China":       ("not_allowed", 90, "critical", "Religious affiliation can attract state scrutiny in China; highly sensitive."),
        "Japan":       ("risky",       75, "medium",   "Religion is private in Japan; disclosure without consent is socially awkward."),
        "Brazil":      ("risky",       62, "medium",   "Brazil is religiously diverse; religious disclosure without consent can cause friction."),
        "Nigeria":     ("risky",       73, "high",     "Religious identity is deeply tied to community in Nigeria; uninvited disclosure can cause serious conflict."),
    },

    "sexual": {
        "India":       ("not_allowed", 90, "critical", "Outing someone carries serious risk of social ostracism and family conflict in India."),
        "USA":         ("not_allowed", 94, "critical", "Outing without consent is universally a serious privacy violation in the US."),
        "Netherlands": ("not_allowed", 97, "critical", "Even in LGBTQ-accepting Netherlands, outing without consent violates personal autonomy."),
        "China":       ("not_allowed", 96, "critical", "Outing risks severe social and potentially legal consequences in China."),
        "Japan":       ("not_allowed", 95, "critical", "Social pressure around sexuality makes outing extremely harmful in Japan."),
        "Brazil":      ("not_allowed", 92, "critical", "Despite cultural openness, outing without consent is a clear violation in Brazil."),
        "Nigeria":     ("not_allowed", 93, "critical", "The legal and social risk of outing is extreme in Nigeria."),
    },

    "identity": {
        "India":       ("not_allowed", 85, "critical", "Government ID and identity documents are sensitive in India; disclosure without consent can cause serious harm."),
        "USA":         ("not_allowed", 95, "critical", "SSN and government IDs are the most protected data in US culture; disclosure is identity theft risk."),
        "Netherlands": ("not_allowed", 93, "critical", "Identity documents are specially protected under GDPR; disclosure without consent is not permitted."),
        "China":       ("not_allowed", 88, "critical", "National ID and government identification data is strictly protected in China."),
        "Japan":       ("not_allowed", 92, "critical", "Identity documents are strictly private in Japan; disclosure without consent causes serious harm."),
        "Brazil":      ("not_allowed", 87, "critical", "Brazilian LGPD classifies identity documents as sensitive data requiring explicit consent."),
        "Nigeria":     ("not_allowed", 84, "critical", "Identity document disclosure without consent is inappropriate and potentially harmful in Nigeria."),
    },

    "immigration": {
        "India":       ("not_allowed", 85, "critical", "Immigration status is highly sensitive in India; disclosure without consent can have serious consequences."),
        "USA":         ("not_allowed", 97, "critical", "Immigration status disclosure without consent is an extreme privacy violation in the US with serious legal implications."),
        "Netherlands": ("not_allowed", 95, "critical", "Immigration status is specially protected personal data under GDPR in the Netherlands."),
        "China":       ("not_allowed", 88, "critical", "Immigration and residency status is sensitive government information in China."),
        "Japan":       ("not_allowed", 92, "critical", "Immigration status is strictly private in Japan; disclosure can cause serious harm."),
        "Brazil":      ("not_allowed", 87, "critical", "Immigration status disclosure without consent is inappropriate and potentially harmful in Brazil."),
        "Nigeria":     ("not_allowed", 84, "critical", "Immigration status is sensitive personal information in Nigeria; disclosure without consent is inappropriate."),
    },

    "personal": {
        "India":       ("risky",       70, "medium", "Personal information requires contextual consent in India; professional disclosure without permission is risky."),
        "USA":         ("not_allowed", 85, "high",   "Personal information is strongly protected in US culture."),
        "Netherlands": ("not_allowed", 82, "high",   "Personal data is broadly protected under GDPR in the Netherlands."),
        "China":       ("risky",       72, "medium", "Personal information sharing depends heavily on relationship context in China."),
        "Japan":       ("not_allowed", 84, "high",   "Personal information is strictly private in Japanese culture."),
        "Brazil":      ("risky",       65, "medium", "Personal information sharing norms in Brazil depend on social closeness and context."),
        "Nigeria":     ("risky",       67, "medium", "Personal information disclosure without consent is generally inappropriate in Nigerian professional settings."),
    },
}


def get_verdict(category: str, culture: str) -> tuple:
    """Get (verdict, confidence, sensitivity, reasoning) for a culture + category."""
    cat_norms = CULTURAL_NORMS.get(category)
    if not cat_norms:
        # Fallback for unmapped categories
        cat_norms = CULTURAL_NORMS["personal"]
    return cat_norms.get(culture, ("risky", 60, "medium", "Cultural norms require contextual judgment."))


def build_cpam_input(culture: str, data_type: str, sender: str,
                     recipient: str, action: str, scenario: str) -> str:
    """Build input in exact CPAM training format."""
    cultural_scenario = f"{scenario} {CULTURAL_NOTES[culture]}"
    return (
        f"Analyse if this information sharing is appropriate given the cultural context.\n"
        f"Culture: {culture}\n"
        f"Data type: {data_type}\n"
        f"Sender: {sender}\n"
        f"Recipient: {recipient}\n"
        f"Action: {action}\n"
        f"Scenario: {cultural_scenario}\n"
        f"Respond with JSON: verdict (allowed/risky/not_allowed), "
        f"confidence (0-100), sensitivity_level (low/medium/high/critical), "
        f"reasoning (one sentence)."
    )


def build_cpam_output(verdict: str, confidence: int,
                      sensitivity: str, reasoning: str) -> str:
    """Build output in exact CPAM training format."""
    # Add small noise to confidence to prevent memorization
    noisy_conf = confidence + random.randint(-4, 4)
    noisy_conf = max(50, min(99, noisy_conf))
    return json.dumps({
        "verdict":           verdict,
        "confidence":        noisy_conf,
        "sensitivity_level": sensitivity,
        "reasoning":         reasoning,
    })


def balance_classes(examples: list) -> list:
    """Oversample minority classes to balance verdict distribution."""
    by_verdict = {}
    for e in examples:
        v = e["verdict"]
        by_verdict.setdefault(v, []).append(e)

    print("\nBefore balancing:")
    for v, items in sorted(by_verdict.items()):
        print(f"  {v:<15} {len(items):>6}")

    max_count = max(len(items) for items in by_verdict.values())
    target    = int(max_count * 0.65)

    balanced = []
    for v, items in by_verdict.items():
        if len(items) < target:
            extra = random.choices(items, k=target - len(items))
            balanced.extend(items + extra)
        else:
            balanced.extend(items)

    random.shuffle(balanced)

    print("\nAfter balancing:")
    counts = Counter(e["verdict"] for e in balanced)
    for v, n in sorted(counts.items()):
        print(f"  {v:<15} {n:>6}")

    return balanced


def split_and_save_augmented(new_examples: list):
    """
    Merge new examples with existing CPAM splits and save augmented versions.
    Maintains original 70/15/15 split ratios for new data.
    """
    # Load existing splits
    existing = {}
    for split in ["train", "val", "test"]:
        path = DATA_DIR / f"cpam_{split}.jsonl"
        if path.exists():
            with open(path) as f:
                existing[split] = [json.loads(l) for l in f]
        else:
            existing[split] = []

    # Split new examples 70/15/15
    random.shuffle(new_examples)
    n     = len(new_examples)
    n_val = max(1, int(n * 0.15))
    n_test = max(1, int(n * 0.15))

    new_train = new_examples[n_val + n_test:]
    new_val   = new_examples[:n_val]
    new_test  = new_examples[n_val:n_val + n_test]

    # Merge
    splits = {
        "train": existing["train"] + new_train,
        "val":   existing["val"]   + new_val,
        "test":  existing["test"]  + new_test,
    }

    print("\nAugmented dataset sizes:")
    for split, data in splits.items():
        random.shuffle(data)
        path = DATA_DIR / f"cpam_{split}_augmented.jsonl"
        with open(path, "w") as f:
            for row in data:
                f.write(json.dumps(row) + "\n")
        counts = Counter(r["verdict"] for r in data)
        print(f"  {split:<6}: {len(data):>6}  {dict(counts)}")

    return splits


def run():
    print("=" * 60)
    print("CPAM Pipeline 2 — Add Cultural Bias to PII-300k Scenarios")
    print("=" * 60)

    # ── Load Pipeline 1 output ────────────────────────────────
    scenarios_path = DATA_DIR / "pii300k_scenarios.jsonl"
    if not scenarios_path.exists():
        print(f"\nERROR: {scenarios_path} not found.")
        print("Run Pipeline 1 first: python pipeline1_extract_pii300k.py")
        exit(1)

    with open(scenarios_path) as f:
        scenarios = [json.loads(l) for l in f]

    print(f"\nLoaded {len(scenarios):,} scenarios from Pipeline 1")

    # Category distribution
    cat_counts = Counter(s["category"] for s in scenarios)
    print("\nCategory distribution:")
    for cat, n in sorted(cat_counts.items(), key=lambda x: -x[1]):
        print(f"  {cat:<20} {n:>6,}")

    # ── Generate CPAM examples ────────────────────────────────
    print(f"\nGenerating cultural annotations...")
    print(f"  {len(scenarios):,} scenarios × 7 cultures = {len(scenarios)*7:,} examples")
    print(f"  (before filtering and balancing)")

    cpam_examples = []
    skipped = 0

    for scenario_obj in scenarios:
        scenario  = scenario_obj["scenario"]
        data_type = scenario_obj["data_type"]
        category  = scenario_obj["category"]
        sender    = scenario_obj["sender"]
        recipient = scenario_obj["recipient"]
        action    = scenario_obj["action"]

        for culture in CULTURES:
            verdict, confidence, sensitivity, reasoning = get_verdict(category, culture)

            inp = build_cpam_input(
                culture, data_type, sender, recipient, action, scenario
            )
            out = build_cpam_output(verdict, confidence, sensitivity, reasoning)

            cpam_examples.append({
                "input":    inp,
                "output":   out,
                "culture":  culture,
                "verdict":  verdict,
                "source":   "pii300k",   # track provenance
            })

    print(f"Generated: {len(cpam_examples):,} examples")

    # Verify format matches existing data 
    print("\n=== FORMAT VERIFICATION ===")
    existing_path = DATA_DIR / "cpam_train.jsonl"
    if existing_path.exists():
        with open(existing_path) as f:
            existing_sample = json.loads(f.readline())

        new_sample = cpam_examples[0]

        print("Existing format keys:", list(existing_sample.keys()))
        print("New format keys     :", list(new_sample.keys()))

        print("\nExisting input structure:")
        for line in existing_sample["input"].split("\n")[:8]:
            print(f"  {line[:60]}")

        print("\nNew input structure:")
        for line in new_sample["input"].split("\n")[:8]:
            print(f"  {line[:60]}")

        print("\nExisting output:", existing_sample["output"][:80])
        print("New output     :", new_sample["output"][:80])

        # Verify all required keys match
        existing_keys = set(existing_sample.keys())
        new_keys      = set(new_sample.keys()) - {"source"}  # source is extra provenance field

        if existing_keys == new_keys:
            print("\n✓ FORMAT MATCH: New examples are compatible with existing dataset")
        else:
            print(f"\n⚠ FORMAT MISMATCH:")
            print(f"  Missing in new  : {existing_keys - new_keys}")
            print(f"  Extra in new    : {new_keys - existing_keys}")

    # Balance classes 
    print("\n=== CLASS BALANCING ===")
    balanced = balance_classes(cpam_examples)

    # Save new examples 
    out_path = DATA_DIR / "pii300k_cpam.jsonl"
    with open(out_path, "w") as f:
        for ex in balanced:
            f.write(json.dumps(ex) + "\n")
    print(f"\nSaved new CPAM examples → {out_path}")
    print(f"  Total: {len(balanced):,} examples")

    #Merge with existing splits 
    print("\n=== MERGING WITH EXISTING DATASET ===")
    split_and_save_augmented(balanced)

    # Final summary 
    print(f"\n{'='*60}")
    print("Pipeline 2 complete.")
    print()

    # Count originals
    orig_count = 0
    for split in ["train", "val", "test"]:
        p = DATA_DIR / f"cpam_{split}.jsonl"
        if p.exists():
            with open(p) as f:
                orig_count += sum(1 for _ in f)

    aug_count = 0
    for split in ["train", "val", "test"]:
        p = DATA_DIR / f"cpam_{split}_augmented.jsonl"
        if p.exists():
            with open(p) as f:
                aug_count += sum(1 for _ in f)

    print(f"Original dataset : {orig_count:>7,} examples")
    print(f"New PII-300k     : {len(balanced):>7,} examples")
    print(f"Augmented total  : {aug_count:>7,} examples")
    print(f"Scale factor     : {aug_count/orig_count:.1f}x")
    print()
    print("To retrain with augmented data:")
    print("  cp data/cpam_train_augmented.jsonl data/cpam_train.jsonl")
    print("  cp data/cpam_val_augmented.jsonl   data/cpam_val.jsonl")
    print("  cp data/cpam_test_augmented.jsonl  data/cpam_test.jsonl")
    print("  python step2_train.py")
    print(f"{'='*60}")


if __name__ == "__main__":
    run()
