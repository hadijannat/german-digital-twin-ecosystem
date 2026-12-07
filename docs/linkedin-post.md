# LinkedIn Release Package — v2.0 (December 2026)

Ready-to-publish copy, carousel outline, first-comment links, and accessibility alt text for sharing **The German Digital Twin Ecosystem — v2.0** on LinkedIn.

> The figures describe the 5 December 2026 dataset. All 54 comments and replies on the original post were reviewed.

---

## Loop video post — v2.2.2 (7 December 2026)

Drafted with advice from Antigravity and an independent reviewer. Every figure comes from `data/*.json`.

**Video:** [`assets/german-digital-twin-ecosystem-2026-v3-loop-8s.mp4`](../assets/german-digital-twin-ecosystem-2026-v3-loop-8s.mp4) (`1920 × 1080`, `30 fps`, `8.0 s`, silent, `7.8 MB`). It is the seamless 8 s loop of [`v3-live.html`](../viz/v3-live.html) without the 4 s intro (frames 120–359), so LinkedIn's auto-loop never replays the intro. It is encoded once, straight from the lossless PNG frames, so LinkedIn's own re-encode starts from a near-lossless master. Made with:

```bash
python3 scripts/render_v3_live.py --frames-dir /tmp/v3frames   # or reuse capture() alone, to leave the 12 s assets untouched
ffmpeg -framerate 30 -start_number 120 -i /tmp/v3frames/f_%04d.png -frames:v 240 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset veryslow -crf 10 -profile:v high -tune animation -g 30 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -an assets/german-digital-twin-ecosystem-2026-v3-loop-8s.mp4
```

**Captions:** [`assets/german-digital-twin-ecosystem-2026-v3-loop-8s.en_US.srt`](../assets/german-digital-twin-ecosystem-2026-v3-loop-8s.en_US.srt), five cues timed to the on-screen stage card (`S` and `CAP_AT` in `viz/v3-live.js`). Add it in the video upload dialog on desktop.

### Post

```text
Last December, my map of the German Digital Twin ecosystem drew 393 reactions and 54 comments and replies, which I consolidated into 20 corrections and requests from practitioners.
The 2026 edition answers them: 168 verified entities, 234 relations, 218 cited sources.

The video walks through the structure in four layers, bottom to top:
– Bedrock: policy, EU law and standards
– AAS core: governance around the Asset Administration Shell and its OPC UA bridge
– Dataspace highway: Manufacturing-X, Catena-X
– Ecosystem city: research, OT adopters, IT enablers

What changed since last year:
– Ministries: BMWK → BMWE, BMBF → BMFTR, plus the new BMDS
– EU law: Data Act, Battery Regulation (battery passport), ESPR / Digital Product Passport, AI Act, Machinery Regulation
– Industrial AI: IDTA 02058 AI Dataset, 02059 AI Deployment, 02060 AI Model Nameplate
– Bodies the first map missed: NAMUR, PI (PROFIBUS & PROFINET International), SCI 4.0

Everything behind it is open and citable: 59 standards and EU laws, 17 open-source repositories, CC BY 4.0 with a Zenodo DOI. Links are in the first comment.

Work with AAS, Manufacturing-X, OPC UA, NAMUR/MTP or the DPP? Tell me what is outdated or missing, with a primary source, and it goes into the next revision.

Disclaimer: This post and the repository are for information and education only, not legal or compliance advice. They draw on publicly available sources, each cited in the repository. Names and logos belong to their owners; no endorsement is implied.

#DigitalTwin #Industrie40 #Industry40 #AssetAdministrationShell #Verwaltungsschale #ManufacturingX #CatenaX #DigitalProductPassport #OPCUA #OpenSource
```

### First comment

```text
Everything is open to inspect, cite and reuse (data and visuals CC BY 4.0, code MIT, third-party logos excluded):
– Repository (4K PNG, SVG, PDF, JSON, CSV, BibTeX): https://github.com/hadijannat/german-digital-twin-ecosystem
– Live animated poster: https://hadijannat.github.io/german-digital-twin-ecosystem/viz/v3-live.html
– Interactive explorer (168 entities, 234 relations): https://hadijannat.github.io/german-digital-twin-ecosystem/viz/
– Zenodo archive, always the latest release: https://doi.org/10.5281/zenodo.24922243
– 218 numbered sources: https://github.com/hadijannat/german-digital-twin-ecosystem/blob/main/citations/REFERENCES.md
– How last year's comments were resolved: https://github.com/hadijannat/german-digital-twin-ecosystem/blob/main/docs/feedback-resolution.md
```

### Hashtags

| Tag | Reaches |
| :--- | :--- |
| `#DigitalTwin` | Broad reach beyond Germany |
| `#Industrie40` | The shared DACH / EU tag across factory, process, policy and standards people |
| `#Industry40` | The English spelling, for readers outside DACH |
| `#AssetAdministrationShell` | IDTA, Eclipse BaSyx and AAS implementers |
| `#Verwaltungsschale` | German-speaking AAS practitioners |
| `#ManufacturingX` | The federated data-space programme (Factory-X and the others) |
| `#CatenaX` | Automotive data-space participants |
| `#DigitalProductPassport` | ESPR and battery-passport compliance teams |
| `#OPCUA` | OT and automation engineers |
| `#OpenSource` | Eclipse BaSyx, Tractus-X and toolkit developers |

Swap bank, by audience: `#IDTA` `#NAMUR` `#PROFINET` `#DataSpaces` `#ESPR` `#BatteryPassport` `#EUDataAct` `#IndustrialAI` `#DigitalerZwilling` `#EclipseFoundation`. Every post tag names something in the post or video (`#Verwaltungsschale` as the German term for the AAS); ambiguous acronyms (`#AAS`, `#DPP`, `#PI`, `#MTP`) are left out.

### LinkedIn video rules (LinkedIn Help, checked 7 December 2026)

- Native video autoplays without sound; videos under 30 s loop automatically ([a565326](https://www.linkedin.com/help/linkedin/answer/a565326)).
- 3 s to 15 min, 75 KB to 5 GB, MP4, aspect ratio 1:2.4 to 2.4:1, one video per post, no GIFs ([a7486279](https://www.linkedin.com/help/linkedin/answer/a7486279), [a548372](https://www.linkedin.com/help/linkedin/answer/a548372/)).
- A custom thumbnail and an `.srt` caption file can be added only when uploading from desktop ([a7486279](https://www.linkedin.com/help/linkedin/answer/a7486279)).
- Not stated by LinkedIn: whether 16:9 or 4:5 gets more reach, or any limit or optimum for the number of hashtags (not checked against LinkedIn Help).

### Rules of thumb (not LinkedIn rules)

- Post Tuesday to Thursday, 07:45–09:15 or 11:30–13:00 CET; before the mid-December slowdown.
- Keep about 10 hashtags; many more starts to read as spam.
- Upload from desktop to set a thumbnail. Don't edit the post soon after publishing.
- Reply to early technical comments in depth during the first hour.
- Tag only people from last year's thread who sent corrections. Tagging IDTA is the author's call, since its logo is used without endorsement.

---

## Media Upload Guide (Recommended Formats)

| Post Format | Recommended File | Specs / Size | Why Use It |
| :--- | :--- | :--- | :--- |
| **#1 Low-Text Logo-First CGI Flagship (`16:9`)** | [`assets/german-digital-twin-ecosystem-2026-signature.mp4`](../assets/german-digital-twin-ecosystem-2026-signature.mp4) *(interactive: [`viz/signature.html`](../viz/signature.html))* | `1920 × 1080` · `30 fps` · `12.0 s` (`3×` loop, H.264 `+faststart`) · `2.11 MB` | Raytraced glass/titanium sculpture with **`80%` lower word count (`227` words)**, **`64` crisp inline SVG marks/flags/icons**, and verified **`640 px` LinkedIn feed thumbnail legibility** — pair with `viz/signature.html` (`91` hotspots + searchable `218 Sources` drawer)! *(Also as **`1.20 MB`** [`.gif`](../assets/german-digital-twin-ecosystem-2026-signature.gif) or 4K still [`.png`](../assets/german-digital-twin-ecosystem-2026-signature.png) `3.70 MB`.)* |
| **"One Year Later" Still — 2026 Edition of the v1 Poster (`16:9`)** | [`assets/german-digital-twin-ecosystem-2026-v3.png`](../assets/german-digital-twin-ecosystem-2026-v3.png) | `3840 × 2160` · PNG · `5.43 MB` | **Best single image to pair with last year's post.** Same layout people recognise, rebuilt with sharp typed labels and the 2026 names (BMWE, BMFTR, BMDS, Cumulocity, EU Data Act, ESPR / DPP). LinkedIn downsizes it, so check the feed preview before posting. |
| **"One Year Later" Animated — v3 Poster in Motion (`16:9`)** | [`assets/german-digital-twin-ecosystem-2026-v3-live.mp4`](../assets/german-digital-twin-ecosystem-2026-v3-live.mp4) *(live page: [`viz/v3-live.html`](../viz/v3-live.html))* | `1920 × 1080` · `30 fps` · `12.0 s` (`4 s` intro + `8 s` loop, H.264 `+faststart`, no audio) · `3.25 MB` | **The same poster, with the eye guided.** One cyan signal walks stages 1 → 4 while the 3D base stays still, and a large stage caption ("Bedrock", "AAS core", "Dataspace highway", "Ecosystem city") reads at feed size. The first frame is the finished poster, so the thumbnail already works. *(Also as a `1.11 MB` loop [`.gif`](../assets/german-digital-twin-ecosystem-2026-v3-live.gif).)* |
| **3D Bionic Film v2 — Dark Studio Redesign (`16:9` + `4:5`)** | [`bionic-16x9-v2.mp4`](../assets/german-digital-twin-ecosystem-2026-bionic-16x9-v2.mp4) *(widescreen)* & [`bionic-4x5-v2.mp4`](../assets/german-digital-twin-ecosystem-2026-bionic-4x5-v2.mp4) *(mobile portrait)* | `1920 × 1080` (`25.0 MiB`) & `1080 × 1350` (`23.0 MiB`) · **`60 fps`** · `24.0 s` · H.264 + AAC `48 kHz` (`-14.0 LUFS / -2.8 dBFS`, `+faststart`) | **Recommended over the original bionic films for the feed.** Same machine, beats and score, with a dark studio look that holds its silhouette at thumbnail size, plain-language headlines (opening on *"No central cloud. A federated stack."*), larger labels that read on a phone, and a segmented progress bar. The first frame is the thumbnail and already carries the hook. |
| **3D Bionic Engineering Film w/ Synced Audio (`16:9` + `4:5`)** | [`bionic-16x9.mp4`](../assets/german-digital-twin-ecosystem-2026-bionic-16x9.mp4) *(widescreen)* & [`bionic-4x5.mp4`](../assets/german-digital-twin-ecosystem-2026-bionic-4x5.mp4) *(mobile portrait)* · interactive: [`viz/bionic-3d.html`](../viz/bionic-3d.html) | `1920 × 1080` (`24.6 MiB`) & `1080 × 1350` (`21.3 MiB`) · **`60 fps`** · `24.0 s` · H.264 + AAC `48 kHz` (`-14.0 LUFS / -2.8 dBFS`, `+faststart`) | Industrial biomimicry real-time 3D cutaway mastered to **`-14.0 LUFS`** (`113` timeline-synced procedural cues) for **sound-on engagement**, plus a native **`4:5` mobile portrait video** that fills vertical feeds — link [`viz/bionic-3d.html`](../viz/bionic-3d.html) (`831 KB`, `Solid/Glass/Explode` + 181 BibTeX citations)! *(Also preview [`.gif`](../assets/german-digital-twin-ecosystem-2026-bionic-preview.gif) `3.8 MiB` & 4K hero [`.png`](../assets/german-digital-twin-ecosystem-2026-bionic-hero.png) `1.24 MB`.)* |
| **Direct "1-Year Later" v1 → v2 Remake (`16:9`)** | [`assets/german-digital-twin-ecosystem-2026-v2-live.mp4`](../assets/german-digital-twin-ecosystem-2026-v2-live.mp4) *(interactive: [`viz/v2-live.html`](../viz/v2-live.html))* | `1920 × 1080` · `30 fps` · `12.0 s` (`3×` loop, H.264 `+faststart`) · `3.62 MB` | Instantly echoes the original 393-reaction Dec 2025 graphic with crisp rebuilt labels, 8 animated flows & `55` `[N]` citations — pair with **`viz/v2-live.html`**'s draggable **`Compare v1` split-curtain**! *(Also as [`.gif`](../assets/german-digital-twin-ecosystem-2026-v2-live.gif) `2.09 MB` or 4K still [`.png`](../assets/german-digital-twin-ecosystem-2026-v2-live.png) `4.83 MB`.)* |
| **Storytelling Scroll-Stopper Video (`4:5`)** | [`assets/german-digital-twin-ecosystem-2026-living-tree.mp4`](../assets/german-digital-twin-ecosystem-2026-living-tree.mp4) | `1080 × 1350` (`4:5`) · `30 fps` · `12.0 s` (`3×` loop, H.264 `+faststart`) · `3.65 MB` | Solarpunk Living Tree metaphor (roots → trunk → boughs → canopy) with 8 organic animations & `35` synced `[N]` citations *(also as [`.gif`](../assets/german-digital-twin-ecosystem-2026-living-tree.gif) `2.24 MB` or `2×` still [`.png`](../assets/german-digital-twin-ecosystem-2026-living-tree.png) `3.81 MB`)*. |
| **#1 Mobile-First System-Flow Video (`4:5`)** | [`assets/german-digital-twin-ecosystem-2026-editorial.mp4`](../assets/german-digital-twin-ecosystem-2026-editorial.mp4) | `1080 × 1350` (`4:5`) · `30 fps` · `12.0 s` (`3×` loop, H.264 `+faststart`) · `3.09 MB` | Bright daylight ByteByteGo-style portrait — fills the mobile feed with **no pinch-zooming, zero sidebars, 18 large icons**, and silky auto-loop playback *(also available as [`.gif`](../assets/german-digital-twin-ecosystem-2026-editorial.gif) `2.32 MB` or `2×` still [`.png`](../assets/german-digital-twin-ecosystem-2026-editorial.png) `1.75 MB`)*. |
| **Compact Dark 3D Diorama Video (`16:9`)** | [`assets/german-digital-twin-ecosystem-2026-animated.mp4`](../assets/german-digital-twin-ecosystem-2026-animated.mp4) | `1920 × 1080` · `30 fps` · `12.0 s` (`3×` loop, H.264 `+faststart`) · `2.99 MB` | Alternate dark isometric 3D hybrid architecture with glassmorphic sidebars and **zero 256-color GIF banding**. |
| **Direct Animated GIF** | [`signature.gif`](../assets/german-digital-twin-ecosystem-2026-signature.gif) (`16:9`, **`1.20 MB`**!), [`v2-live.gif`](../assets/german-digital-twin-ecosystem-2026-v2-live.gif) (`16:9`), [`living-tree.gif`](../assets/german-digital-twin-ecosystem-2026-living-tree.gif) (`4:5`), [`editorial.gif`](../assets/german-digital-twin-ecosystem-2026-editorial.gif) (`4:5`), [`animated.gif`](../assets/german-digital-twin-ecosystem-2026-animated.gif) (`16:9`), or [`bionic-preview.gif`](../assets/german-digital-twin-ecosystem-2026-bionic-preview.gif) (`16:9`, `3.8 MiB`, `6.9 s` 3D tour) | `1.20`–`2.50 MB` (`20 fps`, `4.0 s`) · `3.8 MiB` bionic (`10 fps`, `6.9 s`) | Direct GIF attachment for posts, newsletters, Slack/Discord, or X *(also [`-web.gif`](../assets/german-digital-twin-ecosystem-2026-animated-web.gif) `1.84 MB` for lighter diorama embeds)*. |
| **Matched `4:5` 3-Slide Visual Arc *(Multi-Image / PDF)*** | 1. [`living-tree.png`](../assets/german-digital-twin-ecosystem-2026-living-tree.png) *(metaphor)* → 2. [`editorial.png`](../assets/german-digital-twin-ecosystem-2026-editorial.png) *(system flow)* → 3. [`v1-to-v2-delta-card.png`](../assets/v1-to-v2-delta-card.png) *(changelog & BibTeX)* | `2160 × 2700` + `2160 × 2700` + `1920 × 2400` *(all exact `4:5`!)* | Cohesive 3-slide swipe story: hook with the Living Tree metaphor, unpack mechanics in Bright Editorial flow, close with verified v1→v2 deltas & BibTeX. |
| **Pure-Vector Print / Schematic** | [`assets/german-digital-twin-ecosystem-2026.png`](../assets/german-digital-twin-ecosystem-2026.png) · [`.svg`](../assets/german-digital-twin-ecosystem-2026.svg) · [`.pdf`](../assets/german-digital-twin-ecosystem-2026.pdf) | `3840 × 2160` (`3.07 MB`) / vector (`225 KB` SVG, `1.23 MB` PDF) | Best for technical readers who prefer a crisp flat vector schematic or printable poster. |

---

For the LinkedIn post, attach the [animated full poster](../assets/german-digital-twin-full-poster-motion.mp4), a silent, 36-second, 1440 × 1440 MP4. All four layers stay in view as they lift and light up. The arrows stay attached to the labels they connect.

The separate [three-route MP4](../assets/german-digital-twin-architecture-motion.mp4) follows the same nine relationships as the [interactive route player](https://hadijannat.github.io/german-digital-twin-ecosystem/viz/#architecture-motion).

## Option A — Full post

```text
A year ago I shared a drawing of Germany’s industrial digital twin ecosystem. It drew 393 reactions and 54 comments and replies. I went back through the whole thread for this edition.

One reader asked why open source occupied a small box on the side. Another pointed out that a research consortium and a network already exchanging data looked the same on the map. Readers working in process engineering also asked where MTP and DEXPI fit.

Those questions changed the map. The open-source toolkit now has its own place in the architecture, including Eclipse AASPortal for viewing shells. The dataspace view distinguishes pilots from operational networks and completed projects. MTP and DEXPI have entries that explain what each specification exchanges. The atlas also credits HTW Berlin’s work on the BaSyx AAS Web UI and identifies the commercial BaSyx Enterprise offering separately.

The repository contains 168 entities, 59 standards, specifications and EU laws, 25 selected IDTA submodel templates, and 17 open-source tools. The 218 numbered sources are available as BibTeX and CSL-JSON. In the explorer, you can select an entry and follow its references back to the publisher.

In the 36-second video, all four layers stay in view. As each layer lifts and lights up, follow the arrows from one label to the next. You can see how ECLASS gives digital twin properties a shared meaning, how Eclipse Tractus-X uses the Asset Administration Shell registry interface, and where BMW Group fits into Catena-X. For a closer look, open the 4K poster or vector PDF. The feedback ledger shows what changed and the two questions I could only partly resolve.

The repository and explorer links are in the first comment. If a project’s status has changed, I’d welcome a correction with a dated primary source.

#DigitalTwin #Industrie40 #ManufacturingX #AssetAdministrationShell #OpenSource
```

---

## Option B — Concise Executive / Scannable Post (~1,050 chars)

```text
Last December’s "German Digital Twin Ecosystem" graphic hit 393 reactions and 54 comments and replies.

Here is v2.0 (Dec 2026): a 4K vector map backed by an auditable, open-source dataset (100% citation coverage):

🔹 168 entities · 234 directed relations
🔹 59 standards & EU laws (ESPR/DPP, Battery Reg., Data Act, CRA, Machinery Reg., AI Act, NIS2)
🔹 25 curated IDTA submodels (of 58 published 02xxx base IDs)
🔹 17 open-source toolkit repositories (elevated out of the sidebar!)
🔹 218 unique citations (BibTeX, CSL-JSON & IEEE/APA)

Top 2025 → 2026 updates:
• BMWK → BMWE, BMBF → BMFTR, + new BMDS
• IEC 63278-4:2026, ISO 23247-5/6:2026, ECLASS 17.0 & AAS v3.2
• Catena-X live growth: 182 → 1,069 active companies
• Clear maturity tiers (Production vs. R&D vs. Completed)
• Software AG → Cumulocity MBO + dual-role Siemens & Bosch
• Added ECLASS, HCDP, Furniture-X, Transfer-X & integrators

In the 36-second video, the poster’s four layers lift and light up as you follow four connections across them. The explorer, 4K poster and sources are in the first comment 👇

#DigitalTwin #Industrie40 #ManufacturingX #IDTA #AssetAdministrationShell #CatenaX #OpenSource
```

---

## Option C — 6-Slide Carousel / Multi-Image Companion Outline

Upload as a PDF carousel (`1920 × 2400` or `1080 × 1350`) or multi-image post pairing the static deliverables:

| Slide | Title | Visual Asset / Layout | Core Message & Key Proof Points |
| :---: | :--- | :--- | :--- |
| **1** | **The German Digital Twin Ecosystem — v2.0 (Dec 2026)** | [`signature.png`](../assets/german-digital-twin-ecosystem-2026-signature.png) (`16:9` low-text CGI), [`bionic-hero.png`](../assets/german-digital-twin-ecosystem-2026-bionic-hero.png) (`16:9` 4K daylight bionic still), [`living-tree.png`](../assets/german-digital-twin-ecosystem-2026-living-tree.png), or [`editorial.png`](../assets/german-digital-twin-ecosystem-2026-editorial.png) *(matched `4:5`; also [`v2-live.png`](../assets/german-digital-twin-ecosystem-2026-v2-live.png) / [`hero-3d.png`](../assets/german-digital-twin-ecosystem-2026-hero-3d.png) / pure-vector [`.png`](../assets/german-digital-twin-ecosystem-2026.png))* | Hook: *147 entities · 50 standards & EU laws · 181 verified citations · 0% guesswork.* Federated architecture built for durability by design. |
| **2** | **What Changed: v1 (2025) → v2 (2026)** | [`assets/v1-to-v2-delta-card.png`](../assets/v1-to-v2-delta-card.png) | Side-by-side highlights: `BMWK→BMWE`, `BMBF→BMFTR`, `+BMDS`, EU laws added, `Software AG → Cumulocity`, `OPC UA` correction, `HARTING`/`TRUMPF`, `End-to-End. IoT` typo removed, `IEC PAS 63088` withdrawn (`2024-09-27`). |
| **3** | **Inside AAS v3.2 (`IDTA-01001..01005`)** | Screenshot of Interactive Explorer → *AAS v3.2 Anatomy* tab | Goodbye legacy `Header / Body`. Show normative `Environment` (`AssetAdministrationShell`, `Submodel` refs, `semanticId` IRDI via ECLASS 17.0 / IEC CDD, `ConceptDescription`), `AssetKind` (`Role` v3.1, **`Batch` v3.2**), plus `IDTA 02006` / `02023` / `02035` / `02099-1` & `02027` AIMC fix. |
| **4** | **Dataspace Maturity Reality Check** | Screenshot of Interactive Explorer → *Dataspace Maturity Matrix* tab | Stop mixing PoCs with production (`C-02`!): **Live Production** (`Catena-X`: `182 → 1,069` companies, `MDS`, `Eona-X`, `HCDP`, `FAIRagro`) vs. **Active R&D** (`Construct-X`, `Wind-X`, `RoX`) vs. **Initial Phase Completed 2026** (`Factory-X`, `Aerospace-X`, `Semiconductor-X`, `Chem-X`). |
| **5** | **The Elevated Open-Source Spine** | Screenshot of Interactive Explorer → *OSS Toolkit Pipeline* tab | Following a public comment (`C-03`): **Eclipse Digital Twin** is infrastructure, not a sidebox. 16 verified repos across **`Create → SDK → Validate → Host → View → Exchange`** (`Validate` before `Host`!). |
| **6** | **Cite, Fork & Verify It Yourself** | Clean call-to-action card + QR code pointing to `https://github.com/hadijannat/german-digital-twin-ecosystem` | Dual-licensed (`MIT` code + `CC BY 4.0` data/visuals). Native `CITATION.cff`, `references.bib`, CSL-JSON, Excel-ready CSVs, offline `viz/index.html`, and zero-dependency `make all` validation. |

---

## Ready-to-Paste First Comment

```text
All files are open-source and free to inspect, cite, and reuse (CC BY 4.0 for data/posters/docs; MIT for code/scripts/explorer):

▶ Live animated poster: https://hadijannat.github.io/german-digital-twin-ecosystem/viz/v3-live.html
♻️ Sharing a visual? Credit it as: "The German Digital Twin Ecosystem (2026)" by Hadi Jannatabadi, CC BY 4.0, with a link to the repo.
🎬 Watch the full poster in motion (36 seconds): https://hadijannat.github.io/german-digital-twin-ecosystem/assets/german-digital-twin-full-poster-motion.mp4
🔗 GitHub Repository (4K PNG, SVG, Print PDF, JSON/CSL/BibTeX, CSVs): https://github.com/hadijannat/german-digital-twin-ecosystem
🧭 Interactive Architecture Explorer (all 168 entities, works offline too): https://hadijannat.github.io/german-digital-twin-ecosystem/viz/
📚 Full Numbered Bibliography (218 verified sources): https://github.com/hadijannat/german-digital-twin-ecosystem/blob/main/citations/REFERENCES.md
📝 Detailed v1 → v2 Changelog: https://github.com/hadijannat/german-digital-twin-ecosystem/blob/main/CHANGELOG.md
💬 Feedback ledger (all 54 comments and replies reviewed, with the sources behind the changes): https://github.com/hadijannat/german-digital-twin-ecosystem/blob/main/docs/feedback-resolution.md
```

### Optional citation reply

```text
Quick BibTeX citation:
@misc{jannatabadi2026german_dt_ecosystem,
  author       = {Jannatabadi, Hadi},
  title        = {{The German Digital Twin Ecosystem (v2.0, 2026): Verified Dataset, Taxonomy, and Technical Visualization}},
  year         = {2026},
  month        = {12},
  version      = {2.0.0},
  url          = {https://github.com/hadijannat/german-digital-twin-ecosystem}
}
```

---

## Accessible description for the video

> The full poster stays in view. Its four layers lift and brighten, and arrowheads follow their labels as they move. ECLASS identifiers give properties in an Asset Administration Shell a shared meaning. The Eclipse Tractus-X Digital Twin Registry implements IDTA’s registry interface. Tractus-X provides open-source software for Catena-X, and BMW Group participates in Catena-X as a vehicle manufacturer.

## Accessibility Alt Text (for Hero Poster Upload)

Use this alt text when uploading `assets/german-digital-twin-ecosystem-2026-signature.{png,gif}`, `assets/german-digital-twin-ecosystem-2026-bionic-{hero.png,preview.gif}`, `assets/german-digital-twin-ecosystem-2026-v2-live.{png,gif}`, `assets/german-digital-twin-ecosystem-2026-living-tree.{png,gif}`, `assets/german-digital-twin-ecosystem-2026-editorial.{png,gif}`, `assets/german-digital-twin-ecosystem-2026-hero-3d.png`, `assets/german-digital-twin-ecosystem-2026-animated.gif`, or `assets/german-digital-twin-ecosystem-2026.png` on LinkedIn:

> Technical architectural poster titled "The German Digital Twin Ecosystem — v2.0 (December 2026)" depicting 63 flagship entities (representing 168 verified entities in the companion repository) organized across four horizontal federated layers plus two vertical spines: a central Digital Thread (an illustrative workflow linking type, batch and instance records) and an elevated cross-cutting Open-Source Spine (Eclipse Digital Twin). Layer 1 (Bedrock) shows German federal ministries (BMWE, BMFTR, BMDS), Plattform Industrie 4.0, RAMI 4.0 (DIN SPEC 91345:2016-04), EU regulations (ESPR/DPP, Batteries Regulation, Data Act), international standards (IEC 63278, ISO 23247), and semantic dictionaries (ECLASS 17.0, IEC CDD). Layer 2 (Core Governance & Bridge) centers on IDTA e.V. (142 members, AAS v3.2) flanked by founding associations ZVEI, VDMA, and Bitkom, bridged to OT via the OPC Foundation (OPC UA / I4AAS). Layer 3 (Sovereign Dataspace Infrastructure) illustrates core building blocks (Manufacturing-X, IDSA, Eclipse DSP, Gaia-X, Eclipse EDC, Eclipse Tractus-X) and sectoral dataspaces with explicit operational maturity indicators separating live production networks (Catena-X with 1,069 active companies, Mobility Data Space) from completed initial-phase projects (Factory-X, Aerospace-X, energy data-X). Layer 4 (Ecosystem Applications) groups Research Engine (Fraunhofer IESE, IOSB, ISST, RWTH Aachen), Testbeds & SME Transfer (ARENA2036, SmartFactory-KL, Transfer-X), dual-role OT Adopters (Siemens, Bosch, Festo, Phoenix Contact, TRUMPF), IT Enablers (SAP, Microsoft, Cumulocity ex-Software AG IIoT, XITASO), and System Integrators (Accenture). Companion panels illustrate the 6-stage open-source developer toolkit (Create, SDK, Validate, Host, View, Exchange), normative AAS v3.2 metamodel with IDTA 02xxx submodels, and circular lifecycle synchronization, with inline citation numbers synced to 218 verified references.

*(Character count: ~1,970 chars — fits within LinkedIn's image alt-text guidelines; shorten to first two sentences if a shorter limit applies.)*

---

## Curated Hashtag Sets

- **Core (5–6 recommended for LinkedIn algorithm cleanliness):** `#DigitalTwin #Industrie40 #ManufacturingX #AssetAdministrationShell #IDTA #DigitalProductPassport`
- **Technical / Open-Source supplement:** `#OpenSource #EclipseFoundation #CatenaX #OPCUA #ECLASS #DataSovereignty`
- **Regulatory / Standards supplement:** `#ESPR #BatteryPassport #EUDataAct #IEC63278 #ISO23247 #Standards`
