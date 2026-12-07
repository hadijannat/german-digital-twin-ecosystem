#!/usr/bin/env python3
"""Export canonical JSON datasets to flat RFC 4180 CSV tables for Excel/pandas/R.

Generates:
  - ``exports/entities.csv``
  - ``exports/standards.csv``
  - ``exports/submodels.csv``
  - ``exports/toolkit.csv``
  - ``exports/citations.csv``
  - ``exports/feedback.csv`` (when ``data/feedback.json`` exists)

Multi-value lists are joined with ``"; "`` and numeric citation references
(``[N]``) match ``citations/REFERENCES.md`` and ``viz/data-bundle.js`` 1-to-1.
Pure Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_OUT_DIR = REPO_ROOT / "exports"

STAGE_ORDER = {
    "create": 1,
    "sdk": 2,
    "validate": 3,
    "host": 4,
    "view": 5,
    "exchange": 6,
}


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def join_list(values: Any, sep: str = "; ") -> str:
    if not values or not isinstance(values, list):
        return ""
    return sep.join(str(v) for v in values)


def fmt_citation_numbers(keys: Any, index_map: dict[str, int]) -> str:
    if not keys or not isinstance(keys, list):
        return ""
    nums = [index_map[k] for k in keys if k in index_map]
    return "; ".join(f"[{n}]" for n in sorted(nums))


def fmt_relations(relations: Any) -> str:
    if not relations or not isinstance(relations, list):
        return ""
    parts: list[str] = []
    for r in relations:
        kind = r.get("target_kind", "entity")
        prefix = "" if kind == "entity" else f"{kind}:"
        parts.append(f"{r.get('type', '')}->{prefix}{r.get('target_id', '')} ({r.get('label', '')})")
    return "; ".join(parts)


def fmt_milestones(milestones: Any) -> str:
    if not milestones or not isinstance(milestones, list):
        return ""
    return "; ".join(f"{m.get('date', '')}: {m.get('label', '')}" for m in milestones)


def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, Any]],
    encoding: str = "utf-8",
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=encoding, newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=fieldnames,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            clean = {k: ("" if row.get(k) is None else row.get(k)) for k in fieldnames}
            writer.writerow(clean)


def export_all(data_dir: Path, out_dir: Path, use_bom: bool = False) -> dict[str, int]:
    encoding = "utf-8-sig" if use_bom else "utf-8"
    counts: dict[str, int] = {}

    # Load citations first to compute deterministic [N] indices
    cit_doc = load_json(data_dir / "citations.json")
    sorted_citations = sorted(cit_doc.get("citations", []), key=lambda c: (c.get("since") or "", str(c["key"]).lower()))
    index_map = {c["key"]: idx for idx, c in enumerate(sorted_citations, start=1)}

    # 1. entities.csv
    eco_doc = load_json(data_dir / "ecosystem.json")
    entities = sorted(
        eco_doc.get("entities", []),
        key=lambda e: (str(e.get("layer", "")), str(e.get("district", "")), str(e.get("name", "")).lower()),
    )
    entity_fields = [
        "id",
        "name",
        "short_name",
        "german_name",
        "aliases",
        "entity_type",
        "tagline",
        "layer",
        "district",
        "secondary_districts",
        "aas_alignment",
        "maturity",
        "v1_status",
        "v1_label",
        "v1_note",
        "feedback_refs",
        "featured_in_poster",
        "hq_location",
        "country",
        "founded_or_launched",
        "role_summary",
        "key_contributions",
        "relations",
        "tags",
        "url",
        "repo_url",
        "citation_keys",
        "citation_numbers",
        "notes",
    ]
    entity_rows = [
        {
            **e,
            "aliases": join_list(e.get("aliases")),
            "secondary_districts": join_list(e.get("secondary_districts")),
            "feedback_refs": join_list(e.get("feedback_refs")),
            "key_contributions": join_list(e.get("key_contributions")),
            "relations": fmt_relations(e.get("relations")),
            "tags": join_list(e.get("tags")),
            "citation_keys": join_list(e.get("citation_keys")),
            "citation_numbers": fmt_citation_numbers(e.get("citation_keys"), index_map),
        }
        for e in entities
    ]
    write_csv(out_dir / "entities.csv", entity_fields, entity_rows, encoding)
    counts["entities.csv"] = len(entity_rows)

    # 2. standards.csv
    std_doc = load_json(data_dir / "standards.json")
    standards = sorted(
        std_doc.get("standards", []),
        key=lambda s: (str(s.get("category", "")), str(s.get("code", "")).lower()),
    )
    std_fields = [
        "id",
        "code",
        "short_name",
        "title",
        "category",
        "issuing_body",
        "issuing_entity_id",
        "layer",
        "version_or_edition",
        "status",
        "publication_date",
        "effective_date",
        "key_milestones",
        "summary",
        "aas_relevance",
        "supersedes",
        "related_standard_ids",
        "related_entity_ids",
        "v1_status",
        "v1_note",
        "feedback_refs",
        "featured_in_poster",
        "doi",
        "url",
        "tags",
        "citation_keys",
        "citation_numbers",
        "notes",
    ]
    std_rows = [
        {
            **s,
            "key_milestones": fmt_milestones(s.get("key_milestones")),
            "supersedes": join_list(s.get("supersedes")),
            "related_standard_ids": join_list(s.get("related_standard_ids")),
            "related_entity_ids": join_list(s.get("related_entity_ids")),
            "feedback_refs": join_list(s.get("feedback_refs")),
            "tags": join_list(s.get("tags")),
            "citation_keys": join_list(s.get("citation_keys")),
            "citation_numbers": fmt_citation_numbers(s.get("citation_keys"), index_map),
        }
        for s in standards
    ]
    write_csv(out_dir / "standards.csv", std_fields, std_rows, encoding)
    counts["standards.csv"] = len(std_rows)

    # 3. submodels.csv
    sm_doc = load_json(data_dir / "submodels.json")
    submodels = sorted(
        sm_doc.get("submodels", []),
        key=lambda m: (str(m.get("idta_number", "")), str(m.get("name", "")).lower()),
    )
    sm_fields = [
        "id",
        "idta_number",
        "name",
        "short_name",
        "version",
        "status",
        "domain_group",
        "semantic_role",
        "semantic_id",
        "lifecycle_phases",
        "dpp_relevance",
        "dpp_note",
        "release_date",
        "semantic_dictionaries",
        "related_standard_ids",
        "related_entity_ids",
        "v1_status",
        "v1_note",
        "feedback_refs",
        "featured_in_poster",
        "url",
        "repo_url",
        "tags",
        "citation_keys",
        "citation_numbers",
        "notes",
    ]
    sm_rows = [
        {
            **m,
            "lifecycle_phases": join_list(m.get("lifecycle_phases")),
            "semantic_dictionaries": join_list(m.get("semantic_dictionaries")),
            "related_standard_ids": join_list(m.get("related_standard_ids")),
            "related_entity_ids": join_list(m.get("related_entity_ids")),
            "feedback_refs": join_list(m.get("feedback_refs")),
            "tags": join_list(m.get("tags")),
            "citation_keys": join_list(m.get("citation_keys")),
            "citation_numbers": fmt_citation_numbers(m.get("citation_keys"), index_map),
        }
        for m in submodels
    ]
    write_csv(out_dir / "submodels.csv", sm_fields, sm_rows, encoding)
    counts["submodels.csv"] = len(sm_rows)

    # 4. toolkit.csv
    tk_doc = load_json(data_dir / "toolkit.json")
    tools = sorted(
        tk_doc.get("tools", []),
        key=lambda t: (STAGE_ORDER.get(str(t.get("stage", "")), 99), str(t.get("name", "")).lower()),
    )
    tk_fields = [
        "id",
        "name",
        "short_name",
        "stage",
        "secondary_stages",
        "maintainer",
        "maintainer_entity_id",
        "license",
        "open_source",
        "maturity",
        "languages",
        "aas_spec_support",
        "summary",
        "v1_status",
        "v1_note",
        "feedback_refs",
        "featured_in_poster",
        "url",
        "repo_url",
        "tags",
        "citation_keys",
        "citation_numbers",
        "notes",
    ]
    tk_rows = [
        {
            **t,
            "secondary_stages": join_list(t.get("secondary_stages")),
            "languages": join_list(t.get("languages")),
            "feedback_refs": join_list(t.get("feedback_refs")),
            "tags": join_list(t.get("tags")),
            "citation_keys": join_list(t.get("citation_keys")),
            "citation_numbers": fmt_citation_numbers(t.get("citation_keys"), index_map),
        }
        for t in tools
    ]
    write_csv(out_dir / "toolkit.csv", tk_fields, tk_rows, encoding)
    counts["toolkit.csv"] = len(tk_rows)

    # 5. citations.csv (bonus bibliography table)
    cit_fields = [
        "index",
        "key",
        "type",
        "title",
        "authors_or_org",
        "year",
        "publication_date",
        "date_accessed",
        "standard_id",
        "doi",
        "publisher",
        "container_title",
        "version",
        "source_tier",
        "verified",
        "url",
        "archive_url",
        "verification_note",
        "notes",
    ]
    cit_rows = [
        {
            **c,
            "index": index_map[c["key"]],
            "authors_or_org": join_list(c.get("authors_or_org")),
        }
        for c in sorted_citations
    ]
    write_csv(out_dir / "citations.csv", cit_fields, cit_rows, encoding)
    counts["citations.csv"] = len(cit_rows)

    # 6. feedback.csv (if present)
    fb_path = data_dir / "feedback.json"
    if fb_path.exists():
        fb_doc = load_json(fb_path)
        fb_items = sorted(fb_doc.get("feedback_items", []), key=lambda f: str(f.get("id", "")))
        fb_fields = [
            "id",
            "theme",
            "source_comment_id",
            "source_comment_ids",
            "contributor_label",
            "severity_or_priority",
            "status",
            "summary",
            "action_taken",
            "affected_ids",
            "affected_artifacts",
            "citation_keys",
            "citation_numbers",
            "notes",
        ]
        fb_rows = [
            {
                **f,
                "source_comment_ids": join_list(f.get("source_comment_ids")),
                "affected_ids": join_list(f.get("affected_ids")),
                "affected_artifacts": join_list(f.get("affected_artifacts")),
                "citation_keys": join_list(f.get("citation_keys")),
                "citation_numbers": fmt_citation_numbers(f.get("citation_keys"), index_map),
            }
            for f in fb_items
        ]
        write_csv(out_dir / "feedback.csv", fb_fields, fb_rows, encoding)
        counts["feedback.csv"] = len(fb_rows)

    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description="Export data/*.json datasets to CSV files.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument(
        "--bom",
        action="store_true",
        help="Write UTF-8 with BOM (utf-8-sig) for legacy Windows Excel compatibility.",
    )
    args = parser.parse_args()

    required = ["citations.json", "ecosystem.json", "standards.json", "submodels.json", "toolkit.json"]
    missing = [f for f in required if not (args.data_dir / f).exists()]
    if missing:
        print(f"Error: missing data file(s) in {args.data_dir}: {', '.join(missing)}", file=sys.stderr)
        return 1

    counts = export_all(args.data_dir, args.out_dir, use_bom=args.bom)
    summary = ", ".join(f"{name} ({n})" for name, n in counts.items())
    print(f"Exported CSV tables -> {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
