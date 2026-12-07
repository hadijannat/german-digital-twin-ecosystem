# Contributing to the German Digital Twin Ecosystem

Thank you for helping keep this ecosystem map accurate, current, neutral, and rigorously cited. Because this repository serves as both an engineering reference and an academic-grade dataset, **every factual record requires at least one verified primary citation**.

## Quick Checklist

Before opening a pull request, make sure your change:

1. **Edits only canonical source files** in `data/*.json` (do not hand-edit generated files in `citations/`, `exports/`, or `viz/data-bundle.js`).
2. **Includes a verified citation** in `data/citations.json` (prefer official standards bodies, EU Official Journal / EUR-Lex, ministry announcements, IDTA specifications, consortium portals, peer-reviewed papers, or official source repositories).
3. **Uses neutral, factual descriptions** — avoid marketing buzzwords or unverified claims. Disclose any direct affiliation with an entity you propose adding.
4. **Passes validation and rebuilds generated outputs**:
   ```bash
   make all
   ```
   Optional reachability check for newly added URLs:
   ```bash
   make check-urls
   ```

## Repository Source Files

| File | Schema | Purpose |
| --- | --- | --- |
| `data/ecosystem.json` | `schemas/ecosystem.schema.json` | Organizations, ministries, regulations, associations, dataspaces, testbeds, and cross-layer relations |
| `data/standards.json` | `schemas/standards.schema.json` | IEC, ISO, DIN/DKE, IDTA specifications, dataspace protocols, and EU regulations |
| `data/submodels.json` | `schemas/submodels.schema.json` | IDTA `02xxx` Submodel Templates, versions, lifecycle phases, and DPP relevance |
| `data/toolkit.json` | `schemas/toolkit.schema.json` | Open-source & reference developer tools across `create`, `sdk`, `host`, `view`, `validate`, `exchange` |
| `data/citations.json` | `schemas/citations.schema.json` | Canonical citation registry generating BibTeX, CSL-JSON, and `citations/REFERENCES.md` |
| `data/feedback.json` | `schemas/feedback.schema.json` | Community feedback resolution ledger (`FB-xx`) linking proposals/critiques to changes |

## How to Add or Update an Entity

1. **Add the citation first** in `data/citations.json`:
   - Choose a stable lowercase key (`[a-z0-9_-]+`, e.g. `idta-aas-part1-2025`, `din-spec-91406-2019`).
   - Provide `title`, `authors_or_org`, `year`, `date_accessed` (`YYYY-MM-DD`), `url`, and `verified: true` only after personally checking the target URL.
   - Set `"is_organizational_author": true` for institutional authors so BibTeX and CSL-JSON render the name without splitting it into first/last names.
2. **Add or update the record** in `data/ecosystem.json` (or `standards.json` / `submodels.json` / `toolkit.json`):
   - Use a stable lowercase kebab-case `id` slug (never change an existing `id` without noting provenance).
   - Assign the primary `layer` and matching `district`. If an organization plays a dual role (e.g., both OT adopter and IT enabler), list extra districts in `secondary_districts`.
   - Reference your citation key(s) in `citation_keys` (non-empty array required).
   - Set `v1_status` accurately (`retained`, `updated`, `renamed`, `added`, `split_or_divested`, `contextualized`, or `deprecated`) and document changes in `v1_note`.
   - Add verified cross-layer edges in `relations` (`{target_id, type, label}`).
   - Keep `featured_in_poster: false` for specialized/long-tail additions unless proposing a poster slot swap with rationale.
3. **Update `last_updated`** at the top of each modified JSON file (`YYYY-MM-DD`).
4. **Validate and regenerate derived artifacts**:
   ```bash
   python3 scripts/validate.py
   python3 scripts/generate_citations.py
   python3 scripts/export_csv.py
   python3 scripts/build_viz_data.py
   ```
   *(All scripts use pure Python 3 standard library — no `pip install` required. If `jsonschema` is installed, Draft 2020-12 schema validation runs automatically alongside the built-in validator.)*

## Source Quality Guidelines

| Tier | Examples | Preferred? |
| --- | --- | --- |
| `primary-official` | EUR-Lex, German federal ministries (BMWE), official company/consortium governance pages | Yes |
| `standards-body` | IEC, ISO, DIN, DKE, IDTA, OPC Foundation, ECLASS, W3C | Yes |
| `peer-reviewed` | IEEE, Springer, Elsevier, CIRP, IFAC papers (include `doi` when available) | Yes |
| `open-source-repo` | Official Eclipse Foundation, `admin-shell-io`, Fraunhofer GitHub repos | Yes |
| `industry-consortium` | Plattform Industrie 4.0, Factory-X, Catena-X, Gaia-X, IDSA, VDMA, ZVEI | Yes |
| `secondary-reputable` | Established trade press or technical analyst reports | Supporting only |
| `community-post` | Social posts / blog discussions (use only to document community provenance, not primary specs) | Provenance only |

## Opening an Issue

Not ready to edit JSON directly? Open an issue describing:
- The entity, standard, submodel, or correction.
- Proposed layer/district (if applicable).
- One or more public primary URLs verifying the fact.

## Licensing of Contributions

By submitting a pull request, you agree that code contributions are licensed under the **MIT License**, and data, documentation and visual (image, GIF, video, SVG, PDF) contributions under **CC BY 4.0** (see [LICENSING.md](LICENSING.md), [LICENSE](LICENSE) and [LICENSE-CODE](LICENSE-CODE)).
