#!/usr/bin/env python3
"""Bundle data/*.json into viz/data-bundle.js for offline file:// and HTTP use.

Produces a deterministic JavaScript bundle exposing ``window.ECOSYSTEM_DATA``
(plus ``globalThis.ECOSYSTEM_DATA`` and CommonJS ``module.exports``) so
``viz/index.html`` works identically when opened locally via ``file://`` or
served via GitHub Pages / HTTP with zero CORS issues.

Citation ``index`` values (1..N) follow the exact same ``(since, key.lower())`` order as
``scripts/generate_citations.py`` so inline ``[N]`` badges stay synchronized.
Pure Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_OUT_PATH = REPO_ROOT / "viz" / "data-bundle.js"

DEFAULT_LAYERS = [
    {
        "id": "1-bedrock",
        "order": 1,
        "name": "Layer 1: Policy, Regulation & Standards Bedrock",
        "short_name": "Bedrock",
        "red_thread_step": "1",
        "subtitle": "Industrial policy, EU mandates, international standards & semantic foundations",
        "color": "#1E3A5F",
    },
    {
        "id": "2-core-governance",
        "order": 2,
        "name": "Layer 2: Core AAS Governance & Associations",
        "short_name": "Core Governance",
        "red_thread_step": "2",
        "subtitle": "IDTA hub, German/European industry associations & OT transport bridges",
        "color": "#0F766E",
    },
    {
        "id": "3-dataspace-infra",
        "order": 3,
        "name": "Layer 3: Sovereign Dataspace Infrastructure",
        "short_name": "Dataspaces",
        "red_thread_step": "3",
        "subtitle": "Building blocks, Manufacturing-X initiatives & sibling European dataspaces",
        "color": "#4338CA",
    },
    {
        "id": "4-ecosystem-apps",
        "order": 4,
        "name": "Layer 4: Ecosystem Applications & Adoption",
        "short_name": "Ecosystem & Apps",
        "red_thread_step": "4",
        "subtitle": "Academia & research, OT adopters, IT enablers & real-world testbeds",
        "color": "#B45309",
    },
    {
        "id": "cross-cutting",
        "order": 5,
        "name": "Cross-Cutting Enablers",
        "short_name": "Cross-Cutting",
        "red_thread_step": None,
        "subtitle": "Programs and foundations spanning multiple architectural layers",
        "color": "#475569",
    },
]

DEFAULT_DISTRICTS = [
    {"id": "policy-strategy", "layer": "1-bedrock", "name": "Policy & Strategy"},
    {"id": "eu-regulation", "layer": "1-bedrock", "name": "EU Regulation"},
    {"id": "international-standards", "layer": "1-bedrock", "name": "International Standards"},
    {"id": "semantic-foundations", "layer": "1-bedrock", "name": "Semantic Foundations"},
    {"id": "core-hub", "layer": "2-core-governance", "name": "Core AAS Hub"},
    {"id": "industry-associations", "layer": "2-core-governance", "name": "Industry Associations"},
    {"id": "transport-bridge", "layer": "2-core-governance", "name": "Transport & Shopfloor Bridge"},
    {"id": "dataspace-building-blocks", "layer": "3-dataspace-infra", "name": "Dataspace Building Blocks"},
    {"id": "manufacturing-x-dataspaces", "layer": "3-dataspace-infra", "name": "Manufacturing-X Dataspaces"},
    {"id": "sibling-dataspaces", "layer": "3-dataspace-infra", "name": "Sibling Dataspaces"},
    {"id": "academia-research", "layer": "4-ecosystem-apps", "name": "Academia & Research"},
    {"id": "ot-adopters", "layer": "4-ecosystem-apps", "name": "OT Adopters"},
    {"id": "it-enablers", "layer": "4-ecosystem-apps", "name": "IT Enablers"},
    {"id": "consultants-integrators", "layer": "4-ecosystem-apps", "name": "Consultants & System Integrators"},
    {"id": "testbeds-networks", "layer": "4-ecosystem-apps", "name": "Testbeds & Networks"},
    {"id": "cross-cutting", "layer": "cross-cutting", "name": "Cross-Cutting"},
]

DEFAULT_STAGES = [
    {"id": "create", "order": 1, "label": "Create", "description": "Author AAS packages and submodel templates"},
    {"id": "sdk", "order": 2, "label": "SDK", "description": "Generate and manipulate AAS models in code"},
    {"id": "validate", "order": 3, "label": "Validate", "description": "Check compliance against AAS schemas & API specs before/alongside hosting"},
    {"id": "host", "order": 4, "label": "Host", "description": "Serve AAS repositories, registries & discovery APIs"},
    {"id": "view", "order": 5, "label": "View", "description": "Explore, inspect, and visualize digital twins"},
    {"id": "exchange", "order": 6, "label": "Exchange", "description": "Share twins across sovereign dataspaces"},
]


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_indices(keys: Any, index_map: dict[str, int]) -> list[int]:
    if not keys or not isinstance(keys, list):
        return []
    return sorted({index_map[k] for k in keys if k in index_map})


def build_bundle(data_dir: Path) -> dict[str, Any]:
    eco_doc = load_json(data_dir / "ecosystem.json")
    std_doc = load_json(data_dir / "standards.json")
    sm_doc = load_json(data_dir / "submodels.json")
    tk_doc = load_json(data_dir / "toolkit.json")
    cit_doc = load_json(data_dir / "citations.json")
    fb_path = data_dir / "feedback.json"
    fb_doc = load_json(fb_path) if fb_path.exists() else {
        "schema_version": eco_doc.get("schema_version", "2.0.0"),
        "dataset_version": eco_doc.get("dataset_version", "2.0.0"),
        "last_updated": eco_doc.get("last_updated", ""),
        "feedback_items": [],
    }

    docs = [eco_doc, std_doc, sm_doc, tk_doc, cit_doc, fb_doc]
    dates = [str(d.get("last_updated", "")) for d in docs if d.get("last_updated")]
    max_updated = max(dates) if dates else ""

    # Deterministic 1-based citation numbering matching generate_citations.py
    sorted_citations = sorted(cit_doc.get("citations", []), key=lambda c: (c.get("since") or "", str(c["key"]).lower()))
    index_map: dict[str, int] = {}
    citations_indexed: list[dict[str, Any]] = []
    for idx, cit in enumerate(sorted_citations, start=1):
        index_map[cit["key"]] = idx
        citations_indexed.append({"index": idx, **cit})

    usage: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"entities": [], "standards": [], "submodels": [], "tools": [], "feedback": [], "total": 0}
    )

    def track(keys: Any, bucket: str, record_id: str) -> None:
        if not isinstance(keys, list):
            return
        for k in keys:
            if k in index_map and record_id not in usage[k][bucket]:
                usage[k][bucket].append(record_id)

    # Enrich entities + flatten verified edges
    entities: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for ent in eco_doc.get("entities", []):
        eid = ent["id"]
        track(ent.get("citation_keys"), "entities", eid)
        enriched_rels = []
        for rel in ent.get("relations") or []:
            r_keys = rel.get("citation_keys") or []
            track(r_keys, "entities", eid)
            r_indices = resolve_indices(r_keys, index_map)
            enriched_rel = {**rel, "citation_indices": r_indices}
            enriched_rels.append(enriched_rel)
            edges.append(
                {
                    "source": eid,
                    "target": rel["target_id"],
                    "target_kind": rel.get("target_kind", "entity"),
                    "type": rel["type"],
                    "label": rel["label"],
                    "citation_keys": r_keys,
                    "citation_indices": r_indices,
                }
            )
        ent_copy = {
            **ent,
            "citation_indices": resolve_indices(ent.get("citation_keys"), index_map),
        }
        if "relations" in ent:
            ent_copy["relations"] = enriched_rels
        entities.append(ent_copy)

    standards = []
    for std in std_doc.get("standards", []):
        track(std.get("citation_keys"), "standards", std["id"])
        standards.append(
            {**std, "citation_indices": resolve_indices(std.get("citation_keys"), index_map)}
        )

    submodels = []
    for sm in sm_doc.get("submodels", []):
        track(sm.get("citation_keys"), "submodels", sm["id"])
        submodels.append(
            {**sm, "citation_indices": resolve_indices(sm.get("citation_keys"), index_map)}
        )

    tools = []
    for tool in tk_doc.get("tools", []):
        track(tool.get("citation_keys"), "tools", tool["id"])
        tools.append(
            {**tool, "citation_indices": resolve_indices(tool.get("citation_keys"), index_map)}
        )

    feedback_items = []
    for fb in fb_doc.get("feedback_items", []):
        track(fb.get("citation_keys"), "feedback", fb["id"])
        feedback_items.append(
            {**fb, "citation_indices": resolve_indices(fb.get("citation_keys"), index_map)}
        )

    # Finalize sorted usage maps
    citation_usage: dict[str, dict[str, Any]] = {}
    for cit in citations_indexed:
        k = cit["key"]
        u = usage.get(
            k,
            {"entities": [], "standards": [], "submodels": [], "tools": [], "feedback": [], "total": 0},
        )
        for b in ("entities", "standards", "submodels", "tools", "feedback"):
            u[b].sort()
        u["total"] = sum(len(u[b]) for b in ("entities", "standards", "submodels", "tools", "feedback"))
        citation_usage[k] = u

    citation_by_key = {c["key"]: c for c in citations_indexed}

    stats = {
        "entities_total": len(entities),
        "entities_featured": sum(1 for e in entities if e.get("featured_in_poster")),
        "standards_total": len(standards),
        "submodels_total": len(submodels),
        "tools_total": len(tools),
        "citations_total": len(citations_indexed),
        "citations_verified": sum(1 for c in citations_indexed if c.get("verified")),
        "feedback_total": len(feedback_items),
        "relations_total": len(edges),
        "by_layer": dict(sorted(Counter(e["layer"] for e in entities).items())),
        "by_district": dict(sorted(Counter(e["district"] for e in entities).items())),
        "by_v1_status": dict(sorted(Counter(e["v1_status"] for e in entities).items())),
        "by_aas_alignment": dict(sorted(Counter(e["aas_alignment"] for e in entities).items())),
        "by_maturity": dict(
            sorted(Counter(e.get("maturity") or "unspecified" for e in entities).items())
        ),
        "by_standard_category": dict(sorted(Counter(s["category"] for s in standards).items())),
        "by_submodel_domain": dict(sorted(Counter(m["domain_group"] for m in submodels).items())),
        "by_dpp_relevance": dict(sorted(Counter(m["dpp_relevance"] for m in submodels).items())),
        "by_toolkit_stage": dict(sorted(Counter(t["stage"] for t in tools).items())),
        "by_feedback_status": dict(sorted(Counter(f["status"] for f in feedback_items).items())),
        "by_source_tier": dict(
            sorted(Counter(c.get("source_tier") or "unspecified" for c in citations_indexed).items())
        ),
    }

    return {
        "meta": {
            "title": eco_doc.get("title", "German Digital Twin Ecosystem"),
            "schema_version": eco_doc.get("schema_version", "2.0.0"),
            "dataset_version": eco_doc.get("dataset_version", "2.0.0"),
            "last_updated": max_updated,
            "generated_by": "scripts/build_viz_data.py",
            "files_included": [
                "ecosystem.json",
                "standards.json",
                "submodels.json",
                "toolkit.json",
                "citations.json",
                *(["feedback.json"] if fb_path.exists() else []),
            ],
        },
        "stats": stats,
        "layers": eco_doc.get("layers") or DEFAULT_LAYERS,
        "districts": eco_doc.get("districts") or DEFAULT_DISTRICTS,
        "toolkit_stages": tk_doc.get("stages") or DEFAULT_STAGES,
        "entities": entities,
        "edges": edges,
        "standards": standards,
        "submodels": submodels,
        "submodels_meta": {
            "description": sm_doc.get("description"),
            "catalog_total_note": sm_doc.get("catalog_total_note"),
        },
        "tools": tools,
        "citations": citations_indexed,
        "citation_index_map": index_map,
        "citation_by_key": citation_by_key,
        "citation_usage": citation_usage,
        "feedback_items": feedback_items,
        "feedback_meta": {
            "source_post_url": fb_doc.get("source_post_url"),
            "source_post_date": fb_doc.get("source_post_date"),
            "privacy_note": fb_doc.get("privacy_note"),
            "description": fb_doc.get("description"),
        },
    }


def serialize_js_bundle(bundle: dict[str, Any], minify: bool = False) -> str:
    if minify:
        json_payload = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
    else:
        json_payload = json.dumps(bundle, ensure_ascii=False, indent=2)

    # Guard against closing script tags and JS line-separator edge cases
    json_payload = (
        json_payload.replace("</", r"<\/")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )

    meta = bundle["meta"]
    stats = bundle["stats"]
    header = (
        "/* eslint-disable */\n"
        "/**\n"
        " * German Digital Twin Ecosystem — Offline-Ready Visualization Data Bundle\n"
        f" * Dataset version : {meta['dataset_version']}\n"
        f" * Last updated    : {meta['last_updated']}\n"
        f" * Counts          : {stats['entities_total']} entities, {stats['standards_total']} standards, "
        f"{stats['submodels_total']} submodels, {stats['tools_total']} tools, "
        f"{stats['citations_total']} citations, {stats['feedback_total']} feedback items\n"
        " *\n"
        " * AUTO-GENERATED by scripts/build_viz_data.py from data/*.json.\n"
        " * Do not edit manually; run `make build` after modifying data/*.json.\n"
        " */\n"
    )
    return (
        header
        + "(function (root) {\n"
        + "  'use strict';\n"
        + f"  var DATA = {json_payload};\n"
        + "  if (typeof window !== 'undefined') {\n"
        + "    window.ECOSYSTEM_DATA = DATA;\n"
        + "  }\n"
        + "  if (typeof globalThis !== 'undefined') {\n"
        + "    globalThis.ECOSYSTEM_DATA = DATA;\n"
        + "  }\n"
        + "  if (root && typeof root === 'object') {\n"
        + "    root.ECOSYSTEM_DATA = DATA;\n"
        + "  }\n"
        + "  if (typeof module !== 'undefined' && module.exports) {\n"
        + "    module.exports = DATA;\n"
        + "  }\n"
        + "})(typeof self !== 'undefined' ? self : this);\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bundle data/*.json into viz/data-bundle.js (window.ECOSYSTEM_DATA)."
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    parser.add_argument("--minify", action="store_true", help="Emit compact JSON inside JS bundle.")
    args = parser.parse_args()

    required = ["citations.json", "ecosystem.json", "standards.json", "submodels.json", "toolkit.json"]
    missing = [f for f in required if not (args.data_dir / f).exists()]
    if missing:
        print(f"Error: missing data file(s) in {args.data_dir}: {', '.join(missing)}", file=sys.stderr)
        return 1

    bundle = build_bundle(args.data_dir)
    js_text = serialize_js_bundle(bundle, minify=args.minify)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(js_text, encoding="utf-8")

    st = bundle["stats"]
    kb = len(js_text.encode("utf-8")) / 1024.0
    print(
        f"Bundled {args.out.name} ({kb:.1f} KB): "
        f"{st['entities_total']} entities, {st['standards_total']} standards, "
        f"{st['submodels_total']} submodels, {st['tools_total']} tools, "
        f"{st['citations_total']} citations, {st['feedback_total']} feedback items, "
        f"{st['relations_total']} edges"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
