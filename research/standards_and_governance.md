# Standards, Policy Bedrock, Governance & AAS Specifications — Verified Research Dossier (v2 / December 2026)

> **Scope:** Layer 1 (Policy Bedrock, EU Regulation, International & National Standards, Semantic Dictionaries), Layer 2 (Core Governance, Industry Associations, OPC UA Bridge & International Liaisons), Sidebar B (AAS Technical Anatomy, Core Specifications `IDTA-01xxx` & Submodel Templates `IDTA 02xxx`), and Sidebar C (Lifecycle Synchronization).  
> **Verification Date:** `2026-12-05`  
> **Author:** `standards-researcher`  
> **Verification Policy:** Every date, version, standard ID, CELEX/BGBl reference, member figure, and URL below was verified against live web search results, resolved HTTP redirects, and official public repositories (`admin-shell-io`, EUR-Lex, IEC Webstore, DIN Media, Recht.Bund.de, IDTA) on `2026-12-05`. Any specific attribute that could not be directly verified from a live primary source is explicitly flagged `[UNVERIFIED]`.

---

## Executive Highlights (Key 2025–2026 Shifts Since the v1 Graphic)

1. **German Federal Ministry Restructuring (May 6, 2025):** Under the Merz cabinet's *Organisationserlass* (`BGBl. 2025 I Nr. 131`), **BMWK** reverted to **BMWE** (*Federal Ministry for Economic Affairs and Energy*), **BMBF** was renamed **BMFTR** (*Federal Ministry of Research, Technology and Space*), and a brand-new **BMDS** (*Federal Ministry for Digital Transformation and Government Modernisation*) was established `[gov-org-erlass-2025]`.
2. **EU Digital Product Passport (DPP) Harmonized Standards Adopted (July 2026):** **Commission Implementing Decision (EU) 2026/1736** formally cited the first six horizontal **CEN/CLC/JTC 24** standards (`EN 18216:2026` through `EN 18223:2026`, excluding unassigned 18217/18218) in the EU Official Journal, creating a presumption of conformity with **ESPR** (`(EU) 2024/1781`) Articles 10–11 `[eu-dpp-2026-1736]`.
3. **EU Data Act Applicable & CRA Phased Rollout:** The **EU Data Act** (`(EU) 2023/2854`) took general effect on **2025-09-12** (Article 3(1) design-for-access from **2026-09-12**); the **Cyber Resilience Act** (`(EU) 2024/2847`) began phased vulnerability reporting under Article 14 on **2026-09-11** (full application **2027-12-11**); the **EU Battery Passport** (`(EU) 2023/1542`) becomes mandatory on **2027-02-18** `[eu-data-act-2023]` `[eu-cra-2024]` `[eu-battery-reg-2023]`.
4. **International Digital Twin Standards Advanced in 2026:**
   - **IEC PAS 63088:2017** (RAMI 4.0) was **withdrawn on 2024-09-27** on the IEC Webstore `[std-iec-pas-63088]`.
   - **IEC 63278-4:2026** (*Applications of Asset Administration Shell*) was published on **2026-09-17** alongside `IEC 63278-1:2023` `[std-iec-63278-4]`.
   - **ISO 23247-5:2026** (*Digital thread*, **2026-06-24**) and **ISO 23247-6:2026** (*Digital twin composition*, **2026-07-14**) expanded the 2021 manufacturing digital twin framework `[std-iso-23247-5]` `[std-iso-23247-6]`.
   - **ECLASS Release 17.0** shipped on **2026-11-30** with dedicated DPP & BatteryPass aspects aligned to ESPR, `EN 18223:2026`, and `DIN DKE SPEC 99100:2025-02` `[sem-eclass-releases]`.
5. **AAS Specification v3.2 & Release 26-01 (July–December 2026):** Core IDTA specs moved from v3.0 (2023) → v3.1 (May 2025, open-source Antora HTML) → **v3.2** (**2026-07-21**), adding `Batch` to `AssetKind` (after adding `Role` in v3.1), introducing **IDTA-01003-b** (*Measurement Units* v3.0.0), and shipping **IDTA-01002 v3.2.1** on **2026-12-02** `[spec-idta-01001]` `[spec-idta-01002]` `[spec-idta-01003b]`.
6. **Submodel Template Ecosystem Scale:** As of `2026-12-05`, the official `admin-shell-io/submodel-templates/published/` repository holds **56 published top-level template directories** spanning **58 unique `IDTA 02xxx` base identifiers** (including 7-part Digital Battery Passport `IDTA 02035-1..7`, DPP Part 1 `IDTA 02099-1`, and 3 AI templates `IDTA 02058–02060`) `[spec-idta-submodels-repo]`.

---

## 1. German Federal Ministries & Policy Bedrock (Layer 1)

### 1.1 German Federal Government Restructuring (21st Legislative Period — Merz Cabinet)

Effective **May 6, 2025**, pursuant to the Federal Chancellor's Organizational Decree (*Organisationserlass des Bundeskanzlers vom 6. Mai 2025*, published in `BGBl. 2025 I Nr. 131` / `BAnz AT 12.05.2025 B2`), the German federal ministries anchoring Industrie 4.0 and industrial digital twins were restructured `[gov-org-erlass-2025]` `[gov-org-erlass-pdf]`:

| Abbr. | Former Abbr. (v1 Graphic) | Official German Name | Official English Name | Effective Date | Leadership / Key Portfolio Note | Official URL | Citation Keys |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BMWE** | **BMWK** (*Wirtschaft und Klimaschutz*) | Bundesministerium für Wirtschaft und Energie | Federal Ministry for Economic Affairs and Energy | 2025-05-06 | Minister Katherina Reiche (succeeded Dr. Robert Habeck, May 2025). Co-leads Plattform Industrie 4.0, industrial digitalization, Manufacturing-X, and Industrial AI economic policy. Transferred space & certain tech/innovation units to BMFTR. | `https://www.bmwe.de/` (portal: `https://www.bundeswirtschaftsministerium.de/Navigation/EN/Home/home.html`) | `[gov-org-erlass-2025]` `[gov-bmwe]` |
| **BMFTR** | **BMBF** (*Bildung und Forschung*) | Bundesministerium für Forschung, Technologie und Raumfahrt | Federal Ministry of Research, Technology and Space | 2025-05-06 | Co-leads Plattform Industrie 4.0 research pillars and funding programs (e.g., *Zukunft der Wertschöpfung*). Absorbed space & key technology portfolios; education moved to a separate ministry. | `https://www.bmftr.bund.de/` | `[gov-org-erlass-2025]` `[gov-bmftr]` |
| **BMDS** | *(New — not in v1)* | Bundesministerium für Digitales und Staatsmodernisierung | Federal Ministry for Digital Transformation and Government Modernisation | 2025-05-06 | Newly created ministry bundling cross-cutting digital policy, digital sovereignty, federal IT steering, digital infrastructure, and data ecosystems. Intersects with Plattform I4.0 / dataspaces on EU Data Act, digital identities (EU Wallets), AI regulation, and cross-ministerial digital transformation. | `https://bmds.bund.de/en/` | `[gov-org-erlass-2025]` `[gov-bmds]` |

### 1.2 Plattform Industrie 4.0 & RAMI 4.0

| Initiative / Model | Status | Key Dates | Structure, Lead & Role | Standard / Document ID | Official URL | Citation Keys |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Plattform Industrie 4.0** | Active | Term coined 2011; initial platform launched 2013 (Bitkom, VDMA, ZVEI); expanded **2015** as public-private partnership | Germany's central coordination network for digital manufacturing. Co-led by **BMWE** and **BMFTR** (with **BMDS** as cross-cutting partner for data ecosystems, EU Data Act, digital identity, and AI) alongside industry associations **Bitkom**, **VDMA**, and **ZVEI**, trade unions, and academia. Incubated the Asset Administration Shell (AAS) prior to spinning out IDTA in Sept 2020. | Flagship strategy: *2030 Vision for Industrie 4.0* (*Leitbild 2030*, 2019 — 3 pillars: **Sovereignty**, **Interoperability**, **Sustainability**) | `https://www.plattform-i40.de/IP/Navigation/EN/Home/home.html` | `[gov-pi40]` |
| **RAMI 4.0** (National Spec) | Published | **2016-04-20** (`2016-04`) | *Reference Architecture Model Industrie 4.0 (RAMI 4.0)* — 3D cubic model integrating: (1) **Hierarchy Levels** (based on IEC 62264 / IEC 61512, extended with *Product* and *Connected World*), (2) **Life Cycle & Value Stream** (based on IEC 62890: *Type* vs. *Instance*), and (3) **Architecture Layers** (*Asset, Integration, Communication, Information, Functional, Business*). | `DIN SPEC 91345:2016-04` | `https://www.dinmedia.de/en/technical-rule/din-spec-91345/250940128` | `[std-din-spec-91345]` |
| **RAMI 4.0** (IEC PAS) | **Withdrawn** (2024-09-27) | Published **2017-03-07**; Withdrawn **2024-09-27** | *Smart manufacturing – Reference architecture model industry 4.0 (RAMI4.0)* (Ed. 1.0, IEC TC 65). Internationalized DIN SPEC 91345. Still widely referenced historically as the conceptual ancestor of RAMI 4.0, while operative AAS standardization shifted to `IEC 63278` (and smart manufacturing frameworks such as `IEC 63283`). Note: a full standalone `IEC 63088` replacement standard is **not** published. | `IEC PAS 63088:2017` | `https://webstore.iec.ch/en/publication/30082` | `[std-iec-pas-63088]` |

### 1.3 European Regulatory Context (Major 2025–2026 Layer 1 Addition)

The 2025 v1 graphic omitted European legislation entirely. By late 2026, EU regulations are the single strongest legal demand driver turning AAS & industrial dataspaces from voluntary pilots into compliance infrastructure:

| Regulation / Act | Official Number & CELEX | Adoption / OJ Publication | Entry into Force | Key Application Deadlines | Direct Relevance to AAS & Digital Twins | Official EUR-Lex / EC URL | Citation Keys |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ESPR** (Ecodesign for Sustainable Products Regulation) | Reg. (EU) **2024/1781** (`32024R1781`) | Adopted **2024-06-13**; OJ L **2024-06-28** | **2024-07-18** | Product-specific delegated acts phased via Working Plan (replaces Dir. 2009/125/EC) | Establishes the EU-wide legal framework for the **Digital Product Passport (DPP)** linked via physical data carrier (QR/RFID/NFC) for nearly all physical goods placed on the EU market. | `https://eur-lex.europa.eu/eli/reg/2024/1781/oj/eng` | `[eu-espr-2024]` |
| **ESPR & Energy Labelling Working Plan 2025–2030** | EC Working Plan 2025–2030 | Adopted **2025-04-16** | n/a (roadmap) | Indicative delegated acts: **Iron & Steel** (2026), **Aluminium / Textiles / Tyres** (2027), **Furniture & Mattresses** (2028); mid-term review **2028** | Prioritizes intermediate & final product groups plus horizontal repairability/recyclability measures for electronics, directly triggering sectoral DPP adoption (e.g., `IDTA 02032` steel inspection docs, `IDTA 02099-1` DPP). | `https://green-forum.ec.europa.eu/news/2025-2030-working-plan-2025-07-11_en` | `[eu-espr-wp-2025]` |
| **EU DPP Harmonised Standards Citation** | Commission Implementing Decision (EU) **2026/1736** (`32026D1736`) | Adopted **2026-07-14**; OJ L **2026-07-15** | **2026-07-15** `[UNVERIFIED: exact art. entry date]` | Immediate presumption of conformity upon publication | Publishes the first 6 **CEN/CLC/JTC 24** horizontal DPP standards (`EN 18216, 18219, 18220, 18221, 18222, 18223:2026`) in the Official Journal, giving presumption of conformity with **ESPR Articles 10 & 11**. | `https://eur-lex.europa.eu/eli/dec_impl/2026/1736/oj/eng` | `[eu-dpp-2026-1736]` |
| **EU Batteries Regulation** | Reg. (EU) **2023/1542** (`32023R1542`) | OJ L 191 **2023-07-28** | **2023-08-17** | General application **2024-02-18**; **Battery Passport & QR codes mandatory 2027-02-18** | Requires electronic **Battery Passport** via QR code for **EV**, **LMT**, and **industrial batteries > 2 kWh** (due diligence, carbon footprint, material composition, state of health). Implemented via `DIN DKE SPEC 99100` & `IDTA 02035-1..7`. | `https://eur-lex.europa.eu/eli/reg/2023/1542/oj/eng` | `[eu-battery-reg-2023]` |
| **EU Data Act** | Reg. (EU) **2023/2854** (`32023R2854`) | OJ L **2023-12-22** | **2024-01-11** | General application **2025-09-12**; **Art. 3(1)** connected-product design requirements from **2026-09-12** | Mandates fair B2B/B2C access to data generated by connected industrial products & related services, bans unfair data-sharing terms, and facilitates cloud switching — directly motivating sovereign Manufacturing-X dataspaces & standardized AAS APIs. | `https://eur-lex.europa.eu/eli/reg/2023/2854/oj/eng` | `[eu-data-act-2023]` |
| **EU Cyber Resilience Act (CRA)** | Reg. (EU) **2024/2847** (`32024R2847`) | OJ L **2024-11-20** | **2024-12-10** | **Ch. IV** (conformity assessment bodies): **2026-06-11**; **Art. 14** (vulnerability/incident reporting): **2026-09-11**; **Full application: 2027-12-11** | Horizontal cybersecurity-by-design, SBOM/vulnerability handling, update obligations & CE conformity for hardware/software "products with digital elements" (industrial OT & edge). Reinforces AAS security (`IDTA-01004`), software nameplates (`IDTA 02007`), and lifecycle traceability. | `https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng` | `[eu-cra-2024]` |

#### CEN/CLC/JTC 24 Horizontal DPP Standards (Standardisation Request `M/604`)

Developed jointly by **CEN** and **CENELEC** under Joint Technical Committee **CEN/CLC/JTC 24** (*Digital Product Passport – Framework and System*), responding to EC mandate `M/604` `[std-jtc24-dpp]` `[eu-dpp-2026-1736]`:

| Standard ID | Title | Cited in `(EU) 2026/1736`? | Technical Role |
| :--- | :--- | :--- | :--- |
| **EN 18216:2026** | Digital product passport – Data exchange protocols | Yes | Protocols & machine-readable formats (e.g., HTTPS, HTTP/2, JSON-LD) |
| *(EN 18217 / 18218)* | *(No standard numbers assigned in this series)* | — | Gap in numbering sequence |
| **EN 18219:2026** | Digital product passport – Unique identifiers | Yes | Unique identification schemes for products (model/batch/item), economic operators & facilities |
| **EN 18220:2026** | Digital product passport – Data carriers | Yes | Physical-to-digital carriers (2D optical codes/QR, RFID, NFC), encoding & reading quality |
| **EN 18221:2026** | Digital product passport – Data storage, archiving, and data persistence | Yes | Storage, versioning, backup & post-bankruptcy persistence |
| **EN 18222:2026** | Digital product passport – APIs for the product passport lifecycle management and searchability | Yes | APIs for resolving, retrieving, searching & updating DPP data |
| **EN 18223:2026** | Digital product passport – System interoperability | Yes | Cross-platform architecture & semantic interoperability (explicitly aligned with AAS v3.2 & ECLASS 17.0!) |
| **EN 18239** | Access rights management, information system security, and business confidentiality | Security companion (not in initial 6-pack) | Access control & confidentiality module completing Mandate M/604 |
| **EN 18246** | Data authentication, reliability, and integrity | Security companion (not in initial 6-pack) | Cryptographic integrity & authenticity module completing Mandate M/604 |

---

## 2. International & National Standards (Layer 1 & 2)

### 2.1 IEC 63278 Series — Asset Administration Shell for Industrial Applications

Managed by **IEC TC 65** (*Industrial-process measurement, control and automation*) / **WG 24**, transferring the IDTA / Plattform Industrie 4.0 AAS specifications into international standards:

| Standard ID | Title | Committee | Publication Date | Status (as of Dec 2026) | Official URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IEC 63278-1:2023** | Asset administration shell for industrial applications – Part 1: Asset Administration Shell structure | IEC TC 65 / WG 24 | **2023-12-14** | Published / Valid | `https://webstore.iec.ch/en/publication/65628` | `[std-iec-63278-1]` |
| **IEC 63278-2** | Asset administration shell for industrial applications – Part 2: Information meta model | IEC TC 65 / WG 24 | *(pending)* | Under preparation / Committee Draft stage | `https://webstore.iec.ch` `[UNVERIFIED: no published ID yet]` | `[std-iec-63278-1]` |
| **IEC 63278-3** | Asset administration shell for industrial applications – Part 3: Security provisions for Asset Administration Shells | IEC TC 65 / WG 24 | *(pending)* | Under preparation / Committee Draft stage | `https://webstore.iec.ch` `[UNVERIFIED: no published ID yet]` | `[std-iec-63278-1]` |
| **IEC 63278-4:2026** | Asset administration shell for industrial applications – Part 4: Applications of Asset Administration Shell | IEC TC 65 / WG 24 | **2026-09-17** | **Published / Valid** *(major 2026 update!)* | `https://webstore.iec.ch/en/publication/83593` | `[std-iec-63278-4]` |
| **IEC 63278-5** | Asset administration shell for industrial applications – Part 5: Interfaces | IEC TC 65 / WG 24 | *(pending)* | Under preparation | `https://webstore.iec.ch` `[UNVERIFIED: no published ID yet]` | `[std-iec-63278-1]` |

### 2.2 ISO 23247 Series — Digital Twin Framework for Manufacturing

Managed by **ISO/TC 184** (*Automation systems and integration*) / **SC 4** (*Industrial data*):

| Standard ID | Title | Publication Date | Status (as of Dec 2026) | Verified Reference URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ISO 23247-1:2021** | Automation systems and integration — Digital twin framework for manufacturing — Part 1: Overview and general principles | **October 2021** | Published / Valid | `https://www.dinmedia.de/en/standard/iso-23247-1/347264480` | `[std-iso-23247-1]` |
| **ISO 23247-2:2021** | Automation systems and integration — Digital twin framework for manufacturing — Part 2: Reference architecture | **October 2021** | Published / Valid | `https://www.iso.org/committee/54134.html` | `[std-iso-23247-2]` |
| **ISO 23247-3:2021** | Automation systems and integration — Digital twin framework for manufacturing — Part 3: Digital representation of manufacturing elements | **October 2021** | Published / Valid | `https://www.iso.org/committee/54134.html` | `[std-iso-23247-1]` |
| **ISO 23247-4:2021** | Automation systems and integration — Digital twin framework for manufacturing — Part 4: Information exchange | **October 2021** | Published / Valid | `https://www.iso.org/committee/54134.html` | `[std-iso-23247-1]` |
| **ISO 23247-5:2026** | Automation systems and integration — Digital twin framework for manufacturing — Part 5: Digital thread for digital twin | **2026-06-24** | **Published / Valid** *(2026 update!)* | `https://standards.iteh.ai/catalog/standards/iso/d17087ab-9836-40e5-a6a4-7f4b9de6565b/iso-23247-5-2026` | `[std-iso-23247-5]` |
| **ISO 23247-6:2026** | Automation systems and integration — Digital twin framework for manufacturing — Part 6: Digital twin composition | **2026-07-14** | **Published / Valid** *(2026 update!)* | `https://standards.iteh.ai/catalog/standards/iso/cf8cd11a-7f33-4a82-af4d-5425c18fb0d9/iso-23247-6-2026` | `[std-iso-23247-6]` |
| *(ISO 23247-7)* | *(Commissioning — under development / exploration)* | *(pending)* | Under exploration / work item `[UNVERIFIED: exact stage]` | `https://www.iso.org/committee/54134.html` | `[std-iso-23247-1]` |

#### Technical Comparison: IEC 63278 (AAS) vs. ISO 23247

These two standards are **complementary, not competing** — a distinction frequently confused when only generic "IEC" / "ISO" logos are shown:

| Dimension | IEC 63278 (Asset Administration Shell) | ISO 23247 (Manufacturing DT Framework) |
| :--- | :--- | :--- |
| **Standards Committee** | **IEC TC 65 / WG 24** | **ISO/TC 184 / SC 4** |
| **Architectural Level** | **Micro / Structural specification** — defines concrete asset-centric metamodels, submodels, serialization (JSON, XML, RDF, AASX), and API/security specs (with IDTA). | **Macro / Reference framework** — defines generic functional entities (Device Communication Entity, Digital Twin Entity, User Entities) for *Observable Manufacturing Elements* (OMEs: personnel, equipment, materials, processes, facilities, environment, products, documents). |
| **Primary Scope** | Whole lifecycle & cross-company value chains (design → manufacturing → operation → circularity / DPP). | Manufacturing / shop-floor domain operations, extended in 2026 with digital thread (Part 5) & composition (Part 6). |
| **Interplay** | Provides the **concrete interoperable container & semantic payload** that can implement OME digital representations inside an ISO 23247 reference architecture. | Provides the **system-level architectural blueprint** for deploying digital twins in a factory without prescribing a single file format or syntax. |

### 2.3 Identification Link, Lifecycle, National & Battery Standards

| Standard ID | Title | Body | Edition / Pub. Date | Technical Role in Ecosystem | Official URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IEC 61406-1:2022** | Identification link – Part 1: General requirements | IEC | Ed. 1.0, **2022-09-15** | Globally unique URI/QR identification link bridging physical industrial objects to digital twins (formerly rooted in DIN SPEC 91406). Powers QR codes on Digital Nameplates (`IDTA 02006`). | `https://webstore.iec.ch/en/publication/67673` | `[std-iec-61406-1]` |
| **IEC 61406-2:2024** | Identification link – Part 2: Types/models, lots/batches, items and characteristics | IEC | Ed. 1.0, **2024-05-08** | Extends Identification Link to distinguish types/models, lots/batches, individual items, and embedded characteristics — directly matching DPP & AAS v3.2 granularity. | `https://webstore.iec.ch/en/publication/77973` | `[std-iec-61406-2]` |
| **IEC 62890:2020** | Industrial-process measurement, control and automation – Life-cycle-management for systems and components | IEC | Ed. 1.0, **2020-07-22** | Foundational lifecycle & value-stream model distinguishing **Type** vs. **Instance** assets; forms the lifecycle axis of RAMI 4.0 and informs AAS lifecycle synchronization (Sidebar C). | `https://webstore.iec.ch/en/publication/30583` | `[std-iec-62890]` |
| **DIN DKE SPEC 99100:2025-02** | Requirements for data attributes of the battery passport | DIN / DKE (with Battery Pass Consortium) | **2025-02** (announced 2025-01-15) | Specifies mandatory (per Reg. (EU) 2023/1542) and voluntary data attributes for the EU Battery Passport. Directly implemented by AAS submodel suite **IDTA 02035-1..7**. | `https://www.dinmedia.de/en/technical-rule/din-dke-spec-99100/385692321` | `[std-din-dke-99100]` |
| **SCI 4.0** (*Standardization Council Industrie 4.0*) | National coordination body + *German Standardization Roadmap Industrie 4.0* (v5) | DIN, DKE, Bitkom, VDMA, ZVEI | Founded **April 2016** (Hannover Messe); Roadmap **v5: April 2023** | Central German hub coordinating Industrie 4.0 standardization requirements and representing German positions in ISO/IEC. Roadmap v5 prioritizes end-to-end interoperability, digital sovereignty, dataspaces & sustainability. | `https://www.sci40.com/` & `https://www.dke.de/en/areas-of-work/industry/standardization-roadmap-industry-40` | `[gov-sci40]` `[gov-din]` `[gov-dke]` `[std-roadmap-i40-v5]` |

### 2.4 Semantic Dictionaries & Ontologies (Foundation of AAS `semanticId`)

AAS elements do not rely on ambiguous human-readable labels (e.g., `"temperature"`); instead, they bind every `Submodel`, `SubmodelElement`, and `ConceptDescription` via a globally unique **`semanticId`** — most commonly formatted as an **IRDI** (*International Registration Data Identifier*, per `ISO/IEC 11179-6` / `ISO 29002`) `[sem-eclass-home]`:

| Dictionary / Standard | Steward / Committee | Underlying Standards | Latest Verified Release / Edition | Key Features & AAS Interoperability Role | Official URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ECLASS** | ECLASS e.V. | ISO 13584-42, IEC 61360 | **Release 17.0** (**2026-11-30**) | Cross-industry classification & master-data dictionary recommended as a primary semantic dictionary for AAS submodels. **Release 17.0** added a new **DPP aspect** aligned with ESPR & `EN 18223:2026`, expanded **BatteryPass** properties with IDTA & `DIN DKE SPEC 99100`, revised segments 44 (vehicle components) & 49 (defense/NATO), and added segment 52 (*Waste, processing residue*). | `https://eclass.eu/en/eclass-standard/releases` | `[sem-eclass-releases]` |
| **IEC CDD** (*Common Data Dictionary*) | IEC / SC 3D | IEC 61360-1, IEC 61360-2, ISO 13584-42 | Continuous online registry | Official global ISO/IEC dictionary & ontology repository of standardized properties, classes, and units across electrotechnical & industrial domains; mapped natively via `IDTA-01003-a` (AAS Part 3a). | `https://cdd.iec.ch/` | `[sem-iec-cdd]` |
| **ISO 13584-42:2010** | ISO/TC 184 / SC 4 | PLIB (Parts Library) | Published **2010-12-08** | Methodology for structuring supplier-independent part families, characterization classes, and properties underlying both ECLASS and IEC CDD. | `https://standards.iteh.ai/catalog/standards/iso/c88f80d0-f8f5-427d-8694-5772fee824c6/iso-13584-42-2010` | `[std-iso-13584-42]` |
| **IEC 61360-1 / -2** | IEC / SC 3D | Data element types & EXPRESS schema | Part 1 Ed. 4.0 (**July 2017**); Part 2 Ed. 3.0 (**2012-10-02**) | Defines standard data element types, classification principles (`61360-1`) and formal EXPRESS dictionary schema (`61360-2`) used directly by AAS Part 3a (`IDTA-01003-a`). | `https://webstore.iec.ch/en/publication/19710` *(Part 2)* | `[std-iec-61360-2]` |

---

## 3. Core Governance, Associations & International Liaisons (Layer 2)

### 3.1 Industrial Digital Twin Association e.V. (IDTA) — Core Hub

| Attribute | Verified Value | Citation Key |
| :--- | :--- | :--- |
| **Full Legal Name** | Industrial Digital Twin Association e.V. (IDTA) | `[gov-idta-imprint]` |
| **Legal Registry** | Amtsgericht Frankfurt am Main, **VR 16747** | `[gov-idta-imprint]` |
| **Headquarters** | Lyoner Straße 18, 60528 Frankfurt am Main, Germany | `[gov-idta-imprint]` |
| **Founding Date** | **September 23, 2020** (spin-off / user organization of Plattform Industrie 4.0) | `[gov-pi40-idta-founding]` |
| **Founding Count** | **23 founding members** = **3 industry associations** + **20 industrial companies** | `[gov-zvei-idta-founding]` |
| **Founding Associations (3)** | **VDMA**, **ZVEI**, and **Bitkom** *(verified directly against ZVEI's founding announcement: "VDMA and ZVEI… together with Bitkom and 20 companies")* | `[gov-zvei-idta-founding]` |
| **Founding Companies (20)** | ABB, Asentics, Bosch, Bosch Rexroth, Danfoss, Endress+Hauser, Festo, HOMAG, KUKA, Lenze, Pepperl+Fuchs, Phoenix Contact, SAP, Schneider Electric, Schunk, Siemens, TRUMPF, Turck, Volkswagen, WITTENSTEIN | `[gov-zvei-idta-founding]` |
| **Current Membership** | **142 member organizations** + **17 partner organizations** listed on the live official IDTA directory as of **2026-12-05** *(earlier published milestone: 115 members from 17 nations in IDTA's ACHEMA presentation)* | `[gov-idta-members]` `[gov-idta-achema]` |
| **Executive Board** | 13-member Executive Board re-elected **2026-06-12** in Frankfurt: Chairman **Dr. Matthias Bölke** (Schneider Electric), Vice Chairman **Dr. Horst Heinol-Heikkinen** (Asentics), Treasurer **Karsten Schneider** (Siemens), plus reps from Bosch, EPLAN, Hochschule Karlsruhe, Lenze, Phoenix Contact, PTC, SAP, VDMA, Volkswagen, ZVEI *(note: Christian Jopp welcomed as new board member in Dec 2026)* | `[gov-idta-agm-2026]` |
| **International Hubs** | Industry & Research Hubs including **GIMELEC** (France), **Innovalia Association** (Spain), **Plattform Industrie 4.0 Österreich** (Austria), **Clemson University** (USA) | `[gov-idta-hubs]` |
| **Official Website** | `https://industrialdigitaltwin.org/en/` (Specs portal: `https://industrialdigitaltwin.io/aas-specifications/`) | `[gov-idta-home]` |

### 3.2 Founding German Industry Associations & OPC Foundation Bridge

| Organization | Official German & English Name | HQ / Founded | Role in Digital Twin Ecosystem | Flagship Technical Outputs / Initiatives | Official URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ZVEI** | *ZVEI e. V. – Verband der Elektro- und Digitalindustrie* / **Electro and Digital Industry Association** *(renamed in 2021 from Zentralverband Elektrotechnik- und Elektronikindustrie)* | Frankfurt am Main | Co-founder of Plattform I4.0, SCI 4.0, and IDTA; leads electrical, automation & battery industry adoption. | **ZVEI-Show-Case PCF@Control Cabinet** — automates multi-tier Product Carbon Footprint (PCF) aggregation for complex control cabinets using **DPP4.0**, **AAS**, and **IEC 61406**. | `https://www.zvei.org/en/` | `[gov-zvei]` `[gov-zvei-pcf]` |
| **VDMA** | *Verband Deutscher Maschinen- und Anlagenbau e.V.* / **Mechanical Engineering Industry Association** *(also historically German Engineering Federation)* | Frankfurt am Main / **1892** | Co-founder of Plattform I4.0, SCI 4.0, and IDTA; represents European machinery & plant engineering. | Drives **OPC UA Companion Specifications** and leads **umati** (*universal machine tool interface*), linking shop-floor equipment data to IT/AAS. | `https://www.vdma.eu/de/` (umati: `https://umati.org/`) | `[gov-vdma]` `[gov-umati]` |
| **Bitkom** | *Bundesverband Informationswirtschaft, Telekommunikation und neue Medien e. V.* / **Germany's digital association** | Berlin | Co-founder of Plattform I4.0, SCI 4.0, **and founding member of IDTA** (one of the 3 founding associations alongside VDMA & ZVEI). | Represents Germany's IT, cloud, software, AI, and telecom sectors across digital policy, dataspaces & Industrie 4.0 working groups. | `https://www.bitkom.org/EN` | `[gov-bitkom]` `[gov-zvei-idta-founding]` |
| **OPC Foundation** | OPC Foundation | Scottsdale, AZ, USA | Global custodian of **OPC UA** (`IEC 62541`, e.g., `IEC TR 62541-1:2020` Ed. 3.0, pub. 2020-11-18). **Correction to v1:** OPC UA is *not merely* a "Transport Layer" — it is a full information-modeling, security, and communication architecture. | **OPC 30270 (I4AAS)** — *OPC UA for Asset Administration Shell* **v1.00** (pub. **2021-06-04**; joint WG with VDMA, ZVEI & IDTA/Plattform I4.0); **OPC UA FX** (Field eXchange) for controller-to-controller & field-level communication; joint interoperability work with **umati**. | `https://opcfoundation.org/` (`https://reference.opcfoundation.org/specs/OPC-30270`) | `[std-iec-62541-1]` `[std-opc-30270]` `[gov-opc-fx]` |

### 3.3 Testbeds, Transfer Networks & International Liaisons

| Organization | Region / HQ | Relationship to German DT / AAS Ecosystem | Key Focus | Official URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Digital Twin Consortium (DTC)** | Global (USA / OMG) | **Formal liaison agreement with IDTA** signed **December 2021** to harmonize terminology, taxonomy & lifecycle models; listed as an official IDTA partner. | Cross-sector digital twin definitions, open-source collaboration & taxonomy alignment. | `https://www.digitaltwinconsortium.org/` | `[liaison-dtc-idta]` |
| **SmartFactory-KL** | Kaiserslautern, Germany | Independent research & demonstration factory closely linked to DFKI & Plattform I4.0. | Vendor-independent modular factory testbed proving Production Level 4, IT/OT convergence & AAS-based plug-and-produce. | `https://smartfactory.de/` | `[liaison-smartfactory]` |
| **Labs Network Industrie 4.0 (LNI 4.0)** | Germany | Partner association of Plattform I4.0 supporting SME transfer and standardization feedback. | Practical testbeds validating AAS, dataspaces, and I4.0 interoperability for SMEs before feeding results into SDOs (DIN/DKE/IEC). | `https://lni40.de/?lang=en` | `[liaison-lni40]` |
| **Robot Revolution & Industrial IoT Initiative (RRI)** | Japan (established under METI) | **Bilateral partnership with Plattform Industrie 4.0 since 2016** (10-year milestone celebrated 2025); collaborates on **International Manufacturing-X (IM-X)**. | Japanese industrial digital transformation, smart manufacturing, industrial trust/security, sustainability & cross-border data spaces. | `https://www.jmfrri.gr.jp/english/` | `[liaison-rri]` `[liaison-pi40-rri]` |
| **CESMII** (*Clean Energy Smart Manufacturing Innovation Institute*) | USA (Manufacturing USA) | International harmonization partner collaborating with IDTA, DTC & Plattform I4.0 / IM-X. | Aligns **Smart Manufacturing Profiles (SMP)** with **IDTA Asset Administration Shell (AAS)** for global interoperability & DPP/supply chain transparency. | `https://www.cesmii.org/` | `[liaison-cesmii]` |

*(Note: Official IDTA partner page `[gov-idta-members]` also lists 17 ecosystem partner logos including Eclipse Foundation, ECLASS, NAMUR, Open Industry 4.0 Alliance, EUROMAP, and Alliance Industrie du Futur.)*

---

## 4. AAS Core Specifications, Anatomy & Submodel Templates (Sidebar B) + Lifecycle (Sidebar C)

### 4.1 IDTA Core AAS Specifications (`IDTA-01001` – `IDTA-01005`)

Release milestones:
- **v3.0** (April 2023): First unified v3 split-part release line (`IDTA-01001-3-0`, etc.).
- **v3.1** (May 2025): Transitioned all core specifications to **open-source Antora HTML documentation** compiled directly from GitHub (`https://industrialdigitaltwin.io/aas-specifications/`). Added `Role` to `AssetKind`.
- **v3.2 / IDTA Release 26-01** (**July 21, 2026**): Major DPP-readiness cycle adding `Batch` to `AssetKind`, introducing **Part 3b (`IDTA-01003-b` Measurement Units)**, aligning with `EN 18223:2026` / Identification Link discovery, and publishing `IDTA-01002 v3.2.1` on **December 2, 2026**.

Verified directly against `admin-shell-io` GitHub releases on **2026-12-05**:

| Spec ID | Part & Official Title | Latest Release Tag | Release Date | Previous Notable Tag(s) | GitHub Repository URL | Citation Key |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IDTA-01001** | Part 1: Metamodel | **`v3.2.0`** (`IDTA-01001-3-2-0`) | **2026-07-21** | `v3.1.2` (2025-11-10), `v3.1.1` (2025-08-01), `v3.1.0` (May 2025), `v3.0` (Apr 2023) | `https://github.com/admin-shell-io/aas-specs-metamodel` | `[spec-idta-01001]` |
| **IDTA-01002** | Part 2: Application Programming Interfaces (APIs) | **`v3.2.1`** (`IDTA-01002-3-2-1`) | **2026-12-02** | `v3.2.0` (2026-07-21), `v3.1.3` (2026-07-06) | `https://github.com/admin-shell-io/aas-specs-api` | `[spec-idta-01002]` |
| **IDTA-01003-a** | Part 3a: Data Specification – IEC 61360 | **`v3.1.1`** (`IDTA-01003-a-3-1-1`) | **2025-08-01** | `v3.1.0` (2025-05-27) | `https://github.com/admin-shell-io/aas-specs-iec61360` | `[spec-idta-01003a]` |
| **IDTA-01003-b** | Part 3b: Data Specification – Measurement Units | **`v3.0.0`** (`IDTA-01003-b-3-0-0`) | **2026-07-21** | *(new in Release 26-01!)* | `https://github.com/admin-shell-io/aas-specs-measurement-units` | `[spec-idta-01003b]` |
| **IDTA-01004** | Part 4: Security | **`v3.1.0`** (`IDTA-01004-3-1-0`) | **2026-07-21** | `v3.0.2` (2026-04-14), `v3.0.1` (2025-08-01) | `https://github.com/admin-shell-io/aas-specs-security` | `[spec-idta-01004]` |
| **IDTA-01005** | Part 5: Package File Format (AASX) | **`v3.2.0`** (`IDTA-01005-3-2-0`) | **2026-07-21** | `v3.1.0` (2025-05-27) | `https://github.com/admin-shell-io/aas-specs-aasx` | `[spec-idta-01005]` |

Compiled normative HTML portal: `https://industrialdigitaltwin.io/aas-specifications/` `[spec-idta-portal]` (IDTA downloads hub: `https://industrialdigitaltwin.org/en/content-hub/aasspecifications` `[spec-idta-hub]`).

### 4.2 Exact Technical Anatomy of an AAS (Correcting v1's "Header / Body" Simplification)

The 2025 v1 graphic depicted an AAS using the legacy conceptual metaphor **"Header (Unique ID) + Body (Composed of Submodels)"**. While pedagogically friendly, **Metamodel v3.x (`IDTA-01001`)** does *not* define `Header` or `Body` classes. Instead, an exchange container is rooted in an **`Environment`** holding three top-level collections `[spec-idta-01001]` `[spec-idta-portal]`:

```text
Environment
├── assetAdministrationShells: AssetAdministrationShell[]
│   ├── id                    (globally unique IRI/URI — Identifiable)
│   ├── idShort               (short human/path label — Referable)
│   ├── administration        (version, revision, creator, templateId; v3.2: creation/update metadata)
│   ├── derivedFrom           (optional Reference to parent/template AAS)
│   ├── assetInformation
│   │   ├── assetKind         (enum: Type | Instance | NotApplicable | Role [v3.1] | Batch [v3.2])
│   │   ├── globalAssetId     (globally unique URI/IRI of the represented asset, e.g. IEC 61406 ID Link)
│   │   ├── specificAssetIds  (domain-specific key-value pairs, e.g. serialNumber, partInstanceId)
│   │   ├── assetType         (optional reference to the corresponding asset type)
│   │   └── defaultThumbnail  (optional Resource pointing to preview image)
│   └── submodels             (Model References pointing to independent Submodel objects)
├── submodels: Submodel[]
│   ├── id                    (globally unique IRI/URI)
│   ├── idShort               (short identifier, e.g. "Nameplate", "CarbonFootprint")
│   ├── kind                  (ModellingKind: Template | Instance)
│   ├── semanticId            (Reference to external dictionary/template, e.g. ECLASS/IEC CDD IRDI or IDTA IRI)
│   └── submodelElements: SubmodelElement[]
└── conceptDescriptions: ConceptDescription[]
    └── embeddedDataSpecifications (e.g. DataSpecificationIec61360 per IDTA-01003-a)
```

*(Note: Because `AssetAdministrationShell.submodels` stores **References** rather than inline copies, a single `Submodel` can live on a separate server/repository in a federated dataspace.)*

#### `SubmodelElement` Subtypes in Metamodel v3.x

| Category | Concrete Subtypes | Core Role |
| :--- | :--- | :--- |
| **`DataElement` (leaf values)** | `Property`, `MultiLanguageProperty`, `Range`, `Blob`, `File`, `ReferenceElement` | Scalar typed values (`valueType` + optional `valueId`), localized strings, min/max ranges, inline binary data, external file URI references, and cross-references. |
| **Containers** | `SubmodelElementCollection`, `SubmodelElementList` | Unordered set (`Collection`) or strictly ordered list (`List`, added in v3.0) of nested `SubmodelElement`s. |
| **Relationships** | `RelationshipElement`, `AnnotatedRelationshipElement` | Directed link between two referable elements, optionally annotated with extra `DataElement`s. |
| **Structure / Asset Nodes** | `Entity` | Represents a sub-asset (`CoManagedEntity` or `SelfManagedEntity`) inside a hierarchical BoM or assembly. |
| **Behavior / Events** | `Operation`, `Capability`, `BasicEventElement` | Invocable routines (`input`/`output`/`inoutput` variables), implementation-independent asset capabilities, and asynchronous event notifications. |

#### Evolution of `AssetKind` Enumeration Across v3.x

| `AssetKind` Value | Introduced In | Meaning & Practical Use Case |
| :--- | :--- | :--- |
| `Type` | v3.0 *(and earlier)* | Product family, blueprint, catalog model, or machine type (engineering/design phase). |
| `Instance` | v3.0 *(and earlier)* | Concrete physical asset or serialized product unit (operations/field phase). |
| `NotApplicable` | v3.0 | Assets where the type/instance distinction does not apply. |
| `Role` | **v3.1** (May 2025) | Functional role or engineering placeholder prior to assigning a concrete article/type. |
| `Batch` | **v3.2** (July 2026) | Specific production batch/lot — directly supporting **EU DPP** & **EN 18219 / EN 18223:2026** granularity alongside `IEC 61406-2`. |

### 4.3 Published IDTA Submodel Templates (`IDTA 02xxx`)

**Total Count (Verified `2026-12-05`):**
- Official GitHub repository (`admin-shell-io/submodel-templates/tree/main/published`) contains **56 published top-level template directories**, spanning **58 unique `IDTA 02xxx` base identifiers** and **116 specification PDFs** across version histories and multi-part suites (note: multi-part families such as the 7-part Digital Battery Passport `IDTA 02035-1..7` and 4-part Safety Instrumented Functions `02064/02079/02096/02097` live inside grouped top-level folders) `[spec-idta-submodels-repo]`.
- Including **in-development / registered draft** proposals across IDTA's roadmap, IDTA tracks **80–100+ total submodel template work items** `[spec-idta-submodels-hub]`.

#### High-Impact Verified Published Submodel Templates

*(Note: "Latest Major.Minor" reflects the normative specification version; "GitHub Patch Dir" reflects maintenance/bug-fix folders present under `admin-shell-io/submodel-templates/published/` as of `2026-12-05`. Base repository link for all rows: `https://github.com/admin-shell-io/submodel-templates/tree/main/published`.)*

| IDTA Number | Official Submodel Template Title | Latest Major.Minor (GitHub Patch Dir) | Notable Published Date | Lifecycle / Domain Role | EU DPP / Regulatory Relevance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **IDTA 02001** | Module Type Package (MTP) Data into AAS | `1.0` (`1/0/3`) | `[UNVERIFIED: exact day]` | Process industry modular automation (NAMUR / VDI/VDE/NAMUR 2658) | Low (OT engineering) |
| **IDTA 02002** | Contact Information | `1.0` (`1/0/4`) | 2022-05-24 (v1.0) | Standardized manufacturer / operator contact block (reused by Nameplate) | High (ESPR economic operator ID) |
| **IDTA 02003** | Generic Frame for Technical Data for Industrial Equipment in Manufacturing | **`2.0`** (`2/0/4` schema; `2/0/2` PDF) | **2025-03-26** (v2.0) | Core structured technical properties using ECLASS / IEC CDD semantics | High (v1 graphic lacked ID number!) |
| **IDTA 02004** | Handover Documentation | **`2.0`** (`2/0/4` schema; `2/0/2` PDF) | **2025-06-11** (v2.0) | VDI 2770-aligned digital manuals, certificates & compliance docs | High (manuals, declarations) |
| **IDTA 02005** | Provision of Simulation Models | **`1.1`** (`1/1/2`) | **2026-03-25** (v1.1) | Metadata & files for FMI/FMU, CAD/CAE & behavioral simulation models | Medium (design & virtual commissioning) |
| **IDTA 02006** | Digital Nameplate for Industrial Equipment | **`3.0`** (`3/0/3` schema; `3/0/2` PDF; `3.0.1` PDF Oct 2025) | Nov 2024 (v3.0); **2025-10-14** (v3.0.1) `[spec-idta-02006-pdf]` | Mandatory identification nameplate paired with `IEC 61406` QR links | **Critical** (core DPP identity anchor) |
| **IDTA 02007** | Nameplate for Software in Manufacturing | `1.0` (`1/0/3`) | `[UNVERIFIED: exact day]` | Identification, version & provenance metadata for industrial software | **High** (EU CRA / PDE compliance) |
| **IDTA 02008** | Time Series Data | `1.1` (`1/1/3`) | March 2023 (v1.1) | Internal, external, or linked time-series telemetry records | Medium (EU Data Act IoT access) |
| **IDTA 02009** | OPC UA Server Datasheet | `1.0` (`1/0/2`) | `[UNVERIFIED: exact day]` | Describes OPC UA server endpoints & capabilities | Low (IT/OT integration) |
| **IDTA 02010** | Service Request Notification | `1.0` (`1/0/3`) | 2023-10-04 (v1.0) | Standardized cross-company service & maintenance tickets | Medium (repairability / service) |
| **IDTA 02011** | Hierarchical Structures enabling Bills of Material (BoM) | `1.1` (`1/1/4`) | 2023-04-17 (v1.0) | Archetypes (`Full`, `OneDown`, `OneUp`) for nested asset/system BoMs | High (multi-tier PCF / circularity) |
| **IDTA 02011-1** | BoM Extension based on IEC 81346 | **`1.0`** (`1/0/3`) | **2025-08-04** | Reference designation systems for functional/product/location trees | Medium (plant engineering) |
| **IDTA 02012** | Information Model for P&I Diagrams based on DEXPI Standard | `1.0` (`1/0/2`) | `[UNVERIFIED: exact day]` | Process industry P&ID exchange via DEXPI | Low (process engineering) |
| **IDTA 02013** | Reliability | `1.0` (`1/0/3`) | 2022-11-18 (v1.0) | MTTF, MTBF & quantitative reliability metrics | High (ESPR durability) |
| **IDTA 02014** | Functional Safety for Safety-Relevant Devices | `1.0` (`1/0/3`) | 2022-11-18 (v1.0) | Safety integrity levels (SIL/PL) & safety parameters | Medium (machinery compliance) |
| **IDTA 02015 / 02016** | Control Component Type / Control Component Instance | **`2.0`** (`2/0/3` & `2/0/2`) | `[UNVERIFIED: exact v2.0 day]` | Service-oriented control interface split by Type vs. Instance | Low (automation runtime) |
| **IDTA 02017** | Asset Interfaces Description (AID) | **`1.2`** (`1/2/1`) | 2024 (v1.0); 2026 (v1.2) | W3C WoT-aligned live OT/IT endpoint description (HTTP, MQTT, OPC UA, Modbus) | Medium (live data access) |
| **IDTA 02018** | Maintenance Instructions | `1.0` (`1/0/2`) | `[UNVERIFIED: exact day]` | Structured maintenance plans & procedures | High (ESPR repairability) |
| **IDTA 02020** | Capability Description | `1.0` (`1/0/2`) | `[UNVERIFIED: exact day]` | Implementation-independent asset production capabilities | Low (modular manufacturing) |
| **IDTA 02022** | Wireless Communication | `1.0` (`1/0/3`) | `[UNVERIFIED: exact day]` | Radio/wireless parameters & compliance attributes | Medium (radio/RED compliance) |
| **IDTA 02023** | Carbon Footprint | **`1.0`** (`1/0/3`) | **2025-03-25** (v1.0; v0.9 Nov 2023) `[spec-idta-02023-pdf]` | Product Carbon Footprint (PCF) & Transport Carbon Footprint (TCF) — core of PCF@Control Cabinet | **Critical** (v1 graphic lacked ID!) |
| **IDTA 02026** | Provision of 3D Models | `1.0` (`1/0/3`) | `[UNVERIFIED: exact day]` | Standardized 3D geometry model provision & metadata | Low (engineering / visualization) |
| **IDTA 02027** | Asset Interfaces Mapping Configuration (AIMC) *(Note: **NOT** `IDTA 02024`!)* | **`2.0`** (`2/0/1`) | 2024-06-14 (v1.0); 2026 (v2.0) | Declarative mapping linking live AID (`02017`) interface values to AAS `SubmodelElement`s | Medium (automated twin sync) |
| **IDTA 02029-1** | Sensor 4.0 – Part 1: Measurement Value | `1.0` (`1/0/2`) | `[UNVERIFIED: exact day]` | Hardware-independent live sensor measurement values, units & timestamps | Medium (IoT / Data Act) |
| **IDTA 02031-1 / -2** | Process Parameters – Part 1: Type / Part 2: Instance | `1.0` | `[UNVERIFIED: exact day]` | Planned input vs. executed historical manufacturing process parameters | Medium (traceability) |
| **IDTA 02032** | Inspection Documents of Steel Products | `1.0` (`1/0/1`) | `[UNVERIFIED: exact day]` | Digital quality/mill test certificates for steel products | **High** (ESPR priority #1: iron & steel!) |
| **IDTA 02035-1..7** | **Digital Battery Passport (DBP)** *(7-part suite + IDTA/Catena-X Guideline)* | **`1.0`** (`1/0/1` – `1/0/2`) | **Early 2026** (updated Oct 2026) `[spec-idta-02035-2-pdf]` | Parts: `-1` Nameplate, `-2` Handover Doc, `-3` PCF, `-4` Technical Data, `-5` Product Condition, `-6` Material Composition, `-7` Circularity. Jointly aligned with **Catena-X**, **Battery Pass** & **`DIN DKE SPEC 99100`**. | **Critical** (EU Reg. 2023/1542 deadline **2027-02-18**!) |
| **IDTA 02036** | Product Change Notifications (PCN) | `1.0` (`1/0/1`) | `[UNVERIFIED: exact day]` | Standardized engineering & lifecycle product change notifications | High (lifecycle / supply chain) |
| **IDTA 02048** | Predictive Maintenance | **`1.0`** (`1/0/1`) | `[UNVERIFIED: exact day]` | Predictive health & maintenance indicators | Medium (operations / lifetime extension) |
| **IDTA 02058 / 02059 / 02060** | AI Dataset (`02058`), AI Deployment (`02059`), AI Model Nameplate (`02060`) | **`1.0`** (`1/0/2`) | **2026** `[UNVERIFIED: exact day]` | Standardizes industrial AI assets, training datasets, deployment specs & model identity | **High** (Industrial AI / EU AI Act alignment) |
| **IDTA 02064 / 02097 / 02079 / 02096** | Safety Instrumented Functions (Parts 1–4) | `1.0` | `[UNVERIFIED: exact day]` | Part 1 SIF (`02064`), Part 2 SIS (`02097`), Part 3 SIS Device (`02079`), Part 4 EUC (`02096`) | Low (process safety) |
| **IDTA 02076** | Energy Flexibility Data Model | `1.0` (`1/0/3`) | `[UNVERIFIED: exact day]` | Describes factory energy flexibility potentials for grid/market integration | Medium (Energy Data-X / grid) |
| **IDTA 02099-1** | **Digital Product Passport – Part 1** | **`1.0`** (`1/0/2`) | **2026** (updated Oct 2026) | Horizontal AAS submodel template specifically for the EU Digital Product Passport | **Critical** (ESPR `(EU) 2024/1781`) |

> **Numbering Correction Flag:** `IDTA 02024` is **not** *Asset Interfaces Mapping Configuration* (which is officially **`IDTA 02027`**). `IDTA 02024` was referenced in draft material for *Material Integration* and is not currently among the 58 published `02xxx` base numbers in `admin-shell-io/submodel-templates/published/`.

### 4.4 Lifecycle Synchronization: Type → Batch → Instance & Circularity (Sidebar C)

Rooted in **IEC 62890:2020** (*Life-cycle-management for systems and components*, pub. `2020-07-22`) `[std-iec-62890]` and expanded by **AAS Metamodel v3.1 / v3.2** `AssetKind` `[spec-idta-01001]`, digital twin synchronization is no longer a simple two-state loop (*Type ↔ Instance*). In late 2026 it spans **five integrated lifecycle phases**:

| Phase | Lifecycle Label | Primary AAS `AssetKind` | Representative Submodel Templates | Direction & Synchronization Flow |
| :--- | :--- | :--- | :--- | :--- |
| **1. Engineering & Design** | *As-Designed / Functional Role* | **`Role`** *(v3.1)* → **`Type`** | `02003` Technical Data, `02005` Simulation Models, `02011` BoM, `02015` Control Component Type, `02020` Capability, `02026` 3D Models | Placeholder requirements (`Role`) resolve into catalog blueprints (`Type`) published by component/machine OEMs. |
| **2. Production Lot / Manufacturing** | *As-Planned / As-Manufactured Lot* | **`Batch`** *(new in v3.2!)* | `02031-1/-2` Process Parameters (Type/Instance), `02032` Steel Inspection Docs, `02023` Carbon Footprint | Batch-level quality, chemistry & PCF certificates inherit from `Type` (`derivedFrom`) and satisfy ESPR/DPP batch granularity (`EN 18219:2026`, `IEC 61406-2`). |
| **3. Commissioning & Handover** | *As-Built* | **`Instance`** | `02006` Digital Nameplate (`IEC 61406` QR), `02004` Handover Documentation, `02007` Software Nameplate, `02016` Control Component Instance | Serialized physical product receives unique `globalAssetId`; static documentation & type specs are linked to the serialized `Instance`. |
| **4. Operations & Maintenance** | *As-Maintained / In-Service* | **`Instance`** *(feedback → **`Type`**)* | `02008` Time Series Data, `02010` Service Request, `02013` Reliability, `02017` AID, `02027` AIMC, `02036` PCN, `02048` Predictive Maintenance | Live OT telemetry, anomalies, firmware patches & service events update the `Instance` twin and **feed back** to engineering to refine the next-generation `Type` design (closing the RAMI 4.0 / IEC 62890 loop). |
| **5. End-of-Life & Circularity** | *Decommissioning / Second Life / Recycling* | **`Instance`** *(persistent archive)* | `02035-5..7` Battery Condition / Materials / Circularity, `02080` Plastic Waste Material Data, `02099-1` DPP Part 1 | Enables remanufacturing, battery second-life assessment, disassembly & material recovery; long-term persistence governed by **EN 18221:2026** & ESPR. |

---

## 5. v1 (2025 Graphic) → v2 (2026) Corrections & Delta Highlights

| # | Area | What v1 (2025 Graphic) Showed | Verified 2026 Correction / Update | Severity |
| :--- | :--- | :--- | :--- | :--- |
| **D-01** | Layer 1 — Ministries | **BMWK** (*Federal Ministry for Economic Affairs and Climate Action*) | Renamed **BMWE** (*Federal Ministry for Economic Affairs and Energy*) on **2025-05-06** (`BGBl. 2025 I Nr. 131`). | **High (Stale)** |
| **D-02** | Layer 1 — Ministries | **BMBF** (*Federal Ministry of Education and Research*) | Renamed **BMFTR** (*Federal Ministry of Research, Technology and Space*) on **2025-05-06**. | **High (Stale)** |
| **D-03** | Layer 1 — Ministries | Omitted digital ministry | Add **BMDS** (*Federal Ministry for Digital Transformation and Government Modernisation*), created **2025-05-06**, covering cross-cutting digital sovereignty, data ecosystems, EU Data Act & digital identity. | **High (Omission)** |
| **D-04** | Layer 1 — EU Regulation | No European regulations shown | Add EU regulatory bedrock driving adoption: **ESPR** `(EU) 2024/1781` + **CEN/CLC/JTC 24** (`EN 18216–18223:2026`, cited in **`(EU) 2026/1736`**), **Batteries Reg.** `(EU) 2023/1542` (**2027-02-18** passport), **Data Act** `(EU) 2023/2854` (**2025-09-12**), **CRA** `(EU) 2024/2847`. | **Critical (Omission)** |
| **D-05** | Layer 1 — RAMI 4.0 | Generic `RAMI 4.0` cube, no standard citation | Cite **`DIN SPEC 91345:2016-04`** and note **`IEC PAS 63088:2017` was withdrawn on 2024-09-27**. | **Medium (Precision)** |
| **D-06** | Layer 1 — IEC / ISO Logos | Generic `IEC 63278` (no parts) and bare `ISO` logo (no number!) | Break out **`IEC 63278-1:2023`** & **`IEC 63278-4:2026`** (pub. 2026-09-17; Parts 2/3/5 in prep); specify **`ISO 23247-1..4:2021`**, **`-5:2026`** & **`-6:2026`** and explain complementary relationship. | **High (Incomplete)** |
| **D-07** | Layer 1 — Missing Standards | QR codes drawn on Layer 4 ("Digital Nameplate"), but no ID Link / lifecycle / national SDO standards shown | Add **`IEC 61406-1:2022` & `-2:2024`** (Identification Link), **`IEC 62890:2020`** (lifecycle), **`DIN DKE SPEC 99100:2025-02`** (battery passport), and **DIN / DKE / SCI 4.0**. | **High (Omission)** |
| **D-08** | Layer 1 — Semantics | No semantic dictionaries shown | Add **ECLASS** (**Release 17.0**, 2026-11-30; `ISO 13584-42`) & **IEC CDD** (`IEC 61360`) + **IRDI** powering AAS `semanticId`. | **Critical (Omission)** |
| **D-09** | Layer 2 — Step 2 Copy | `"IDTA creates the standard (AAS) so machines can speak."` | Clarify nuance: **AAS was incubated by Plattform I4.0**; **IDTA** develops open industry specifications (`IDTA-01xxx`, `02xxx`) & submodel templates and feeds them into formal IEC standardization (`IEC TC 65 / WG 24`). Also update IDTA scale to **142 listed members** (up from 23 founders: VDMA, ZVEI, **Bitkom** + 20 companies). | **Medium (Accuracy)** |
| **D-10** | Layer 2 — ZVEI Subtitle | `ZVEI — Electronics` | Update to **Electro & Digital Industry** (rebranded in 2021 to *Verband der Elektro- und Digitalindustrie*). | **Low (Stale)** |
| **D-11** | Layer 2 — OPC Foundation | `OPC Foundation (Transport Layer)` | **Technical correction:** OPC UA (`IEC 62541`) is *not* just a transport layer — it is an **information-modeling, security & communication architecture** bridging AAS via **OPC 30270 (I4AAS)**, **umati**, and **OPC UA FX**. | **High (Inaccuracy)** |
| **D-12** | Sidebar B — AAS Anatomy | Legacy simplified `Header` / `Body` diagram; missing spec version & IDTA numbers for PCF & Technical Data | Map to actual **Metamodel v3.2 (`IDTA-01001-3-2-0`)**: `Environment` → `AssetAdministrationShell` (`assetInformation`, `submodels` refs) + `Submodel` (`semanticId`, `SubmodelElement`s) + `ConceptDescription`. Add exact IDs: **`IDTA 02006`** (v3.0), **`IDTA 02023`** (v1.0), **`IDTA 02003`** (v2.0), plus **`IDTA 02035`** (Battery Passport) & **`IDTA 02099-1`** (DPP Part 1). Note **56 published template directories** (`58` unique `02xxx` base numbers). | **High (Precision)** |
| **D-13** | Sidebar B — Submodel ID Check | *(Internal draft check)* Tentative attribution of AIMC to `IDTA 02024` | Verified **`IDTA 02027`** is *Asset Interfaces Mapping Configuration (AIMC)* (v2.0). Do **not** cite `IDTA 02024` as AIMC. | **Medium (Prevented Error)** |
| **D-14** | Sidebar C — Lifecycle | Simple two-state `Type ↔ Instance` loop, no standard citation | Anchor in **`IEC 62890:2020`**; reflect v3.1 **`Role`** & v3.2 **`Batch`** `AssetKind` values plus **End-of-Life / Circularity & DPP persistence (`EN 18221:2026`)**. | **Medium (Enhancement)** |

---

## 6. Canonical Citation Registry

All citations accessed and verified on **`2026-12-05`**. Keys follow deterministic prefixes (`gov-`, `eu-`, `std-`, `sem-`, `liaison-`, `spec-`) compatible with `schemas/citations.schema.json`.

| Key | Type | Title | Author / Organization | Date / Year | Document ID / CELEX / BGBl | Exact Verified URL | Verification Note |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `gov-org-erlass-2025` | legislation | Organisationserlass des Bundeskanzlers vom 6. Mai 2025 | Bundeskanzler / Bundesministerium der Justiz (BGBl.) | 2025-05-06 | `BGBl. 2025 I Nr. 131` / `BAnz AT 12.05.2025 B2` | `https://www.recht.bund.de/bgbl/1/2025/131/VO.html` | Resolved via `search_web` grounding redirect; verified restructuring of BMWE, BMFTR, BMDS. |
| `gov-org-erlass-pdf` | report | Organisationserlass des Bundeskanzlers (Official PDF) | Die Bundesregierung | 2025-05-06 | `2025-05-06-organisationserlass` | `https://www.bundesregierung.de/resource/blob/992814/2345476/cdff731d8650c3ea9281853dedf46d2c/2025-05-06-organisationserlass-data.pdf` | Resolved directly from `bundesregierung.de` grounding redirect. |
| `gov-bmwe` | webpage | Federal Ministry for Economic Affairs and Energy (BMWE) — Official Portal | Bundesministerium für Wirtschaft und Energie (BMWE) | 2025–2026 | — | `https://www.bmwe.de/` | Verified HTTP 200; English portal at `bundeswirtschaftsministerium.de` confirmed via `search_web` (automated bot check on HEAD). |
| `gov-bmftr` | webpage | Federal Ministry of Research, Technology and Space (BMFTR) — Official Portal | Bundesministerium für Forschung, Technologie und Raumfahrt (BMFTR) | 2025–2026 | — | `https://www.bmftr.bund.de/` | Verified via `search_web` (`site:bmftr.bund.de`); HEAD returns HTTP 400 to script clients. |
| `gov-bmds` | webpage | Federal Ministry for Digital Transformation and Government Modernisation (BMDS) | Bundesministerium für Digitales und Staatsmodernisierung (BMDS) | 2025–2026 | — | `https://bmds.bund.de/en/` | Resolved from `bund.de` grounding redirect; HEAD returns HTTP 400 to script clients. |
| `gov-pi40` | webpage | Plattform Industrie 4.0 — Official English Homepage | Plattform Industrie 4.0 (BMWE / BMFTR) | 2026 | — | `https://www.plattform-i40.de/IP/Navigation/EN/Home/home.html` | Verified via `search_web` (Radware bot check on automated HEAD). |
| `gov-pi40-idta-founding` | press_release | Weiche Schale, harter Kern – Gründung der Nutzerorganisation Industrial Digital Twin Association (IDTA) | Plattform Industrie 4.0 | 2020-09-24 | — | `https://www.plattform-i40.de/IP/Redaktion/DE/Pressemitteilungen/2020/2020-09-24-Weiche-Schale-harter-Kern_Gruendung-Nutzerorganisation.html` | Resolved from `plattform-i40.de` redirect; confirms founding on 23 September 2020. |
| `gov-sci40` | webpage | Standardization Council Industrie 4.0 (SCI 4.0) | DIN, DKE, Bitkom, VDMA, ZVEI | 2026 | — | `https://www.sci40.com/` | Verified HTTP 200. |
| `std-roadmap-i40-v5` | report | German Standardization Roadmap Industrie 4.0 — Version 5 | DIN / DKE / SCI 4.0 | 2023-04 | — | `https://www.dke.de/en/areas-of-work/industry/standardization-roadmap-industry-40` | Resolved from `dke.de` grounding redirect. |
| `eu-espr-2024` | legislation | Regulation (EU) 2024/1781 establishing a framework for the setting of ecodesign requirements for sustainable products (ESPR) | European Parliament and Council | 2024-06-13 (OJ: 2024-06-28) | `CELEX:32024R1781` | `https://eur-lex.europa.eu/eli/reg/2024/1781/oj/eng` | Verified HTTP 200 on EUR-Lex ELI endpoint. |
| `eu-espr-wp-2025` | report | Ecodesign for Sustainable Products and Energy Labelling Working Plan 2025–2030 | European Commission | 2025-04-16 | — | `https://green-forum.ec.europa.eu/news/2025-2030-working-plan-2025-07-11_en` | Resolved from `europa.eu` grounding redirect. |
| `eu-dpp-2026-1736` | legislation | Commission Implementing Decision (EU) 2026/1736 on harmonised standards for the digital product passport drafted in support of Regulation (EU) 2024/1781 | European Commission | 2026-07-14 (OJ: 2026-07-15) | `CELEX:32026D1736` / `OJ:L_202601736` | `https://eur-lex.europa.eu/eli/dec_impl/2026/1736/oj/eng` | Verified HTTP 200 on EUR-Lex ELI endpoint; PDF also resolved at `OJ:L_202601736`. |
| `eu-battery-reg-2023` | legislation | Regulation (EU) 2023/1542 concerning batteries and waste batteries | European Parliament and Council | 2023-07-28 | `CELEX:32023R1542` (OJ L 191) | `https://eur-lex.europa.eu/eli/reg/2023/1542/oj/eng` | Verified HTTP 200 on EUR-Lex ELI endpoint. |
| `eu-data-act-2023` | legislation | Regulation (EU) 2023/2854 on harmonised rules on fair access to and use of data (Data Act) | European Parliament and Council | 2023-12-22 | `CELEX:32023R2854` | `https://eur-lex.europa.eu/eli/reg/2023/2854/oj/eng` | Verified HTTP 200 on EUR-Lex ELI endpoint. |
| `eu-cra-2024` | legislation | Regulation (EU) 2024/2847 on horizontal cybersecurity requirements for products with digital elements (Cyber Resilience Act) | European Parliament and Council | 2024-11-20 | `CELEX:32024R2847` | `https://eur-lex.europa.eu/eli/reg/2024/2847/oj/eng` | Verified HTTP 200 on EUR-Lex ELI endpoint. |
| `std-jtc24-dpp` | webpage | CEN & CENELEC — Labelling, Traceability & Digital Product Passport (CEN/CLC/JTC 24) | CEN / CENELEC | 2026 | Mandate `M/604` | `https://www.cencenelec.eu/areas-of-work/cen-cenelec-topics/ecodesign-labelling-and-traceability-of-products/labelling-and-traceability-of-products/` | Resolved from `cencenelec.eu` grounding redirect. |
| `std-din-spec-91345` | standard | DIN SPEC 91345:2016-04 — Reference Architecture Model Industrie 4.0 (RAMI4.0) | DIN (Deutsches Institut für Normung) | 2016-04-20 | `DIN SPEC 91345:2016-04` | `https://www.dinmedia.de/en/technical-rule/din-spec-91345/250940128` | Resolved from `dinmedia.de` grounding redirect. |
| `std-iec-pas-63088` | standard | IEC PAS 63088:2017 — Smart manufacturing – Reference architecture model industry 4.0 (RAMI4.0) [Withdrawn 2024-09-27] | IEC (TC 65) | 2017-03-07 | `IEC PAS 63088:2017` | `https://webstore.iec.ch/en/publication/30082` | Resolved from `iec.ch` redirect; confirmed withdrawn 2024-09-27. |
| `std-iec-63278-1` | standard | IEC 63278-1:2023 — Asset administration shell for industrial applications – Part 1: Asset Administration Shell structure | IEC (TC 65 / WG 24) | 2023-12-14 | `IEC 63278-1:2023` | `https://webstore.iec.ch/en/publication/65628` | Resolved from `iec.ch` grounding redirect. |
| `std-iec-63278-4` | standard | IEC 63278-4:2026 — Asset administration shell for industrial applications – Part 4: Applications of Asset Administration Shell | IEC (TC 65 / WG 24) | 2026-09-17 | `IEC 63278-4:2026` | `https://webstore.iec.ch/en/publication/83593` | Resolved from `iec.ch` grounding redirect. |
| `std-iso-23247-1` | standard | ISO 23247-1:2021 — Automation systems and integration — Digital twin framework for manufacturing — Part 1: Overview and general principles | ISO (TC 184 / SC 4) | 2021-10 | `ISO 23247-1:2021` | `https://www.dinmedia.de/en/standard/iso-23247-1/347264480` | Resolved from `dinmedia.de` grounding redirect; committee verified at `iso.org/committee/54134.html`. |
| `std-iso-23247-2` | standard | ISO/TC 184 Committee Page (ISO 23247-1..4:2021) | ISO (TC 184 / SC 4) | 2021-10 | `ISO 23247:2021` | `https://www.iso.org/committee/54134.html` | Direct URL from `search_web` ISO result. |
| `std-iso-23247-5` | standard | ISO 23247-5:2026 — Digital twin framework for manufacturing — Part 5: Digital thread for digital twin | ISO (TC 184 / SC 4) | 2026-06-24 | `ISO 23247-5:2026` | `https://standards.iteh.ai/catalog/standards/iso/d17087ab-9836-40e5-a6a4-7f4b9de6565b/iso-23247-5-2026` | Resolved from `iteh.ai` grounding redirect. |
| `std-iso-23247-6` | standard | ISO 23247-6:2026 — Digital twin framework for manufacturing — Part 6: Digital twin composition | ISO (TC 184 / SC 4) | 2026-07-14 | `ISO 23247-6:2026` | `https://standards.iteh.ai/catalog/standards/iso/cf8cd11a-7f33-4a82-af4d-5425c18fb0d9/iso-23247-6-2026` | Resolved from `iteh.ai` grounding redirect. |
| `std-iec-61406-1` | standard | IEC 61406-1:2022 — Identification link – Part 1: General requirements | IEC | 2022-09-15 | `IEC 61406-1:2022` | `https://webstore.iec.ch/en/publication/67673` | Resolved from `iec.ch` grounding redirect. |
| `std-iec-61406-2` | standard | IEC 61406-2:2024 — Identification link – Part 2: Types/models, lots/batches, items and characteristics | IEC | 2024-05-08 | `IEC 61406-2:2024` | `https://webstore.iec.ch/en/publication/77973` | Resolved from `iec.ch` redirect; exact title cross-verified. |
| `std-iec-62890` | standard | IEC 62890:2020 — Industrial-process measurement, control and automation – Life-cycle-management for systems and components | IEC | 2020-07-22 | `IEC 62890:2020` | `https://webstore.iec.ch/en/publication/30583` | Resolved from `iec.ch` grounding redirect. |
| `std-din-dke-99100` | standard | DIN DKE SPEC 99100:2025-02 — Requirements for data attributes of the battery passport | DIN / DKE | 2025-02 | `DIN DKE SPEC 99100:2025-02` | `https://www.dinmedia.de/en/technical-rule/din-dke-spec-99100/385692321` | Resolved from `dinmedia.de` grounding redirect. |
| `std-iso-13584-42` | standard | ISO 13584-42:2010 — Parts library – Part 42: Description methodology: Methodology for structuring parts families | ISO (TC 184 / SC 4) | 2010-12-08 | `ISO 13584-42:2010` | `https://standards.iteh.ai/catalog/standards/iso/c88f80d0-f8f5-427d-8694-5772fee824c6/iso-13584-42-2010` | Resolved from `iteh.ai` grounding redirect. |
| `std-iec-61360-2` | standard | IEC 61360-2:2012 — Standard data element types with associated classification scheme – Part 2: EXPRESS dictionary schema | IEC (SC 3D) | 2012-10-02 | `IEC 61360-2:2012` (Ed. 3.0) | `https://webstore.iec.ch/en/publication/19710` | Resolved from `iec.ch` grounding redirect (Part 1 Ed. 4.0 July 2017 verified via `search_web`). |
| `std-iec-62541-1` | standard | IEC TR 62541-1:2020 — OPC Unified Architecture – Part 1: Overview and concepts | IEC | 2020-11-18 | `IEC TR 62541-1:2020` (Ed. 3.0) | `https://webstore.iec.ch/en/publication/61109` | Resolved from `iec.ch` grounding redirect. |
| `std-opc-30270` | standard | OPC 30270 — OPC UA for Asset Administration Shell (I4AAS), Version 1.00 | OPC Foundation, VDMA, ZVEI, IDTA | 2021-06-04 | `OPC 30270 v1.00` | `https://reference.opcfoundation.org/specs/OPC-30270` | Resolved from `opcfoundation.org` redirect; online docs at `https://reference.opcfoundation.org/I4AAS/v100/docs/`. |
| `sem-eclass-home` | webpage | ECLASS Standard — Official Portal | ECLASS e.V. | 2026 | — | `https://eclass.eu/en` | Verified HTTP 200. |
| `sem-eclass-releases` | webpage | ECLASS Releases (including Release 17.0, published November 30, 2026) | ECLASS e.V. | 2026-11-30 | `ECLASS 17.0` | `https://eclass.eu/en/eclass-standard/releases` | Resolved from `eclass.eu` grounding redirect. |
| `sem-iec-cdd` | database | IEC Common Data Dictionary (IEC CDD) | IEC (SC 3D) | 2026 | — | `https://cdd.iec.ch/` | Confirmed via `search_web` (HEAD returns 403 to script clients). |
| `gov-din` | webpage | DIN — German Institute for Standardization | DIN e.V. | 2026 | — | `https://www.din.de/en` | Verified HTTP 200. |
| `gov-dke` | webpage | DKE — German Commission for Electrical, Electronic & Information Technologies | DKE / VDE | 2026 | — | `https://www.dke.de/en` | Verified HTTP 200. |
| `gov-idta-home` | webpage | Industrial Digital Twin Association (IDTA) — Homepage | IDTA e.V. | 2026 | — | `https://industrialdigitaltwin.org/en/` | Verified HTTP 200. |
| `gov-idta-imprint` | webpage | IDTA Legal Notice / Imprint (VR 16747, Frankfurt am Main) | IDTA e.V. | 2026 | `VR 16747` | `https://industrialdigitaltwin.org/en/imprint` | Verified HTTP 200; directly inspected address & registry entry. |
| `gov-idta-members` | webpage | IDTA Members & Partners Directory | IDTA e.V. | 2026-12-05 | — | `https://industrialdigitaltwin.org/en/about-idta/members-idta` | Verified HTTP 200; counted 142 member logos + 17 partner logos on live page on 2026-12-05. |
| `gov-idta-achema` | presentation | Standardising Industrial Digital Twin (IDTA ACHEMA Press Conference — 115 members / 17 nations milestone) | Meik Billmann / IDTA (hosted by R. STAHL) | 2024 | — | `https://r-stahl.com/fileadmin/user_upload/mitarbeiter/01_DE/01_Home/03_Branchen/08_Innovationen/12_Digitales_Typenschild/Pressekonferenz_ACHEMA/Standardising_Industrial_Digital_Twin_Meik_Billmann_IDTA.pdf` | Resolved from `r-stahl.com` redirect; cited as historical milestone alongside live 142-member directory. |
| `gov-idta-agm-2026` | press_release | IDTA General Meeting Re-elects Executive Board | IDTA e.V. | 2026-06-17 | — | `https://industrialdigitaltwin.org/en/news-dates/idta-general-meeting-re-elects-executive-board-7695` | Verified HTTP 200; inspected live text confirming 13-member board elected 2026-06-12. |
| `gov-idta-hubs` | webpage | IDTA International Hubs | IDTA e.V. | 2026 | — | `https://industrialdigitaltwin.org/en/about-idta/internationalhubs` | Verified HTTP 200; confirmed GIMELEC, Innovalia, Plattform I4.0 Austria, Clemson University. |
| `gov-zvei` | webpage | ZVEI — Electro and Digital Industry Association | ZVEI e. V. | 2026 | — | `https://www.zvei.org/en/` | Verified HTTP 200. |
| `gov-zvei-idta-founding` | press_release | User organization "Industrial Digital Twin Association" founded | ZVEI e. V. | 2020-09 | — | `https://www.zvei.org/en/subjects/user-organization-industrial-digital-twin-association-founded` | Verified HTTP 200; verbatim check confirmed Bitkom + VDMA + ZVEI + 20 companies. |
| `gov-zvei-pcf` | webpage | ZVEI-Show-Case PCF@Control Cabinet | ZVEI e. V. | 2025–2026 | — | `https://www.zvei.org/en/subjects/zvei-show-case-pcfcontrolcabinet` | Resolved from `zvei.org` grounding redirect. |
| `gov-vdma` | webpage | VDMA — Mechanical Engineering Industry Association | VDMA e.V. | 2026 | — | `https://www.vdma.eu/de/` | Verified HTTP 200 (`vdma.org` redirects here). |
| `gov-umati` | webpage | umati — universal machine tool interface | VDMA / umati | 2026 | — | `https://umati.org/` | Verified HTTP 200. |
| `gov-bitkom` | webpage | Bitkom — Germany's Digital Association (English) | Bitkom e.V. | 2026 | — | `https://www.bitkom.org/EN` | Verified HTTP 200. |
| `gov-opc-fx` | webpage | OPC UA FX (Field eXchange) | OPC Foundation | 2026 | — | `https://opcfoundation.org/about/opc-technologies/opc-ua/fx/` | Verified via `search_web` (HEAD returns 403 to script clients). |
| `liaison-dtc-idta` | press_release | Digital Twin Consortium & IDTA Liaison Announcement | Digital Twin Consortium | 2021-12-02 | — | `https://www.digitaltwinconsortium.org/press-room/12-02-21/` | Resolved from `digitaltwinconsortium.org` grounding redirect. |
| `liaison-smartfactory` | webpage | Technologie-Initiative SmartFactory KL e.V. | SmartFactory-KL | 2026 | — | `https://smartfactory.de/` | Verified HTTP 200. |
| `liaison-lni40` | webpage | Labs Network Industrie 4.0 e.V. (LNI 4.0) | LNI 4.0 | 2026 | — | `https://lni40.de/?lang=en` | Verified HTTP 200. |
| `liaison-rri` | webpage | Robot Revolution & Industrial IoT Initiative (RRI) — English | RRI (Japan) | 2026 | — | `https://www.jmfrri.gr.jp/english/` | Verified HTTP 200. |
| `liaison-pi40-rri` | press_release | 10 Years of Cooperation: Plattform Industrie 4.0 & RRI | Plattform Industrie 4.0 | 2025 | — | `https://www.plattform-i40.de/IP/Redaktion/EN/PressReleases/2025/10yPI40RRI_e.html` | Resolved from `plattform-i40.de` grounding redirect. |
| `liaison-cesmii` | webpage | CESMII — The Smart Manufacturing Institute | CESMII | 2026 | — | `https://www.cesmii.org/` | Verified via `search_web` (HEAD returns 403 to script clients). |
| `spec-idta-portal` | documentation | Official HTML Specification Portal for the Asset Administration Shell | IDTA e.V. | 2026 | — | `https://industrialdigitaltwin.io/aas-specifications/` | Verified HTTP 200. |
| `spec-idta-hub` | webpage | IDTA Content Hub — AAS Specifications | IDTA e.V. | 2026 | — | `https://industrialdigitaltwin.org/en/content-hub/aasspecifications` | Verified HTTP 200. |
| `spec-idta-submodels-hub` | webpage | IDTA Content Hub — AAS Submodels | IDTA e.V. | 2026 | — | `https://industrialdigitaltwin.org/en/content-hub/submodels` | Verified HTTP 200. |
| `spec-idta-01001` | specification | Specification of the Asset Administration Shell Part 1: Metamodel (`v3.2.0`) | IDTA (`admin-shell-io`) | 2026-07-21 | `IDTA-01001-3-2-0` | `https://github.com/admin-shell-io/aas-specs-metamodel` | Verified via GitHub Releases API (`v3.2.0`, 2026-07-21). |
| `spec-idta-01002` | specification | Specification of the Asset Administration Shell Part 2: Application Programming Interfaces (`v3.2.1`) | IDTA (`admin-shell-io`) | 2026-12-02 | `IDTA-01002-3-2-1` | `https://github.com/admin-shell-io/aas-specs-api` | Verified via GitHub Releases API (`v3.2.1`, 2026-12-02). |
| `spec-idta-01003a` | specification | Specification of the Asset Administration Shell Part 3a: Data Specification – IEC 61360 (`v3.1.1`) | IDTA (`admin-shell-io`) | 2025-08-01 | `IDTA-01003-a-3-1-1` | `https://github.com/admin-shell-io/aas-specs-iec61360` | Verified via GitHub Releases API (`v3.1.1`, 2025-08-01). |
| `spec-idta-01003b` | specification | Specification of the Asset Administration Shell Part 3b: Data Specification – Measurement Units (`v3.0.0`) | IDTA (`admin-shell-io`) | 2026-07-21 | `IDTA-01003-b-3-0-0` | `https://github.com/admin-shell-io/aas-specs-measurement-units` | Verified via GitHub Releases API (`v3.0.0`, 2026-07-21). |
| `spec-idta-01004` | specification | Specification of the Asset Administration Shell Part 4: Security (`v3.1.0`) | IDTA (`admin-shell-io`) | 2026-07-21 | `IDTA-01004-3-1-0` | `https://github.com/admin-shell-io/aas-specs-security` | Verified via GitHub Releases API (`v3.1.0`, 2026-07-21). |
| `spec-idta-01005` | specification | Specification of the Asset Administration Shell Part 5: Package File Format (AASX) (`v3.2.0`) | IDTA (`admin-shell-io`) | 2026-07-21 | `IDTA-01005-3-2-0` | `https://github.com/admin-shell-io/aas-specs-aasx` | Verified via GitHub Releases API (`v3.2.0`, 2026-07-21). |
| `spec-idta-submodels-repo` | repository | IDTA Registered & Published Submodel Templates Repository (`56` published dirs / `58` unique `02xxx` base IDs) | IDTA (`admin-shell-io`) | 2026-12-05 | `IDTA 02xxx` | `https://github.com/admin-shell-io/submodel-templates` | Verified HTTP 200 & live recursive git tree count on 2026-12-05. |
| `spec-idta-02006-pdf` | specification | IDTA 02006-3-0-1 — Submodel Template: Digital Nameplate for Industrial Equipment | IDTA e.V. | 2025-10-14 | `IDTA 02006-3-0-1` | `https://industrialdigitaltwin.org/wp-content/uploads/2025/10/IDTA-02006-3-0-1_Submodel_Digital-Nameplate.pdf` | Resolved from `industrialdigitaltwin.org` redirect (newer patch `3/0/2` also in GitHub repo). |
| `spec-idta-02023-pdf` | specification | IDTA 02023-1-0 — Submodel Template: Carbon Footprint | IDTA e.V. | 2025-03-25 | `IDTA 02023-1-0` | `https://industrialdigitaltwin.org/wp-content/uploads/2025/03/IDTA-02023_Submodel_CarbonFootprint.pdf` | Resolved from `industrialdigitaltwin.org` redirect (patch `1/0/3` in GitHub repo). |
| `spec-idta-02035-2-pdf` | specification | IDTA 02035-2 — Digital Battery Passport Part 2: Handover Documentation (sample part of 7-part suite) | IDTA e.V. | 2026-02 | `IDTA 02035-2` | `https://industrialdigitaltwin.org/en/wp-content/uploads/sites/2/2026/02/IDTA-02035-2_DBP-Part-2_HandoverDocumentation.pdf` | Resolved from `industrialdigitaltwin.org` redirect; all 7 parts verified in `submodel-templates/published/Digital Battery Passport/`. |

**Total Citation Entries in Registry:** **69** verified canonical citations.
