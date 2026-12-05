# Release verification, 5 December 2026

The December 2026 atlas passed the dataset, citation, browser and poster checks below. The signed-in review accounted for all 54 entries on the original LinkedIn post. Two feedback questions remain partially resolved. Ten external sites declined the automated link check.

## What changed after the handoff

The Antigravity handoff contained the poster and explorer implementation and two revisions awaiting independent review. Both revisions were checked. The full discussion supplied changes that were absent from the public preview. The atlas now includes Coalition-X, HTW Berlin, objective partner and bill-X. The catalog adds MTP 2.0 and DEXPI 2.0.1. The visualization stage adds Eclipse AASPortal with its source repository, Apache-2.0 license and Eclipse contribution history. The 13 additional bibliography entries follow the original 181, preserving their numbers. [Comment index](linkedin_feedback.md) · [Resolution ledger](../docs/feedback-resolution.md) · [New references](../citations/REFERENCES.md#ref-182)

## Data and citations

| Check | Result |
| --- | --- |
| Dataset inventory | 151 entities, 46 featured in the poster, 52 standards/specifications/laws, 25 curated submodel templates and 16 tools |
| Relations | 215 directed edges. 135 connect different layers and 80 connect records within a layer |
| Source coverage | 194 unique bibliography entries, all referenced. Every entity, standard, submodel and tool has a citation. The LinkedIn entry supports discussion provenance |
| Integrity | Draft 2020-12 and pure-stdlib validation passed with zero unused citations under strict mode. Fixture self-tests passed |
| Reproducibility | Two successive builds produced byte-identical copies of the three bibliography files, six CSVs and offline data bundle |
| Interchange | The numbered registry, BibTeX, CSL-JSON, citation CSV and explorer used the same 194 keys in the same order. CITATION.cff validated against the CFF 1.2.0 schema |
| Discussion | 39 reader entries and 15 author replies. The six public-preview IDs were preserved. The 54-entry index includes thanks, mentions and replies with no requested change |
| Disposition | 22 feedback items, 20 addressed and two partial. The original v1 image prompt or sketch was unavailable, and the referenced food-sector exchange was unnamed |

The source check sampled more than 20 claims. Examples include the IDTA metamodel, API and four other specification releases, the five asset-kind values in the v3.2 schema, the upstream submodel catalog and the identifiers for Digital Nameplate, Provision of 3D Models and Asset Interfaces Mapping Configuration. The review also checked the titles of ISO 23247 Parts 1–6, IEC 63278-4, the six DPP standards cited by EU Decision 2026/1736, ECLASS 17.0 and the dated Catena-X participation figures. Coverage of a source URL measures attribution. Independent factual checks were sampled. [Standards research](standards_and_governance.md) · [Ecosystem research](ecosystem_and_tooling.md) · [Numbered bibliography](../citations/REFERENCES.md)

The updated Semiconductor-X entry uses the 2026 ministry funding sheet, which identifies Intel Deutschland as consortium lead and Fraunhofer IFF as a participant. The revised architecture guide distinguishes a concept description’s identifier from a reference to a semantic definition. The lifecycle examples label their application payloads and distinguish them from normative AAS fields. [Architecture guide](../docs/architecture.md) · [Methodology](../docs/methodology.md)

A final documentation pass resolved all 567 relative links across eight release documents, including 507 numbered citation links.

## Live URLs

The checker visited 222 distinct dataset URLs. The first pass found 211 successful responses, ten HTTP 403 responses and one timeout. A normal GET for the BMW Group URL succeeded on retry, bringing the result to **212 reachable and ten access-restricted**. The ten were IEC CDD, Festo, Pepperl+Fuchs, Phoenix Contact, Pilz, SAP, Schaeffler, the US SEC filing, TRUMPF and Weidmüller. The SEC filing text was also available to the research browser. A 403 establishes the checker's access result only. [URL policy and exceptions](../docs/methodology.md)

## Offline and HTTP explorer

Chromium exercised seven views in both themes at 1440 × 900 and 390 × 844, once from an offline local file and once over localhost HTTP. All **56 combinations** passed. No console warnings, page errors, failed requests or horizontal page overflow appeared. The tests opened the IDTA inspector and its relation arcs, switched between 46 flagships and all 151 entities, used the community filter, copied citation text and downloaded both citation formats. Spotlight found MTP 2.0, DEXPI 2.0.1, Eclipse AASPortal and feedback tied to C-54. The downloaded BibTeX and citation CSV each contained the canonical 194 keys.

All four lifecycle illustrations parse as JSON. Their code panels fit both viewports. The type example now uses IDTA 02026 for 3D models, and the circularity example references 02099-1, 02035 and 02023. [Open the explorer](../viz/index.html)

## Poster and change card

| Output | Checks |
| --- | --- |
| [Hero PNG](../assets/german-digital-twin-ecosystem-2026.png) | 3840 × 2160. Inspected four quadrants at zoom and the 1200-pixel thumbnail. The four layers remain distinguishable at thumbnail size. Fine-print citations require zoom |
| [Hero SVG](../assets/german-digital-twin-ecosystem-2026.svg) | Standalone vector, 1920 × 1080 viewBox. Independently rasterized and inspected. Its text stays within the canvas. All 60 distinct numbered references resolve |
| [Hero PDF](../assets/german-digital-twin-ecosystem-2026.pdf) | Single 1440 × 810 pt landscape page. Rasterized for visual review and independently checked for selectable text |
| [Change card](../assets/v1-to-v2-delta-card.png) | 1920 × 2400. All 23 distinct citation numbers resolve. The footer fits. The card reports the reviewed discussion and the updated counts |

The SVG and HTML matched byte-for-byte across macOS and an isolated Linux build. The PNGs and PDF rendered in both environments. The printed QR symbol decoded from the 4K PNG to the published Siemens identification example. The final checks confirmed the ISO 23247-5 Digital Thread and Part 6 composition captions, the six DPP EN numbers, the IEC 63278-4 title, Eclipse AASPortal in the View stage and the distinct status of Coalition-X as a pilot. [Poster renderer](../scripts/render_poster.py)

## Repeating the checks

From the repository root, run the following commands. The Draft 2020-12 path uses the optional Python jsonschema package. The offline validator and the bibliography, CSV and explorer generators require only the Python standard library.

```sh
make self-test
make all
python3 scripts/validate.py --strict-unused-citations --require-verified
python3 scripts/validate.py --stdlib-only --strict-unused-citations --require-verified
make check-urls
```

The [LinkedIn release draft](../docs/linkedin-post.md) includes space for the public repository and hosted explorer URLs. This verification covers the local release and its files.
