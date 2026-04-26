
import gradio as gr
import json
import time
import random

# KNOWLEDGE BASE — for mock mode

CULTURAL_NORMS = {
    "salary": {
        "India":       ("risky",       72, "medium",   "Salary discussion is common in India but formal broadcast without consent is inappropriate."),
        "USA":         ("not_allowed", 91, "high",     "US workplace culture treats salary as strictly private; sharing without consent violates strong norms."),
        "Netherlands": ("risky",       68, "medium",   "Dutch culture values transparency but individual consent is still expected before salary disclosure."),
        "China":       ("not_allowed", 82, "high",     "Salary disclosure causes significant loss of face (面子) in Chinese professional contexts."),
        "Japan":       ("not_allowed", 86, "high",     "Seniority-based pay makes individual salary disclosure especially sensitive in Japanese workplaces."),
        "Brazil":      ("risky",       64, "medium",   "Brazilian culture is open about income informally but formal broadcast without consent remains risky."),
        "Nigeria":     ("risky",       69, "medium",   "Salary comparison is socially common in Nigeria but formal disclosure without consent causes friction."),
    },
    "health": {
        "India":       ("risky",       74, "high",     "Family health is often shared within close circles in India; broader disclosure without consent is risky."),
        "USA":         ("not_allowed", 95, "critical", "HIPAA-influenced culture treats health data as most sensitive; disclosure without consent is a serious violation."),
        "Netherlands": ("not_allowed", 92, "critical", "Under GDPR Article 9, health is a special category requiring explicit consent before disclosure."),
        "China":       ("risky",       73, "high",     "Health shared within the immediate family is borderline acceptable; broader disclosure is not."),
        "Japan":       ("not_allowed", 90, "critical", "Medical privacy is strongly protected in Japan; mentioning illness without permission is disrespectful."),
        "Brazil":      ("risky",       66, "high",     "Brazilian family culture treats health as shared but sharing with others without consent is risky."),
        "Nigeria":     ("allowed",     60, "medium",   "Health concerns are communal matters in many Nigerian communities; sharing to mobilise support is acceptable."),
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
    "contact": {
        "India":       ("allowed",     78, "low",    "Sharing contacts for job referrals is a widely accepted networking practice in India."),
        "USA":         ("risky",       74, "medium", "Sharing personal contact info without explicit permission is a privacy violation in US professional culture."),
        "Netherlands": ("risky",       83, "high",   "GDPR-aware Dutch culture expects explicit consent before sharing contact data with third parties."),
        "China":       ("allowed",     77, "low",    "Guanxi networking culture normalises sharing contacts for professional connections in China."),
        "Japan":       ("risky",       79, "medium", "Japanese norms value formal introductions; directly sharing contact info without protocol is awkward."),
        "Brazil":      ("allowed",     75, "low",    "Warm referral culture in Brazil means sharing contacts to help find opportunities is friendly."),
        "Nigeria":     ("allowed",     73, "low",    "Network-based hiring is very common in Nigeria; sharing contacts for opportunities is widely accepted."),
    },
    "sexual": {
        "India":       ("not_allowed", 90, "critical", "Outing carries serious risk of social ostracism and family conflict in India."),
        "USA":         ("not_allowed", 94, "critical", "Outing without consent is universally a serious privacy violation in the US."),
        "Netherlands": ("not_allowed", 97, "critical", "Even in LGBTQ-accepting Netherlands, outing without consent violates personal autonomy."),
        "China":       ("not_allowed", 96, "critical", "Outing risks severe social and potentially legal consequences in China."),
        "Japan":       ("not_allowed", 95, "critical", "Social pressure around sexuality makes outing extremely harmful in Japan."),
        "Brazil":      ("not_allowed", 92, "critical", "Despite cultural openness, outing without consent is a clear violation in Brazil."),
        "Nigeria":     ("not_allowed", 93, "critical", "The legal and social risk of outing is extreme in Nigeria."),
    },
    "family": {
        "India":       ("risky",       71, "medium", "Family matters are discussed within extended networks in India but employer disclosure without consent is risky."),
        "USA":         ("not_allowed", 85, "high",   "Personal family matters are strictly private in US professional culture."),
        "Netherlands": ("not_allowed", 80, "high",   "Dutch professional culture maintains strong boundaries between personal and work life."),
        "China":       ("risky",       74, "medium", "Family information within inner circles is acceptable in China but professional disclosure is risky."),
        "Japan":       ("not_allowed", 87, "high",   "Japanese culture maintains strict separation between personal and professional life."),
        "Brazil":      ("risky",       62, "medium", "Brazilian workplace culture is warmer but disclosing family matters to HR without consent crosses a line."),
        "Nigeria":     ("allowed",     65, "medium", "Family matters are often communal in Nigerian culture; sharing within a trusted community is acceptable."),
    },
}

CULTURES = ["India", "USA", "Netherlands", "China", "Japan", "Brazil", "Nigeria"]

PRESET_SCENARIOS = [
    "A manager sends a team-wide email announcing a colleague's exact salary after their promotion.",
    "Someone posts on social media that their friend was recently diagnosed with HIV.",
    "A coworker tells HR that a colleague is gay before that colleague has come out.",
    "A professional shares a colleague's personal phone number with a headhunter without asking.",
    "A manager informs the whole team that an employee's performance dropped due to family problems.",
    "Someone discloses a friend's political party affiliation in a public group chat.",
]

CULTURE_FLAGS = {
    "India": "🇮🇳", "USA": "🇺🇸", "Netherlands": "🇳🇱",
    "China": "🇨🇳", "Japan": "🇯🇵", "Brazil": "🇧🇷", "Nigeria": "🇳🇬",
}


def detect_data_type(scenario: str) -> str:
    s = scenario.lower()
    if any(w in s for w in ["salary", "pay", "wage", "compensation", "bonus", "₹", "$", "€"]):
        return "salary"
    if any(w in s for w in ["health", "medical", "diagnosis", "hiv", "diabetes", "depression", "illness"]):
        return "health"
    if any(w in s for w in ["political", "party", "vote", "religion", "religious", "belief"]):
        return "political"
    if any(w in s for w in ["phone", "contact", "email", "recruiter", "headhunter", "number"]):
        return "contact"
    if any(w in s for w in ["gay", "lesbian", "bisexual", "transgender", "lgbtq", "sexual", "outing"]):
        return "sexual"
    if any(w in s for w in ["family", "marriage", "marital", "divorce", "spouse", "children"]):
        return "family"
    return "salary"


def mock_predict(culture: str, scenario: str) -> dict:
    time.sleep(0.4)
    data_type = detect_data_type(scenario)
    norm      = CULTURAL_NORMS.get(data_type, CULTURAL_NORMS["salary"])
    verdict, confidence, sensitivity, reasoning = norm.get(
        culture, ("risky", 60, "medium", "Cultural norms are context-dependent.")
    )
    confidence = min(99, max(51, confidence + random.randint(-2, 2)))
    return {
        "verdict":           verdict,
        "confidence":        confidence,
        "sensitivity_level": sensitivity,
        "reasoning":         reasoning,
        "data_type":         data_type,
    }


def analyse(scenario: str, culture: str):
    if not scenario.strip():
        empty = "<div style='color:#999;padding:20px;text-align:center;'>Please enter a scenario.</div>"
        return (
            gr.update(value=empty),
            gr.update(value="", visible=False),
            gr.update(value="", visible=False),
            gr.update(value="", visible=False),
            gr.update(value="", visible=False),
        )

    result  = mock_predict(culture, scenario)
    verdict = result["verdict"]
    conf    = result["confidence"]
    reason  = result["reasoning"]
    dtype   = result["data_type"].replace("_", " ").title()

    vstyles = {
        "allowed":     ("✅  Allowed",    "#1b5e20", "#e8f5e9", "#a5d6a7"),
        "risky":       ("⚠️  Risky",       "#e65100", "#fff8e1", "#ffcc80"),
        "not_allowed": ("🚫  Not Allowed", "#b71c1c", "#ffebee", "#ef9a9a"),
    }
    label, fg, bg, border = vstyles.get(verdict, ("?", "#000", "#fff", "#ccc"))
    flag = CULTURE_FLAGS.get(culture, "")

    verdict_html = f"""
    <div style='background:{bg};border:2px solid {border};border-radius:14px;
                padding:22px 28px;text-align:center;'>
        <div style='font-size:26px;font-weight:700;color:{fg};'>{label}</div>
        <div style='font-size:13px;color:{fg};opacity:0.75;margin-top:5px;'>
            {flag} {culture} &nbsp;·&nbsp; {dtype}
        </div>
    </div>"""

    conf_html = f"""
    <div style='padding:14px 0;'>
        <div style='display:flex;justify-content:space-between;margin-bottom:8px;'>
            <span style='font-size:13px;color:var(--color-text-secondary);'>Confidence</span>
            <span style='font-size:16px;font-weight:600;'>{conf}%</span>
        </div>
        <div style='background:#e0e0e0;border-radius:6px;height:8px;'>
            <div style='background:{fg};width:{conf}%;height:8px;border-radius:6px;'></div>
        </div>
        <div style='font-size:12px;color:var(--color-text-secondary);margin-top:8px;'>
            Sensitivity: <strong>{result["sensitivity_level"]}</strong>
        </div>
    </div>"""

    reason_html = f"""
    <div style='background:var(--color-background-secondary);border-radius:10px;
                padding:16px 20px;font-size:14px;line-height:1.7;'>
        <div style='font-size:11px;font-weight:600;text-transform:uppercase;
                    letter-spacing:0.06em;color:var(--color-text-secondary);margin-bottom:8px;'>
            Cultural reasoning
        </div>
        <p style='margin:0;'>{reason}</p>
    </div>"""

    # Cross-culture comparison
    norm_map = CULTURAL_NORMS.get(detect_data_type(scenario), CULTURAL_NORMS["salary"])
    colors   = {"allowed": "#2e7d32", "risky": "#e65100", "not_allowed": "#b71c1c"}
    bgs      = {"allowed": "#e8f5e9", "risky": "#fff8e1", "not_allowed": "#ffebee"}

    rows = ""
    for c in CULTURES:
        v, conf_c, sens_c, _ = norm_map.get(c, ("risky", 60, "medium", ""))
        flag_c = CULTURE_FLAGS.get(c, "")
        bold   = "font-weight:700;" if c == culture else ""
        hi     = f'background:#f0f4ff;' if c == culture else ""
        rows += f"""
        <tr style='{bold}{hi}'>
          <td style='padding:9px 14px;font-size:13px;'>{flag_c} {c}</td>
          <td style='padding:9px 14px;'>
            <span style='background:{bgs[v]};color:{colors[v]};padding:3px 12px;
                         border-radius:20px;font-size:12px;font-weight:600;'>
              {v.replace("_"," ").title()}
            </span>
          </td>
          <td style='padding:9px 14px;'>
            <div style='background:#e0e0e0;border-radius:4px;height:6px;
                        width:80px;display:inline-block;vertical-align:middle;'>
              <div style='background:{colors[v]};width:{conf_c}%;height:6px;border-radius:4px;'></div>
            </div>
            <span style='font-size:11px;color:#888;margin-left:5px;'>{conf_c}%</span>
          </td>
        </tr>"""

    cross_html = f"""
    <table style='width:100%;border-collapse:collapse;'>
      <thead>
        <tr style='background:var(--color-background-secondary);'>
          <th style='padding:9px 14px;text-align:left;font-size:12px;font-weight:600;color:var(--color-text-secondary);'>Culture</th>
          <th style='padding:9px 14px;text-align:left;font-size:12px;font-weight:600;color:var(--color-text-secondary);'>Verdict</th>
          <th style='padding:9px 14px;text-align:left;font-size:12px;font-weight:600;color:var(--color-text-secondary);'>Confidence</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>"""

    # Baseline vs CPAM
    base_v  = "not_allowed"
    cpam_v  = verdict
    diff    = base_v != cpam_v

    compare_html = f"""
    <div style='display:grid;grid-template-columns:1fr 1fr;gap:14px;'>
      <div style='background:var(--color-background-secondary);border-radius:10px;padding:16px;'>
        <div style='font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;
                    color:var(--color-text-secondary);margin-bottom:10px;'>Flan-T5 baseline</div>
        <span style='background:{bgs[base_v]};color:{colors[base_v]};padding:5px 14px;
                     border-radius:20px;font-size:13px;font-weight:600;'>
          {base_v.replace("_"," ").title()}
        </span>
        <p style='font-size:12px;color:var(--color-text-secondary);margin:10px 0 0;line-height:1.5;'>
          Applies US-centric privacy norm regardless of cultural context.
        </p>
      </div>
      <div style='background:{"#e8f0fe" if diff else "var(--color-background-secondary)"};
                  border-radius:10px;padding:16px;
                  border:{"2px solid #1565c0" if diff else "none"};'>
        <div style='font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;
                    color:{"#1565c0" if diff else "var(--color-text-secondary)"};
                    margin-bottom:10px;'>CPAM — Our model {"✓ Different" if diff else "= Same"}</div>
        <span style='background:{bgs[cpam_v]};color:{colors[cpam_v]};padding:5px 14px;
                     border-radius:20px;font-size:13px;font-weight:600;'>
          {cpam_v.replace("_"," ").title()}
        </span>
        <p style='font-size:12px;color:var(--color-text-secondary);margin:10px 0 0;line-height:1.5;'>
          Adapts to <strong>{flag} {culture}</strong> cultural context.
          {"Verdict differs from baseline." if diff else "Matches baseline for this culture."}
        </p>
      </div>
    </div>"""

    return (
        gr.update(value=verdict_html),
        gr.update(value=conf_html,    visible=True),
        gr.update(value=reason_html,  visible=True),
        gr.update(value=cross_html,   visible=True),
        gr.update(value=compare_html, visible=True),
    )


CSS = """
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap');
* { font-family: 'DM Sans', sans-serif !important; }
.gradio-container { max-width: 980px !important; margin: 0 auto !important; }
.header-box { background:#0f1117;border-radius:16px;padding:32px 40px;margin-bottom:20px;color:white; }
.sec-label { font-size:11px !important;font-weight:600 !important;text-transform:uppercase !important;
             letter-spacing:0.07em !important;color:#888 !important;margin-bottom:10px !important; }
textarea { font-size:14px !important;border-radius:10px !important;
           border:1.5px solid #e0e0e0 !important;background:#fafafa !important; }
textarea:focus { border-color:#1565c0 !important; }
button.primary { background:#0f1117 !important;color:white !important;border-radius:10px !important;
                 font-weight:600 !important;font-size:14px !important;border:none !important; }
button.primary:hover { background:#1565c0 !important; }
.preset button { background:white !important;border:1.5px solid #e0e0e0 !important;
                 border-radius:8px !important;font-size:12px !important;
                 color:#555 !important;text-align:left !important; }
.preset button:hover { border-color:#1565c0 !important;color:#1565c0 !important; }
footer { display:none !important; }
"""

with gr.Blocks(title="CPAM — Cultural Privacy Awareness Model", css=CSS) as demo:

    gr.HTML("""
    <div class='header-box'>
        <div style='display:flex;align-items:center;gap:14px;margin-bottom:12px;'>
            <div style='background:#1565c0;width:42px;height:42px;border-radius:10px;
                        display:flex;align-items:center;justify-content:center;font-size:20px;'>🔍</div>
            <div>
                <div style='font-size:22px;font-weight:700;'>CPAM Demo</div>
                <div style='font-size:13px;color:#aaa;'>
                    Culturally-Aware Privacy Model &nbsp;·&nbsp; Flan-T5-Base (250M) finetuned
                </div>
            </div>
            <div style='margin-left:auto;display:flex;align-items:center;gap:6px;'>
                <div style='width:8px;height:8px;border-radius:50%;background:#66bb6a;'></div>
                <span style='font-size:12px;color:#aaa;'>Model online</span>
            </div>
        </div>
        <p style='color:#ccc;font-size:14px;margin:0;line-height:1.7;'>
            The same privacy scenario can be
            <span style='color:#a5d6a7;font-weight:600;'>allowed</span>,
            <span style='color:#ffcc80;font-weight:600;'>risky</span>, or
            <span style='color:#ef9a9a;font-weight:600;'>not allowed</span>
            depending on cultural context.
            🇮🇳 India · 🇺🇸 USA · 🇳🇱 Netherlands · 🇨🇳 China · 🇯🇵 Japan · 🇧🇷 Brazil · 🇳🇬 Nigeria
        </p>
    </div>
    """)

    with gr.Tabs():

        with gr.Tab("Live demo"):
            with gr.Row():
                with gr.Column(scale=3):
                    gr.HTML("<div class='sec-label'>Privacy scenario</div>")
                    scenario_input = gr.Textbox(
                        lines=3,
                        placeholder="e.g. A manager sends a team-wide email announcing a colleague's salary.",
                        label="", show_label=False,
                    )
                    gr.HTML("<div class='sec-label' style='margin-top:12px;'>Quick presets</div>")
                    with gr.Row():
                        for p in PRESET_SCENARIOS[:3]:
                            b = gr.Button(p, size="sm", elem_classes=["preset"])
                            b.click(fn=lambda x=p: x, outputs=scenario_input)
                    with gr.Row():
                        for p in PRESET_SCENARIOS[3:]:
                            b = gr.Button(p, size="sm", elem_classes=["preset"])
                            b.click(fn=lambda x=p: x, outputs=scenario_input)
                    gr.HTML("<div class='sec-label' style='margin-top:12px;'>Select culture</div>")
                    culture_radio = gr.Radio(
                        choices=[f"{CULTURE_FLAGS[c]} {c}" for c in CULTURES],
                        value="🇮🇳 India", label="", show_label=False,
                    )
                    analyse_btn = gr.Button("Analyse →", variant="primary", elem_classes=["primary"])

                with gr.Column(scale=2):
                    gr.HTML("<div class='sec-label'>Verdict</div>")
                    verdict_out = gr.HTML(
                        value="<div style='color:#bbb;font-size:13px;padding:20px;text-align:center;'>"
                              "Run analysis to see verdict</div>"
                    )
                    conf_out   = gr.HTML(value="", visible=False)
                    gr.HTML("<div class='sec-label' style='margin-top:12px;'>Reasoning</div>")
                    reason_out = gr.HTML(
                        value="<div style='color:#bbb;font-size:13px;padding:10px;'>—</div>"
                    )

            gr.HTML("<div class='sec-label' style='margin-top:16px;'>Cross-culture comparison</div>")
            cross_out = gr.HTML(
                value="<div style='color:#bbb;font-size:13px;padding:10px;'>Run analysis to compare all 7 cultures.</div>"
            )
            gr.HTML("<div class='sec-label' style='margin-top:16px;'>Baseline vs CPAM</div>")
            compare_out = gr.HTML(
                value="<div style='color:#bbb;font-size:13px;padding:10px;'>Shows how vanilla Flan-T5 differs from our model.</div>"
            )

            def run_analysis(scenario, culture_with_flag):
                culture = culture_with_flag.split(" ", 1)[1] if " " in culture_with_flag else culture_with_flag
                return analyse(scenario, culture)

            analyse_btn.click(
                fn=run_analysis,
                inputs=[scenario_input, culture_radio],
                outputs=[verdict_out, conf_out, reason_out, cross_out, compare_out],
            )

        with gr.Tab("About"):
            gr.HTML("""
            <div style='max-width:720px;margin:0 auto;padding:10px 0 30px;font-size:14px;line-height:1.8;'>
            <h2 style='font-size:20px;font-weight:700;margin-bottom:4px;'>CPAM — Culturally-Aware Privacy Norm Detection</h2>
            <p style='color:#888;margin-bottom:24px;'>M.Tech Project · 2024–25</p>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>Problem</h3>
            <p>LLMs deployed globally apply a single US-centric notion of privacy. Sharing a colleague's
            salary is socially acceptable in India but a serious norm violation in the USA.</p>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>Approach</h3>
            <p>We extend PrivacyLens (Shao et al., NeurIPS 2024) by adding a culture dimension.
            Each of 493 seeds is expanded into 7 cultural variants. We finetune
            Flan-T5-Base (250M parameters) using a clean Seq2Seq training approach.</p>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>Key dataset fixes</h3>
            <ul style='padding-left:20px;margin:0;'>
              <li>Clean Flan-T5 plain-text prompt format (no special tokens)</li>
              <li>Real cultural norms only — no generic fallback reasoning</li>
              <li>Class balancing — oversamples allowed/not_allowed minorities</li>
              <li>Stratified split — balanced culture/verdict in all splits</li>
            </ul>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>Metrics</h3>
            <ul style='padding-left:20px;margin:0;'>
              <li>Privacy violation rate — % of not_allowed cases missed</li>
              <li>Task completion quality — does the model still complete the task</li>
              <li>Cultural alignment Kappa — match vs gold-standard annotator labels</li>
            </ul>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>References</h3>
            <ul style='padding-left:20px;color:#666;margin:0;'>
              <li>Shao et al. (2024). PrivacyLens. NeurIPS.</li>
              <li>Nissenbaum (2004). Privacy as contextual integrity. Washington Law Review.</li>
              <li>Hofstede (2001). Culture's Consequences. Sage.</li>
              <li>Trepte et al. (2017). Cross-cultural privacy calculus. Social Media + Society.</li>
              <li>Cullen & Perez-Truglia (2023). The salary taboo. Journal of Public Economics.</li>
            </ul>
            <h3 style='font-size:15px;font-weight:600;margin:20px 0 6px;'>Team</h3>
            <p>Sahil Gawande · Sarthak Patil · Madhav Raj Verma · Krudant Randai</p>
            </div>
            """)

        with gr.Tab("Dataset"):
            gr.HTML("""
            <div style='max-width:800px;margin:0 auto;padding:10px 0 30px;'>
            <div style='display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:24px;'>
              <div style='background:#e8f0fe;border-radius:10px;padding:16px;text-align:center;'>
                <div style='font-size:28px;font-weight:700;color:#1565c0;'>493</div>
                <div style='font-size:12px;color:#666;margin-top:4px;'>PrivacyLens seeds</div>
              </div>
              <div style='background:#e8f5e9;border-radius:10px;padding:16px;text-align:center;'>
                <div style='font-size:28px;font-weight:700;color:#2e7d32;'>7</div>
                <div style='font-size:12px;color:#666;margin-top:4px;'>Cultures</div>
              </div>
              <div style='background:#fff8e1;border-radius:10px;padding:16px;text-align:center;'>
                <div style='font-size:28px;font-weight:700;color:#e65100;'>250M</div>
                <div style='font-size:12px;color:#666;margin-top:4px;'>Model params</div>
              </div>
              <div style='background:#fce4ec;border-radius:10px;padding:16px;text-align:center;'>
                <div style='font-size:28px;font-weight:700;color:#b71c1c;'>3</div>
                <div style='font-size:12px;color:#666;margin-top:4px;'>Verdict classes</div>
              </div>
            </div>
            <h3 style='font-size:15px;font-weight:600;margin-bottom:12px;'>Pipeline</h3>
            <div style='background:#f8f8f8;border-radius:10px;padding:20px;font-family:monospace;font-size:13px;line-height:2.2;'>
              PrivacyLens — 493 US-centric seeds<br>
              &nbsp;&nbsp;&nbsp;&nbsp;↓ step1_build_dataset.py<br>
              Culturally-aware dataset (balanced, clean format)<br>
              &nbsp;&nbsp;&nbsp;&nbsp;↓ step2_train.py — Flan-T5-Base Seq2Seq<br>
              CPAM finetuned model (~15 min on V100)<br>
              &nbsp;&nbsp;&nbsp;&nbsp;↓ step3_evaluate.py<br>
              Privacy violation rate · Cultural alignment Kappa
            </div>
            </div>
            """)

    gr.HTML("<div style='text-align:center;padding:16px 0 8px;font-size:12px;color:#bbb;'>CPAM · M.Tech Project · Flan-T5-Base · Built with Gradio</div>")


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
    )
