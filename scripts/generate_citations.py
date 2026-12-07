#!/usr/bin/env python3
"""Deterministically generate citations in BibTeX, CSL-JSON, and Markdown formats.

Reads ``data/citations.json`` (and cross-references usage across the other
``data/*.json`` files when present) to emit:
  - ``citations/references.bib``  (standard BibTeX)
  - ``citations/references.json`` (CSL-JSON 1.0.2 for Zotero / Pandoc / Citeproc)
  - ``citations/REFERENCES.md``   (numbered [N] table + IEEE + APA 7th lists)

Citation indices ``[1]``, ``[2]``, ... are sorted deterministically by
``(since, key.lower())`` so they match ``viz/data-bundle.js`` and ``exports/*.csv`` 1-to-1.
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
DEFAULT_OUT_DIR = REPO_ROOT / "citations"

BIBTEX_TYPE_MAP = {
    "article": "article",
    "inproceedings": "inproceedings",
    "book": "book",
    "standard": "techreport",
    "specification": "techreport",
    "report": "techreport",
    "regulation": "misc",
    "webpage": "misc",
    "software": "misc",
    "press_release": "misc",
    "dataset": "misc",
    "presentation": "misc",
}

TECHREPORT_LABEL_MAP = {
    "standard": "Standard",
    "specification": "Technical Specification",
    "report": "Technical Report",
}

CSL_TYPE_MAP = {
    "standard": "standard",
    "regulation": "legislation",
    "specification": "report",
    "report": "report",
    "article": "article-journal",
    "inproceedings": "paper-conference",
    "book": "book",
    "webpage": "webpage",
    "software": "software",
    "press_release": "article",
    "dataset": "dataset",
    "presentation": "speech",
}

ORG_HINTS = (
    "association",
    "commission",
    "institute",
    "ministry",
    "foundation",
    "consortium",
    "alliance",
    "union",
    "parliament",
    "council",
    "gmbh",
    "e.v.",
    "ag",
    "inc",
    "corp",
    "fraunhofer",
    "din",
    "dke",
    "iec",
    "iso",
    "idta",
    "vdma",
    "zvei",
    "bitkom",
    "bmwk",
    "bmwe",
    "plattform",
    "eclipse",
    "gaia-x",
    "catena-x",
    "factory-x",
)

MONTH_NAMES_SHORT = [
    "",
    "Jan.",
    "Feb.",
    "Mar.",
    "Apr.",
    "May",
    "Jun.",
    "Jul.",
    "Aug.",
    "Sep.",
    "Oct.",
    "Nov.",
    "Dec.",
]


def load_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def sort_citations(citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Canonical ordering shared with export_csv.py and build_viz_data.py."""
    # ponytail: `since` compares as a string, fine until a 2.10.0; parse to an int tuple in every renderer then.
    return sorted(citations, key=lambda c: (c.get("since") or "", str(c["key"]).lower()))


def is_org_author(citation: dict[str, Any], name: str) -> bool:
    if "is_organizational_author" in citation and isinstance(
        citation["is_organizational_author"], bool
    ):
        return citation["is_organizational_author"]
    lower = name.lower()
    if any(hint in lower for hint in ORG_HINTS):
        return True
    if "," in name:
        parts = [p.strip() for p in name.split(",", 1)]
        if len(parts) == 2 and len(parts[0].split()) <= 3 and len(parts[1].split()) <= 3:
            return False
    return True


def escape_bibtex(text: str) -> str:
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    out = text
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def escape_md_cell(text: str) -> str:
    return text.replace("|", r"\|").replace("\n", " ").strip()


def parse_date_parts(date_str: str | None) -> list[int] | None:
    if not date_str or not isinstance(date_str, str):
        return None
    parts = date_str.split("-")
    out: list[int] = []
    for p in parts:
        if p.isdigit():
            out.append(int(p))
        else:
            return None
    return out or None


def format_ieee_date(iso_date: str) -> str:
    parts = parse_date_parts(iso_date)
    if not parts:
        return iso_date
    if len(parts) == 3 and 1 <= parts[1] <= 12:
        return f"{MONTH_NAMES_SHORT[parts[1]]} {parts[2]}, {parts[0]}"
    if len(parts) == 2 and 1 <= parts[1] <= 12:
        return f"{MONTH_NAMES_SHORT[parts[1]]} {parts[0]}"
    return str(parts[0])


def format_person_ieee(name: str) -> str:
    if "," not in name:
        return name
    family, given = [p.strip() for p in name.split(",", 1)]
    initials = " ".join(f"{tok[0]}." for tok in given.split() if tok)
    return f"{initials} {family}".strip()


def format_person_apa(name: str) -> str:
    if "," not in name:
        return name
    family, given = [p.strip() for p in name.split(",", 1)]
    initials = " ".join(f"{tok[0]}." for tok in given.split() if tok)
    return f"{family}, {initials}".strip()


def format_authors_ieee(citation: dict[str, Any]) -> str:
    names = citation.get("authors_or_org", [])
    formatted = [
        n if is_org_author(citation, n) else format_person_ieee(n) for n in names
    ]
    if not formatted:
        return "Unknown"
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]} and {formatted[1]}"
    return ", ".join(formatted[:-1]) + f", and {formatted[-1]}"


def format_authors_apa(citation: dict[str, Any]) -> str:
    names = citation.get("authors_or_org", [])
    formatted = [
        n if is_org_author(citation, n) else format_person_apa(n) for n in names
    ]
    if not formatted:
        return "Unknown"
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]}, & {formatted[1]}"
    if len(formatted) <= 20:
        return ", ".join(formatted[:-1]) + f", & {formatted[-1]}"
    return ", ".join(formatted[:19]) + f", ... {formatted[-1]}"


def collect_citation_usage(data_dir: Path) -> dict[str, dict[str, list[str]]]:
    usage: dict[str, dict[str, list[str]]] = defaultdict(
        lambda: {"entities": [], "standards": [], "submodels": [], "tools": [], "feedback": []}
    )
    mappings = [
        ("ecosystem.json", "entities", "entities"),
        ("standards.json", "standards", "standards"),
        ("submodels.json", "submodels", "submodels"),
        ("toolkit.json", "tools", "tools"),
        ("feedback.json", "feedback_items", "feedback"),
    ]
    for filename, list_key, bucket in mappings:
        doc = load_json_optional(data_dir / filename)
        if not doc or not isinstance(doc.get(list_key), list):
            continue
        for item in doc[list_key]:
            item_id = str(item.get("id", ""))
            for ck in item.get("citation_keys") or []:
                if item_id not in usage[ck][bucket]:
                    usage[ck][bucket].append(item_id)
            if bucket == "entities":
                for rel in item.get("relations") or []:
                    for ck in rel.get("citation_keys") or []:
                        if item_id not in usage[ck][bucket]:
                            usage[ck][bucket].append(item_id)
    for buckets in usage.values():
        for lst in buckets.values():
            lst.sort()
    return dict(usage)


def render_bibtex(
    citations: list[dict[str, Any]],
    dataset_version: str,
    last_updated: str,
) -> str:
    lines = [
        "% =============================================================================",
        "% German Digital Twin Ecosystem — Canonical Bibliography (BibTeX)",
        f"% Dataset version : {dataset_version}",
        f"% Last updated    : {last_updated}",
        f"% Total entries   : {len(citations)}",
        "% AUTO-GENERATED by scripts/generate_citations.py from data/citations.json.",
        "% Do not edit this file manually; edit data/citations.json and run `make build`.",
        "% =============================================================================",
        "",
    ]

    for idx, cit in enumerate(citations, start=1):
        ctype = cit["type"]
        bib_type = BIBTEX_TYPE_MAP.get(ctype, "misc")
        key = cit["key"]
        authors = cit.get("authors_or_org", [])
        bib_authors = " and ".join(
            f"{{{escape_bibtex(a)}}}" if is_org_author(cit, a) else escape_bibtex(a)
            for a in authors
        )
        year_str = str(cit.get("year", "n.d."))
        title_escaped = escape_bibtex(cit["title"])

        fields: list[tuple[str, str]] = [
            ("author", f"{{{bib_authors}}}"),
            ("title", f"{{{{{title_escaped}}}}}"),
        ]
        if year_str.isdigit():
            fields.append(("year", f"{{{year_str}}}"))
        else:
            fields.append(("year", "{n.d.}"))

        pub_date = cit.get("publication_date")
        if pub_date:
            parts = parse_date_parts(pub_date)
            if parts and len(parts) >= 2 and 1 <= parts[1] <= 12:
                fields.append(("month", f"{{{parts[1]:02d}}}"))

        if bib_type == "article" and cit.get("container_title"):
            fields.append(("journal", f"{{{escape_bibtex(cit['container_title'])}}}"))
        elif bib_type == "inproceedings" and cit.get("container_title"):
            fields.append(("booktitle", f"{{{escape_bibtex(cit['container_title'])}}}"))
        elif bib_type == "techreport":
            inst = cit.get("publisher") or (authors[0] if authors else "")
            if inst:
                fields.append(("institution", f"{{{escape_bibtex(inst)}}}"))
            fields.append(("type", f"{{{TECHREPORT_LABEL_MAP.get(ctype, 'Technical Report')}}}"))

        if cit.get("publisher") and bib_type != "techreport":
            fields.append(("publisher", f"{{{escape_bibtex(cit['publisher'])}}}"))
        if cit.get("standard_id"):
            fields.append(("number", f"{{{escape_bibtex(cit['standard_id'])}}}"))
        if cit.get("version"):
            fields.append(("version", f"{{{escape_bibtex(cit['version'])}}}"))
        if cit.get("volume"):
            fields.append(("volume", f"{{{escape_bibtex(cit['volume'])}}}"))
        if cit.get("issue") and not cit.get("standard_id"):
            fields.append(("number", f"{{{escape_bibtex(cit['issue'])}}}"))
        if cit.get("pages"):
            fields.append(("pages", f"{{{escape_bibtex(cit['pages'])}}}"))
        if cit.get("doi"):
            fields.append(("doi", f"{{{cit['doi']}}}"))

        url = cit["url"]
        if bib_type == "misc":
            fields.append(("howpublished", f"{{\\url{{{url}}}}}"))
        fields.append(("url", f"{{{url}}}"))
        fields.append(("urldate", f"{{{cit['date_accessed']}}}"))

        note_parts = [f"Ref [{idx}]", f"Accessed: {cit['date_accessed']}"]
        if cit.get("standard_id") and bib_type == "misc":
            note_parts.append(f"Identifier: {escape_bibtex(cit['standard_id'])}")
        if cit.get("version") and bib_type in ("misc", "techreport"):
            note_parts.append(f"Version: {escape_bibtex(cit['version'])}")
        if ctype == "regulation":
            note_parts.append("EU Legislation")
        elif ctype == "software":
            note_parts.append("Software")
        fields.append(("note", f"{{{'; '.join(note_parts)}}}"))

        lines.append(f"@{bib_type}{{{key},")
        for f_idx, (fname, fval) in enumerate(fields):
            comma = "," if f_idx < len(fields) - 1 else ""
            lines.append(f"  {fname:<13} = {fval}{comma}")
        lines.append("}")
        lines.append("")

    return "\n".join(lines)


def render_csl_json(citations: list[dict[str, Any]]) -> str:
    items: list[dict[str, Any]] = []
    for idx, cit in enumerate(citations, start=1):
        csl_authors: list[dict[str, str]] = []
        for a in cit.get("authors_or_org", []):
            if is_org_author(cit, a) or "," not in a:
                csl_authors.append({"literal": a})
            else:
                family, given = [p.strip() for p in a.split(",", 1)]
                csl_authors.append({"family": family, "given": given})

        entry: dict[str, Any] = {
            "id": cit["key"],
            "citation-key": cit["key"],
            "citation-label": f"[{idx}]",
            "type": CSL_TYPE_MAP.get(cit["type"], "webpage"),
            "title": cit["title"],
            "author": csl_authors,
            "URL": cit["url"],
        }

        pub_parts = parse_date_parts(cit.get("publication_date"))
        year_val = cit.get("year")
        if pub_parts:
            entry["issued"] = {"date-parts": [pub_parts]}
        elif isinstance(year_val, int):
            entry["issued"] = {"date-parts": [[year_val]]}
        elif isinstance(year_val, str) and year_val.isdigit():
            entry["issued"] = {"date-parts": [[int(year_val)]]}

        acc_parts = parse_date_parts(cit.get("date_accessed"))
        if acc_parts:
            entry["accessed"] = {"date-parts": [acc_parts]}

        if cit.get("doi"):
            entry["DOI"] = cit["doi"]
        if cit.get("standard_id"):
            entry["number"] = cit["standard_id"]
        if cit.get("publisher"):
            entry["publisher"] = cit["publisher"]
        if cit.get("container_title"):
            entry["container-title"] = cit["container_title"]
        if cit.get("volume"):
            entry["volume"] = cit["volume"]
        if cit.get("issue"):
            entry["issue"] = cit["issue"]
        if cit.get("pages"):
            entry["page"] = cit["pages"]
        if cit.get("version"):
            entry["version"] = cit["version"]
        if cit.get("language"):
            entry["language"] = cit["language"]

        note_bits = []
        if cit.get("source_tier"):
            note_bits.append(f"source-tier: {cit['source_tier']}")
        note_bits.append(f"verified: {'true' if cit.get('verified') else 'false'}")
        entry["note"] = "; ".join(note_bits)

        items.append(entry)

    return json.dumps(items, indent=2, ensure_ascii=False) + "\n"


def format_ieee_entry(idx: int, cit: dict[str, Any]) -> str:
    authors = format_authors_ieee(cit)
    title = cit["title"]
    ctype = cit["type"]
    parts = [f"{authors},"]

    if ctype in ("article", "inproceedings", "webpage", "press_release", "presentation"):
        parts.append(f'"{title},"')
    else:
        parts.append(f"*{title}*,")

    if cit.get("container_title"):
        parts.append(f"*{cit['container_title']}*,")
    if cit.get("standard_id"):
        parts.append(f"{cit['standard_id']},")
    if cit.get("version"):
        parts.append(f"v{cit['version'].lstrip('v')},")
    if cit.get("volume"):
        parts.append(f"vol. {cit['volume']},")
    if cit.get("issue"):
        parts.append(f"no. {cit['issue']},")
    if cit.get("pages"):
        parts.append(f"pp. {cit['pages']},")
    if cit.get("publisher") and cit["publisher"] not in authors:
        parts.append(f"{cit['publisher']},")

    year_display = (
        format_ieee_date(cit["publication_date"])
        if cit.get("publication_date")
        else str(cit.get("year", "n.d."))
    )
    parts.append(f"{year_display}.")

    if cit.get("doi"):
        parts.append(f"doi: [{cit['doi']}](https://doi.org/{cit['doi']}).")
    parts.append(f"[Online]. Available: {cit['url']} (accessed {format_ieee_date(cit['date_accessed'])}).")
    return f'<a id="ieee-{idx}"></a>**[{idx}]** ' + " ".join(parts)


def format_apa_entry(idx: int, cit: dict[str, Any]) -> str:
    authors = format_authors_apa(cit)
    year = str(cit.get("year", "n.d."))
    title = cit["title"]
    ctype = cit["type"]

    bits = [f"{authors} ({year})."]
    if ctype == "article" and cit.get("container_title"):
        bits.append(f"{title}.")
        vol_str = f"*{cit['volume']}*" if cit.get("volume") else ""
        iss_str = f"({cit['issue']})" if cit.get("issue") else ""
        pg_str = f", {cit['pages']}" if cit.get("pages") else ""
        bits.append(f"*{cit['container_title']}*{', ' if vol_str else ''}{vol_str}{iss_str}{pg_str}.")
    else:
        id_suffix = f" ({cit['standard_id']})" if cit.get("standard_id") else ""
        ver_suffix = f" [Version {cit['version']}]" if cit.get("version") else ""
        bits.append(f"*{title}*{id_suffix}{ver_suffix}.")
        if cit.get("container_title"):
            bits.append(f"{cit['container_title']}.")
        if cit.get("publisher") and cit["publisher"] not in authors:
            bits.append(f"{cit['publisher']}.")

    if cit.get("doi"):
        bits.append(f"https://doi.org/{cit['doi']}")
    else:
        bits.append(f"Retrieved {cit['date_accessed']}, from {cit['url']}")

    return f"- `[{idx}]` " + " ".join(bits)


def render_markdown(
    citations: list[dict[str, Any]],
    usage: dict[str, dict[str, list[str]]],
    dataset_version: str,
    last_updated: str,
) -> str:
    verified_count = sum(1 for c in citations if c.get("verified"))
    tier_counts = Counter(c.get("source_tier") or "unspecified" for c in citations)

    lines = [
        "# References & Citation Registry",
        "",
        "> **Auto-generated** by `scripts/generate_citations.py` from `data/citations.json`. "
        "Do not edit directly — update `data/citations.json` and run `make build`.",
        "",
        "Every inline citation badge **`[N]`** in the interactive visualization (`viz/index.html`), "
        "CSV exports (`exports/*.csv`), and documentation corresponds deterministically to the "
        "numbered entries below.",
        "",
        f"- **Dataset version**: `{dataset_version}`",
        f"- **Last updated**: `{last_updated}`",
        f"- **Total references**: **{len(citations)}** ({verified_count} verified)",
        "- **Machine-readable exports**: [BibTeX (`references.bib`)](references.bib) · "
        "[CSL-JSON (`references.json`)](references.json)",
        "",
        "### Source Tier Breakdown",
        "",
        "| Source Tier | Count |",
        "| --- | ---: |",
    ]
    for tier, cnt in sorted(tier_counts.items()):
        lines.append(f"| `{tier}` | {cnt} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## Quick-Reference Table",
            "",
            "| # | Key | Author / Organization | Year | Title | Standard / DOI | Tier | Verified | Accessed | Cited By |",
            "| ---: | --- | --- | :---: | --- | --- | --- | :---: | :---: | ---: |",
        ]
    )

    for idx, cit in enumerate(citations, start=1):
        key = cit["key"]
        authors = escape_md_cell("; ".join(cit.get("authors_or_org", [])))
        year = escape_md_cell(str(cit.get("year", "n.d.")))
        title = escape_md_cell(cit["title"])
        url = cit["url"]
        ident_parts = []
        if cit.get("standard_id"):
            ident_parts.append(f"`{escape_md_cell(cit['standard_id'])}`")
        if cit.get("doi"):
            doi = cit["doi"]
            ident_parts.append(f"[DOI](https://doi.org/{doi})")
        ident = " / ".join(ident_parts) if ident_parts else "—"
        tier = f"`{cit['source_tier']}`" if cit.get("source_tier") else "—"
        ver = "✓" if cit.get("verified") else "Pending"
        acc = cit["date_accessed"]
        u = usage.get(key, {})
        total_refs = sum(len(v) for v in u.values())
        anchor = f'<a id="ref-{idx}"></a><a id="key-{key}"></a>[{idx}]'
        lines.append(
            f"| {anchor} | `{key}` | {authors} | {year} | [{title}]({url}) | "
            f"{ident} | {tier} | {ver} | {acc} | {total_refs} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Numbered Bibliography (IEEE Style)",
            "",
        ]
    )
    for idx, cit in enumerate(citations, start=1):
        lines.append(format_ieee_entry(idx, cit))
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## Alphabetical Bibliography (APA 7th Style)",
            "",
        ]
    )
    indexed = list(enumerate(citations, start=1))
    indexed.sort(
        key=lambda pair: (
            (pair[1].get("authors_or_org") or [""])[0].lower(),
            str(pair[1].get("year", "")),
            pair[1].get("title", "").lower(),
            pair[1]["key"].lower(),
        )
    )
    for idx, cit in indexed:
        lines.append(format_apa_entry(idx, cit))

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate BibTeX, CSL-JSON, and REFERENCES.md from data/citations.json."
    )
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    cit_path = args.data_dir / "citations.json"
    if not cit_path.exists():
        print(f"Error: {cit_path} not found. Populate data/citations.json first.", file=sys.stderr)
        return 1

    with cit_path.open("r", encoding="utf-8") as fh:
        doc = json.load(fh)

    dataset_version = str(doc.get("dataset_version", "2.0.0"))
    last_updated = str(doc.get("last_updated", ""))
    citations = sort_citations(doc.get("citations", []))
    usage = collect_citation_usage(args.data_dir)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    bib_path = args.out_dir / "references.bib"
    csl_path = args.out_dir / "references.json"
    md_path = args.out_dir / "REFERENCES.md"

    bib_path.write_text(render_bibtex(citations, dataset_version, last_updated), encoding="utf-8")
    csl_path.write_text(render_csl_json(citations), encoding="utf-8")
    md_path.write_text(
        render_markdown(citations, usage, dataset_version, last_updated),
        encoding="utf-8",
    )

    print(
        f"Generated {len(citations)} citations -> "
        f"{bib_path.name}, {csl_path.name}, {md_path.name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
