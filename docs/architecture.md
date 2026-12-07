# Technical Architecture Guide — The German Digital Twin Ecosystem (v2.0, Dec 2026)

> Authoritative reference accompanying [`data/ecosystem.json`](../data/ecosystem.json) (`168` entities, `234` directed relations, of which 147 cross layers and 87 stay within a layer), [`data/standards.json`](../data/standards.json) (`59` standards & EU regulations), [`data/submodels.json`](../data/submodels.json) (`25` curated published templates), and [`data/toolkit.json`](../data/toolkit.json) (`17` open-source repos). All factual claims were verified on **`2026-12-05`**. Inline indices **`[N]`** link directly to [`citations/REFERENCES.md`](../citations/REFERENCES.md).

---

## 1. Design Thesis: Federated Interoperability vs. Centralized Cloud Lock-In

Unlike centralized platform architectures that consolidate industrial data into a single hyperscaler or proprietary cloud, Germany's Industrie 4.0 / digital twin stack separates **normative standards** from **runtime instances**, and **neutral governance** from **commercial execution** [[90]](../citations/REFERENCES.md#ref-90)[[104]](../citations/REFERENCES.md#ref-104). Its architecture comprises **four horizontal strata** joined vertically by two cross-cutting spines:

1. **The Digital Thread** — continuous asset lifecycle linkage across engineering, production lots, operations, and circularity (`IEC 62890:2020` [[148]](../citations/REFERENCES.md#ref-148) + `AssetKind` in AAS v3.2 [[129]](../citations/REFERENCES.md#ref-129)).
2. **The Open-Source Spine (`Eclipse Digital Twin`)** — community-maintained, permissively licensed reference implementations turning specifications into executable infrastructure across Layers 2, 3, and 4 [[172]](../citations/REFERENCES.md#ref-172).

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  LAYER 4 · ECOSYSTEM APPLICATIONS & ADOPTION (90 entities)                   │
│  Research Engine (19) · Testbeds & Transfer (4) · OT Adopters (36)           │
│  IT Enablers (25) · Consultants & System Integrators (6)                     │
├──────────────────────────────▲──────────────────────────▲────────────────────┤
│  LAYER 3 · SOVEREIGN DATASPACE INFRASTRUCTURE (40)      │  CROSS-CUTTING     │
│  Building Blocks (13): IDSA, DSP, DCP, Gaia-X, EDC,     │  OPEN-SOURCE SPINE │
│    Tractus-X, DSSC, Simpl, 8ra, MX-Port, MXGB, IMX      │  Eclipse Digital   │
│  Manufacturing-X / MXGB (14) · Sibling / Pools (13)     │  Twin + IDTA OSS   │
├──────────────────────────────▲──────────────────────────┤  (17 verified      │
│  LAYER 2 · CORE AAS GOVERNANCE & BRIDGE (15 entities)   │   repos across     │
│  IDTA Core Hub (1) · Associations & Liaisons (10)       │   6 stages)        │
│  OPC Foundation, umati, PI & FieldComm Group (4)        │                    │
├──────────────────────────────▲──────────────────────────▼────────────────────┤
│  LAYER 1 · POLICY, EU REGULATION & STANDARDS BEDROCK (22 entities)           │
│  Policy & Strategy (5) · EU Regulation & DPP (9)                             │
│  International & National Standards (6) · Semantic Dictionaries (2)          │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Layer 1 — Policy, EU Regulation, Standards & Semantics Bedrock

### 2.1 German Federal Ministries (Post-May 2025 Restructuring)

Pursuant to the Federal Chancellor's Organizational Decree of **May 6, 2025** (*Organisationserlass*, `BGBl. 2025 I Nr. 131` / `BAnz AT 12.05.2025 B2`) [[88]](../citations/REFERENCES.md#ref-88)[[89]](../citations/REFERENCES.md#ref-89):

| Abbr. | Former (v1) | Official German / English Name | Effective | Role in Ecosystem | Ref |
| :--- | :--- | :--- | :---: | :--- | :---: |
| **BMWE** | `BMWK` | *Bundesministerium für Wirtschaft und Energie* / Federal Ministry for Economic Affairs and Energy | `2025-05-06` | Co-leads Plattform Industrie 4.0; funds the `~€140–150M` core Manufacturing-X federal programme; hosts Manufacturing-X Council Germany. | [[78]](../citations/REFERENCES.md#ref-78), [[105]](../citations/REFERENCES.md#ref-105) |
| **BMFTR** | `BMBF` | *Bundesministerium für Forschung, Technologie und Raumfahrt* / Federal Ministry of Research, Technology and Space | `2025-05-06` | Co-leads Plattform Industrie 4.0 research pillars; absorbed space & key technology portfolios (education moved separately). | [[77]](../citations/REFERENCES.md#ref-77), [[88]](../citations/REFERENCES.md#ref-88) |
| **BMDS** | *(New)* | *Bundesministerium für Digitales und Staatsmodernisierung* / Federal Ministry for Digital Transformation and Government Modernisation | `2025-05-06` | Newly created cross-cutting ministry covering digital sovereignty, federal IT steering, data ecosystems, EU Data Act, AI governance & EU Identity Wallets. | [[76]](../citations/REFERENCES.md#ref-76), [[88]](../citations/REFERENCES.md#ref-88) |

**Plattform Industrie 4.0** (initial launch 2013, expanded 2015) unites BMWE, BMFTR, BMDS, Bitkom, VDMA, ZVEI, trade unions, and academia under the *2030 Vision* (*Sovereignty, Interoperability, Sustainability*). It incubated the AAS prior to founding IDTA in September 2020 and kicked off Manufacturing-X in December 2022 [[90]](../citations/REFERENCES.md#ref-90)[[91]](../citations/REFERENCES.md#ref-91).

**RAMI 4.0** (*Reference Architecture Model Industrie 4.0*) integrates three axes — *Hierarchy Levels* (`IEC 62264` / `IEC 61512` extended with *Product* and *Connected World*), *Life Cycle & Value Stream* (`IEC 62890`: *Type* vs. *Instance*), and six *Architecture Layers* (*Asset, Integration, Communication, Information, Functional, Business*). Its national specification **`DIN SPEC 91345:2016-04`** remains valid [[143]](../citations/REFERENCES.md#ref-143), whereas the international adaptation **`IEC PAS 63088:2017` was withdrawn on `2024-09-27`** (no standalone `IEC 63088` replacement exists; operative AAS standardization lives in `IEC 63278`) [[151]](../citations/REFERENCES.md#ref-151).

### 2.2 European Regulatory Drivers (Missing in v1)

By late 2026, binding EU legislation has shifted AAS and sovereign dataspaces from voluntary innovation pilots to regulatory compliance infrastructure:

| Act / Decision | Number (`CELEX`) | Key Dates & Deadlines | Direct Link to Digital Twins & AAS | Ref |
| :--- | :--- | :--- | :--- | :---: |
| **ESPR** (Ecodesign for Sustainable Products Regulation) | `Reg. (EU) 2024/1781` (`32024R1781`) | Adopted `2024-06-13`; in force `2024-07-18`; replaces Dir. `2009/125/EC` | Establishes the EU-wide **Digital Product Passport (DPP)** mandate linked via physical data carriers for physical goods. | [[73]](../citations/REFERENCES.md#ref-73) |
| **ESPR Working Plan 2025–2030** | EC Working Plan | Adopted `2025-04-16`; indicative acts: Iron & Steel (`2026`), Aluminium/Textiles/Tyres (`2027`), Furniture (`2028`) | Prioritizes product groups driving `IDTA 02032` (steel docs), `Furniture-X`, and `IDTA 02099-1` (DPP Part 1). | [[74]](../citations/REFERENCES.md#ref-74) |
| **EU DPP Harmonised Standards Citation** | `Decision (EU) 2026/1736` (`32026D1736`) | Adopted `2026-07-14`; OJ L `2026-07-15` | Cites the first 6 **CEN/CLC/JTC 24** horizontal DPP standards (`EN 18216:2026`, `EN 18219–18223:2026`), conferring presumption of conformity with ESPR Arts. 10–11. | [[72]](../citations/REFERENCES.md#ref-72) |
| **EU Batteries Regulation** | `Reg. (EU) 2023/1542` (`32023R1542`) | General app. `2024-02-18`; **Battery Passport mandatory `2027-02-18`** | Mandates QR-linked Battery Passports for EV, LMT & industrial batteries `> 2 kWh`; realized by `DIN DKE SPEC 99100` & `IDTA 02035-1..7`. | [[69]](../citations/REFERENCES.md#ref-69), [[142]](../citations/REFERENCES.md#ref-142) |
| **EU Data Act** | `Reg. (EU) 2023/2854` (`32023R2854`) | Applicable **`2025-09-12`**; Art. 3(1) design-for-access **`2026-09-12`** | Guarantees fair B2B/B2C access to connected-product data & cloud switching — motivating `Eclipse DSP`/`EDC` dataspaces & `IDTA-01002` APIs. | [[71]](../citations/REFERENCES.md#ref-71) |
| **Cyber Resilience Act (CRA)** | `Reg. (EU) 2024/2847` (`32024R2847`) | Ch. IV `2026-06-11`; Art. 14 reporting **`2026-09-11`**; full **`2027-12-11`** | Horizontal cybersecurity-by-design, SBOM & vulnerability duties for products with digital elements; aligns with `IDTA-01004` & `IDTA 02007`. | [[70]](../citations/REFERENCES.md#ref-70) |

**CEN/CLC/JTC 24 Horizontal DPP Series (Mandate `M/604`)** [[72]](../citations/REFERENCES.md#ref-72)[[157]](../citations/REFERENCES.md#ref-157):
- Cited in `Decision (EU) 2026/1736`: `EN 18216:2026` (exchange protocols), `EN 18219:2026` (unique identifiers — model/batch/item), `EN 18220:2026` (data carriers — QR/RFID/NFC), `EN 18221:2026` (storage, archiving & persistence), `EN 18222:2026` (lifecycle & search APIs), and `EN 18223:2026` (system interoperability — aligned with AAS v3.2 & ECLASS 17.0). *(Numbers 18217/18218 are unassigned.)*
- Companion security modules (not in initial 6-pack): `EN 18239` (access rights & confidentiality) and `EN 18246` (authentication, reliability & integrity).

### 2.3 International Standards: `IEC 63278` vs. `ISO 23247`

A frequent source of confusion in industry graphics is treating IEC and ISO digital twin standards as competitors. They operate at **complementary architectural levels**:

| Dimension | `IEC 63278` Series (Asset Administration Shell) | `ISO 23247` Series (Manufacturing DT Framework) |
| :--- | :--- | :--- |
| **Committee** | `IEC TC 65 / WG 24` [[149]](../citations/REFERENCES.md#ref-149) | `ISO/TC 184 / SC 4` [[154]](../citations/REFERENCES.md#ref-154) |
| **Published Parts (Dec 2026)** | **Part 1:2023** (Structure, `2023-12-14`) [[149]](../citations/REFERENCES.md#ref-149); **Part 4:2026** (Applications, `2026-09-17`) [[150]](../citations/REFERENCES.md#ref-150). Parts 2 (metamodel), 3 (security) & 5 (interfaces) under prep. | **Parts 1–4:2021** (Overview, Architecture, Digital Representation, Exchange) [[153]](../citations/REFERENCES.md#ref-153)[[154]](../citations/REFERENCES.md#ref-154); **Part 5:2026** (Digital thread, `2026-06-24`) [[155]](../citations/REFERENCES.md#ref-155); **Part 6:2026** (Composition, `2026-07-14`) [[156]](../citations/REFERENCES.md#ref-156). |
| **Architectural Level** | The published IEC parts describe AAS structure and applications. IDTA publishes the implementation specifications for serialization, APIs, security and the AASX package [[129]](../citations/REFERENCES.md#ref-129)[[130]](../citations/REFERENCES.md#ref-130)[[133]](../citations/REFERENCES.md#ref-133)[[134]](../citations/REFERENCES.md#ref-134). | **Macro / reference framework** — generic functional entities (*Device Comm*, *Digital Twin*, *User Entities*) for *Observable Manufacturing Elements* (OMEs). |
| **Primary Scope** | Cross-company whole lifecycle (design → production → operations → circularity / DPP). | Manufacturing / shop-floor operations, extended in 2026 to digital thread & composition. |
| **Interplay** | Provides the concrete, interoperable **container & semantic payload** realizing OME digital representations inside an ISO 23247 blueprint. | Provides the **system-level architectural blueprint** without prescribing a single file syntax or REST schema. |

Supporting international and national specifications:
- **`IEC 61406-1:2022`** (`2022-09-15`, evolved from `DIN SPEC 91406`) [[145]](../citations/REFERENCES.md#ref-145) and **`IEC 61406-2:2024`** (`2024-05-08` — types/models, lots/batches, items & characteristics) [[146]](../citations/REFERENCES.md#ref-146): globally unique URI/QR Identification Links powering Digital Nameplates (`IDTA 02006`).
- **`IEC 62890:2020`** (`2020-07-22`) [[148]](../citations/REFERENCES.md#ref-148): lifecycle & value-stream management standard behind Type/Instance modeling.
- **`DIN DKE SPEC 99100:2025-02`** [[142]](../citations/REFERENCES.md#ref-142): mandatory and voluntary EU Battery Passport data attributes.
- **DIN** [[79]](../citations/REFERENCES.md#ref-79), **DKE** [[80]](../citations/REFERENCES.md#ref-80), and **SCI 4.0** (*Standardization Council Industrie 4.0*, founded Apr 2016; *German Standardization Roadmap Industrie 4.0 v5*, Apr 2023) [[92]](../citations/REFERENCES.md#ref-92)[[159]](../citations/REFERENCES.md#ref-159).

### 2.4 Semantic Foundations (`ECLASS`, `IEC CDD` & IRDI)

A submodel or submodel element can identify its meaning with an optional `semanticId` reference. A local `ConceptDescription` is identified by its own `id`. External concepts can be identified by an **IRDI** (*International Registration Data Identifier*). [[129]](../citations/REFERENCES.md#ref-129) Relevant dictionary standards include **`ISO 13584-42:2010`** (PLIB) [[152]](../citations/REFERENCES.md#ref-152) and **`IEC 61360-1/-2`** [[144]](../citations/REFERENCES.md#ref-144):

- **ECLASS e.V. (`Release 17.0`, published `2026-11-30`)** [[126]](../citations/REFERENCES.md#ref-126)[[127]](../citations/REFERENCES.md#ref-127): primary cross-industry classification & master-data dictionary recommended for AAS submodels. Release 17.0 introduces a dedicated **DPP aspect** aligned with ESPR & `EN 18223:2026`, expands **BatteryPass** properties (`DIN DKE SPEC 99100`), updates segments 44 & 49, and adds segment 52 (*Waste, processing residue*).
- **IEC CDD (*Common Data Dictionary*, IEC SC 3D)** [[128]](../citations/REFERENCES.md#ref-128): continuous online ISO/IEC registry of standardized electrotechnical and industrial classes, properties, and measurement units; mapped natively via `IDTA-01003-a` [[131]](../citations/REFERENCES.md#ref-131).

---

## 3. Layer 2 — Core AAS Governance, Associations & OPC UA Bridge

### 3.1 Industrial Digital Twin Association e.V. (IDTA)

- **Legal identity:** Registered non-profit association (`Amtsgericht Frankfurt am Main, VR 16747`, Lyoner Straße 18, 60528 Frankfurt am Main) [[85]](../citations/REFERENCES.md#ref-85).
- **Founded:** **September 23, 2020** (spun out from Plattform Industrie 4.0) by **23 founding organizations** = **3 founding associations** (**VDMA**, **ZVEI**, and **Bitkom** — verified verbatim via ZVEI's founding announcement) + **20 founding industrial companies** (*ABB, Asentics, Bosch, Bosch Rexroth, Danfoss, Endress+Hauser, Festo, HOMAG, KUKA, Lenze, Pepperl+Fuchs, Phoenix Contact, SAP, Schneider Electric, Schunk, Siemens, TRUMPF, Turck, Volkswagen, WITTENSTEIN*) [[91]](../citations/REFERENCES.md#ref-91)[[96]](../citations/REFERENCES.md#ref-96).
- **Scale (`2026-12-05`):** **`142` listed member organizations + `17` partner organizations** on the live IDTA directory (up from the earlier 2024 ACHEMA milestone of 115 members across 17 nations) [[81]](../citations/REFERENCES.md#ref-81)[[86]](../citations/REFERENCES.md#ref-86).
- **Executive Board:** 13-member board re-elected `2026-06-12` (Chair: Dr. Matthias Bölke, *Schneider Electric*; Vice Chair: Dr. Horst Heinol-Heikkinen, *Asentics*; Treasurer: Karsten Schneider, *Siemens*) [[82]](../citations/REFERENCES.md#ref-82).
- **International Hubs:** GIMELEC (France), Innovalia Association (Spain), Plattform Industrie 4.0 Österreich (Austria), and Clemson University (USA) [[84]](../citations/REFERENCES.md#ref-84).
- **Global Liaisons:** Formal liaison with **Digital Twin Consortium (DTC)** (Dec 2021) [[99]](../citations/REFERENCES.md#ref-99), bilateral Plattform I4.0 partnership with Japan's **RRI** (since 2016; 10-year milestone 2025) [[101]](../citations/REFERENCES.md#ref-101)[[102]](../citations/REFERENCES.md#ref-102), and US **CESMII** aligning Smart Manufacturing Profiles (SMP) with AAS [[98]](../citations/REFERENCES.md#ref-98).

### 3.2 Founding German Associations & the OPC UA Bridge

- **ZVEI e. V.** (*Electro and Digital Industry Association*, rebranded 2021): drives **PCF@Control Cabinet** (*DPP4.0* + `IDTA 02023` + `IEC 61406`) [[95]](../citations/REFERENCES.md#ref-95)[[97]](../citations/REFERENCES.md#ref-97).
- **VDMA e.V.** (*Mechanical Engineering Industry Association*, est. 1892): leads OPC UA Companion Specifications and **umati** (*universal machine tool interface*) [[93]](../citations/REFERENCES.md#ref-93)[[94]](../citations/REFERENCES.md#ref-94).
- **Bitkom e.V.** (*Germany's Digital Association*): represents IT, cloud, software & AI enablers; co-founder of IDTA, SCI 4.0 & Plattform I4.0 [[75]](../citations/REFERENCES.md#ref-75)[[96]](../citations/REFERENCES.md#ref-96).
- **OPC Foundation** (**Correction to v1**): OPC UA (**`IEC 62541`**, e.g. `IEC TR 62541-1:2020`) is **not merely a "Transport Layer"** [[147]](../citations/REFERENCES.md#ref-147). It is a complete industrial interoperability architecture providing semantic information modeling, security, and client/server + PubSub communication. It bridges shop-floor equipment into AAS via **`OPC 30270` (I4AAS v1.00, `2021-06-04`)** [[158]](../citations/REFERENCES.md#ref-158) and extends to deterministic field-level controller communication via **OPC UA FX** [[87]](../citations/REFERENCES.md#ref-87).

---

## 4. AAS Core Specifications (`v3.2` / Release `26-01`) & Normative Anatomy

Core IDTA specifications progressed from `v3.0` (Apr 2023) → `v3.1` (May 2025, open Antora HTML portal [[139]](../citations/REFERENCES.md#ref-139) + `AssetKind.Role`) → **`v3.2` / Release `26-01` (`2026-07-21`)**, introducing `AssetKind.Batch` and new Part 3b (*Measurement Units*):

| Spec ID | Part & Title | Latest Verified Tag | Release Date | Ref |
| :--- | :--- | :---: | :---: | :---: |
| **`IDTA-01001`** | Part 1: Metamodel | `v3.2.0` (`IDTA-01001-3-2-0`) | `2026-07-21` | [[129]](../citations/REFERENCES.md#ref-129) |
| **`IDTA-01002`** | Part 2: Application Programming Interfaces (APIs) | `v3.2.1` (`IDTA-01002-3-2-1`) | `2026-12-02` | [[130]](../citations/REFERENCES.md#ref-130) |
| **`IDTA-01003-a`** | Part 3a: Data Specification – IEC 61360 | `v3.1.1` (`IDTA-01003-a-3-1-1`) | `2025-08-01` | [[131]](../citations/REFERENCES.md#ref-131) |
| **`IDTA-01003-b`** | Part 3b: Data Specification – Measurement Units *(new!)* | `v3.0.0` (`IDTA-01003-b-3-0-0`) | `2026-07-21` | [[132]](../citations/REFERENCES.md#ref-132) |
| **`IDTA-01004`** | Part 4: Security | `v3.1.0` (`IDTA-01004-3-1-0`) | `2026-07-21` | [[133]](../citations/REFERENCES.md#ref-133) |
| **`IDTA-01005`** | Part 5: Package File Format (AASX) | `v3.2.0` (`IDTA-01005-3-2-0`) | `2026-07-21` | [[134]](../citations/REFERENCES.md#ref-134) |

### 4.1 Normative Metamodel vs. v1's Legacy `Header` / `Body` Metaphor

Metamodel `v3.x` (`IDTA-01001`) contains **no** `Header` or `Body` classes [[129]](../citations/REFERENCES.md#ref-129). Exchange payloads are rooted in an **`Environment`** containing three independent top-level lists:

- **`assetAdministrationShells: AssetAdministrationShell[]`** — carries globally unique `id`, `idShort`, `administration`, optional `derivedFrom`, `assetInformation` (`assetKind`, `globalAssetId`, `specificAssetIds`, `assetType`, `defaultThumbnail`), and `submodels` (**References**, allowing submodels to reside on distributed servers in a federated dataspace!).
- **`submodels: Submodel[]`** — independent typed data blocks holding `id`, `idShort`, `kind` (`Template` | `Instance`), `semanticId` (external ECLASS/IEC CDD IRDI or IDTA IRI), and `submodelElements: SubmodelElement[]` (*DataElements*: `Property`, `MultiLanguageProperty`, `Range`, `Blob`, `File`, `ReferenceElement`; *Containers*: `SubmodelElementCollection`, `SubmodelElementList`; *Relationships*: `RelationshipElement`, `AnnotatedRelationshipElement`; *Structure*: `Entity`; *Behavior*: `Operation`, `Capability`, `BasicEventElement`).
- **`conceptDescriptions: ConceptDescription[]`** — embeds dictionary definitions (e.g. `DataSpecificationIec61360` per `IDTA-01003-a` [[131]](../citations/REFERENCES.md#ref-131)).

### 4.2 Submodel Template Ecosystem (`IDTA 02xxx`)

As of **`2026-12-05`**, `admin-shell-io/submodel-templates/published/` contains **`56` published top-level template directories**, spanning **`58` unique `IDTA 02xxx` base identifiers** and **`116` specification PDFs** (with `80–100+` total work items including registered drafts) [[140]](../citations/REFERENCES.md#ref-140)[[141]](../citations/REFERENCES.md#ref-141). Our dataset curates **25 high-impact published templates** in [`data/submodels.json`](../data/submodels.json), including `IDTA 02006` Digital Nameplate (`v3.0` [[135]](../citations/REFERENCES.md#ref-135)), `IDTA 02023` Carbon Footprint (`v1.0` [[136]](../citations/REFERENCES.md#ref-136)), `IDTA 02003` Technical Data (`v2.0`), `IDTA 02004` Handover Documentation (`v2.0`), the 7-part **`IDTA 02035`** Digital Battery Passport (`02035-1..7` [[137]](../citations/REFERENCES.md#ref-137)), **`IDTA 02099-1`** DPP Part 1, and the 2026 AI trio (`02058` Dataset, `02059` Deployment, `02060` Model Nameplate).

> **Important ID Correction:** *Asset Interfaces Mapping Configuration (AIMC)* is officially **`IDTA 02027` (`v2.0`)** — **not** `IDTA 02024` [[141]](../citations/REFERENCES.md#ref-141).

---

## 5. Lifecycle Synchronization (`IEC 62890` + AAS `v3.2` `AssetKind`)

IEC 62890 distinguishes a product type’s lifecycle from an individual product’s lifetime. AAS `assetKind` classifies the asset represented by a shell. The table maps these concepts onto an example manufacturing workflow [[129]](../citations/REFERENCES.md#ref-129)[[148]](../citations/REFERENCES.md#ref-148):

| Phase | State | Primary `AssetKind` | Representative `IDTA 02xxx` Templates | Key Standard / EU Link |
| :--- | :--- | :---: | :--- | :--- |
| **1. Engineering & Design** | As-Designed / Functional | **`Role`** *(v3.1)* → **`Type`** | `02003`, `02005`, `02011`, `02020`, `02026` | `IEC 62890`, `DIN SPEC 91345` |
| **2. Production Lot** | As-Planned / As-Manufactured | **`Batch`** *(new in v3.2!)* | `02023`, `02032` *(+ `02031-1/-2`)* | `EN 18219:2026`, `IEC 61406-2` |
| **3. Commissioning & Handover** | As-Built | **`Instance`** | `02006`, `02004`, `02007` | `IEC 61406-1`, `EU CRA` |
| **4. Operations & Maintenance** | As-Maintained *(feedback → `Type`)* | **`Instance`** | `02008`, `02010`, `02013`, `02017`, `02027`, `02036`, `02048` | `EU Data Act`, `OPC 30270` |
| **5. End-of-Life & Circularity** | Second Life / Recycling | **`Instance`** *(archive)* | `02035-5..7`, `02099-1` | `ESPR`, `EN 18221:2026` |

*(Note: `AssetKind.NotApplicable` also exists for assets where the type/instance split does not apply.)*

---

## 6. Layer 3 — Sovereign Dataspace Infrastructure & 5-Tier Maturity Taxonomy

### 6.1 Core Building Blocks

v1 compressed Layer 3's technical stack to a single rim label (`EDC`). In production, sovereign exchange combines:
- **Governance & blueprints:** **Manufacturing-X** umbrella [[105]](../citations/REFERENCES.md#ref-105), **MXGB** (coordinating `20+` projects) [[106]](../citations/REFERENCES.md#ref-106), **IMX Council** (`13+` partner economies, "one country, one vote") [[90]](../citations/REFERENCES.md#ref-90), **IDSA** (+ *IDSA Rulebook*) [[19]](../citations/REFERENCES.md#ref-19), and **DSSC** (*Blueprint v3.0*, early 2026) [[17]](../citations/REFERENCES.md#ref-17).
- **Wire & trust protocols:** **Eclipse DSP** (`2025-1-err2` → **`ISO/IEC DIS 26450`**, ODRL contracts) [[16]](../citations/REFERENCES.md#ref-16), **Eclipse DCP** (`v1.0` → **`ISO/IEC DIS 26451`**, W3C Verifiable Credentials) [[15]](../citations/REFERENCES.md#ref-15), and **Gaia-X Trust Framework** (`Danube / 3.0`, Nov 2025, BYOR + GXDCH clearing houses) [[18]](../citations/REFERENCES.md#ref-18).
- **Middleware & continuum:** **Eclipse EDC** (`v0.18.2`) [[174]](../citations/REFERENCES.md#ref-174), **Eclipse Tractus-X** (`DTR v0.13.0` + `SAMM v2.2.0` descending from Bosch's BAMM & dissolved OMP 2019–2022) [[20]](../citations/REFERENCES.md#ref-20)[[175]](../citations/REFERENCES.md#ref-175)[[180]](../citations/REFERENCES.md#ref-180)[[181]](../citations/REFERENCES.md#ref-181), **Simpl** (EU smart middleware) [[21]](../citations/REFERENCES.md#ref-21), **8ra / IPCEI-CIS** (`€1.2B` public + `€1.4B` private across 12 EU states) [[14]](../citations/REFERENCES.md#ref-14), and **MX-Port** (Factory-X technical access-point spec, not a separate consortium) [[33]](../citations/REFERENCES.md#ref-33)[[178]](../citations/REFERENCES.md#ref-178).

### 6.2 Five-Tier Operational Maturity Taxonomy (`28` Surveyed Initiatives)

Directly addressing LinkedIn feedback **`C-02`** (`FB-05`), we separate **live production networks** from **funded R&D consortia** and **completed project phases** (`27` Layer 3 dataspaces/pools + `Transfer-X` in Layer 4 `testbeds-networks`):

| Maturity Tier | Schema `maturity` Value | Initiatives (Status as of `2026-12-05`) |
| :--- | :---: | :--- |
| **1. Live Production Operations** | `production` | **Catena-X / Cofinity-X** (`182 → 1,069` active companies, Dec 2025–Sep 2026 [[25]](../citations/REFERENCES.md#ref-25)[[27]](../citations/REFERENCES.md#ref-27)), **Mobility Data Space (MDS)** [[39]](../citations/REFERENCES.md#ref-39), **Eona-X** [[31]](../citations/REFERENCES.md#ref-31), **HCDP** *(ECLASS/GS1 GDSN pool, distinct from DSP/EDC)* [[36]](../citations/REFERENCES.md#ref-36), **FAIRagro** *(NFDI research)* [[34]](../citations/REFERENCES.md#ref-34) |
| **2. Active Association / Industry Initiative** | `pilot-lighthouse` | **sphin-X e.V.** [[45]](../citations/REFERENCES.md#ref-45), **DataSpace4Health / Dataspace4Luxembourg** [[29]](../citations/REFERENCES.md#ref-29), **Process-X** [[40]](../citations/REFERENCES.md#ref-40), **Furniture-X** *(target 2030 DPP)* [[35]](../citations/REFERENCES.md#ref-35) and **Coalition-X**, a building-data pilot [[187]](../citations/REFERENCES.md#ref-187) |
| **3. Active R&D Consortium (Ongoing Post-2026)** | `funded-consortium` | **Construct-X** (`→ Feb 2028` [[28]](../citations/REFERENCES.md#ref-28)), **Wind-X** (`→ Jul 2027` [[47]](../citations/REFERENCES.md#ref-47)), **RoX** (`~€52M`, `→ Feb 2027`, distinct from `Robot-X` [[42]](../citations/REFERENCES.md#ref-42)), **Railway-X** (`→ Dec 2026` [[41]](../citations/REFERENCES.md#ref-41)) |
| **4. Initial Funded Phase Completed (Mid/Late 2026)** | `completed` | **Factory-X** (`~€153M`, `Jun 2026` [[33]](../citations/REFERENCES.md#ref-33)), **Aerospace-X** (`~€56M`, `Jun 2026` [[22]](../citations/REFERENCES.md#ref-22)), **Robot-X** (`13MX003F`, `Jun 2026` [[120]](../citations/REFERENCES.md#ref-120)), **HealthTrack-X** (`Jul 2026 → sphin-X` [[37]](../citations/REFERENCES.md#ref-37)), **Semiconductor-X** (`€30.4M`, `Sep 2026` [[44]](../citations/REFERENCES.md#ref-44)), **SCALE-MX** (`Sep 2026` [[43]](../citations/REFERENCES.md#ref-43)), **energy data-X** (`~€9.5M`, `Sep 2026` [[30]](../citations/REFERENCES.md#ref-30)), **Chem-X** (`Nov 2026` [[26]](../citations/REFERENCES.md#ref-26)) |
| **5. Completed Lighthouse / Transfer (2024–2025)** | `completed` | **Agri-Gaia** (`Dec 2024` [[23]](../citations/REFERENCES.md#ref-23)), **EuProGigant** (`Feb 2025` [[32]](../citations/REFERENCES.md#ref-32)), **Health-X dataLOFT** (`Mar 2025` [[18]](../citations/REFERENCES.md#ref-18)), **Marispace-X** (`€15M`, `Mar 2025` [[38]](../citations/REFERENCES.md#ref-38)), **The Battery Pass** (`€12M`, `Apr 2025` [[24]](../citations/REFERENCES.md#ref-24)), **Transfer-X** (`Dec 2025; portal live` [[46]](../citations/REFERENCES.md#ref-46)) |

---

## 7. Cross-Cutting Open-Source Spine & Layer 4 Applications

### 7.1 Six-Stage Open-Source Developer Toolkit (`Validate` Before `Host`)

Correcting v1's Panel A ordering (`Create → Host → View → Validate`), v2 places **`Validate` ahead of/alongside `Host`** (continuous CI/CD validation) and elevates the **Eclipse Digital Twin Top-Level Project** [[172]](../citations/REFERENCES.md#ref-172) as an architectural spine:

1. **Create (`1`):** `Eclipse AASX Package Explorer` (`Apache-2.0`, `v2025-10-21`) [[163]](../citations/REFERENCES.md#ref-163)
2. **SDKs / Core (`4`):** `Eclipse AAS Core Works` (`MIT`, 7 languages) [[162]](../citations/REFERENCES.md#ref-162), `Eclipse AAS4J` (`eclipse-aas4j/aas4j`, `3.0.1`, `Apache-2.0`) [[161]](../citations/REFERENCES.md#ref-161), `Eclipse BaSyx Python SDK` (`2.2.0`, `MIT`) [[168]](../citations/REFERENCES.md#ref-168), `Eclipse ESMF / SAMM` (`v2.2.0`, `MPL-2.0`) [[175]](../citations/REFERENCES.md#ref-175)[[176]](../citations/REFERENCES.md#ref-176)
3. **Validate (`2`):** `IDTA AAS Test Engines` (`PyPI 1.0.3`, `Apache-2.0`) [[160]](../citations/REFERENCES.md#ref-160), `IDTA Submodel Templates Repo` (`CC-BY-4.0`) [[141]](../citations/REFERENCES.md#ref-141)
4. **Host (`3`):** `Eclipse BaSyx v2` (`MIT`, multi-language) [[165]](../citations/REFERENCES.md#ref-165)–[[167]](../citations/REFERENCES.md#ref-167)[[169]](../citations/REFERENCES.md#ref-169)[[170]](../citations/REFERENCES.md#ref-170), `FA³ST Service` (`FraunhoferIOSB/FAAAST-Service`, `v1.3.0`, active vs. `eclipse-fa3st` transition repo) [[173]](../citations/REFERENCES.md#ref-173)[[177]](../citations/REFERENCES.md#ref-177), `Eclipse AASX Server` (`Apache-2.0`) [[164]](../citations/REFERENCES.md#ref-164)
5. **View (`3`):** `Eclipse Mnestix Browser` (`v2.4.1`, `MIT`) [[179]](../citations/REFERENCES.md#ref-179), `Eclipse BaSyx AAS Web UI` (`v2-261113`, `MIT`) [[171]](../citations/REFERENCES.md#ref-171), and Eclipse AASPortal [[182]](../citations/REFERENCES.md#ref-182).
6. **Exchange (`4`):** `Eclipse EDC` (`v0.18.2`, `Apache-2.0`) [[174]](../citations/REFERENCES.md#ref-174), `Eclipse Tractus-X DTR` (`0.13.0`, `Apache-2.0`) [[180]](../citations/REFERENCES.md#ref-180), `Factory-X EDC` (*archived reference `2026-06-29`*) [[178]](../citations/REFERENCES.md#ref-178), `SAP AAS MCP Server` (`v0.5.0`, `Apache-2.0`, lets LLM agents read and write AAS) [[213]](../citations/REFERENCES.md#ref-213)

### 7.1a Additions in v2.2.0

- **EU bedrock:** Machinery Regulation `(EU) 2023/1230` [[202]](../citations/REFERENCES.md#ref-202), AI Act `(EU) 2024/1689` [[199]](../citations/REFERENCES.md#ref-199), NIS 2 `(EU) 2022/2555` [[203]](../citations/REFERENCES.md#ref-203), Data Governance Act `(EU) 2022/868` [[201]](../citations/REFERENCES.md#ref-201) and CSRD `(EU) 2022/2464` [[200]](../citations/REFERENCES.md#ref-200). They shape what a machine's digital twin must document: safety and software updates, AI components, cyber incidents, data intermediaries and product carbon data.
- **Process and fieldbus bodies:** NAMUR with the Module Type Package [[195]](../citations/REFERENCES.md#ref-195)[[190]](../citations/REFERENCES.md#ref-190), PROFIBUS & PROFINET International [[211]](../citations/REFERENCES.md#ref-211), FieldComm Group [[205]](../citations/REFERENCES.md#ref-205), VDI/VDE-GMA with VDI/VDE 2193 [[214]](../citations/REFERENCES.md#ref-214), Open Industry 4.0 Alliance [[208]](../citations/REFERENCES.md#ref-208) and PACT [[210]](../citations/REFERENCES.md#ref-210).
- **OT adopters restored from v1:** ASENTICS, Danfoss, HOMAG, SCHUNK, Turck and WITTENSTEIN.

### 7.2 Layer 4 Districts & Dual-Role Players (`90` Distinct Entities)

- **Research Engine (`19`):** 8 Fraunhofer institutes (`IESE` [[112]](../citations/REFERENCES.md#ref-112), `IOSB` [[114]](../citations/REFERENCES.md#ref-114), `ISST` [[118]](../citations/REFERENCES.md#ref-118), `IPA` [[115]](../citations/REFERENCES.md#ref-115), `IPT` [[117]](../citations/REFERENCES.md#ref-117), `IPK` [[116]](../citations/REFERENCES.md#ref-116), `IFF` [[113]](../citations/REFERENCES.md#ref-113), `IEE` [[111]](../citations/REFERENCES.md#ref-111)), 6 universities (`RWTH Aachen IoP` [[123]](../citations/REFERENCES.md#ref-123), `TUM` [[125]](../citations/REFERENCES.md#ref-125), `TU Dresden` [[124]](../citations/REFERENCES.md#ref-124), `HSU` [[119]](../citations/REFERENCES.md#ref-119), `KIT` [[121]](../citations/REFERENCES.md#ref-121), `OVGU` [[122]](../citations/REFERENCES.md#ref-122)), `DFKI` [[109]](../citations/REFERENCES.md#ref-109), `acatech` [[107]](../citations/REFERENCES.md#ref-107), `ifak` [[120]](../citations/REFERENCES.md#ref-120), and `DLR` [[110]](../citations/REFERENCES.md#ref-110).
- **Testbeds & SME Transfer (`4`):** `ARENA2036` [[108]](../citations/REFERENCES.md#ref-108), `SmartFactory-KL` [[103]](../citations/REFERENCES.md#ref-103), `LNI 4.0` [[100]](../citations/REFERENCES.md#ref-100), and `Transfer-X` [[46]](../citations/REFERENCES.md#ref-46).
- **OT Adopters (`36`):** Industrial leaders deploying AAS on hardware — including **dual-role `Siemens`** [[61]](../citations/REFERENCES.md#ref-61) and **`Bosch`** [[82]](../citations/REFERENCES.md#ref-82)[[96]](../citations/REFERENCES.md#ref-96) (tagged with `secondary_districts: ["it-enablers"]`), `Festo` [[4]](../citations/REFERENCES.md#ref-4), `Phoenix Contact` [[96]](../citations/REFERENCES.md#ref-96), `TRUMPF` [[12]](../citations/REFERENCES.md#ref-12), `Lenze` [[7]](../citations/REFERENCES.md#ref-7), `SICK` [[11]](../citations/REFERENCES.md#ref-11), `HARTING` [[5]](../citations/REFERENCES.md#ref-5), automotive OEMs, aerospace, semiconductors, process & robotics leaders.
- **IT Enablers (`25`):** Enterprise software, cloud, dataspace operators, and AAS specialists (`SAP` [[60]](../citations/REFERENCES.md#ref-60), `Microsoft` [[56]](../citations/REFERENCES.md#ref-56), **`Cumulocity`** ex-Software AG IIoT [[52]](../citations/REFERENCES.md#ref-52), `XITASO` [[68]](../citations/REFERENCES.md#ref-68), `Neoception` [[59]](../citations/REFERENCES.md#ref-59), `sovity` [[64]](../citations/REFERENCES.md#ref-64), `T-Systems` [[66]](../citations/REFERENCES.md#ref-66), `Cofinity-X` [[27]](../citations/REFERENCES.md#ref-27), `CONTACT Software` [[50]](../citations/REFERENCES.md#ref-50), `CONWEAVER` [[51]](../citations/REFERENCES.md#ref-51), `Tomorrow Things` [[65]](../citations/REFERENCES.md#ref-65), adjacent 3D reality-capture `Twinsity` [[67]](../citations/REFERENCES.md#ref-67), APAC `IndustryApps` [[54]](../citations/REFERENCES.md#ref-54), and historical provenance entry `Software AG` [[62]](../citations/REFERENCES.md#ref-62)).
- **Consultants & System Integrators (`6`):** Roster-verified implementers bridging OT hardware, IT platforms, and customer use cases (`Accenture` [[48]](../citations/REFERENCES.md#ref-48), `Capgemini` [[22]](../citations/REFERENCES.md#ref-22), `MHP` [[55]](../citations/REFERENCES.md#ref-55), `msg` [[58]](../citations/REFERENCES.md#ref-58), `BearingPoint` [[49]](../citations/REFERENCES.md#ref-49), `Deloitte` [[53]](../citations/REFERENCES.md#ref-53)).
