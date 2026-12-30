# Serendipity Engine v3.0 (`wb-shift-agent`) 🧬✨

> **Turn "Weird Experimental Patterns" Into Scientific Breakthroughs.**  
> **General Life-Science Anomaly Forensics, 51-Case Historical Precedent Matching & Mechanistic Hypothesis Discovery**

[![Version](https://img.shields.io/badge/Release-v0.3.0-1A73E8?style=flat-square)](pyproject.toml)
[![Google Cloud UI](https://img.shields.io/badge/UI-Google_Cloud_Console-1E8E3E?style=flat-square)](app.py)
[![Precedent Bank](https://img.shields.io/badge/Knowledge_Base-51_Published_Landmarks-9334E6?style=flat-square)](docs/TOP_50_SERENDIPITY_PATTERNS.md)
[![AI Models](https://img.shields.io/badge/AI-Gemini_%7C_OpenAI_%7C_Anthropic-EA4335?style=flat-square)](src/wb_shift_agent/reasoning.py)

---

## ⚡ Why **Serendipity Engine v3.0**?

Great discoveries in life science rarely look like clean textbook curves — they appear first as **reproducible anomalies**:
* A **subtle `<0.5 kDa` upward shift of a band's true centroid** (easily mistaken for **band thickening**, as in **`BRD1732` covalent small-molecule ubiquitination**, *Li et al., Nature Chemical Biology*)
* A **lipidated protein running FASTER** (**`LC3-II`**, *EMBO J. 2000*) or an **ATP-pocket kinase inhibitor erasing `Cyclin K`** (**`CR8`**, *Nature 2020*)
* A **high-dose rebound** (**`PROTAC Hook Effect`**), an **active "zero-enzyme negative control"** (**`Cech Ribozyme`**), a **`>100×` off-scale LC-MS peak** (**`IDH1 R-2-HG`**), or a **`<1%` single-cell cluster carrying `>50%` of `CFTR`** (**`Pulmonary Ionocytes`**)

📖 **Read the full curated catalog in the repo:** **[Top 50 (+1) Published Serendipity & Unusual Patterns in Life Science (`docs/TOP_50_SERENDIPITY_PATTERNS.md`)](docs/TOP_50_SERENDIPITY_PATTERNS.md)**

---

## 🗺️ v3.0 General Serendipity Architecture

```mermaid
flowchart LR
    A["🖼️ Gels & Western Blots\nOR 📊 Multi-Assay Tables\n(LC-MS • Controls • scRNA • Curves)"] --> B["🔬 Math & 2D Forensics\nCentroid-vs-Thickening Symmetry\nSAR/KO Gates • Burnout/Bubbles"]
    B --> C{"🛡️ Artifact Triage"}
    C -->|"🛠️ Noise"| D["Quarantine\nECL Burnout • Bubbles\nSmiling • Overloading"]
    C -->|"✨ True Anomaly"| E["📚 51-Case Precedent Matcher\n(#0 BRD1732 → #50 Ionocytes)"]
    E --> F["🤖 Multimodal Co-Scientist\nGemini • OpenAI • Anthropic"]
    F --> G["💡 3 Ranked Hypotheses\n+ Decisive Wet-Lab Tests"]
```

---

## 🎯 6 Universal Serendipity Signals Computed

| # | Anomaly Primitive | What v3.0 Measures | Example Historical Landmarks Matched |
|---|---|---|---|
| **1** | **True Centroid Shift vs. Thickening** | Sub-pixel **`Δy_centroid`** vs. **`(Δy_top_edge, Δy_bot_edge)`** symmetry + **reverse faster shifts** | **`#0 BRD1732`** (*Nat Chem Biol*), **`#1 LC3-II`**, **`#2 KRAS G12C`**, **`#3 pSer65-Ub`** |
| **2** | **SAR & Genetic KO Specificity** | Active compound vs. **inactive enantiomers (`BRD-E/D`)** & **enzyme KOs (`UBE2L3-KO`)** | **`#0 BRD1732`** (`RNF19A/B` & `UBE2L3`), **`#10 GPX4-RSL3`**, **`#22 CR8`** |
| **3** | **New Topology & Cleavage Switches** | **Periodic `ΔkDa` ladders**, **well-origin aggregates**, **sharp lower-MW clips** | **`#11 Ub Ladders`**, **`#12 SUMO`**, **`#16 PolyQ`**, **`#29 GSDMD`**, **`#30 PARP`** |
| **4** | **Band Erasure & Inhibitor Surges** | **Selective `<0.25×` erasure** (glues) & **paradoxical `>1.7×` surge** under inhibitors | **`#21 IMiDs`**, **`#22 CR8/Cyclin K`**, **`#26 AKT Priming`**, **`#38 BRAF`** |
| **5** | **Kinetic Paradoxes & Oscillations** | **U-shaped Hook curves**, **biphasic rebounds**, **multi-wave oscillations** | **`#37 PROTAC Hook`**, **`#39 mTOR/p-AKT`**, **`#40 NF-κB Waves`** |
| **6** | **Multi-Assay & Control Outliers** | **`>25×` LC-MS neomorphic peaks**, **active zero-enzyme controls**, **`<3%` high-share clusters** | **`#44 Ribozyme`**, **`#49 IDH1 R-2-HG`**, **`#50 CFTR+ Ionocytes`** |

---

## 🧪 7 Live Benchmarks Included Out-of-the-Box

### 1️⃣ `brd1732` & 2️⃣ `brd1732_natchembio_sar_ko` (*Li et al., Nature Chemical Biology*)
* **Centroid-vs-Thickening Proof:** Proves the monoubiquitin band's **center shifts upward (`+0.29 kDa / -23.3 px`)** rather than widening symmetrically.
* **24-Lane Chemical-Genetic Specificity:** Confirms shift & di-/tri-Ub induction occur **only with active `BRD`** (flat in **`BRD-E` / `BRD-D`**) and are **completely abolished in `UBE2L3 E2-KO` clones**.

![BRD1732 NatChemBio Diagnostic Panel A](outputs/natchembio_demo/natchembio_panel_a_sar_diagnostic.png)
![BRD1732 NatChemBio Diagnostic Panel C](outputs/natchembio_demo/natchembio_panel_c_e2ko_diagnostic.png)
![Gel 2 High-Res Diagnostic](outputs/brd1732_demo/brd1732_gel2_12pct_diagnostic.png)

### 3️⃣ `protac_hook` (Hook Rebound + Poly-Ladder + Well Aggregate) & 4️⃣ `artifact_triage` (2D Artifact Forensics)
![PROTAC Hook Diagnostic](outputs/protac_hook_demo/protac_hook_blot_diagnostic.png)
![Artifact Triage Diagnostic](outputs/artifact_triage_demo/triage_blot_1_diagnostic.png)

### 5️⃣ `idh1_2hg_lcms` • 6️⃣ `cech_ribozyme_control` • 7️⃣ `ionocyte_rare_cluster` (General Multi-Assay Mode)
![IDH1 R-2-HG LC-MS Outlier](outputs/idh1_demo/idh1_lcms_peaks_diagnostic.png)

---

## 🚀 Quickstart

```bash
# 1. Launch the Google-Cloud-styled Serendipity Engine v3.0 Console:
uv run streamlit run app.py

# 2. Run any of the 7 Gel or Multi-Assay benchmarks via CLI:
uv run wb-agent demo --case brd1732
uv run wb-agent demo --case brd1732_natchembio_sar_ko
uv run wb-agent demo --case protac_hook
uv run wb-agent demo --case artifact_triage
uv run wb-agent demo --case idh1_2hg_lcms
uv run wb-agent demo --case cech_ribozyme_control
uv run wb-agent demo --case ionocyte_rare_cluster

# 3. Search the 51-Case Published Serendipity Knowledge Base from CLI:
uv run wb-agent precedents --query ubiquitin

# 4. Run full v3.0 automated test suite:
uv run pytest -v
```
