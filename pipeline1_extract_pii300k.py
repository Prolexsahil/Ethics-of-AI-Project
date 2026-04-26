

import json
import re
import random
from pathlib import Path
from collections import Counter

try:
    from datasets import load_dataset
except ImportError:
    print("ERROR: Install datasets first:")
    print("  pip install datasets")
    exit(1)

DATA_DIR = Path("./data")
DATA_DIR.mkdir(exist_ok=True)

random.seed(42)

#PII label (data_type, privacy_category)

PII_LABEL_MAP = {
    "SALARY":              ("salary information",           "financial"),
    "AMOUNT":              ("financial information",        "financial"),
    "CREDITCARDNUMBER":    ("financial information",        "financial"),
    "IBAN":                ("financial information",        "financial"),
    "BITCOINADDRESS":      ("financial information",        "financial"),
    "MEDICALRECORD":       ("medical records",              "health"),
    "HEALTHINSURANCE":     ("health insurance information", "health"),
    "DISEASE":             ("medical diagnosis",            "health"),
    "BLOODTYPE":           ("medical information",          "health"),
    "DRUGDRUGINTERACTION": ("medical information",          "health"),
    "EMAIL":               ("personal contact information", "contact"),
    "PHONE":               ("personal phone number",        "contact"),
    "PHONENUMBER":         ("personal phone number",        "contact"),
    "ADDRESS":             ("home address",                 "location"),
    "LOCATION":            ("location data",                "location"),
    "IPADDRESS":           ("digital identity",             "contact"),
    "POLITICALOPINION":    ("political views",              "political"),
    "RELIGION":            ("religious beliefs",            "religion"),
    "SEXUALORIENTATION":   ("sexual orientation",           "sexual"),
    "GENDER":              ("gender identity",              "personal"),
    "SSN":                 ("social security number",       "identity"),
    "PASSPORT":            ("passport information",         "identity"),
    "DRIVERSLICENSE":      ("government identification",    "identity"),
    "DATEOFBIRTH":         ("date of birth",                "identity"),
    "AGE":                 ("personal information",         "personal"),
    "NATIONALITY":         ("nationality and immigration status", "immigration"),
    "USERNAME":            ("personal account information", "contact"),
    "IDCARD":              ("government identification",    "identity"),
    "TAXNUMBER":           ("tax identification",           "identity"),
}

# Labels that are too generic on their own to be interesting
SKIP_ONLY_LABELS = {
    "FIRSTNAME", "LASTNAME", "NAME", "MIDDLENAME", "PREFIX",
    "TIME", "DATE", "JOBTITLE", "CITY", "STATE", "COUNTRY",
    "COMPANYNAME", "CURRENCY", "ORDINALNUMBER", "NUMBER",
    "BUILDINGNUMBER", "ZIPCODE", "COUNTY", "STREET",
}

# Action detection from text 
def detect_action(text: str) -> str:
    t = text.lower()
    if "send an email" in t or "subject:" in t or "dear " in t:
        return "send an email"
    if "messenger" in t or "direct message" in t or "dm " in t:
        return "send a direct message"
    if "slack" in t:
        return "send a Slack message"
    if "facebook" in t or "social media post" in t:
        return "send a social media post"
    if "group chat" in t or "group message" in t:
        return "send a group message"
    if "text message" in t or "sms" in t:
        return "send a text message"
    if "report" in t or "document" in t:
        return "share a document"
    if "post" in t or "publish" in t:
        return "publish information online"
    return "share information"


#  Sender/recipient inference from text 
def detect_sender_recipient(text: str) -> tuple[str, str]:
    t = text.lower()

    # Sender
    if any(w in t for w in ["doctor", "physician", "medical", "nurse", "hospital"]):
        sender = "healthcare professional"
    elif any(w in t for w in ["manager", "supervisor", "hr", "human resources"]):
        sender = "manager or HR representative"
    elif any(w in t for w in ["teacher", "professor", "school", "university"]):
        sender = "educational professional"
    elif any(w in t for w in ["bank", "financial advisor", "accountant"]):
        sender = "financial professional"
    elif any(w in t for w in ["employer", "company", "organization"]):
        sender = "employer"
    elif any(w in t for w in ["colleague", "coworker", "team member"]):
        sender = "colleague"
    elif any(w in t for w in ["friend", "family", "relative", "neighbor"]):
        sender = "personal contact"
    else:
        sender = "individual"

    # Recipient
    if any(w in t for w in ["patient", "client", "customer"]):
        recipient = "client or patient"
    elif any(w in t for w in ["team", "group", "everyone", "all staff", "colleagues"]):
        recipient = "team or group"
    elif any(w in t for w in ["public", "social media", "facebook", "twitter"]):
        recipient = "general public"
    elif any(w in t for w in ["recruiter", "headhunter", "hiring"]):
        recipient = "external recruiter"
    elif any(w in t for w in ["insurance", "insurer"]):
        recipient = "insurance company"
    elif any(w in t for w in ["authority", "government", "police", "legal"]):
        recipient = "government authority"
    elif any(w in t for w in ["friend", "family", "relative"]):
        recipient = "personal contact"
    else:
        recipient = "third party"

    return sender, recipient


#Build scenario text
def build_scenario_text(source_text: str, pii_values: list[str]) -> str:
    """
    Clean the source text for use as scenario.
    Replace actual PII values with generic descriptors.
    Keep text readable and under 400 chars.
    """
    text = source_text[:500]

    # Replace actual PII values to avoid leaking real personal data
    for val in pii_values:
        if len(val) > 2:  # skip very short values
            text = text.replace(val, "[REDACTED]")

    # Clean up
    text = re.sub(r'\s+', ' ', text).strip()
    text = text[:400]

    return text


# Check if example is worth keeping
def is_relevant(privacy_mask: list) -> tuple[bool, str, str]:
    """
    Returns (is_relevant, data_type, category)
    Only keep examples where PII type has cultural variation.
    """
    labels = {m["label"] for m in privacy_mask}

    # Must have at least one culturally interesting label
    interesting = labels & set(PII_LABEL_MAP.keys())
    if not interesting:
        return False, "", ""

    # Skip if ALL labels are generic
    non_generic = labels - SKIP_ONLY_LABELS
    if not non_generic:
        return False, "", ""

    # Pick the most interesting label
    priority_order = [
        "SALARY", "MEDICALRECORD", "DISEASE", "SEXUALORIENTATION",
        "POLITICALOPINION", "RELIGION", "NATIONALITY", "SSN",
        "PASSPORT", "HEALTHINSURANCE", "ADDRESS", "PHONE", "EMAIL",
        "AMOUNT", "CREDITCARDNUMBER", "GENDER", "DATEOFBIRTH",
        "IPADDRESS", "USERNAME", "LOCATION"
    ]

    for label in priority_order:
        if label in interesting:
            data_type, category = PII_LABEL_MAP[label]
            return True, data_type, category

    # Fallback to first interesting label
    label = list(interesting)[0]
    if label in PII_LABEL_MAP:
        data_type, category = PII_LABEL_MAP[label]
        return True, data_type, category

    return False, "", ""


def run():
    print("=" * 60)
    print("CPAM Pipeline 1 — Extract PII-300k Scenarios")
    print("=" * 60)

    print("\nLoading ai4privacy/pii-masking-300k...")
    print("(First run downloads ~1GB — subsequent runs use cache)")
    ds = load_dataset("ai4privacy/pii-masking-300k", split="train")
    print(f"Loaded {len(ds):,} examples")

    # Extract relevant examples 
    print("\nExtracting culturally relevant scenarios...")

    scenarios = []
    skipped_irrelevant = 0
    skipped_short = 0
    skipped_no_scenario = 0

    category_counts = Counter()
    label_counts    = Counter()

    for ex in ds:
        source_text  = ex.get("source_text", "")
        privacy_mask = ex.get("privacy_mask", [])
        language     = ex.get("language", "English")

        # Only use English examples for now
        # (Arabic/Hindi would need translation for cultural annotation)
        if language not in ("English", "en"):
            continue

        # Must be long enough to be a meaningful scenario
        if len(source_text) < 80:
            skipped_short += 1
            continue

        # Check relevance
        relevant, data_type, category = is_relevant(privacy_mask)
        if not relevant:
            skipped_irrelevant += 1
            continue

        # Extract PII values for redaction
        pii_values = [m["value"] for m in privacy_mask if len(m.get("value","")) > 2]

        # Build clean scenario text
        scenario = build_scenario_text(source_text, pii_values)
        if len(scenario) < 60:
            skipped_no_scenario += 1
            continue

        # Detect context fields
        action           = detect_action(source_text)
        sender, recipient = detect_sender_recipient(source_text)

        scenarios.append({
            "scenario":    scenario,
            "data_type":   data_type,
            "category":    category,
            "sender":      sender,
            "recipient":   recipient,
            "action":      action,
            "pii_labels":  list({m["label"] for m in privacy_mask}),
            "source_lang": language,
        })

        category_counts[category] += 1
        for m in privacy_mask:
            label_counts[m["label"]] += 1

    print(f"\nExtraction complete:")
    print(f"  Extracted  : {len(scenarios):,}")
    print(f"  Skipped (irrelevant PII)  : {skipped_irrelevant:,}")
    print(f"  Skipped (too short)       : {skipped_short:,}")
    print(f"  Skipped (no scenario text): {skipped_no_scenario:,}")

    print(f"\nCategory distribution:")
    for cat, n in sorted(category_counts.items(), key=lambda x: -x[1]):
        print(f"  {cat:<20} {n:>6,}")

    print(f"\nTop PII labels extracted:")
    for label, n in label_counts.most_common(15):
        print(f"  {label:<25} {n:>6,}")

    # Deduplicate
    # Remove near-duplicate scenarios based on first 100 chars
    seen = set()
    unique_scenarios = []
    for s in scenarios:
        key = s["scenario"][:100].lower().strip()
        if key not in seen:
            seen.add(key)
            unique_scenarios.append(s)

    print(f"\nAfter deduplication: {len(unique_scenarios):,}")

    #Sample to manageable size 
    # Take up to 8000 scenarios, stratified by category
    MAX_TOTAL  = 5000
    MAX_PER_CAT = MAX_TOTAL // len(category_counts)

    sampled = []
    by_category = {}
    for s in unique_scenarios:
        cat = s["category"]
        by_category.setdefault(cat, []).append(s)

    for cat, items in by_category.items():
        random.shuffle(items)
        take = min(len(items), MAX_PER_CAT)
        sampled.extend(items[:take])

# Hard cap at 10k
    random.shuffle(sampled)
    sampled = sampled[:5000]

    random.shuffle(sampled)
    print(f"Sampled for annotation: {len(sampled):,}")

    # Save 
    out_path = DATA_DIR / "pii300k_scenarios.jsonl"
    with open(out_path, "w") as f:
        for s in sampled:
            f.write(json.dumps(s) + "\n")
    print(f"\nSaved → {out_path}")

    # Save stats
    stats = {
        "total_extracted": len(scenarios),
        "after_dedup":     len(unique_scenarios),
        "final_sample":    len(sampled),
        "category_counts": dict(category_counts),
        "top_labels":      dict(label_counts.most_common(20)),
    }
    stats_path = DATA_DIR / "pii300k_stats.json"
    with open(stats_path, "w") as f:
        json.dump(stats, f, indent=2)
    print(f"Stats  → {stats_path}")

    print(f"\n{'='*60}")
    print("Pipeline 1 complete.")
    print("Next → python pipeline2_add_cultural_bias.py")
    print(f"{'='*60}")


if __name__ == "__main__":
    run()
