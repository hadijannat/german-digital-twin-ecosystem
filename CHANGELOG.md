# Changelog

All notable changes to **The German Digital Twin Ecosystem** dataset, bibliography, architecture taxonomy, scripts, and visual deliverables are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and dataset versions follow [Semantic Versioning](https://semver.org/). Inline citation numbers **`[N]`** link to [`citations/REFERENCES.md`](citations/REFERENCES.md).

---

## [2.0.0] — 2026-12-05

The final comment review accounted for all 54 entries on the original post. It added Coalition-X, HTW Berlin, objective partner, bill-X, MTP, DEXPI and Eclipse AASPortal. Sources for the additions start at [reference 182](citations/REFERENCES.md#ref-182), preserving the original citation numbers. The [feedback ledger](docs/feedback-resolution.md) records 22 items, including two with evidence still missing.


Complete scholarly and engineering overhaul superseding the December 2025 v1 infographic (`v1.0.0`), verified live on **`2026-12-05`**. Every one of the **38 entities** present in the v1 graphic is explicitly accounted for (`19 retained`, `15 updated`, `2 renamed`, `1 split_or_divested`, `1 contextualized`), joined by **`113` newly verified entities** (`151` total distinct entities), **`215` directed entity relations, including 135 between different layers**, **`52` standards & EU regulations**, **`25` curated IDTA submodel templates**, **`16` open-source toolkit repositories**, and **`194` unique verified citations** (**100% coverage**).

### Added

- **Repository, Schema & Automation Infrastructure**
  - Standalone JSON Schema Draft 2020-12 contracts in `schemas/` (`ecosystem`, `standards`, `submodels`, `toolkit`, `citations`, `feedback`), including canonical `maturity` enum (`production`, `pilot-lighthouse`, `funded-consortium`, `standard-published`, `in-development`, `completed`, `concept`) and dual-role `secondary_districts`.
  - Zero-dependency pure Python 3 standard-library pipeline in `scripts/`: `validate.py` (with optional `jsonschema` Draft 2020-12 acceleration, `--stdlib-only`, `--check-urls`, `--strict-unused-citations`, `--require-verified`, `--self-test`), `generate_citations.py` (deterministic BibTeX, CSL-JSON, numbered IEEE/APA `REFERENCES.md`), `export_csv.py` (6 RFC 4180 CSV tables), and `build_viz_data.py` (offline-safe `viz/data-bundle.js`).
  - Dual licensing (`MIT` for code/viz/schemas + `CC BY 4.0` for data/docs/visuals), `CITATION.cff` (CFF 1.2.0), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `Makefile`.
- **Layer 1 — New German Ministry, EU Regulatory Bedrock & Semantic Foundations**
  - Added **BMDS** (*Federal Ministry for Digital Transformation and Government Modernisation*), created May 6, 2025 [[76]](citations/REFERENCES.md#ref-76)[[88]](citations/REFERENCES.md#ref-88).
  - Added `eu-regulation` district: **ESPR** (`Reg. (EU) 2024/1781`) [[73]](citations/REFERENCES.md#ref-73), **ESPR Working Plan 2025–2030** [[74]](citations/REFERENCES.md#ref-74), **Commission Implementing Decision `(EU) 2026/1736`** [[72]](citations/REFERENCES.md#ref-72), **Batteries Regulation** (`Reg. (EU) 2023/1542`, passport mandatory `2027-02-18`) [[69]](citations/REFERENCES.md#ref-69), **EU Data Act** (`Reg. (EU) 2023/2854`, applicable `2025-09-12`) [[71]](citations/REFERENCES.md#ref-71), and **Cyber Resilience Act (CRA)** (`Reg. (EU) 2024/2847`) [[70]](citations/REFERENCES.md#ref-70).
  - Added **CEN/CLC/JTC 24** (`EN 18216:2026`, `EN 18219–18223:2026`, plus companion security modules `EN 18239` & `EN 18246`) [[72]](citations/REFERENCES.md#ref-72)[[157]](citations/REFERENCES.md#ref-157), **DIN** [[79]](citations/REFERENCES.md#ref-79), **DKE** [[80]](citations/REFERENCES.md#ref-80), and **SCI 4.0** (Roadmap v5) [[92]](citations/REFERENCES.md#ref-92)[[159]](citations/REFERENCES.md#ref-159).
  - Added `IEC 63278-4:2026` (published `2026-09-17`) [[150]](citations/REFERENCES.md#ref-150), `IEC 63278-2/-3/-5` WIP drafts [[149]](citations/REFERENCES.md#ref-149), `ISO 23247-1..4:2021` [[153]](citations/REFERENCES.md#ref-153)[[154]](citations/REFERENCES.md#ref-154) plus **`ISO 23247-5:2026`** (Digital thread) [[155]](citations/REFERENCES.md#ref-155) & **`-6:2026`** (Composition) [[156]](citations/REFERENCES.md#ref-156), **`IEC 61406-1:2022` / `-2:2024`** [[145]](citations/REFERENCES.md#ref-145)[[146]](citations/REFERENCES.md#ref-146), **`IEC 62890:2020`** [[148]](citations/REFERENCES.md#ref-148), and **`DIN DKE SPEC 99100:2025-02`** [[142]](citations/REFERENCES.md#ref-142).
  - Added `semantic-foundations` district addressing LinkedIn `C-02` (`FB-02`): **ECLASS e.V.** (`Release 17.0`, published `2026-11-30`) [[126]](citations/REFERENCES.md#ref-126)[[127]](citations/REFERENCES.md#ref-127) and **IEC CDD** (`IEC 61360` / `ISO 13584-42` IRDIs) [[128]](citations/REFERENCES.md#ref-128)[[144]](citations/REFERENCES.md#ref-144)[[152]](citations/REFERENCES.md#ref-152).
- **Layer 2 — Global Liaisons & OT Interoperability**
  - Added **Digital Twin Consortium (DTC)** [[99]](citations/REFERENCES.md#ref-99), **RRI (Japan)** [[101]](citations/REFERENCES.md#ref-101)[[102]](citations/REFERENCES.md#ref-102), **CESMII (USA)** [[98]](citations/REFERENCES.md#ref-98), and **umati** [[93]](citations/REFERENCES.md#ref-93).
  - Documented full **IDTA AAS v3.2 / Release 26-01** spec suite: `IDTA-01001 v3.2.0` [[129]](citations/REFERENCES.md#ref-129), `01002 v3.2.1` (`2026-12-02`) [[130]](citations/REFERENCES.md#ref-130), `01003-a v3.1.1` [[131]](citations/REFERENCES.md#ref-131), new **`01003-b` Measurement Units `v3.0.0`** [[132]](citations/REFERENCES.md#ref-132), `01004 v3.1.0` [[133]](citations/REFERENCES.md#ref-133), and `01005 v3.2.0` [[134]](citations/REFERENCES.md#ref-134).
- **Cross-Cutting Open-Source Spine (`C-03` / `FB-06`)**
  - Elevated **Eclipse Digital Twin Top-Level Project** [[172]](citations/REFERENCES.md#ref-172) from a small sidebar into a cross-cutting core entity.
  - Expanded open-source developer toolkit from 4 boxes to **16 verified repositories** across 6 workflow stages (`create`, `sdk`, `validate`, `host`, `view`, `exchange`), including `Eclipse AAS Core Works` [[162]](citations/REFERENCES.md#ref-162), `Eclipse AAS4J` (`eclipse-aas4j/aas4j`) [[161]](citations/REFERENCES.md#ref-161), `Eclipse BaSyx Python SDK` [[168]](citations/REFERENCES.md#ref-168), `Eclipse ESMF / SAMM` [[175]](citations/REFERENCES.md#ref-175)[[176]](citations/REFERENCES.md#ref-176), `FA³ST Service` [[177]](citations/REFERENCES.md#ref-177), `Eclipse AASX Server` [[164]](citations/REFERENCES.md#ref-164), `Eclipse BaSyx AAS Web UI` [[171]](citations/REFERENCES.md#ref-171), `IDTA Submodel Templates Repo` [[141]](citations/REFERENCES.md#ref-141), `Eclipse Tractus-X DTR` [[180]](citations/REFERENCES.md#ref-180), and archived `Factory-X EDC` [[178]](citations/REFERENCES.md#ref-178).
- **Layer 3 — Sovereign Dataspace Building Blocks & 24 Additional Initiatives**
  - Added **MXGB** [[106]](citations/REFERENCES.md#ref-106), **IMX Council** [[90]](citations/REFERENCES.md#ref-90), **IDSA** [[19]](citations/REFERENCES.md#ref-19), **Eclipse DSP** (`2025-1-err2` / `ISO/IEC DIS 26450`) [[16]](citations/REFERENCES.md#ref-16), **Eclipse DCP** (`v1.0` / `ISO/IEC DIS 26451`) [[15]](citations/REFERENCES.md#ref-15), **Gaia-X AISBL** (`Danube / 3.0`, Nov 2025) [[18]](citations/REFERENCES.md#ref-18), **DSSC** (`Blueprint v3.0`) [[17]](citations/REFERENCES.md#ref-17), **Eclipse Tractus-X** [[180]](citations/REFERENCES.md#ref-180)[[181]](citations/REFERENCES.md#ref-181), **Simpl** [[21]](citations/REFERENCES.md#ref-21), **8ra / IPCEI-CIS** [[14]](citations/REFERENCES.md#ref-14), and **MX-Port** [[33]](citations/REFERENCES.md#ref-33)[[178]](citations/REFERENCES.md#ref-178).
  - Added core BMWE Manufacturing-X projects: **Semiconductor-X** [[44]](citations/REFERENCES.md#ref-44), **Chem-X** [[26]](citations/REFERENCES.md#ref-26), **HealthTrack-X** [[37]](citations/REFERENCES.md#ref-37), **Robot-X** (`13MX003F`) [[120]](citations/REFERENCES.md#ref-120), **SCALE-MX** [[43]](citations/REFERENCES.md#ref-43).
  - Added externally funded MXGB projects: **Construct-X** [[28]](citations/REFERENCES.md#ref-28), **RoX** (`~€52M`, distinct from `Robot-X`) [[42]](citations/REFERENCES.md#ref-42), **Process-X** [[40]](citations/REFERENCES.md#ref-40), **Railway-X** [[41]](citations/REFERENCES.md#ref-41), **Wind-X** [[47]](citations/REFERENCES.md#ref-47).
  - Added sibling dataspaces, completed lighthouses & productive pools: **Mobility Data Space (MDS)** [[39]](citations/REFERENCES.md#ref-39), **Eona-X** [[31]](citations/REFERENCES.md#ref-31), **The Battery Pass Consortium** [[24]](citations/REFERENCES.md#ref-24), **sphin-X e.V.** [[45]](citations/REFERENCES.md#ref-45), **DataSpace4Health / Dataspace4Luxembourg** [[29]](citations/REFERENCES.md#ref-29), **EuProGigant** [[32]](citations/REFERENCES.md#ref-32), **Agri-Gaia** [[23]](citations/REFERENCES.md#ref-23), **Health-X dataLOFT** [[18]](citations/REFERENCES.md#ref-18), **Marispace-X** [[38]](citations/REFERENCES.md#ref-38), **Furniture-X** [[35]](citations/REFERENCES.md#ref-35), **HCDP** [[36]](citations/REFERENCES.md#ref-36), and **FAIRagro** [[34]](citations/REFERENCES.md#ref-34).
- **Layer 4 — Expanded Research, Testbeds, OT Adopters, IT Enablers & Integrators**
  - Added 12 research institutes (`Fraunhofer IPA/IPT/ISST/IPK/IFF/IEE`, `DFKI`, `acatech`, `HSU Hamburg`, `KIT`, `OVGU Magdeburg`, `ifak`, `DLR` — with `ARENA2036` categorized in `testbeds-networks` + secondary `academia-research`).
  - Added dedicated `testbeds-networks` district with **SmartFactory-KL** [[103]](citations/REFERENCES.md#ref-103), **LNI 4.0** [[100]](citations/REFERENCES.md#ref-100), **Transfer-X** (`C-06` / `FB-09`) [[46]](citations/REFERENCES.md#ref-46), and **ARENA2036** [[108]](citations/REFERENCES.md#ref-108).
  - Added 22 verified OT adopters (`Bosch Rexroth`, `WAGO`, `Weidmüller`, `Beckhoff`, `Endress+Hauser`, `ABB`, `Schneider Electric`, `Pilz`, `Pepperl+Fuchs`, `Rittal`, `Schaeffler`, `KUKA`, `Murrelektronik`, `BASF`, `BMW Group`, `Mercedes-Benz`, `Volkswagen`, `ZF`, `Continental`, `Airbus`, `Infineon`, `DMG MORI`).
  - Added 16 verified IT enablers (`Cumulocity`, `Neoception`, `sovity`, `T-Systems`, `Cofinity-X`, `CONTACT Software`, `EPLAN`, `M&M Software`, `Meta-Level`, `Cybus`, `Bosch Digital`, `doubleSlash`, `IBM`, `AWS`, `SupplyOn`, and Singapore's **`IndustryApps`** per `C-04` / `FB-07` [[54]](citations/REFERENCES.md#ref-54)).
  - Added dedicated `consultants-integrators` district (`C-05` / `FB-08`) with 6 roster-verified consultancies: **Accenture** [[48]](citations/REFERENCES.md#ref-48), **Capgemini** [[22]](citations/REFERENCES.md#ref-22)[[25]](citations/REFERENCES.md#ref-25), **MHP** [[55]](citations/REFERENCES.md#ref-55), **msg** [[58]](citations/REFERENCES.md#ref-58), **BearingPoint** [[49]](citations/REFERENCES.md#ref-49), and **Deloitte** [[53]](citations/REFERENCES.md#ref-53).
- **Submodel Templates (22 new entries beyond v1's 3 examples)**
  - Expanded from 3 unversioned examples to **25 curated published `IDTA 02xxx` templates** including `02002`, `02004`, `02005`, `02007`, `02008`, `02010`, `02011`, `02013`, `02014`, `02017` (AID), `02020`, `02026`, `02027` (AIMC), `02032` (Steel Inspection Docs), **`02035` (7-part Digital Battery Passport)** [[137]](citations/REFERENCES.md#ref-137), `02036`, `02048`, **`02058–02060` (AI Dataset / Deployment / Model Nameplate)**, `02076` (Energy Flexibility), and **`02099-1` (DPP Part 1)** [[141]](citations/REFERENCES.md#ref-141).
- **Deliverables & Docs**
  - Interactive Explorer (`viz/index.html`), 4K poster (`PNG`/`SVG`/`PDF`), v1→v2 delta card, `docs/architecture.md`, `docs/feedback-resolution.md`, `docs/methodology.md`, and `docs/linkedin-post.md`.

### Changed

- **Renamed Ministries (`2025-05-06`, `BGBl. 2025 I Nr. 131`):** `BMWK` → **`BMWE`** [[78]](citations/REFERENCES.md#ref-78)[[88]](citations/REFERENCES.md#ref-88); `BMBF` → **`BMFTR`** [[77]](citations/REFERENCES.md#ref-77)[[88]](citations/REFERENCES.md#ref-88).
- **Divested / Split (`split_or_divested`):** **`Software AG`** (`Darmstadt`) moved out of active poster IIoT slot following Silver Lake's 2023–2024 buyout & carve-up (TrendMiner → Proemion Apr 2024; webMethods/StreamSets → IBM `€2.13B` Jul 2024; Alfabet → Bizzdesign late 2024/Jan 2025; **`Cumulocity`** Düsseldorf spun off via Jan 2025 MBO) [[52]](citations/REFERENCES.md#ref-52)[[62]](citations/REFERENCES.md#ref-62)[[63]](citations/REFERENCES.md#ref-63).
- **Dual-Role Tagging:** Reclassified **`Siemens`** (primary `ot-adopters`, secondary `it-enablers`) and **`Bosch`** (primary `ot-adopters`, secondary `it-enablers`) to eliminate misleading single-bucket placement (`C-03`, `C-04`).
- **Contextualized:** Clarified **`Twinsity`** (HQ: **Breuna**) as an adjacent 3D drone reality-capture platform, *not* an IDTA/AAS standard member [[67]](citations/REFERENCES.md#ref-67).
- **Updated Entity Metrics & Statuses:**
  - **`IDTA`**: `142` member organizations + `17` partners on live directory (`2026-12-05`); re-elected 13-member Executive Board (`2026-06-12`); clarified Plattform I4.0 incubated AAS before spinning out IDTA [[82]](citations/REFERENCES.md#ref-82)[[86]](citations/REFERENCES.md#ref-86)[[91]](citations/REFERENCES.md#ref-91).
  - **`ZVEI`**: updated sub-label from `Electronics` to *Electro & Digital Industry* (2021 rebrand) [[95]](citations/REFERENCES.md#ref-95).
  - **`Catena-X`**: updated to `maturity: "production"` reflecting verified scaling from **`182` active companies (Dec 2025) to `1,069` (Sep 2026)** [[25]](citations/REFERENCES.md#ref-25).
  - **`Factory-X`**, **`Aerospace-X`**, **`energy data-X`**: updated with completion of initial funded phases (`Jun–Sep 2026`) and verified volumes (`~€153M`, `~€56M`, `~€9.5M`) [[22]](citations/REFERENCES.md#ref-22)[[30]](citations/REFERENCES.md#ref-30)[[33]](citations/REFERENCES.md#ref-33).
  - **`Microsoft`**: updated sub-label from `Azure Ind. IoT` to `Azure IoT Operations` [[56]](citations/REFERENCES.md#ref-56).
  - **`AASX Package Explorer`**: renamed to **`Eclipse AASX Package Explorer (AASPE)`** (`eclipse-aaspe/package-explorer`) [[163]](citations/REFERENCES.md#ref-163).
  - **`IDTA Validation Service`**: mapped to canonical repo **`IDTA AAS Test Engines`** (`admin-shell-io/aas-test-engines`, PyPI `1.0.3`; noting online portal returned HTTP 502 on `2026-12-05`) [[160]](citations/REFERENCES.md#ref-160).
- **Toolkit Workflow Ordering:** Moved **`Validate`** ahead of/alongside **`Host`** (`Create → SDK → Validate → Host → View → Exchange`) instead of v1's post-hoc `Create → Host → View → Validate`.
- **Lifecycle Model:** Replaced simple two-state `Type ↔ Instance` loop with an illustrative five-phase workflow combining IEC 62890 type/instance concepts and AAS v3.2 asset kinds (`Role → Type → Batch → Instance → End-of-Life/Circularity`) [[129]](citations/REFERENCES.md#ref-129)[[148]](citations/REFERENCES.md#ref-148).
- **Submodel Versions:** Updated `IDTA 02006` (Digital Nameplate) to **`v3.0`** (`v3.0.1` PDF `2025-10-14`) [[135]](citations/REFERENCES.md#ref-135), `IDTA 02023` (Carbon Footprint) to **`v1.0`** (`2025-03-25`) [[136]](citations/REFERENCES.md#ref-136), and `IDTA 02003` (Technical Data) to **`v2.0`** (`2025-03-26`) [[141]](citations/REFERENCES.md#ref-141).

### Fixed (Technical, Copy & v1 Visual Defects)

- **OPC UA mischaracterization:** Replaced v1's inaccurate `OPC Foundation (Transport Layer)` label with full modeling, security, and communication architecture (`IEC 62541`, `OPC 30270` I4AAS, `OPC UA FX`) [[87]](citations/REFERENCES.md#ref-87)[[147]](citations/REFERENCES.md#ref-147)[[158]](citations/REFERENCES.md#ref-158).
- **Deprecated AAS terms:** Replaced legacy `Header` / `Body` wording with actual AAS v3.2 metamodel classes (`Environment`, `AssetAdministrationShell`, `assetInformation`, `Submodel`, `semanticId`, `SubmodelElement`, `ConceptDescription`) [[129]](citations/REFERENCES.md#ref-129).
- **`IDTA 02027` vs `02024` numbering:** Confirmed *Asset Interfaces Mapping Configuration (AIMC)* is **`IDTA 02027` (v2.0)**, preventing draft misattribution to `IDTA 02024` [[141]](citations/REFERENCES.md#ref-141).
- **Withdrawn RAMI 4.0 IEC PAS:** Flagged `IEC PAS 63088:2017` as **withdrawn `2024-09-27`** (retaining valid `DIN SPEC 91345:2016-04`) [[143]](citations/REFERENCES.md#ref-143)[[151]](citations/REFERENCES.md#ref-151).
- **Corporate HQ verification:** Verified `Tomorrow Things` headquarters as **Bonn** (`Bundeskanzlerplatz 2`, correcting informal Cologne references) [[65]](citations/REFERENCES.md#ref-65) and `Twinsity` as **Breuna** [[67]](citations/REFERENCES.md#ref-67).
- **Typos & brand casing from v1 image:**
  - `Siemens (End-to-End. IoT)` stray period removed.
  - `Harting` → **`HARTING`**; `Trumpf` → **`TRUMPF`**; `Energy Data-X` → **`energy data-X`**.
  - `IDTA 02006` distorted trailing `6` glyph (which resembled `0200b` in v1) fixed via crisp vector typography.
  - Missing submodel IDs added (`IDTA 02023` for Carbon Footprint, `IDTA 02003` for Technical Data).
  - Bare `ISO` sub-label replaced with explicit `ISO 23247-1..6`.
  - Standardized `Industrie 4.0` naming and Red Thread caption punctuation consistency.
- **Structural graphic defects fixed in v2 visuals:**
  - Added missing district header for `Adopters (Hardware / OT)`.
  - Re-routed Panel B (`AAS Structure`) connector to **Layer 2 (IDTA / AAS Core)** instead of Layer 3 (`Manufacturing-X`).
  - Re-aimed Red Thread `Step 4` callout to Layer 4 broadly instead of pointing exclusively at Academia while naming Festo & SAP.
  - Removed unexplained `3` / `4` numeric badges on Layer 4 horizontal connectors, duplicated rim labels, distorted OPC emblem, garbled AI building pseudo-text, and fake non-scannable QR noise textures.
  - Connected Toolkit panel into the architecture via the cross-cutting OSS spine; labeled the central AAS hub explicitly.

### Removed / Excluded (Verified Non-Existent Terms)

- Audited and explicitly **excluded** as standalone Manufacturing-X dataspaces: `Textile-X`, `Ship-X` (maritime work was Gaia-X lighthouse **Marispace-X**), `MedTech-X` (canonical entities are **HealthTrack-X**, **sphin-X e.V.**, and **HCDP**), and `Green-X`. Confirmed **`MX-Port`** is a Factory-X technical spec, not a separate funded consortium.

---

## [1.0.0] — 2025-12-16

- Initial viral single-image infographic *The German Digital Twin Ecosystem* (`1024 × 558` px JPEG, published on LinkedIn [[104]](citations/REFERENCES.md#ref-104); archived at [`assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg`](assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg)).
- Depicted 4 isometric layers (`38` entity/platform nodes), 3 side callout panels (`A`: 4-tool Developer's Toolkit, `B`: simplified Header/Body AAS with 3 submodel examples, `C`: 2-state Type/Instance cycle), Red Thread steps `1–4`, and central Digital Thread spine.
- Generated **393 reactions and 54 comments** on LinkedIn, motivating the structured, citation-backed v2.0 repository.
