# Serendipity Engine (`wb-shift-agent`) 🧬✨

> **Turn "Weird Gels" Into Scientific Breakthroughs.**  
> **Automated Serendipity, Anomaly Triage & Mechanistic Hypothesis Discovery for Wet-Lab Biology**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-1A73E8?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Streamlit Cloud UI](https://img.shields.io/badge/UI-Google_Cloud_Style-1E8E3E?style=flat-square)](app.py)
[![Models](https://img.shields.io/badge/AI-Gemini_%7C_OpenAI_%7C_Anthropic-9334E6?style=flat-square)](src/wb_shift_agent/reasoning.py)
[![Tests](https://img.shields.io/badge/Tests-5%2F5_Passing-1E8E3E?style=flat-square)](tests/test_wb_shift_agent.py)

---

## ⚡ The Core Idea: Engineering **Scientific Serendipity**

In experimental biology, **breakthroughs hide inside unexpected patterns** — an extra **+8.5 kDa band**, a **high-dose rebound**, an **insoluble aggregate at the well**, or a **subtle `<1 kDa` monomer shift** that only shows up on a **12% gel**. Most pipelines either ignore these anomalies or confuse them with **technical gel artifacts**.

**Serendipity Engine** pairs **1D/2D Computer-Vision Forensics** with **Multimodal AI Reasoning** (**Gemini**, **OpenAI**, **Anthropic**) to:
1. **Catch Every Unusual Signal** across lanes, doses, timepoints, and gel protocols.
2. **Quarantine Technical Noise** (**ECL burnout**, **transfer air bubbles**, **gel smiling**) so artifacts never masquerade as biology.
3. **Trigger Serendipity** — connect real **Expectation Violations** to **Cell Line**, **Perturbation**, **Pre-WB Protocol**, and **Disease** context to propose **3 Ranked, Testable Hypotheses**.

---

## 🗺️ How Serendipity Is Discovered

```mermaid
flowchart LR
    A["🖼️ Wet-Lab Gels\n+ Loading Controls"] --> C["🔬 1D/2D CV Forensics\nSub-Pixel Shifts • Ladders\nWell Aggregates • 2D Cores"]
    B["📋 Context & Protocol\nCell Line • Drug • Dose/Time\nGel % • Redox • Disease"] --> D["⚡ 5-Class Serendipity Scanner\nExpectation vs. Reality"]
    C --> D
    D --> E{"🛡️ Artifact Triage"}
    E -->|"🛠️ Technical Noise"| F["Quarantine\nECL Burnout • Bubbles • Smiling"]
    E -->|"🧬 True Biological Surprise"| G["🤖 Multimodal Co-Scientist\nGemini • OpenAI • Anthropic"]
    G --> H["💡 3 Ranked Hypotheses\n+ Next Wet-Lab Experiments"]
```

---

## 🎯 5 Serendipity & Anomaly Signals Tracked

| Signal Class | Key Patterns Caught | Engine Verdict |
|---|---|---|
| **1. Species Topology** | **Covalent Dimers** (`+8.5 kDa`), **Sub-Pixel Monomer Adducts** (`<1 kDa`), **Poly-Ladders**, **Well Aggregates**, **Cleavage** | `🧬 SERENDIPITY SIGNAL` |
| **2. Kinetic Paradoxes** | **PROTAC Hook Effect** (high-dose rebound), **Biphasic Feedback Rebound** | `🧬 SERENDIPITY SIGNAL` |
| **3. Cross-Gel Paradoxes** | **Gel-% Conditional Shifts** (`12%` vs `4–12%`), **Phospho/Total Surge**, **Housekeeping Shift** | `🧬 SERENDIPITY` / `🔍 CHECK` |
| **4. Expectation Violation** | **Observed Gel Reality** vs. **Textbook Mechanism Model** (`Serendipity Index 0–1`) | `⚡ MODEL BREAKTHROUGH` |
| **5. 2D Artifact Forensics** | **ECL Hollow Burnout**, **Transfer Air-Bubble Voids**, **Thermal Gel Smiling** | `🛠️ QUARANTINED NOISE` |

---

## 🧪 3 Live Benchmarks Included Out-of-the-Box

### 1️⃣ Real Paper Discovery — `brd1732` (Gel-Conditional Ubiquitin Adduct + Dimer)
* **Key Catch:** **~17 kDa covalent Ubiquitin dimer** (`1.61×–1.62×` across both gels, **GAPDH-verified**) **PLUS** a **`+0.29 kDa` (`-23.3 px`) monomer adduct shift** resolved selectively on the **`12% Bis-Tris`** gel.

![BRD1732 Source Blots](examples/brd1732/full_figure_brd1732.png)
![Gel 1 Diagnostic](outputs/brd1732_demo/brd1732_gel1_4_12_diagnostic.png)
![Gel 2 Diagnostic](outputs/brd1732_demo/brd1732_gel2_12pct_diagnostic.png)

### 2️⃣ Kinetic + Topology Paradox — `protac_hook` (Hook Rebound + Poly-Ladder + Well Aggregate)
* **Key Catch:** **80% clearance at `0.1–0.5 µM`** reverses at **`2.5–10 µM` (Hook Effect)**, coupled with a **3-rung periodic poly-conjugate ladder** and **10 µM stacking-well aggregation**.

![PROTAC Hook Diagnostic](outputs/protac_hook_demo/protac_hook_blot_diagnostic.png)

### 3️⃣ Mixed Forensics — `artifact_triage` (True Cleavage Rescued From 3 Gel Artifacts)
* **Key Catch:** Quarantines **ECL hollow burnout** (`Lane 2`), **air-bubble void** (`Lane 4`), and **edge smiling**, while rescuing the true **~25 kDa regulated proteolytic cleavage fragment**.

![Artifact Triage Diagnostic](outputs/artifact_triage_demo/triage_blot_1_diagnostic.png)

---

## 🚀 Quickstart (Zero API Key Needed to Demo)

```bash
# 1. Launch the Google-Cloud-styled Serendipity Console:
uv run streamlit run app.py

# 2. Or run any benchmark from the CLI:
uv run wb-agent demo --case brd1732
uv run wb-agent demo --case protac_hook
uv run wb-agent demo --case artifact_triage

# 3. Run full test suite:
uv run pytest -v
```

### Live Multimodal AI Keys *(Optional — Auto-Fallbacks Offline)*
```bash
export GEMINI_API_KEY="your-key"      # gemini-helium | gemini-4-neon | gemini-4-carbon
export OPENAI_API_KEY="your-key"      # gpt-4o | gpt-4.1 | o4-mini
export ANTHROPIC_API_KEY="your-key"   # claude-sonnet-4-5 | claude-opus-4-5
```
