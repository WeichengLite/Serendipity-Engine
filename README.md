# WB-Shift-Agent v2.0 🧬⚡

**Western Blot Unusual Pattern, Protein-Shift & Biological Anomaly Discovery Engine**

`WB-Shift-Agent` (**v2.0**) goes far beyond basic densitometry or simple band-shift counting: it combines **1D/2D computer-vision gel forensics**, **kinetic & cross-protocol anomaly detection**, and **multimodal biological reasoning** (**Google Gemini Interactions API**, **OpenAI**, and **Anthropic Claude**, plus a zero-key offline v2 synthesizer) to recognize *unusual patterns* on Western blots, separate **technical artifacts** from **unexpected biology**, and propose **testable mechanistic hypotheses**.

---

## v2.0 System Architecture

```mermaid
flowchart TD
    A["Western Blot Images\n+ Loading Controls"] --> C["Layer 1A: 1D/2D CV Engine\n(Lane Profiles, Ladder log-MW, Sub-Pixel Centroids,\nWell-Origin Retention, 2D Hollow-Core & Bubble Forensics)"]
    B["Rich Biological & Pre-WB Metadata\n(Cell Line, Perturbation, Dose/Time Series,\nGel %, Redox/Boiling, Inhibitors, Expected Outcome)"] --> D["Layer 1B: 5-Class Anomaly Scanner\n(Topology, Kinetics/Hook, Cross-Blot Paradox,\nExpectation Divergence, 2D Artifact Triage)"]
    C --> D
    D --> E["v2.0 BlotEvidencePayload JSON\n(Biological Surprise Score + Quarantined Artifacts)"]
    E --> F["Layer 2: Multimodal Bio-Reasoning\n(Gemini / OpenAI / Anthropic +\nUniProtKB & PubMed Grounding)"]
    F --> G["Anomaly Triage + 3 Ranked Hypotheses\n+ Decisive Wet-Lab Validation Experiments"]
```

---

## 5-Class Unusual Pattern & Anomaly Taxonomy

| # | Taxonomy Class | Detected Unusual Subtypes | Triage Verdict |
|---|---|---|---|
| **1** | **Species & Topology Anomalies** (`species_topology_anomaly`) | Stacking-gel / well insoluble aggregates, periodic poly-conjugate ladders (`ΔkDa` rungs), major covalent/PTM upshifts, sub-pixel `<1 kDa` monomer mobility shifts, proteolytic cleavage fragments, micro-heterogeneity smears | 🧬 Unexpected Biology |
| **2** | **Dose & Time Kinetic Paradoxes** (`kinetics_dose_paradox`) | **Hook-effect bell/U-curves** (e.g., PROTAC high-dose rebound), **biphasic time-course rebounds** (feedback relief / transient pulses) | 🧬 Unexpected Biology |
| **3** | **Cross-Blot & Stoichiometric Paradoxes** (`cross_blot_stoichiometric_paradox`) | **Protocol/gel-%-conditional species emergence** (e.g., `12%` vs `4–12%` Bis-Tris), systematic housekeeping loading-control shifts, modified-vs-total stoichiometry surges | 🧬 Unexpected Biology / 🔍 Needs Control |
| **4** | **Expectation Violations** (`expectation_violation_surprise`) | Explicit divergence between expected textbook perturbation behavior and observed gel topology/kinetics | 🧬 Unexpected Biology |
| **5** | **2D Technical Artifact Forensics** (`technical_artifact_anomaly`) | **ECL substrate-depletion burnout** ("hollow / ghost bands" mimicking doublets), **transfer air-bubble circular voids**, **thermal gel smiling** across outer lanes, detector clipping | 🛠️ Quarantined Technical Artifact |

---

## 3 Built-In Discovery & Triage Benchmarks

### Case 1 (Real Wet-Lab Paper Data): `brd1732` — Multi-Gel Ubiquitin Shift & Gel-Conditional Monomer Adduct
Compares two valid blots for **BRD1732 (`●`) vs. Control (`○`)**:
- **`4–12% Bis-Tris gradient gel` (+ GAPDH):** Verifies equal loading and detects the **~17.5 kDa** covalent Ubiquitin dimer (`upper/canonical ratio`: `0.136 → 0.478`, `1.61×`).
- **`12% Bis-Tris gel` (4-lane replicates):** Confirms replicate reproducibility (`1.62×`, `~15.9 kDa`) AND uncovers a **protocol-conditional `+0.29 kDa` (`-23.3 px`) upward monomer mobility shift** resolved selectively by the tighter 12% acrylamide matrix.

![BRD1732 Source Blots](examples/brd1732/full_figure_brd1732.png)
![Gel 1 Diagnostic](outputs/brd1732_demo/brd1732_gel1_4_12_diagnostic.png)
![Gel 2 Diagnostic](outputs/brd1732_demo/brd1732_gel2_12pct_diagnostic.png)

### Case 2 (Kinetic + Topology Paradox): `protac_hook` — PROTAC Hook Effect, Poly-Ub Ladder & Stacking Aggregate
6-point log-dose titration (`0, 0.02, 0.1, 0.5, 2.5, 10 µM`) automatically discovering:
- **Non-monotonic Hook Effect** (80% target clearance at `0.1–0.5 µM` followed by paradoxical rebound at `2.5–10 µM`),
- **Mid-dose periodic poly-conjugate ladder** rungs, and
- **High-dose SDS-resistant well/stacking-gel aggregate** trapping at `10 µM`.

![PROTAC Hook & Aggregate Diagnostic](outputs/protac_hook_demo/protac_hook_blot_diagnostic.png)

### Case 3 (Artifact vs. Biology Forensics): `artifact_triage` — Rescuing True Cleavage Amid ECL Burnout, Bubble Void & Gel Smiling
Demonstrates mixed-blot forensics: quarantines an **ECL hollow-core burnout** in Lane 2 (`⚠`), a **transfer air-bubble puncture** in Lane 4 (`⚠`), and **parabolic thermal gel smiling** across outer lanes, while rescuing the genuine **~25 kDa regulated proteolytic cleavage fragment** in treated replicates.

![Artifact vs Biology Triage Diagnostic](outputs/artifact_triage_demo/triage_blot_1_diagnostic.png)

---

## Quickstart

### 1. Launch Interactive v2.0 Web App (Streamlit)
```bash
uv run streamlit run app.py
```

### 2. Run Any Built-In Case or Custom Config via CLI (`wb-agent`)
```bash
# Case 1: Real BRD1732 two-gel Ubiquitin discovery
uv run wb-agent demo --case brd1732 --provider gemini

# Case 2: PROTAC Hook effect + stacking aggregate + poly-Ub ladder
uv run wb-agent demo --case protac_hook --provider gemini

# Case 3: Technical artifact forensics vs. true proteolytic cleavage
uv run wb-agent demo --case artifact_triage --provider gemini

# Analyze your own blots from JSON config
uv run wb-agent analyze --config examples/brd1732/brd1732_config.json --provider anthropic
```

### 3. Run Automated v2.0 Test Suite
```bash
uv run pytest -v
```

### Optional Environment Variables for Live Multimodal LLM Calls
```bash
export GEMINI_API_KEY="your-gemini-key"
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
```
