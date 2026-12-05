# The German Digital Twin Ecosystem — v2.0 (December 2026)

**Verified Open Dataset · Citation Registry · Static Poster Suite · Interactive Architecture Explorer**

`151 Entities` · `52 Standards & EU Laws` · `25 Curated Submodels (58 IDTA Base IDs)` · `16 OSS Repos` · `194 Verified Citations` · `215 Directed Relations` · `100% Citation Coverage` · `Dual License: MIT + CC BY 4.0`

---

> Germany is not building a single centralized industrial cloud. It is building a **federated, open-standard digital twin stack** anchored in German industrial policy and EU regulation, governed neutrally around the **Asset Administration Shell (AAS)**, executed on **open-source infrastructure**, and exchanged peer-to-peer through **sovereign Manufacturing-X data spaces**.

![The German Digital Twin Ecosystem — v2.0 (Dec 2026)](assets/german-digital-twin-ecosystem-2026.png)

### Visual & Interactive Deliverables

| Artifact | Format / Resolution | Best For |
| :--- | :--- | :--- |
| **[Animated full poster (MP4)](https://hadijannat.github.io/german-digital-twin-ecosystem/assets/german-digital-twin-full-poster-motion.mp4)** | Silent, 36 seconds, square (`1440 × 1440`) | Watch the four layers lift and light up. Arrows follow ECLASS, IDTA, Eclipse Tractus-X, Catena-X and BMW Group as their positions change. |
| **[Three interactive atlas routes (MP4)](assets/german-digital-twin-architecture-motion.mp4)** | Silent, 16:9 video | Follow nine documented relationships across three routes |
| **[Hero Poster (PNG)](assets/german-digital-twin-ecosystem-2026.png)** | 4K Raster (`3840 × 2160`) | LinkedIn, slide decks, quick sharing |
| **[Hero Poster (SVG)](assets/german-digital-twin-ecosystem-2026.svg)** | Pure Scalable Vector | Infinite zoom, web embedding, remixing |
| **[Hero Poster (PDF)](assets/german-digital-twin-ecosystem-2026.pdf)** | Single-page 16:9 vector PDF | Slide decks, zooming and scaled printing |
| **[v1 → v2 Delta Card](assets/v1-to-v2-delta-card.png)** | Portrait (`1920 × 2400`) | LinkedIn carousel slide / executive summary of changes |
| **[Interactive Explorer](https://hadijannat.github.io/german-digital-twin-ecosystem/viz/)** | Offline-ready HTML/JS (`file://` & HTTP) | Searching all 151 entities, graph relations, AAS v3.2 anatomy, 194 citations |
| **[Original v1 Graphic (2025)](assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg)** | Archived JPEG (`1024 × 558`) | Historical provenance of the Dec 2025 graphic |

---

## Why This Repository Exists

In December 2025, the v1 infographic *The German Digital Twin Ecosystem* received **393 reactions and 54 comments** on LinkedIn [[104]](citations/REFERENCES.md#ref-104). The full thread review covered 39 reader entries and 15 author replies. It led to additions such as HTW Berlin, Coalition-X, MTP, DEXPI and Eclipse AASPortal. The feedback ledger records which suggestions changed the atlas and where the evidence remains incomplete.

Each entity, standard, submodel and tool links to at least one source in the 194-entry bibliography. The dataset contains 222 distinct URLs. The release audit reached 212. Ten returned HTTP 403 to the link checker. [Verification report](research/verification_report.md)

---

## Architectural Overview (4 Layers + Cross-Cutting Open-Source Spine)

Every inline badge **`[N]`** below matches the deterministic numbering shared identically across [`citations/REFERENCES.md`](citations/REFERENCES.md), [`citations/references.bib`](citations/references.bib), [`citations/references.json`](citations/references.json), [`exports/*.csv`](exports/), and [`viz/data-bundle.js`](viz/data-bundle.js).

| Stratum | Districts (Entity Count) | Poster Flagships | Core Role & Key Citations |
| :--- | :--- | :---: | :--- |
| **Layer 1: Policy, Regulation & Standards Bedrock** | `policy-strategy` (5), `eu-regulation` (4), `international-standards` (6), `semantic-foundations` (2) — **17 total** | **12** | Post-May 2025 federal ministries (**BMWE** [[78]](citations/REFERENCES.md#ref-78), **BMFTR** [[77]](citations/REFERENCES.md#ref-77), **BMDS** [[76]](citations/REFERENCES.md#ref-76)) [[88]](citations/REFERENCES.md#ref-88); **Plattform Industrie 4.0** [[90]](citations/REFERENCES.md#ref-90) & **RAMI 4.0** (`DIN SPEC 91345:2016-04`) [[143]](citations/REFERENCES.md#ref-143); EU **ESPR/DPP** [[73]](citations/REFERENCES.md#ref-73), **Batteries Reg.** [[69]](citations/REFERENCES.md#ref-69), **Data Act** [[71]](citations/REFERENCES.md#ref-71), **CRA** [[70]](citations/REFERENCES.md#ref-70); **IEC 63278** [[149]](citations/REFERENCES.md#ref-149)[[150]](citations/REFERENCES.md#ref-150), **ISO 23247** [[153]](citations/REFERENCES.md#ref-153)–[[156]](citations/REFERENCES.md#ref-156), **IEC 61406** [[145]](citations/REFERENCES.md#ref-145)[[146]](citations/REFERENCES.md#ref-146), **DIN/DKE/SCI 4.0** [[79]](citations/REFERENCES.md#ref-79)[[80]](citations/REFERENCES.md#ref-80)[[92]](citations/REFERENCES.md#ref-92); **ECLASS 17.0** [[127]](citations/REFERENCES.md#ref-127) & **IEC CDD** [[128]](citations/REFERENCES.md#ref-128). |
| **Layer 2: Core AAS Governance & Associations** | `core-hub` (1), `industry-associations` (6), `transport-bridge` (2) — **9 total** | **5** | **IDTA e.V.** (`142` members + `17` partners, `VR 16747`) [[83]](citations/REFERENCES.md#ref-83)[[85]](citations/REFERENCES.md#ref-85)[[86]](citations/REFERENCES.md#ref-86) maintaining **AAS v3.2** [[129]](citations/REFERENCES.md#ref-129)–[[134]](citations/REFERENCES.md#ref-134); founding associations **ZVEI** [[95]](citations/REFERENCES.md#ref-95), **VDMA** [[94]](citations/REFERENCES.md#ref-94), **Bitkom** [[75]](citations/REFERENCES.md#ref-75) [[96]](citations/REFERENCES.md#ref-96); global liaisons (**DTC** [[99]](citations/REFERENCES.md#ref-99), **RRI Japan** [[102]](citations/REFERENCES.md#ref-102), **CESMII USA** [[98]](citations/REFERENCES.md#ref-98)); **OPC Foundation** (`IEC 62541` [[147]](citations/REFERENCES.md#ref-147), `OPC 30270` I4AAS [[158]](citations/REFERENCES.md#ref-158), `OPC UA FX` [[87]](citations/REFERENCES.md#ref-87)) & **umati** [[93]](citations/REFERENCES.md#ref-93). |
| **Layer 3: Sovereign Dataspace Infrastructure** | `dataspace-building-blocks` (13), `manufacturing-x-dataspaces` (14), `sibling-dataspaces` (13) — **40 total** | **11** | **Manufacturing-X** [[105]](citations/REFERENCES.md#ref-105), **MXGB** [[106]](citations/REFERENCES.md#ref-106), **IMX Council** [[90]](citations/REFERENCES.md#ref-90); **IDSA** [[19]](citations/REFERENCES.md#ref-19), **Eclipse DSP** (`ISO/IEC DIS 26450`) [[16]](citations/REFERENCES.md#ref-16), **DCP** (`ISO/IEC DIS 26451`) [[15]](citations/REFERENCES.md#ref-15), **Gaia-X Danube 3.0** [[18]](citations/REFERENCES.md#ref-18), **DSSC v3.0** [[17]](citations/REFERENCES.md#ref-17), **Eclipse EDC** [[174]](citations/REFERENCES.md#ref-174), **Tractus-X** [[180]](citations/REFERENCES.md#ref-180)[[181]](citations/REFERENCES.md#ref-181), **Simpl** [[21]](citations/REFERENCES.md#ref-21), **8ra/IPCEI-CIS** [[14]](citations/REFERENCES.md#ref-14); **27** sectoral dataspaces & data pools (plus `Transfer-X` in Layer 4 = **28** surveyed) differentiated by operational maturity. |
| **Layer 4: Ecosystem Applications & Adoption** | `academia-research` (19), `testbeds-networks` (4), `ot-adopters` (30), `it-enablers` (25), `consultants-integrators` (6) — **84 total** | **17** | Fraunhofer institutes (`IESE`, `IOSB`, `ISST`, `IPA`, `IPT`, `IPK`, `IFF`, `IEE`), universities (`RWTH Aachen`, `TUM`, `TU Dresden`, `HSU`, `KIT`, `OVGU`), `DFKI`, `acatech`, `ifak`, `DLR`; testbeds & SME transfer (`ARENA2036`, `SmartFactory-KL`, `LNI 4.0`, `Transfer-X`); dual-role leaders (`Siemens`, `Bosch`); OT adopters, IT enablers (`SAP`, `Microsoft`, `Cumulocity`, `XITASO`, `IndustryApps`, etc.), and 6 roster-verified system integrators (`Accenture`, `Capgemini`, `MHP`, `msg`, `BearingPoint`, `Deloitte`). |
| **Cross-Cutting: Open-Source Spine** | `cross-cutting` (1) — **1 total** | **1** | **Eclipse Digital Twin Top-Level Project** [[172]](citations/REFERENCES.md#ref-172) elevated from v1's tiny sidebar box in response to LinkedIn feedback (`C-03`), anchoring the 16-repository **6-stage OSS developer toolkit** (`Create → SDK → Validate → Host → View → Exchange`). |

For full deep-dive technical commentary, read **[`docs/architecture.md`](docs/architecture.md)**.

---

## What Changed: v1 (Dec 2025) → v2 (Dec 2026)

| Area | v1 Infographic (`2025-12-16`) | v2.0 Repository & Visuals (`2026-12-05`) | Ref |
| :--- | :--- | :--- | :---: |
| **German Federal Ministries** | `BMWK` & `BMBF` (pre-May 2025 names); no digital ministry | Renamed to **BMWE** & **BMFTR** + added newly created **BMDS** (effective `2025-05-06`, `BGBl. 2025 I Nr. 131`) | [[76]](citations/REFERENCES.md#ref-76)–[[78]](citations/REFERENCES.md#ref-78), [[88]](citations/REFERENCES.md#ref-88) |
| **EU Regulatory Bedrock** | Entirely absent | Added **ESPR** `(EU) 2024/1781` + **Decision `(EU) 2026/1736`** (6 **CEN/CLC/JTC 24** DPP ENs), **Batteries Reg.** `(EU) 2023/1542` (mandatory passport `2027-02-18`), **Data Act** `(EU) 2023/2854` (`2025-09-12`), **CRA** `(EU) 2024/2847` | [[69]](citations/REFERENCES.md#ref-69)–[[74]](citations/REFERENCES.md#ref-74), [[157]](citations/REFERENCES.md#ref-157) |
| **International Standards** | Generic `IEC 63278`; bare `ISO` logo with no number; no RAMI citation | Split **IEC 63278-1:2023** & **`-4:2026`** (Parts 2/3/5 WIP); added **ISO 23247-1..4:2021** + **`-5:2026` & `-6:2026`**; noted **`IEC PAS 63088:2017` withdrawn `2024-09-27`**; added **IEC 61406**, **IEC 62890**, **DIN/DKE/SCI 4.0**, **DIN DKE SPEC 99100** | [[142]](citations/REFERENCES.md#ref-142)–[[156]](citations/REFERENCES.md#ref-156) |
| **Semantic Foundations** | Missing | Added dedicated district: **ECLASS Release 17.0** (`2026-11-30`, DPP & BatteryPass aspects) & **IEC CDD** (`IEC 61360` / `ISO 13584-42` IRDIs) | [[126]](citations/REFERENCES.md#ref-126)–[[128]](citations/REFERENCES.md#ref-128), [[144]](citations/REFERENCES.md#ref-144), [[152]](citations/REFERENCES.md#ref-152) |
| **AAS Specifications & Anatomy** | Legacy `Header` / `Body` metaphor; no spec versions; unnumbered PCF & Technical Data | **AAS v3.2 / Release 26-01** (`IDTA-01001..01005`, incl. new `01003-b` Units); normative `Environment` metamodel; expanded `AssetKind` (`Role` v3.1, **`Batch` v3.2**); **25 curated templates** from **56 published dirs / 58 unique base IDs** | [[129]](citations/REFERENCES.md#ref-129)–[[141]](citations/REFERENCES.md#ref-141) |
| **Submodel ID Fix (`AIMC`)** | Draft notes often misattributed AIMC to `02024` | Verified *Asset Interfaces Mapping Configuration (AIMC)* is **`IDTA 02027` (v2.0)**, **not** `IDTA 02024` | [[141]](citations/REFERENCES.md#ref-141) |
| **Governance & OPC UA** | `ZVEI — Electronics`; `OPC Foundation (Transport Layer)` | **IDTA**: 23 founders (confirming **Bitkom** as co-founder) → **142 members + 17 partners**; **ZVEI** 2021 rebrand (*Electro & Digital Industry*); **OPC UA** corrected to full modeling/security/comm architecture (`OPC 30270` I4AAS, `OPC UA FX`, `umati`) | [[86]](citations/REFERENCES.md#ref-86), [[87]](citations/REFERENCES.md#ref-87), [[95]](citations/REFERENCES.md#ref-95), [[96]](citations/REFERENCES.md#ref-96), [[147]](citations/REFERENCES.md#ref-147), [[158]](citations/REFERENCES.md#ref-158) |
| **Dataspace Stack & Scale** | 4 hubs (`Catena-X`, `Factory-X`, `Aerospace-X`, `Energy Data-X`) + bare `EDC`; no maturity tiers | Added **IDSA, DSP (`DIS 26450`), DCP (`DIS 26451`), Gaia-X 3.0, DSSC v3.0, Tractus-X, Simpl, 8ra, MX-Port, MXGB, IMX**; **28 surveyed initiatives** with explicit `maturity` tiers; **Catena-X** scaled **182 → 1,069 active companies** (Dec 2025 – Sep 2026) | [[14]](citations/REFERENCES.md#ref-14)–[[47]](citations/REFERENCES.md#ref-47), [[106]](citations/REFERENCES.md#ref-106) |
| **Corporate Restructuring** | `Software AG` listed centrally in IT Enablers | Documented 2024–2025 breakup post-Silver Lake buyout (`split_or_divested`): **Cumulocity** (Düsseldorf) spun out via Jan 2025 MBO; webMethods/StreamSets → IBM (`€2.13B`); TrendMiner → Proemion; Alfabet → Bizzdesign | [[52]](citations/REFERENCES.md#ref-52), [[62]](citations/REFERENCES.md#ref-62), [[63]](citations/REFERENCES.md#ref-63) |
| **Open-Source Elevation** | Small disconnected Panel A (4 tools; `Validate` placed last) | Elevated **Eclipse Digital Twin** cross-cutting spine; **16 verified OSS repos** across 6 stages with **`Validate` before/alongside `Host`**; tracked `eclipse-aas4j/aas4j` redirect & `factoryx-edc` archive (`2026-06-29`) | [[160]](citations/REFERENCES.md#ref-160)–[[181]](citations/REFERENCES.md#ref-181) |
| **Dual Roles & New Districts** | Single-bucket placements; no integrators; no SME transfer hubs | Dual-role `secondary_districts` for **Siemens** & **Bosch**; new **Consultants & Integrators** district (6 verified firms); added **Transfer-X**, **SCALE-MX**, **HCDP**, **Furniture-X**, **FAIRagro**, **IndustryApps** | [[34]](citations/REFERENCES.md#ref-34)–[[36]](citations/REFERENCES.md#ref-36), [[43]](citations/REFERENCES.md#ref-43), [[46]](citations/REFERENCES.md#ref-46), [[48]](citations/REFERENCES.md#ref-48), [[54]](citations/REFERENCES.md#ref-54) |
| **Visual & Copy Defects** | `End-to-End. IoT` typo, `Harting`/`Trumpf` casing, distorted `02006` glyph, mispointed Panel B & Step 4 arrows, unexplained `3`/`4` labels | All catalogued and resolved across data & v2 poster design (see [`CHANGELOG.md`](CHANGELOG.md)) | [[104]](citations/REFERENCES.md#ref-104) |

Full item-by-item history: **[`CHANGELOG.md`](CHANGELOG.md)**.

---

## Repository Structure

```text
german-digital-twin-ecosystem/
├── README.md                          # Project overview (this file)
├── CITATION.cff                       # CFF 1.2.0 metadata (enables GitHub "Cite this repository")
├── CHANGELOG.md                       # Exhaustive v1.0.0 (2025-12-16) → v2.0.0 (2026-12-05) diff
├── LICENSE                            # Dual license: MIT (code) + CC BY 4.0 (data/docs/visuals)
├── CONTRIBUTING.md                    # PR guide requiring verified citations & passing validate.py
├── CODE_OF_CONDUCT.md                 # Contributor Covenant v2.1 summary
├── Makefile                           # Targets: all, validate, build, check-urls, self-test, compile
├── assets/
│   ├── german-digital-twin-full-poster-motion.mp4  # Four-layer poster video for LinkedIn
│   ├── german-digital-twin-architecture-motion.mp4 # Three routes through the interactive atlas
│   ├── german-digital-twin-ecosystem-2026.png   # 4K static hero poster (3840×2160)
│   ├── german-digital-twin-ecosystem-2026.svg   # Pure scalable vector poster
│   ├── german-digital-twin-ecosystem-2026.pdf   # Print-ready PDF poster
│   ├── v1-to-v2-delta-card.png                  # Portrait delta summary card (1920×2400)
│   └── original-v1/
│       └── german-digital-twin-ecosystem-v1-2025.jpg  # Archived Dec 2025 v1 graphic
├── data/                              # Canonical JSON sources (single source of truth)
│   ├── ecosystem.json                 # 151 entities, 46 poster flagships, 215 relations
│   ├── standards.json                 # 52 standards, IDTA/dataspace specs & EU regulations
│   ├── submodels.json                 # 25 curated published IDTA 02xxx submodel templates
│   ├── toolkit.json                   # 16 verified open-source repos (6 stages)
│   ├── citations.json                 # 194 unique verified citations (222 unique dataset URLs)
│   └── feedback.json                  # LinkedIn community feedback ledger (FB-01..FB-22)
├── schemas/                           # JSON Schema Draft 2020-12 contracts for all 6 datasets
├── scripts/                           # Dataset automation and visual renderers
│   ├── validate.py                    # Schema + integrity + citation + --check-urls + --self-test
│   ├── generate_citations.py          # Deterministic BibTeX, CSL-JSON & REFERENCES.md builder
│   ├── export_csv.py                  # Flat RFC 4180 CSV exporter for Excel/pandas/R
│   ├── render_poster_motion.py        # Full-poster animation renderer (Pillow, Playwright/Chromium and FFmpeg)
│   └── build_viz_data.py              # Offline-safe window.ECOSYSTEM_DATA JS bundler
├── citations/                         # Auto-generated bibliography (do not hand-edit)
│   ├── REFERENCES.md                  # Numbered [1]–[194] table + IEEE + APA 7th lists
│   ├── references.bib                 # Standard BibTeX (194 entries)
│   └── references.json                # CSL-JSON 1.0.2 (Zotero / Pandoc / Citeproc)
├── exports/                           # Auto-generated CSV tables (do not hand-edit)
│   ├── entities.csv
│   ├── standards.csv
│   ├── submodels.csv
│   ├── toolkit.csv
│   ├── citations.csv
│   └── feedback.csv
├── viz/                               # Offline-ready interactive web explorer (no build step)
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── data-bundle.js                 # Auto-generated by scripts/build_viz_data.py
└── docs/                              # Technical documentation & release kit
    ├── architecture.md                # Deep-dive architectural & regulatory reference
    ├── feedback-resolution.md         # Community feedback ledger (54 comments and replies)
    ├── methodology.md                 # Verification policy, source tiers & known live caveats
    └── linkedin-post.md               # Ready-to-publish LinkedIn posts, carousel & alt text
```

---

## Quickstart & Reproducibility

The data validation and export pipeline runs on the **Python 3 standard library** (tested on Python `3.12.3`). If `jsonschema` is installed, Draft 2020-12 validation runs automatically alongside the built-in validator.

```bash
# Validate all 6 data/*.json files + regenerate citations, CSVs, and viz/data-bundle.js
make all

# Strict audit: require 0 unused citations & 100% verified=true
python3 scripts/validate.py --strict-unused-citations --require-verified

# Force pure-stdlib JSON Schema validator (zero external dependencies)
python3 scripts/validate.py --stdlib-only

# Run live HTTP reachability audit across all 222 unique URLs
make check-urls

# Run built-in fixture self-test suite (valid + 9 negative integrity cases + determinism check)
make self-test
```

### Rebuilding the poster

Run `python3 scripts/render_poster.py --no-browser` to regenerate the SVG and HTML from the canonical data. To export the PNGs and PDF as well, install Playwright and its Chromium browser in the same Python environment, then run `python3 scripts/render_poster.py`. The finished files are included in [assets](assets/).

To render the 36-second LinkedIn video from the full poster, make sure `ffmpeg` is on your `PATH`. From the repository root, install Playwright’s Chromium browser and render the video.

```bash
uv run --with playwright python -m playwright install chromium
uv run --with pillow --with playwright python scripts/render_poster_motion.py
```

If your Python environment already has Pillow, Playwright and its Chromium browser, use `python scripts/render_poster_motion.py`. The renderer writes the [square full-poster MP4](assets/german-digital-twin-full-poster-motion.mp4).

### Viewing the Interactive Explorer (`viz/index.html`)

The [animated architecture](https://hadijannat.github.io/german-digital-twin-ecosystem/viz/#architecture-motion) traces three paths through the dataset. Choose AAS semantics, Factory connectivity or Manufacturing-X. Each arrow shows a documented relationship. Select a station to inspect the entity and its sources, or pause and step through each connection. The player starts paused when your device requests reduced motion.

- **Offline (zero server, zero CORS issues):** Because `viz/index.html` loads the pre-bundled [`viz/data-bundle.js`](viz/data-bundle.js) (`window.ECOSYSTEM_DATA`), simply double-click `viz/index.html` or open it directly via `file://`.
- **Local HTTP server (or GitHub Pages):**
  ```bash
  python3 -m http.server 8080
  # Open http://localhost:8080/viz/
  ```

---

## Community Feedback & Transparency

The signed-in discussion contained **54 distinct entries**. All 39 reader comments or replies and 15 author replies are indexed. The six public-preview entries keep their original identifiers. [Comment index](research/linkedin_feedback.md)

The 22 feedback items include 20 addressed and two partially addressed. The historical discussion never identifies the specific food-industry exchange a reader had in mind, and the original v1 image prompt and sketch were unavailable. The v2 renderer and its input files are included. [Resolution ledger](docs/feedback-resolution.md) · [Machine-readable feedback](data/feedback.json) · [Verification report](research/verification_report.md)

---

## How to Cite

GitHub exposes a native **"Cite this repository"** button via [`CITATION.cff`](CITATION.cff) (CFF 1.2.0). For citing the **194 bibliography entries** directly in LaTeX, Zotero, Pandoc, or JabRef, import [`citations/references.bib`](citations/references.bib) or [`citations/references.json`](citations/references.json) (CSL-JSON).

### BibTeX
```bibtex
@misc{jannatabadi2026german_dt_ecosystem,
  author       = {Jannatabadi, Hadi},
  title        = {{The German Digital Twin Ecosystem (v2.0, 2026): Verified Dataset, Taxonomy, and Technical Visualization}},
  year         = {2026},
  month        = {12},
  version      = {2.0.0},
  howpublished = {Open dataset and technical infographic},
  url          = {https://github.com/hadijannat/german-digital-twin-ecosystem},
  note         = {Dataset licensed under CC BY 4.0; code licensed under MIT. Released 2026-12-05. 151 entities, 52 standards/regulations, 25 curated IDTA submodels, 16 OSS repos, 194 verified citations.}
}
```

### APA 7th
> Jannatabadi, H. (2026). *The German Digital Twin Ecosystem (v2.0, 2026): Verified Dataset, Taxonomy, and Technical Visualization* (Version 2.0.0) [Data set]. [https://github.com/hadijannat/german-digital-twin-ecosystem](https://github.com/hadijannat/german-digital-twin-ecosystem).

### IEEE
> H. Jannatabadi, *The German Digital Twin Ecosystem (v2.0, 2026): Verified Dataset, Taxonomy, and Technical Visualization*, version 2.0.0, Dec. 5, 2026. [Online]. Available: [https://github.com/hadijannat/german-digital-twin-ecosystem](https://github.com/hadijannat/german-digital-twin-ecosystem)

---

## Licensing & Provenance

- **Dual License ([`LICENSE`](LICENSE)):**
  - **MIT License** — code, JSON Schemas, build/validation scripts, `Makefile`, and interactive explorer source (`scripts/`, `schemas/`, `viz/`).
  - **CC BY 4.0** — curated datasets, bibliography, documentation, CSV exports, posters, and archived graphics (`data/`, `citations/`, `docs/`, `exports/`, `assets/`).
- **Third-Party Marks:** Organization names, standard designations (IEC, ISO, DIN, IDTA, ECLASS, OPC UA, Eclipse), and product names belong to their respective owners and are used solely for descriptive and scholarly identification.
- **v1 Provenance:** The original December 2025 graphic is preserved verbatim at [`assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg`](assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg).

## Contributing

Corrections, missing primary citations, newly published IDTA submodels, and updates to dataspace maturity are warmly welcomed. **Every record must include at least one verified primary citation and pass `make all`.** See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
