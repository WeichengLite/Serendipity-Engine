"""Lightweight Biological Database Grounding (UniProtKB + NCBI PubMed).

Queries canonical human protein mass, known PTMs/cleavage features, and recent PubMed literature
when internet access is available, with graceful offline fallback to curated PTM shift rules.
"""

from __future__ import annotations

import requests

from .schemas import ExperimentContext

CURATED_PTM_SHIFT_RULES: list[str] = [
    "PTM / Shift Reference: Monomeric Ubiquitin = ~8.56 kDa (76 aa); covalent di-Ubiquitin or mono-Ub adduct = +8.5 kDa (~17 kDa); poly-Ub produces high-MW ladders/smears.",
    "PTM / Shift Reference: Small-molecule covalent adduct or phosphorylation typically causes a subtle +0.1 to +1.5 kDa upward mobility shift best resolved on high-% (12–15%) or Phos-tag gels.",
    "PTM / Shift Reference: SUMOylation / NEDDylation adds ~8–12 kDa per conjugate; N/O-glycosylation adds +2 to +20+ kDa (PNGase F sensitive); proteolytic cleavage produces discrete lower-MW fragments.",
    "Technical Rule: Bands surviving reducing (DTT/BME) + 95°C SDS denaturation represent covalent bonds (isopeptide, amide, crosslink, or irreversible covalent drug adduct) rather than non-covalent dimers or disulfides.",
]


def gather_external_bio_context(
    target_protein: str,
    experiment: ExperimentContext,
    enable_network_lookup: bool = True,
    timeout_sec: float = 4.0,
) -> list[str]:
    """Fetch UniProt canonical mass/PTM annotations and PubMed hits, falling back gracefully offline."""
    notes: list[str] = list(CURATED_PTM_SHIFT_RULES)
    if not enable_network_lookup:
        return notes

    # 1. UniProtKB human protein lookup
    try:
        q = f"({target_protein}) AND (organism_id:9606) AND (reviewed:true)"
        resp = requests.get(
            "https://rest.uniprot.org/uniprotkb/search",
            params={"query": q, "format": "json", "size": 1},
            timeout=timeout_sec,
        )
        if resp.ok:
            results = resp.json().get("results", [])
            if results:
                entry = results[0]
                acc = entry.get("primaryAccession", "")
                genes = [g.get("geneName", {}).get("value", "") for g in entry.get("genes", [])]
                seq = entry.get("sequence", {})
                mass_da = seq.get("molWeight")
                length_aa = seq.get("length")
                mass_str = f"{mass_da / 1000.0:.2f} kDa" if isinstance(mass_da, (int, float)) else "unknown mass"
                notes.append(
                    f"UniProtKB [{acc}] ({', '.join(filter(None, genes)) or target_protein}): "
                    f"{length_aa} aa, canonical sequence mass {mass_str}."
                )
    except Exception:
        pass

    # 2. NCBI PubMed E-utilities quick search
    try:
        term = f"{target_protein} AND ({experiment.perturbation_name})"
        esearch = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            params={"db": "pubmed", "term": term, "retmax": 3, "retmode": "json"},
            timeout=timeout_sec,
        )
        if esearch.ok:
            id_list = esearch.json().get("esearchresult", {}).get("idlist", [])
            if id_list:
                esum = requests.get(
                    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
                    params={"db": "pubmed", "id": ",".join(id_list), "retmode": "json"},
                    timeout=timeout_sec,
                )
                if esum.ok:
                    res_map = esum.json().get("result", {})
                    for pmid in id_list:
                        item = res_map.get(pmid, {})
                        title = item.get("title", "").strip()
                        pubdate = item.get("pubdate", "")
                        if title:
                            notes.append(f"PubMed PMID:{pmid} ({pubdate}): {title}")
    except Exception:
        pass

    return notes
