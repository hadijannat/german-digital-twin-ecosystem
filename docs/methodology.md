# Research, Verification & Reproducibility Methodology

> **Verification snapshot date:** **`2026-12-05`**  
> **Dataset version:** **`2.0.0`** (`schema_version: 2.0.0`)  
> Inline citation numbers **`[N]`** refer to [`citations/REFERENCES.md`](../citations/REFERENCES.md).

---

## 1. Core Evidence Principles

1. **Zero-fabrication policy:** No standard number, DOI, CELEX identifier, publication date, release tag, member count, funding volume, headquarters city, or URL is ever guessed or synthesized from memory. Attributes that cannot be confirmed from a live primary source are explicitly marked `[UNVERIFIED]` in internal notes and omitted from normative claims.
2. **100% citation coverage:** Every single record across `data/ecosystem.json` (`168`), `data/standards.json` (`59`), `data/submodels.json` (`25`), and `data/toolkit.json` (`17`) **must** carry a non-empty `citation_keys` array referencing entries in `data/citations.json`. This is enforced mechanically by `scripts/validate.py` (`minItems: 1`).
3. **Canonical live-verified URLs:** Redirect proxy links, tracking parameters (`utm_*`), and link shorteners are stripped or resolved to canonical official URLs. In the `v2.0.0` release, all **`222` unique dataset URLs** were audited live via `validate.py --check-urls` (upgrading three dossier links discovered during independent verification: `opcfoundation.org/flc/` replacing a 404 legacy path, apex `arena2036.de/` replacing a self-signed `www.` certificate, and `committee.iso.org/home/tc184sc4` replacing an erroneous `iso.org/committee/54134.html` 404), and `data/citations.json` held **`194` strictly unique normalized URLs** (`0` duplicates) in `v2.1.0`; `v2.2.0` holds `218`, and `validate.py` now rejects a repeated citation URL.
4. **Neutrality & non-promotional tone:** Descriptions explain architectural function, standardization scope, license, and governance roles objectively without marketing superlatives.
5. **Respect for platform & access boundaries:** No CAPTCHA, anti-bot gate, paywall, or login wall is bypassed. Where automated probes receive HTTP `403` / `429` or LinkedIn gates comments behind authentication, that restriction is recorded transparently rather than circumvented.

---

## 2. Source Tier Taxonomy

Every entry in [`data/citations.json`](../data/citations.json) carries a `source_tier` classification:

| Tier (`source_tier`) | Scope & Examples | Citation Count (`v2.0.0`) | Role in Verification |
| :--- | :--- | :---: | :--- |
| `primary-official` | EUR-Lex (`eli/`), `recht.bund.de` (`BGBl.`), German federal ministries (`BMWE`, `BMFTR`, `BMDS`), official corporate portals & legal imprints | **75** | Authoritative for laws, decrees, corporate status, HQs & product names |
| `standards-body` | IEC Webstore, ISO, DIN Media, DKE, SCI 4.0, CEN/CENELEC, IDTA (`industrialdigitaltwin.org` / `.io`), ECLASS, OPC Foundation | **47** | Authoritative for standard numbers, editions, status & specifications |
| `industry-consortium` | Plattform Industrie 4.0, MXGB, IDSA, Gaia-X, DSSC, VDMA, ZVEI, Bitkom, sectoral X-consortium portals | **46** | Authoritative for consortium governance, timelines, partners & funding |
| `open-source-repo` | Eclipse Foundation project records, `github.com/eclipse-*`, `github.com/FraunhoferIOSB`, `github.com/admin-shell-io`, `github.com/factory-x-contributions` | **25** | Authoritative for SPDX licenses, release tags, push dates & archive status |
| `community-post` | Original LinkedIn v1 infographic post [[104]](../citations/REFERENCES.md#ref-104) | **1** | Used strictly for v1 provenance & community feedback attribution — **never** as sole proof of a technical standard |
| `peer-reviewed` / `secondary-reputable` | Supported by schema (`schemas/citations.schema.json`) for future PRs | **0** | Peer-reviewed papers (with DOI) encouraged; secondary press supporting only |

*(Historic `v2.0.0` counts. In `v2.2.0` the tiers are `86 + 51 + 54 + 26 + 1 = 218`. Total then: `75 + 47 + 46 + 25 + 1 = 194` unique verified citations; `194 / 194` marked `verified: true`, `194 / 194` actively cited, `0` unused.)*

---

## 3. Deduplication & Deterministic Citation Indexing

During the v2.0.0 merge, two independent domain research tracks were consolidated:
- **69** canonical citations covering policy, EU regulations, standards, semantics, IDTA governance, AAS core specs, and `IDTA 02xxx` submodels.
- **131** canonical citations covering Manufacturing-X, dataspace building blocks, 27 sectoral dataspaces, 80 Layer 4 entities, and 15 open-source repositories.
- **20** overlapping root-URL aliases (e.g., generic `https://industrialdigitaltwin.org` entries duplicated alongside specific IDTA press-release/member-directory URLs, duplicate `admin-shell-io/submodel-templates`, `smartfactory.de`, `lni40.de`, `plattform-i40.de`) were folded into their **most specific canonical primary key**, appending the merged verification notes inside `notes` so zero provenance is lost.
- **1** community provenance citation (`linkedin-v1-post-2025` [[104]](../citations/REFERENCES.md#ref-104)) was added for the v1 thread (`69 + 131 - 20 + 1 = 181`). The full comment review added 13 evidence sources. Their keys sort after the original 181, preserving the earlier numbering and bringing the registry to 194.

### Deterministic `[N]` Assignment
All three downstream generators (`generate_citations.py`, `export_csv.py`, and `build_viz_data.py`) sort `data/citations.json` by **`(since, key.lower())`** and assign 1-based integers **`[1] .. [218]`**. Sources without a `since` field are the v2.1.0 set and keep their numbers `[1] .. [194]`; sources added later carry `since` (for example `"2.2.0"`) and are numbered after them (`[195] .. [218]`), so a number printed on an earlier poster or film never changes. Because `key` is a unique lowercase BibTeX-safe slug (`^[a-z0-9][a-z0-9_-]*[a-z0-9]$`), this total order is deterministic and ensures **`[N]` matches 1-to-1 across**:
- [`citations/REFERENCES.md`](../citations/REFERENCES.md) (anchors `#ref-N` and `#key-<key>`)
- [`citations/references.bib`](../citations/references.bib) (`Ref [N]` inside `note`)
- [`citations/references.json`](../citations/references.json) (`citation-label: "[N]"`)
- [`exports/*.csv`](../exports/) (`citation_numbers` column)
- [`viz/data-bundle.js`](../viz/data-bundle.js) (`citation_index_map` & per-record `citation_indices`)
- Markdown documentation (`README.md`, `CHANGELOG.md`, `docs/*.md`) and static posters

No wall-clock timestamps (`datetime.now()`) are injected into generated outputs; dataset dates derive solely from `last_updated` fields in `data/*.json`, guaranteeing **byte-identical reproducible builds**.

---

## 4. Verification Sources & Automated Quality Gates

Live verification on **`2026-12-05`** used:
- Web search grounding & official portal inspection (`EUR-Lex`, `Recht.Bund.de`, `IEC Webstore`, `DIN Media`, `IDTA`, `ECLASS`, `MXGB`).
- Read-only **GitHub REST API**, raw `LICENSE` file inspection, recursive tree count on `admin-shell-io/submodel-templates/published/` (`56` dirs, `58` unique `IDTA 02xxx` base IDs, `116` PDFs [[141]](../citations/REFERENCES.md#ref-141)), and **PyPI** metadata (`aas-test-engines 1.0.3` [[160]](../citations/REFERENCES.md#ref-160), `basyx-python-sdk 2.2.0` [[168]](../citations/REFERENCES.md#ref-168)).
- **Automated validation (`scripts/validate.py`)** supporting both `jsonschema` (Draft 2020-12) and a pure Python 3 stdlib fallback (`--stdlib-only`):
  1. JSON Schema Draft 2020-12 conformance across all 6 files (`additionalProperties: false`).
  2. Uniqueness of every entity/standard/submodel/tool `id`, citation `key`, and feedback `id`.
  3. 100% citation coverage (`len(citation_keys) >= 1`) and zero orphan citation keys.
  4. Unused-citation & unverified-citation checks (`--strict-unused-citations`, `--require-verified`).
  5. ISO 8601 calendar-date validity (`datetime.date.fromisoformat`, catching e.g. Feb 30).
  6. Strict HTTP(S) URL syntax checks (`urllib.parse.urlparse`).
  7. Primary `layer ↔ district` consistency and no duplicated `secondary_districts` / `secondary_stages`.
  8. Cross-dataset referential integrity (`relations[].target_id` with no self-loops, `feedback_refs`, `affected_ids`, `issuing_entity_id`, `maintainer_entity_id`, `related_entity_ids`, `related_standard_ids`).
  9. Concurrent HTTP reachability auditing (`--check-urls`, polite `HEAD` with `GET` fallback).
  10. Built-in `--self-test` exercising all 6 meta-schemas, valid fixtures, 9 negative failure modes in both engines, and end-to-end build determinism.

---

## 5. Known Live Operational Caveats & Exclusions (`2026-12-05`)

| Item | Observed Condition | Handling in Repository | Ref |
| :--- | :--- | :--- | :---: |
| **`semiconductor-x.com`** | Returned **HTTP 500** on `2026-12-05` | The citation now opens the Fraunhofer IFF project profile. The 2026 ministry programme names Intel Deutschland as coordinator and reports €30.4m total project volume and a 56.1% federal share. | [[44]](../citations/REFERENCES.md#ref-44), [[106]](../citations/REFERENCES.md#ref-106) |
| **`validation-service.admin-shell-io.com`** | Hosted online validator returned **HTTP 502** on `2026-12-05` | Toolkit links canonical GitHub repo `admin-shell-io/aas-test-engines` (PyPI `1.0.3`), documenting the online HTTP 502 outage in `notes`. | [[160]](../citations/REFERENCES.md#ref-160) |
| **`factoryx-edc` repository** | **Archived** on GitHub on **`2026-06-29`** after initial Factory-X project phase ended | Retained in `data/toolkit.json` with `maturity: "archived"` and explicit note explaining lifecycle status. | [[178]](../citations/REFERENCES.md#ref-178) |
| **`IEC PAS 63088:2017` (RAMI 4.0)** | **Withdrawn** on **`2024-09-27`** on the IEC Webstore | Kept in `data/standards.json` with `status: "withdrawn"` so readers do not mis-cite it; paired with valid `DIN SPEC 91345:2016-04`. | [[143]](../citations/REFERENCES.md#ref-143), [[151]](../citations/REFERENCES.md#ref-151) |
| **`eclipse-fa3st` vs. `FraunhoferIOSB`** | `FraunhoferIOSB/FAAAST-Service` remained active primary repo (`v1.3.0`, pushed `2026-12-03`) vs. transition repo `eclipse-fa3st/fa3st-service` (pushed `2025-07-02`) | Primary URL points to `FraunhoferIOSB/FAAAST-Service`; both repositories cited transparently. | [[173]](../citations/REFERENCES.md#ref-173), [[177]](../citations/REFERENCES.md#ref-177) |
| **`eclipse-digitaltwin/aas4j` redirect** | HTTP-redirects to **`eclipse-aas4j/aas4j`** | Canonical post-redirect URL recorded (`eclipse-aas4j/aas4j`, `3.0.1`). | [[161]](../citations/REFERENCES.md#ref-161) |
| **Bot-protected portals (`HTTP 400/403`)** | Certain official sites (`bmftr.bund.de`, `bmds.bund.de`, `cdd.iec.ch`, `opcfoundation.org`, `cesmii.org`, `dfki.de`, `festo.com`, `trumpf.com`, `sap.com`, `plattform-i40.de`) return 400/403 or WAF challenges to automated `HEAD` probes | Categorized as `WARN_RESTRICTED` (not broken `404`) and confirmed via web-search grounding; never bypassed. | — |
| **OPC UA FX URL update** | Legacy path `opcfoundation.org/about/opc-technologies/opc-ua/fx/` returned HTTP 404 | Updated `gov-opc-fx` and `opc-ua-fx` to live HTTP 200 **`https://opcfoundation.org/flc/`**. | [[87]](../citations/REFERENCES.md#ref-87) |
| **ARENA2036 TLS canonicalization** | `www.arena2036.de` served a self-signed certificate on `2026-12-05` | Canonicalized `res-arena2036` and `uni-stuttgart-arena2036` to apex **`https://arena2036.de/`** (valid TLS, HTTP 200). | [[108]](../citations/REFERENCES.md#ref-108) |
| **ISO/TC 184/SC 4 URL fix** | Erroneous committee ID `iso.org/committee/54134.html` returned HTTP 404 | Updated `std-iso-23247-2`, `iso`, and `iso-23247-2/-3/-4` to official **`https://committee.iso.org/home/tc184sc4`** (HTTP 200). | [[154]](../citations/REFERENCES.md#ref-154) |
| **LinkedIn coverage** | Signed-in review covered 54 distinct comments and replies. Six were visible in the public preview. | Local IDs and paraphrases appear in the [source index](../research/linkedin_feedback.md) and [feedback ledger](feedback-resolution.md). | [[104]](../citations/REFERENCES.md#ref-104) |
| **IDTA public roster nuances** | `Beckhoff`, `Cumulocity`, `Tomorrow Things`, `Cybus`, and `sovity` lacked confirmed direct public IDTA member-directory listings on `2026-12-05` | Flagged explicitly in each entity's `notes` as `[UNVERIFIED]` IDTA roster status rather than mislabeling them as members. | [[86]](../citations/REFERENCES.md#ref-86) |
| **Excluded non-existent `-X` terms** | `Textile-X`, `Ship-X`, `MedTech-X`, and `Green-X` | Verified no standalone Manufacturing-X projects exist under these names; excluded to prevent hallucination. | [[38]](../citations/REFERENCES.md#ref-38), [[106]](../citations/REFERENCES.md#ref-106) |

---

## 6. Maintenance Cadence

Because standards (`IEC 63278-2/-3/-5`, `EN 18239/18246`, IDTA submodels), EU regulatory deadlines (e.g., **Battery Passport `2027-02-18`**, **CRA full application `2027-12-11`**), and Manufacturing-X consortium transitions evolve rapidly, contributors should run `make check-urls` and update `last_updated` on each release. See [`CONTRIBUTING.md`](../CONTRIBUTING.md).
