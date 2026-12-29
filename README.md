# WB-Shift-Agent 🧬

**Multimodal Western Blot Protein-Shift Quantification, Technical QC, and Biological Hypothesis Generation Agent**

`WB-Shift-Agent` bridges **computer-vision gel densitometry** and **context-aware biological reasoning** (**Google Gemini Interactions API**, **OpenAI**, and **Anthropic Claude**, plus a deterministic zero-key offline synthesizer) to compare multiple Western blots addressing the same scientific question and propose testable mechanistic hypotheses.

---

## Architecture Overview

```mermaid
flowchart LR
    A["Western Blot Images\n+ Loading Controls"] --> C["Layer 1: CV Shift Engine\n(Lane Profiles, Ladder log-MW,\nSub-Pixel Centroids, Smear Index)"]
    B["Experiment & Pre-WB Metadata\n(Cell Line, Perturbation, Gel %,\nReducing/Boiling, Inhibitors, Disease)"] --> D["Technical QC & Artifact Check\n(Cross-Gel Synthesis)"]
    C --> D
    D --> E["BlotEvidencePayload JSON\n(Standardized Phase 1 -> 2 Schema)"]
    E --> F["Layer 2: Multimodal Bio-Reasoning\n(Gemini / OpenAI / Anthropic +\nUniProtKB & PubMed Grounding)"]
    F --> G["Ranked Testable Hypotheses\n+ Decisive Validation Experiments"]
```

---

## Real-World Demo Case: BRD1732 Ubiquitin Multi-Gel Comparison

Included out of the box (`examples/brd1732/`) comparing two complementary Western blots for the same perturbation (**BRD1732 `●` vs. Control `○`**):

![BRD1732 Source Western Blots](examples/brd1732/full_figure_brd1732.png)

### Automated CV Band-Shift & Sub-Pixel Migration Extraction

1. **Panel A (Left) — `4–12% Bis-Tris gradient gel` (+ GAPDH loading control):**
   - Verifies equal GAPDH loading and quantifies enrichment of the **~17.5 kDa** upshifted Ubiquitin species (`upper/canonical ratio`: `0.136 → 0.478`, `Δ = +0.342`, total fold-change `1.61×`).

![Gel 1 Diagnostic](outputs/brd1732_demo/brd1732_gel1_4_12_diagnostic.png)

2. **Panel A (Right) — `12% Bis-Tris fixed-percentage gel` (4-lane biological replicates):**
   - Reproducibly detects the **~15.9 kDa** upshifted Ubiquitin band across both BRD1732 replicates (`upper/canonical ratio`: `0.000 → 0.364`, `SD = 0.061`, total fold-change `1.62×`).
   - Resolves a **subtle upward monomer mobility shift** on the ~8.6 kDa band (**`+0.29 kDa` / `-23.3 px`**) enabled by the higher 12% acrylamide density.

![Gel 2 Diagnostic](outputs/brd1732_demo/brd1732_gel2_12pct_diagnostic.png)

See the full sample output in [`outputs/brd1732_demo/hypothesis_report.md`](outputs/brd1732_demo/hypothesis_report.md) and [`outputs/brd1732_demo/blot_evidence.json`](outputs/brd1732_demo/blot_evidence.json).

---

## Key Capabilities

1. **Detects All 5 Classes of Protein Shifts:**
   - **Major MW / PTM / Conjugate Upshifts** (e.g., `+8.5 kDa` monomeric Ubiquitin → di-Ubiquitin / covalent conjugate)
   - **Subtle Electrophoretic Mobility Shifts** (sub-pixel centroid tracking resolving `<1 kDa` monomer adducts/phosphorylation on high-% gels)
   - **Doublet / Upper-to-Canonical Species Ratios**
   - **Lower-MW Cleavage / Truncation Fragments**
   - **Poly-Modification / Degradation Smears & Total Expression Fold-Changes**
2. **Cross-Blot Technical Protocol & Artifact Awareness:**
   - Accounts for gel percentage differences (`4–12% Bis-Tris gradient` vs. `12% Bis-Tris`), reducing + boiling conditions, protease/phosphatase/DUB inhibitors, signal saturation, and housekeeping loading controls (`GAPDH`).
3. **Multi-Provider Biological Reasoning + Phase 2 Ready:**
   - Supports **Gemini** (`gemini-helium`, `gemini-4-neon`, `gemini-4-carbon`), **OpenAI** (`gpt-4o`, `gpt-4.1`, `o4-mini`), **Anthropic** (`claude-sonnet-4-5`, `claude-opus-4-5`), and **Offline Demo Mode** (works out of the box with zero API keys).
   - Emits a clean `BlotEvidencePayload` JSON ready to feed into multi-agent hypothesis tournaments (`Biomni`, `ToolUniverse`, `open-ai-co-scientist`).

---

## Quickstart

### 1. Launch Interactive Web App (Streamlit)
```bash
uv run streamlit run app.py
```

### 2. Run via Command-Line Interface (`wb-agent`)
```bash
# Run pre-loaded BRD1732 demo:
uv run wb-agent demo --provider gemini

# Export the BRD1732 JSON configuration as a template for custom batch runs:
uv run wb-agent export-demo-config --out examples/brd1732/brd1732_config.json

# Run custom blots from a JSON config:
uv run wb-agent analyze --config examples/brd1732/brd1732_config.json --provider anthropic
```

### 3. Run Automated Tests
```bash
uv run pytest -v
```

### Optional Environment Variables for Live Multimodal LLM Calls
```bash
export GEMINI_API_KEY="your-gemini-key"
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
```
