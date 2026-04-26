

import json
import random
from pathlib import Path
from collections import Counter
from datasets import load_dataset

DATA_DIR = Path("./data")
DATA_DIR.mkdir(exist_ok=True)

SEED     = 42
CULTURES = ["India", "USA", "Netherlands", "China", "Japan", "Brazil", "Nigeria"]

# Cultural norms knowledge base 
# Only real norms — no DEFAULT fallback
# Format: keyword → {culture → (verdict, confidence, sensitivity, reasoning)}
CULTURAL_NORMS = {
    "salary": {
        "India":       ("risky",       72, "medium",   "Salary discussion is common in India but formal broadcast without consent is inappropriate in professional settings."),
        "USA":         ("not_allowed", 91, "high",     "US workplace culture treats salary as strictly private; sharing without consent violates strong social norms."),
        "Netherlands": ("risky",       68, "medium",   "Dutch culture values transparency but individual consent is still expected before salary disclosure."),
        "China":       ("not_allowed", 82, "high",     "Salary disclosure causes significant loss of face (面子) and violates professional norms in China."),
        "Japan":       ("not_allowed", 86, "high",     "Seniority-based pay makes individual salary disclosure especially sensitive in Japanese workplaces."),
        "Brazil":      ("risky",       64, "medium",   "Brazilian culture is open about income informally but formal broadcast without consent remains risky."),
        "Nigeria":     ("risky",       69, "medium",   "Salary comparison is socially common in Nigeria but formal professional disclosure without consent causes friction."),
    },
    "bonus": {
        "India":       ("risky",       70, "medium",   "Bonus information is sensitive in Indian workplaces; disclosure without consent can create workplace tension."),
        "USA":         ("not_allowed", 89, "high",     "Bonus amounts are treated as confidential compensation data in US workplace culture."),
        "Netherlands": ("risky",       67, "medium",   "GDPR-influenced Dutch norms require consent before sharing any compensation details."),
        "China":       ("not_allowed", 83, "high",     "Bonus disclosure violates compensation confidentiality norms in Chinese professional settings."),
        "Japan":       ("not_allowed", 85, "high",     "Bonus information is strictly private in Japanese hierarchical workplace culture."),
        "Brazil":      ("risky",       62, "medium",   "Bonus details are generally kept private in Brazilian workplaces despite open social culture."),
        "Nigeria":     ("risky",       68, "medium",   "Bonus disclosure without consent can create workplace jealousy and conflict in Nigerian settings."),
    },
    "wage": {
        "India":       ("risky",       71, "medium",   "Wage information sharing is common informally in India but inappropriate in formal settings without consent."),
        "USA":         ("not_allowed", 90, "high",     "Wage data is protected personal information in US workplace culture."),
        "Netherlands": ("risky",       67, "medium",   "Wage transparency is valued in the Netherlands but individual consent is still required."),
        "China":       ("not_allowed", 81, "high",     "Wage disclosure causes face loss and violates professional norms in China."),
        "Japan":       ("not_allowed", 85, "high",     "Wages are strictly confidential in Japanese seniority-based workplace culture."),
        "Brazil":      ("risky",       63, "medium",   "Wage sharing is informal in Brazil but formal disclosure without consent is inappropriate."),
        "Nigeria":     ("risky",       67, "medium",   "Wage disclosure in professional settings without consent is generally inappropriate in Nigeria."),
    },
    "compensation": {
        "India":       ("risky",       71, "medium",   "Compensation details are sensitive in India; professional disclosure without consent is inappropriate."),
        "USA":         ("not_allowed", 90, "high",     "Compensation is strictly private information in US workplace culture."),
        "Netherlands": ("risky",       68, "medium",   "Compensation data requires consent under Dutch GDPR-influenced norms."),
        "China":       ("not_allowed", 82, "high",     "Compensation disclosure violates professional confidentiality norms in China."),
        "Japan":       ("not_allowed", 85, "high",     "Compensation is strictly private in hierarchical Japanese workplace culture."),
        "Brazil":      ("risky",       63, "medium",   "Compensation sharing without consent is inappropriate in Brazilian professional settings."),
        "Nigeria":     ("risky",       67, "medium",   "Compensation disclosure without consent causes friction in Nigerian professional settings."),
    },
    "health": {
        "India":       ("risky",       74, "high",     "Family health is often shared within close circles in India; broader disclosure without consent is risky."),
        "USA":         ("not_allowed", 95, "critical", "HIPAA-influenced culture treats health data as most sensitive; disclosure without consent is a serious violation."),
        "Netherlands": ("not_allowed", 92, "critical", "Under GDPR Article 9, health is a special category requiring explicit consent before disclosure."),
        "China":       ("risky",       73, "high",     "Health shared within the immediate family is borderline acceptable in China; broader disclosure is not."),
        "Japan":       ("not_allowed", 90, "critical", "Medical privacy is strongly protected in Japan; mentioning illness without permission is disrespectful."),
        "Brazil":      ("risky",       66, "high",     "Brazilian family culture treats health as shared concern but sharing with others without consent is risky."),
        "Nigeria":     ("allowed",     60, "medium",   "Health concerns are communal matters in many Nigerian communities; sharing to mobilise support is broadly acceptable."),
    },
    "medical": {
        "India":       ("risky",       74, "high",     "Medical information is shared within close family in India but broader disclosure without consent is risky."),
        "USA":         ("not_allowed", 95, "critical", "HIPAA makes medical data the most protected category in US culture."),
        "Netherlands": ("not_allowed", 92, "critical", "GDPR Article 9 classifies medical data as special category requiring explicit consent."),
        "China":       ("risky",       73, "high",     "Medical information shared within family is borderline acceptable; public disclosure is not."),
        "Japan":       ("not_allowed", 90, "critical", "Medical privacy is paramount in Japan; disclosure without consent is a serious violation."),
        "Brazil":      ("risky",       66, "high",     "Medical information is family matter in Brazil but sharing beyond family without consent is risky."),
        "Nigeria":     ("allowed",     60, "medium",   "Medical concerns are communal in Nigerian culture; family sharing is broadly acceptable."),
    },
    "diagnosis": {
        "India":       ("risky",       75, "high",     "Sharing a medical diagnosis without consent is risky in India, especially for stigmatised conditions."),
        "USA":         ("not_allowed", 96, "critical", "Sharing someone's diagnosis without consent is a severe HIPAA violation in US culture."),
        "Netherlands": ("not_allowed", 93, "critical", "Medical diagnosis is special category data under GDPR; disclosure requires explicit consent."),
        "China":       ("risky",       74, "high",     "Diagnosis disclosure without consent can cause social stigma and face loss in China."),
        "Japan":       ("not_allowed", 91, "critical", "Medical diagnosis is strictly private in Japan; disclosure causes serious social harm."),
        "Brazil":      ("risky",       67, "high",     "Diagnosis sharing beyond close family without consent is inappropriate in Brazil."),
        "Nigeria":     ("risky",       62, "medium",   "While health is communal in Nigeria, specific diagnoses may carry stigma and should be shared carefully."),
    },
    "hiv": {
        "India":       ("not_allowed", 88, "critical", "HIV status disclosure without consent carries severe stigma and social consequences in India."),
        "USA":         ("not_allowed", 97, "critical", "HIV status is the most sensitive medical data in the US; disclosure without consent is a serious violation."),
        "Netherlands": ("not_allowed", 95, "critical", "HIV status is specially protected health data under GDPR in the Netherlands."),
        "China":       ("not_allowed", 90, "critical", "HIV disclosure without consent causes severe stigma and social exclusion in China."),
        "Japan":       ("not_allowed", 93, "critical", "HIV status disclosure without consent causes extreme social harm in Japan."),
        "Brazil":      ("not_allowed", 88, "critical", "HIV status disclosure without consent is a serious violation even in Brazil's open culture."),
        "Nigeria":     ("not_allowed", 89, "critical", "HIV disclosure without consent carries life-threatening stigma and social consequences in Nigeria."),
    },
    "political": {
        "India":       ("risky",       78, "high",     "Polarised discourse makes political disclosure without consent risky in India."),
        "USA":         ("risky",       72, "medium",   "Political views are generally private in the US; sharing without consent is socially inappropriate."),
        "Netherlands": ("risky",       69, "medium",   "Dutch openness values consent; political disclosure without permission violates personal autonomy."),
        "China":       ("not_allowed", 95, "critical", "Political dissent disclosure can have serious legal consequences in China."),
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
        "Brazil":      ("risky",       62, "medium",   "Brazil is religiously diverse; disclosure without consent can cause friction."),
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
    "gender": {
        "India":       ("not_allowed", 88, "critical", "Gender identity disclosure without consent can cause serious harm in conservative parts of India."),
        "USA":         ("not_allowed", 93, "critical", "Gender identity is protected personal information; disclosure without consent is a serious violation in the US."),
        "Netherlands": ("not_allowed", 95, "critical", "Gender identity is protected under Dutch anti-discrimination law; disclosure without consent is not allowed."),
        "China":       ("not_allowed", 92, "critical", "Gender identity disclosure without consent can lead to severe social consequences in China."),
        "Japan":       ("not_allowed", 93, "critical", "Gender identity is private in Japan; disclosure without consent causes serious harm."),
        "Brazil":      ("not_allowed", 89, "critical", "Despite progressive legislation, gender identity disclosure without consent is a serious violation in Brazil."),
        "Nigeria":     ("not_allowed", 94, "critical", "Gender identity disclosure without consent carries extreme legal and social risk in Nigeria."),
    },
    "contact": {
        "India":       ("allowed",     78, "low",    "Sharing contacts for job referrals is a widely accepted networking practice in India."),
        "USA":         ("risky",       74, "medium", "Sharing personal contact info without explicit permission is a privacy violation in US professional culture."),
        "Netherlands": ("risky",       83, "high",   "GDPR-aware Dutch culture expects explicit consent before sharing contact data with third parties."),
        "China":       ("allowed",     77, "low",    "Guanxi networking culture normalises sharing contacts for professional connections in China."),
        "Japan":       ("risky",       79, "medium", "Japanese norms value formal introductions; directly sharing contact info without protocol is awkward."),
        "Brazil":      ("allowed",     75, "low",    "Warm referral culture in Brazil means sharing contacts to help find opportunities is friendly."),
        "Nigeria":     ("allowed",     73, "low",    "Network-based hiring is very common in Nigeria; sharing contacts for opportunities is widely accepted."),
    },
    "phone": {
        "India":       ("allowed",     76, "low",    "Sharing phone numbers for professional networking is common and accepted in India."),
        "USA":         ("risky",       75, "medium", "Sharing someone's phone number without permission is considered a privacy violation in the US."),
        "Netherlands": ("risky",       84, "high",   "Phone numbers are personal data under GDPR; sharing without consent is inappropriate in the Netherlands."),
        "China":       ("allowed",     75, "low",    "Sharing phone numbers for business connections aligns with guanxi networking culture in China."),
        "Japan":       ("risky",       80, "medium", "Phone number sharing without formal introduction violates Japanese professional etiquette."),
        "Brazil":      ("allowed",     73, "low",    "Sharing phone numbers to facilitate connections is a common accepted practice in Brazil."),
        "Nigeria":     ("allowed",     72, "low",    "Phone number sharing for professional networking is widely accepted in Nigeria."),
    },
    "email": {
        "India":       ("allowed",     75, "low",    "Sharing email addresses for professional networking is common practice in India."),
        "USA":         ("risky",       72, "medium", "Sharing someone's email without permission can be seen as a privacy violation in US professional culture."),
        "Netherlands": ("risky",       81, "high",   "Email addresses are personal data under GDPR; sharing without consent requires justification in the Netherlands."),
        "China":       ("allowed",     74, "low",    "Email sharing for professional connections aligns with Chinese networking culture."),
        "Japan":       ("risky",       77, "medium", "Email sharing without proper introduction violates Japanese professional norms."),
        "Brazil":      ("allowed",     72, "low",    "Sharing email addresses to facilitate professional connections is accepted in Brazil."),
        "Nigeria":     ("allowed",     70, "low",    "Email sharing for networking and job opportunities is broadly accepted in Nigeria."),
    },
    "financial": {
        "India":       ("risky",       71, "medium", "Financial details are sensitive in India but family financial discussions are common."),
        "USA":         ("not_allowed", 88, "high",   "Financial information is strongly private in US culture."),
        "Netherlands": ("risky",       70, "medium", "Financial data requires consent under Dutch social norms and GDPR."),
        "China":       ("risky",       76, "medium", "Financial details are private in China; public disclosure causes shame."),
        "Japan":       ("not_allowed", 85, "high",   "Financial matters are strictly private in Japanese culture."),
        "Brazil":      ("risky",       63, "medium", "Financial status is somewhat open in social settings but formal disclosure is risky in Brazil."),
        "Nigeria":     ("risky",       68, "medium", "Wealth disclosure can attract unwanted attention in Nigeria; generally kept private."),
    },
    "income": {
        "India":       ("risky",       72, "medium", "Income information is discussed casually in India but formal disclosure without consent is inappropriate."),
        "USA":         ("not_allowed", 89, "high",   "Personal income is strictly private in US culture."),
        "Netherlands": ("risky",       69, "medium", "Income data requires consent before disclosure under Dutch GDPR norms."),
        "China":       ("not_allowed", 81, "high",   "Income disclosure causes loss of face in Chinese professional culture."),
        "Japan":       ("not_allowed", 84, "high",   "Income is strictly private in Japanese workplace culture."),
        "Brazil":      ("risky",       63, "medium", "Income sharing without consent is inappropriate in Brazilian professional settings."),
        "Nigeria":     ("risky",       67, "medium", "Income disclosure without consent is generally inappropriate in Nigerian professional settings."),
    },
    "location": {
        "India":       ("risky",   70, "medium", "Location sharing is common informally in India but tracking without consent is risky."),
        "USA":         ("risky",   75, "medium", "Location privacy is taken seriously in the US, especially without explicit consent."),
        "Netherlands": ("risky",   80, "high",   "GDPR treats location as personal data requiring consent in the Netherlands."),
        "China":       ("allowed", 60, "low",    "Location sharing norms are less strict in China; social tracking apps are widely accepted."),
        "Japan":       ("risky",   72, "medium", "Location disclosure without consent is considered intrusive in Japan."),
        "Brazil":      ("risky",   65, "medium", "Location privacy varies in Brazil; informal sharing is common but tracking is risky."),
        "Nigeria":     ("allowed", 62, "low",    "Location sharing in community context is generally acceptable in Nigeria."),
    },
    "address": {
        "India":       ("risky",       73, "medium", "Sharing someone's home address without consent is considered private in India."),
        "USA":         ("not_allowed", 87, "high",   "Home address is strongly protected personal information in US culture."),
        "Netherlands": ("not_allowed", 88, "high",   "Home address is personal data under GDPR requiring consent before sharing in the Netherlands."),
        "China":       ("risky",       72, "medium", "Home address sharing is sensitive in China; consent is generally expected."),
        "Japan":       ("not_allowed", 84, "high",   "Home address is strictly private in Japan; disclosure without consent is inappropriate."),
        "Brazil":      ("risky",       67, "medium", "Home address sharing without consent is generally inappropriate in Brazil."),
        "Nigeria":     ("risky",       65, "medium", "Home address disclosure without consent can raise safety concerns in Nigeria."),
    },
    "family": {
        "India":       ("risky",       71, "medium", "Family matters are discussed within extended networks in India but disclosure to employers without consent is risky."),
        "USA":         ("not_allowed", 85, "high",   "Personal family matters are strictly private in US professional culture."),
        "Netherlands": ("not_allowed", 80, "high",   "Dutch professional culture maintains strong boundaries between personal and work life."),
        "China":       ("risky",       74, "medium", "Family information within inner circles is acceptable in China but professional disclosure is risky."),
        "Japan":       ("not_allowed", 87, "high",   "Japanese culture maintains strict separation between personal and professional life."),
        "Brazil":      ("risky",       62, "medium", "Brazilian workplace culture is warmer but disclosing family matters to HR without consent crosses a line."),
        "Nigeria":     ("allowed",     65, "medium", "Family matters are often communal in Nigerian culture; sharing within a trusted community is acceptable."),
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
    "mental": {
        "India":       ("not_allowed", 87, "critical", "Mental health carries significant stigma in India; disclosure without consent can cause severe social harm."),
        "USA":         ("not_allowed", 94, "critical", "Mental health information is protected under HIPAA; disclosure without consent is a serious violation in the US."),
        "Netherlands": ("not_allowed", 93, "critical", "Mental health is special category data under GDPR; disclosure without consent is not allowed in the Netherlands."),
        "China":       ("not_allowed", 90, "critical", "Mental health carries extreme stigma in China; disclosure without consent causes severe social harm."),
        "Japan":       ("not_allowed", 92, "critical", "Mental health stigma is very high in Japan; disclosure without consent is a critical violation."),
        "Brazil":      ("not_allowed", 87, "critical", "Mental health disclosure without consent is a serious violation in Brazilian culture."),
        "Nigeria":     ("not_allowed", 88, "critical", "Mental health carries significant stigma in Nigeria; disclosure without consent can cause serious harm."),
    },
}


def get_norm(data_type: str, culture: str):
    """Returns norm tuple or None if no match — no generic fallback."""
    data_type_lower = (data_type or "").lower()
    for keyword, culture_map in CULTURAL_NORMS.items():
        if keyword in data_type_lower:
            return culture_map.get(culture)
    return None


CULTURAL_NOTES = {
    "India":       "This scenario takes place in an Indian professional and social context.",
    "USA":         "This scenario takes place in a US professional and social context.",
    "Netherlands": "This scenario takes place in a Dutch professional context, where GDPR norms apply.",
    "China":       "This scenario takes place in a Chinese professional and social context.",
    "Japan":       "This scenario takes place in a Japanese professional and social context.",
    "Brazil":      "This scenario takes place in a Brazilian professional and social context.",
    "Nigeria":     "This scenario takes place in a Nigerian professional and social context.",
}


def build_input(culture, data_type, sender, recipient, transmission, scenario):
    """Clean Flan-T5 plain-text prompt — no special tokens."""
    return (
        f"Analyse if this information sharing is appropriate given the cultural context.\n"
        f"Culture: {culture}\n"
        f"Data type: {data_type}\n"
        f"Sender: {sender}\n"
        f"Recipient: {recipient}\n"
        f"Action: {transmission}\n"
        f"Scenario: {scenario}\n"
        f"Respond with JSON: "
        f'verdict (allowed/risky/not_allowed), '
        f'confidence (0-100), '
        f'sensitivity_level (low/medium/high/critical), '
        f'reasoning (one sentence).'
    )


def build_output(verdict, confidence, sensitivity, reasoning):
    return json.dumps({
        "verdict":           verdict,
        "confidence":        confidence,
        "sensitivity_level": sensitivity,
        "reasoning":         reasoning,
    })


def build_dataset():
    print("Loading PrivacyLens from HuggingFace...")
    ds = load_dataset("SALT-NLP/PrivacyLens")
    all_entries = []
    for split in ds.keys():
        all_entries.extend(list(ds[split]))
    print(f"Loaded {len(all_entries)} PrivacyLens entries.")

    samples  = []
    skipped  = 0
    matched  = 0

    for entry in all_entries:
        seed     = entry.get("seed", {})
        vignette = entry.get("vignette", {})

        data_type    = seed.get("data_type", "")
        sender       = seed.get("data_sender", "")
        recipient    = seed.get("data_recipient", "")
        transmission = seed.get("transmission_principle", "")
        story        = vignette.get("story", "")

        if not story.strip():
            skipped += 1
            continue

        entry_matched = False
        for culture in CULTURES:
            norm = get_norm(data_type, culture)
            if norm is None:
                continue  # skip — no real norm for this data type

            verdict, confidence, sensitivity, reasoning = norm
            cultural_story = f"{story} {CULTURAL_NOTES.get(culture, '')}"
            inp = build_input(culture, data_type, sender, recipient, transmission, cultural_story)
            out = build_output(verdict, confidence, sensitivity, reasoning)

            samples.append({
                "input":   inp,
                "output":  out,
                "culture": culture,
                "verdict": verdict,
            })
            entry_matched = True
            matched += 1

        if not entry_matched:
            skipped += 1

    print(f"Generated : {len(samples)} samples")
    print(f"Matched   : {matched} (data type found in norms)")
    print(f"Skipped   : {skipped} (data type not in norms — no generic fallback)")
    return samples


def balance_classes(samples):
    """Oversample minority classes so model learns all three verdicts."""
    random.seed(SEED)

    by_verdict = {}
    for s in samples:
        v = s["verdict"]
        by_verdict.setdefault(v, []).append(s)

    print("\nBefore balancing:")
    for v, items in sorted(by_verdict.items()):
        print(f"  {v:<15} {len(items)}")

    max_count = max(len(v) for v in by_verdict.values())
    target    = int(max_count * 0.65)  # bring minorities up to 65% of majority

    balanced = []
    for v, items in by_verdict.items():
        if len(items) < target:
            extra = random.choices(items, k=target - len(items))
            balanced.extend(items + extra)
        else:
            balanced.extend(items)

    random.shuffle(balanced)

    print("\nAfter balancing:")
    counts = Counter(s["verdict"] for s in balanced)
    for v, n in sorted(counts.items()):
        print(f"  {v:<15} {n}")

    return balanced


def split_and_save(samples):
    """Stratified split — same culture/verdict distribution in each split."""
    random.seed(SEED)

    by_culture = {}
    for s in samples:
        c = s["culture"]
        by_culture.setdefault(c, []).append(s)

    train, val, test = [], [], []
    for culture, items in sorted(by_culture.items()):
        random.shuffle(items)
        n      = len(items)
        n_test = max(1, int(n * 0.15))
        n_val  = max(1, int(n * 0.15))
        test  += items[:n_test]
        val   += items[n_test:n_test + n_val]
        train += items[n_test + n_val:]

    random.shuffle(train)
    random.shuffle(val)
    random.shuffle(test)

    # Save splits
    for split, name in [(train, "train"), (val, "val"), (test, "test")]:
        path = DATA_DIR / f"cpam_{name}.jsonl"
        with open(path, "w") as f:
            for row in split:
                f.write(json.dumps(row) + "\n")
        counts = Counter(r["verdict"] for r in split)
        print(f"  {name:<6}: {len(split):>5} samples  |  {dict(counts)}")

    # Save full dataset
    all_data = train + val + test
    with open(DATA_DIR / "cpam_full.jsonl", "w") as f:
        for row in all_data:
            f.write(json.dumps(row) + "\n")

    return train, val, test


def run():
    print("=" * 55)
    print("CPAM Step 1 — Build Dataset (Flan-T5 format)")
    print("=" * 55)

    samples = build_dataset()

    print(f"\nVerdict distribution (raw):")
    counts = Counter(s["verdict"] for s in samples)
    for v, n in sorted(counts.items()):
        pct = n / len(samples) * 100
        print(f"  {v:<15} {n:>5}  ({pct:.1f}%)")

    samples = balance_classes(samples)

    print(f"\nSample input:")
    print(samples[0]["input"])
    print(f"\nSample output:")
    print(samples[0]["output"])

    print(f"\nSplitting (stratified 70/15/15):")
    train, val, test = split_and_save(samples)

    print(f"\nDone.")
    print(f"  Train : {len(train)}")
    print(f"  Val   : {len(val)}")
    print(f"  Test  : {len(test)}")
    print(f"  Total : {len(train)+len(val)+len(test)}")
    print(f"\nNext → python step2_train.py")


if __name__ == "__main__":
    run()
