#!/usr/bin/env python3
"""Deterministic builder & multi-format exporter for the Hybrid 3D Animated
German Digital Twin Ecosystem v2.0 (2026) poster suite.

Combines the 100% text-free 3D isometric diorama (`assets/poster/base-diorama-3d.jpg`)
with pixel-locked razor-sharp vector typography, glassmorphic side panels, verified
1:1 synced `[N]` citations (from `data/*.json` & `citations/REFERENCES.md`), and
mathematically seamless looping marching-ants dashed arrows + glowing data packets.

Owned outputs ONLY (existing pure-vector static posters remain untouched):
  - assets/poster/animated-ecosystem.html                  (live browser composite + window.setPhase(p))
  - assets/german-digital-twin-ecosystem-2026-hero-3d.png  (3840x2160 4K still frame)
  - assets/german-digital-twin-ecosystem-2026-animated.gif (1440x810, 20 fps, 4.0s exact 80-frame loop)
  - assets/german-digital-twin-ecosystem-2026-animated-web.gif (1152x648 or 1024x576, <= 4.5 MB)
  - assets/german-digital-twin-ecosystem-2026-animated.mp4 (1920x1080, 30 fps, 12.0s = 3x 4.0s loop)

Usage:
  python3 scripts/render_animated.py                # build HTML, 4K still, GIFs, MP4 & verify
  python3 scripts/render_animated.py --still-only   # fast layout preview: HTML + 4K still only
  python3 scripts/render_animated.py --html-only    # regenerate HTML & verify citations only
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CITATIONS_MD = REPO_ROOT / "citations" / "REFERENCES.md"
ASSETS_DIR = REPO_ROOT / "assets"
POSTER_DIR = ASSETS_DIR / "poster"

BASE_DIORAMA = POSTER_DIR / "base-diorama-3d.jpg"
OUT_HTML = POSTER_DIR / "animated-ecosystem.html"
OUT_STILL_4K = ASSETS_DIR / "german-digital-twin-ecosystem-2026-hero-3d.png"
OUT_GIF = ASSETS_DIR / "german-digital-twin-ecosystem-2026-animated.gif"
OUT_GIF_WEB = ASSETS_DIR / "german-digital-twin-ecosystem-2026-animated-web.gif"
OUT_MP4 = ASSETS_DIR / "german-digital-twin-ecosystem-2026-animated.mp4"

# Calibrated diorama placement on 1920x1080 master stage (1.015x native 1376x768)
DIO_X = 304
DIO_Y = 178  # +12px below initial 166 grid for generous L4 badge & ribbon clearance
DIO_W = 1396
DIO_H = 779
DY = 12  # offset added to grid coordinates calibrated at oy=166

# German Precision Monograph typography (locally installed on macOS + clean fallbacks)
FONT_DISPLAY = "'DIN Alternate', 'Avenir Next Condensed', 'Bahnschrift', 'Helvetica Neue', sans-serif"
FONT_SANS = "'Avenir Next', 'Helvetica Neue', 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', monospace"

LOOP_SECONDS = 4.0
GIF_FPS = 20
GIF_FRAMES = int(LOOP_SECONDS * GIF_FPS)   # 80 exact frames
MP4_FPS = 30
MP4_UNIQUE_FRAMES = int(LOOP_SECONDS * MP4_FPS)  # 120 exact frames
MP4_LOOPS = 3  # 12.0s total


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Canonical Dataset & Citation Registry (100% synced with REFERENCES.md)
# ---------------------------------------------------------------------------

class Registry:
    def __init__(self) -> None:
        self.ecosystem = json.loads((DATA_DIR / "ecosystem.json").read_text(encoding="utf-8"))
        self.standards = json.loads((DATA_DIR / "standards.json").read_text(encoding="utf-8"))
        self.submodels = json.loads((DATA_DIR / "submodels.json").read_text(encoding="utf-8"))
        self.toolkit = json.loads((DATA_DIR / "toolkit.json").read_text(encoding="utf-8"))
        cits_raw = json.loads((DATA_DIR / "citations.json").read_text(encoding="utf-8"))
        cits = cits_raw["citations"] if isinstance(cits_raw, dict) else cits_raw
        self.citations: list[dict[str, Any]] = sorted(cits, key=lambda c: (c.get("since") or "", c["key"].lower()))
        self.key_to_num = {c["key"]: idx for idx, c in enumerate(self.citations, start=1)}
        self.num_to_key = {v: k for k, v in self.key_to_num.items()}
        self.key_to_cit = {c["key"]: c for c in self.citations}
        self.used_keys: set[str] = set()

        self.by_district: dict[str, list[dict[str, Any]]] = {}
        for ent in self.ecosystem["entities"]:
            self.by_district.setdefault(ent["district"], []).append(ent)

    def count_district(self, *districts: str) -> int:
        return sum(len(self.by_district.get(d, [])) for d in districts)

    def cite(self, *keys: str) -> str:
        out = []
        for k in keys:
            if k not in self.key_to_num:
                raise KeyError(f"Unknown citation key: {k!r}")
            self.used_keys.add(k)
            out.append(f"[{self.key_to_num[k]}]")
        return "".join(out)

    def verify_against_references_md(self) -> dict[int, str]:
        md = CITATIONS_MD.read_text(encoding="utf-8")
        pattern = re.compile(r'<a id="ref-(\d+)"></a><a id="key-([^"]+)"></a>\[\1\]')
        md_map = {int(n): k for n, k in pattern.findall(md)}
        if len(md_map) != len(self.citations):
            raise ValueError(
                f"Citation count mismatch: REFERENCES.md={len(md_map)} vs citations.json={len(self.citations)}"
            )
        for num, key in md_map.items():
            if self.num_to_key.get(num) != key:
                raise ValueError(
                    f"Citation mismatch at [{num}]: REFERENCES.md={key!r} vs citations.json={self.num_to_key.get(num)!r}"
                )
        return md_map

    def short_label(self, key: str) -> str:
        overrides = {
            "bb-dcp-spec": "Eclipse DCP v1.0 / DIS 26451",
            "bb-dsp-spec": "Eclipse DSP / DIS 26450 (2026)",
            "bb-gaia-x": "Gaia-X Trust Framework 3.0",
            "bb-idsa": "IDSA Rulebook & RAM (2026)",
            "ds-aerospace-x": "Aerospace-X (~€56M, Jun '26)",
            "ds-catena-x": "Catena-X (1,069 orgs, 2026)",
            "ds-energy-data-x": "energy data-X (~€9.5M, Sep '26)",
            "ds-factory-x": "Factory-X (~€153M, Jun '26)",
            "ds-furniture-x": "Furniture-X Open DPP Space",
            "ds-hcdp": "HCDP MedTech Data Pool",
            "ds-mds": "Mobility Data Space (LIVE)",
            "ds-rox": "RoX AI Robotics (€52M)",
            "ds-transfer-x": "Transfer-X SME Hub (2025)",
            "enabler-accenture": "Accenture Industrial DT & SI",
            "enabler-cumulocity-mbo": "Cumulocity MBO (Jan 2025)",
            "enabler-industryapps": "IndustryApps APAC AAS Store",
            "enabler-software-ag-breakup": "Software AG Restructuring",
            "eu-battery-reg-2023": "EU Battery Reg. 2023/1542",
            "eu-cra-2024": "EU CRA 2024/2847",
            "eu-data-act-2023": "EU Data Act 2023/2854",
            "eu-dpp-2026-1736": "EU Dec. 2026/1736 (DPP ENs)",
            "eu-espr-2024": "EU ESPR / DPP 2024/1781",
            "gov-idta-members": "IDTA Members (142) & Partners",
            "gov-opc-fx": "OPC UA FX (FLC Initiative)",
            "gov-org-erlass-2025": "German Cabinet Order (May '25)",
            "gov-pi40": "Plattform Industrie 4.0",
            "gov-zvei-idta-founding": "ZVEI/VDMA/Bitkom Founding",
            "mx-bmwe-program": "BMWE Manufacturing-X Program",
            "sem-eclass-releases": "ECLASS 17.0 (Nov 2026)",
            "sem-iec-cdd": "IEC Common Data Dictionary",
            "spec-idta-01001": "IDTA-01001 AAS Metamodel v3.2",
            "spec-idta-01002": "IDTA-01002 AAS REST API v3.2.1",
            "spec-idta-02006-pdf": "IDTA 02006 Digital Nameplate",
            "spec-idta-submodels-repo": "IDTA SMT Repo (58 02xxx IDs)",
            "std-din-spec-91345": "DIN SPEC 91345 (RAMI 4.0)",
            "std-iec-61406-1": "IEC 61406-1 ID Link",
            "std-iec-62541-1": "IEC 62541 OPC UA Stack",
            "std-iec-62890": "IEC 62890 Lifecycle Stream",
            "std-iec-63278-1": "IEC 63278-1:2023 AAS Part 1",
            "std-iec-63278-4": "IEC 63278-4:2026 AAS Applications",
            "std-iec-pas-63088": "IEC PAS 63088 (withdrawn '24)",
            "std-iso-23247-1": "ISO 23247-1 DT Mfg Framework",
            "std-iso-23247-5": "ISO 23247-5:2026 Digital Thread",
            "std-iso-23247-6": "ISO 23247-6:2026 DT Composition",
            "std-jtc24-dpp": "CEN/CLC JTC 24 DPP Standards",
            "std-opc-30270": "OPC 30270 I4AAS Spec",
            "tool-aas-test-engines": "IDTA AAS Test Engines v1.0.3",
            "tool-aascw": "Eclipse AAS Core Works",
            "tool-aaspe-explorer": "Eclipse AASPE Explorer",
            "tool-basyx-site": "Eclipse BaSyx v2 Middleware",
            "tool-eclipse-dt": "Eclipse Digital Twin TLP",
            "tool-edc": "Eclipse EDC Connector v0.18",
            "tool-faaast-gh": "Fraunhofer FA³ST v1.3",
            "tool-mnestix-gh": "Eclipse Mnestix Browser",
            "tool-tractusx-dtr": "Eclipse Tractus-X DTR",
        }
        if key in overrides:
            return overrides[key]
        t = self.key_to_cit[key].get("title", key)
        return t[:32] + ("…" if len(t) > 32 else "")


# ---------------------------------------------------------------------------
# Crisp Micro SVG Icons (QR, EU Stars, Maturity Markers, Arcs)
# ---------------------------------------------------------------------------

def draw_qr_mini(x: float, y: float, size: float = 26.0) -> str:
    grid = [
        "1111101011111",
        "1000100110001",
        "1010101010101",
        "1000101110001",
        "1111101011111",
        "0000001100000",
        "1011011010110",
        "0000000101001",
        "1111101011010",
        "1000101100101",
        "1010100111011",
        "1000101010100",
        "1111100101111",
    ]
    pad = 2.4
    cell = (size - pad * 2) / len(grid)
    out = [
        f'<rect x="{x - 1.5:.1f}" y="{y - 1.5:.1f}" width="{size + 3:.1f}" height="{size + 3:.1f}" rx="3.5" fill="#1B1206" stroke="#FBBF24" stroke-width="1.2"/>',
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2" fill="#FEF3C7"/>',
    ]
    for r, row in enumerate(grid):
        for c_i, ch in enumerate(row):
            if ch == "1":
                out.append(
                    f'<rect x="{x + pad + c_i * cell:.2f}" y="{y + pad + r * cell:.2f}" '
                    f'width="{cell + 0.08:.2f}" height="{cell + 0.08:.2f}" fill="#0B1220"/>'
                )
    return "".join(out)


def draw_eu_stars(cx: float, cy: float, r: float = 5.4) -> str:
    out = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.6:.1f}" fill="#1D3A7A" stroke="#60A5FA" stroke-width="0.65"/>']
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        out.append(
            f'<circle cx="{cx + r * math.cos(ang):.2f}" cy="{cy + r * math.sin(ang):.2f}" r="0.92" fill="#FACC15"/>'
        )
    return "".join(out)


def mat_dot(mat: str, cx: float, cy: float, r: float = 3.4) -> str:
    if mat == "production":
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.0:.1f}" fill="#22C55E" fill-opacity="0.30"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#22C55E" stroke="#DCFCE7" stroke-width="0.7"/>'
        )
    if mat == "pilot":
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#071320" stroke="#FBBF24" stroke-width="1.15"/>'
            f'<path d="M{cx:.1f},{cy - r:.1f} A{r:.1f},{r:.1f} 0 0,0 {cx:.1f},{cy + r:.1f} Z" fill="#FBBF24"/>'
        )
    if mat == "funded":
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#071B2C" stroke="#38BDF8" stroke-width="1.35"/>'
    d = r * 1.12
    return (
        f'<polygon points="{cx:.1f},{cy - d:.1f} {cx + d:.1f},{cy:.1f} {cx:.1f},{cy + d:.1f} {cx - d:.1f},{cy:.1f}" '
        f'fill="#CBD5E1" stroke="#F8FAFC" stroke-width="0.55"/>'
    )


def arc_path(cx: float, cy: float, r: float, deg_start: float, deg_end: float) -> str:
    """Clockwise circular SVG arc path (0 deg = 12 o'clock)."""
    a0 = math.radians(deg_start - 90.0)
    a1 = math.radians(deg_end - 90.0)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    large = 1 if (deg_end - deg_start) > 180 else 0
    return f"M {x0:.2f},{y0:.2f} A {r:.2f},{r:.2f} 0 {large},1 {x1:.2f},{y1:.2f}"


# ---------------------------------------------------------------------------
# Animated Hybrid 3D Composite HTML/SVG Builder (1920 x 1080)
# ---------------------------------------------------------------------------

def build_animated_html(reg: Registry) -> str:
    c = reg.cite

    # Dynamic counts synced strictly to data/*.json
    total_entities = len(reg.ecosystem["entities"])
    total_standards = len(reg.standards["standards"])
    total_tools = len(reg.toolkit["tools"])
    total_citations = len(reg.citations)
    total_smts = 58

    res_total = reg.count_district("academia-research", "testbeds-networks")  # 22
    ot_total = reg.count_district("ot-adopters")                              # 30
    it_total = reg.count_district("it-enablers")                              # 23
    si_total = reg.count_district("consultants-integrators")                  # 6
    ds_total = reg.count_district("manufacturing-x-dataspaces", "sibling-dataspaces")  # 26

    # Exact inline counts shown -> "+N" strictly matches data/ecosystem.json!
    res_rem = res_total - 8   # IOSB, IESE, ISST, IPA, RWTH, ARENA2036, TUM, TUD -> +14
    ot_rem = ot_total - 8     # Festo, Bosch, Siemens, Phoenix Contact, SICK, HARTING, TRUMPF, Lenze -> +22
    it_rem = it_total - 7     # SAP, Microsoft, Bosch Digital, XITASO, Cumulocity, Tomorrow Things, sovity (+ Siemens Xcelerator cross-role) -> +16
    ds_rem = ds_total - 10    # 4 flagships + HCDP, MDS, RoX, Semiconductor-X, Chem-X, Furniture-X (Transfer-X is testbed) -> +16

    # Pre-register verified inline citations
    c_aas = c("spec-idta-01001")
    c_api = c("spec-idta-01002")
    c_02006 = c("spec-idta-02006-pdf")
    c_smt = c("spec-idta-submodels-repo")
    c_idta = c("gov-idta-members")
    c_found = c("gov-zvei-idta-founding")
    c_mx = c("mx-bmwe-program")
    c_dsp = c("bb-dsp-spec")
    c_dcp = c("bb-dcp-spec")
    c_idsa = c("bb-idsa")
    c_gaiax = c("bb-gaia-x")
    c_edc = c("tool-edc")
    c_trx = c("tool-tractusx-dtr")
    c_edt = c("tool-eclipse-dt")
    c_aaspe = c("tool-aaspe-explorer")
    c_aascw = c("tool-aascw")
    c_ate = c("tool-aas-test-engines")
    c_basyx = c("tool-basyx-site")
    c_faaast = c("tool-faaast-gh")
    c_mnestix = c("tool-mnestix-gh")
    c_catena = c("ds-catena-x")
    c_factory = c("ds-factory-x")
    c_aero = c("ds-aerospace-x")
    c_energy = c("ds-energy-data-x")
    c_hcdp = c("ds-hcdp")
    c_mds = c("ds-mds")
    c_rox = c("ds-rox")
    c_furn = c("ds-furniture-x")
    c_tx = c("ds-transfer-x")
    c_cab = c("gov-org-erlass-2025")
    c_pi40 = c("gov-pi40")
    c_rami = c("std-din-spec-91345")
    c_63088 = c("std-iec-pas-63088")
    c_espr = c("eu-espr-2024")
    c_dpp = c("eu-dpp-2026-1736")
    c_jtc24 = c("std-jtc24-dpp")
    c_batt = c("eu-battery-reg-2023")
    c_dataact = c("eu-data-act-2023")
    c_cra = c("eu-cra-2024")
    c_63278_1 = c("std-iec-63278-1")
    c_63278_4 = c("std-iec-63278-4")
    c_23247_1 = c("std-iso-23247-1")
    c_23247_5 = c("std-iso-23247-5")
    c_23247_6 = c("std-iso-23247-6")
    c_61406 = c("std-iec-61406-1")
    c_62890 = c("std-iec-62890")
    c_eclass = c("sem-eclass-releases")
    c_cdd = c("sem-iec-cdd")
    c_opc = c("std-iec-62541-1")
    c_i4aas = c("std-opc-30270")
    c_opcfx = c("gov-opc-fx")
    c_cum = c("enabler-cumulocity-mbo")
    c_sag = c("enabler-software-ag-breakup")
    c_acc = c("enabler-accenture")
    c_indapp = c("enabler-industryapps")

    # Pixel-locked helper adding vertical offset DY (+12px from 166 grid -> 178)
    def y(gy: float) -> float:
        return gy + DY

    # -----------------------------------------------------------------------
    # Build Panel A (Open-Source Toolkit — 6 animated stages + CI loop-back)
    # -----------------------------------------------------------------------
    tk_stages = [
        ("1", "CREATE", "#38BDF8", None, "Eclipse AASPE", f"{c_aaspe}", "Desktop GUI editor & .aasx authoring"),
        ("2", "SDK", "#818CF8", None, "AAS Core Works", f"{c_aascw}", "Eclipse AAS4J · BaSyx Python · ESMF"),
        ("3", "VALIDATE", "#34D399", "PRE-DEPLOY · CI", "aas-test-engines", f"{c_ate}", f"Conformance CLI/CI · 58 SMTs {c_smt}"),
        ("4", "HOST", "#22F2E6", None, "BaSyx v2 · FA³ST", f"{c_basyx}{c_faaast}", "Production AAS v3 server runtimes"),
        ("5", "VIEW", "#FBBF24", None, "Eclipse Mnestix", f"{c_mnestix}", "BaSyx Web UI · AAS & DPP browsers"),
        ("6", "EXCHANGE", "#FB7185", None, "EDC · Tractus-X", f"{c_edc}{c_trx}", "Sovereign DSP/DCP connector & DTR"),
    ]
    tk_svg = []
    for idx, (snum, slabel, scol, badge, name, cit, desc) in enumerate(tk_stages):
        sy = 166 + idx * 78.5
        tk_svg.append(f"""
        <g class="tk-stage" data-stage="{idx}" data-color="{scol}">
          <rect class="tk-glow" x="31" y="{sy - 1.5:.1f}" width="268" height="62" rx="7" fill="none" stroke="{scol}" stroke-width="2.5" stroke-opacity="0" filter="url(#glowSm)"/>
          <rect class="tk-card" x="32" y="{sy:.1f}" width="266" height="59" rx="6"
                fill="{"rgba(6,44,34,0.88)" if slabel == "VALIDATE" else "rgba(9,19,33,0.88)"}"
                stroke="{scol}" stroke-opacity="{"0.82" if slabel == "VALIDATE" else "0.45"}" stroke-width="1.05"/>
          <rect x="32" y="{sy:.1f}" width="4.2" height="59" rx="2" fill="{scol}"/>
          <rect x="44" y="{sy + 7:.1f}" width="72" height="14" rx="3" fill="{scol}" fill-opacity="0.16" stroke="{scol}" stroke-opacity="0.65" stroke-width="0.65"/>
          <text x="80" y="{sy + 16.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" letter-spacing="0.5" fill="{scol}">{snum} · {slabel}</text>
          {f'<rect x="196" y="{sy + 7:.1f}" width="92" height="14" rx="3" fill="#064E3B" stroke="#34D399" stroke-width="0.65"/><text x="242" y="{sy + 16.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.65" font-weight="700" fill="#A7F3D0">{badge}</text>' if badge else ''}
          <text x="44" y="{sy + 35:.1f}" font-family="{FONT_SANS}" font-size="11.0" font-weight="700" fill="#F8FAFC">{esc(name)} <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="600" fill="#38BDF8">{cit}</tspan></text>
          <text x="44" y="{sy + 49:.1f}" font-family="{FONT_SANS}" font-size="7.9" fill="#94A3B8">{esc(desc)}</text>
        </g>""")
        if idx < 5:
            ay0 = sy + 59.5
            ay1 = sy + 75.5
            tk_svg.append(
                f'<path class="march" data-period="8" data-cycles="2" data-dir="1" '
                f'd="M 165,{ay0:.1f} L 165,{ay1:.1f}" fill="none" stroke="{scol}" stroke-width="2.1" '
                f'stroke-dasharray="4.5 3.5" stroke-linecap="round"/>'
                f'<polygon points="165,{ay1 + 2.5:.1f} 160.5,{ay1 - 3.5:.1f} 169.5,{ay1 - 3.5:.1f}" fill="{scol}"/>'
            )

    # CI/CD loop-back dashed arrow from Stage 4 (Host) back into Stage 3 (Validate)!
    ci_loop_svg = """
      <path class="march" data-period="9" data-cycles="3" data-dir="1"
            d="M 299,431 L 311,431 L 311,353 L 302,353" fill="none"
            stroke="#34D399" stroke-width="1.65" stroke-dasharray="5 4" stroke-linecap="round"/>
      <polygon points="298,353 304.5,349.5 304.5,356.5" fill="#34D399"/>
      <text x="313" y="394" text-anchor="middle" transform="rotate(-90 313 394)"
            font-family="'JetBrains Mono', monospace" font-size="5.3" font-weight="700" fill="#6EE7B7">CI/CD</text>
    """

    # Mini 2025 -> 2026 Shifts Strip
    shifts = [
        ("POLICY", "#38BDF8", "BMWK→BMWE · BMFTR + BMDS", f"May 2025 federal cabinet {c_cab}"),
        ("SCALE", "#22C55E", "Catena-X: 182 → 1,069 orgs", f"+487% live companies (Sep '26) {c_catena}"),
        ("MARKET", "#A78BFA", "Software AG → Cumulocity", f"Jan 2025 independent MBO {c_cum}{c_sag}"),
        ("STD", "#22F2E6", "AAS v3.2 + Batch · API 3.2.1", f"+ IEC 63278-4 & ISO 23247-5/-6 {c_aas}{c_63278_4}"),
        ("EU LAW", "#FBBF24", "EU DPP · 6 JTC 24 ENs", f"EN 18216, 18219–23 (Jul '26) {c_dpp}"),
    ]
    shift_svg = []
    for idx, (tag, col, head, sub) in enumerate(shifts):
        ry = 711 + idx * 38.5
        shift_svg.append(f"""
        <rect x="32" y="{ry:.1f}" width="276" height="32.5" rx="4.5" fill="rgba(9,19,33,0.88)" stroke="#1E293B" stroke-width="0.85"/>
        <rect x="39" y="{ry + 7:.1f}" width="45" height="18.5" rx="3" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-opacity="0.65" stroke-width="0.65"/>
        <text x="61.5" y="{ry + 18.8:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.3" font-weight="700" fill="{col}">{tag}</text>
        <text x="91" y="{ry + 14.2:.1f}" font-family="{FONT_SANS}" font-size="8.65" font-weight="700" fill="#F8FAFC">{esc(head)}</text>
        <text x="91" y="{ry + 25.4:.1f}" font-family="{FONT_MONO}" font-size="6.15" fill="#94A3B8">{esc(sub)}</text>""")

    # -----------------------------------------------------------------------
    # Panel B Top 6 Flagship Submodels
    # -----------------------------------------------------------------------
    smts = [
        ("02006", "Digital Nameplate", f"v3.0 {c_02006}", "#38BDF8"),
        ("02023", "Carbon Footprint (PCF)", "v1.0", "#22C55E"),
        ("02003", "Technical Data", "v2.0", "#FBBF24"),
        ("02035", "Battery Passport", "7-part", "#34D399"),
        ("02099-1", "Digital Product Pass", "v1.0", "#60A5FA"),
        ("02027", "AIMC (not 02024!)", "v2.0", "#FB7185"),
    ]
    smt_svg = []
    for idx, (code, name, ver, col) in enumerate(smts):
        ci = idx % 2
        ri = idx // 2
        sx = 1612 + ci * 139
        sy = 458 + ri * 46
        smt_svg.append(f"""
        <rect x="{sx}" y="{sy}" width="133" height="40" rx="5" fill="rgba(9,20,35,0.90)" stroke="{col}" stroke-opacity="0.56" stroke-width="0.9"/>
        <rect x="{sx}" y="{sy}" width="3.5" height="40" rx="1.6" fill="{col}"/>
        <text x="{sx + 9}" y="{sy + 15.5}" font-family="{FONT_MONO}" font-size="8.2" font-weight="700" fill="{col}">IDTA {code}</text>
        <text x="{sx + 127}" y="{sy + 15.5}" text-anchor="end" font-family="{FONT_MONO}" font-size="5.9" fill="#94A3B8">{ver}</text>
        <text x="{sx + 9}" y="{sy + 31}" font-family="{FONT_SANS}" font-size="7.9" font-weight="600" fill="#F1F5F9">{esc(name)}</text>""")

    # -----------------------------------------------------------------------
    # Bottom Compact Anchor Citation Strip (100% of inline used_keys!)
    # -----------------------------------------------------------------------
    used_sorted = sorted(reg.used_keys, key=lambda k: reg.key_to_num[k])
    cols = 11 if len(used_sorted) > 50 else 10
    n_rows = math.ceil(len(used_sorted) / cols)
    col_w = 1854.0 / cols
    row_h = 8.9 if n_rows >= 5 else 10.6
    y0_cit = 1020.0 if n_rows >= 5 else 1022.0
    cit_cells = []
    for idx, key in enumerate(used_sorted):
        ri = idx // cols
        ci = idx % cols
        num = reg.key_to_num[key]
        lbl = reg.short_label(key)
        max_c = int((col_w - 25) / 3.65)
        if len(lbl) > max_c:
            lbl = lbl[: max_c - 1].rstrip() + "…"
        cit_cells.append(
            f'<text x="{33 + ci * col_w:.1f}" y="{y0_cit + ri * row_h:.1f}" font-family="{FONT_MONO}" font-size="5.75" fill="#CBD5E1">'
            f'<tspan font-weight="700" fill="#38BDF8">[{num}]</tspan> {esc(lbl)}</text>'
        )
    rem_c = len(used_sorted) % cols
    trailing_cit = ""
    if rem_c and (cols - rem_c) >= 2:
        tx = 33 + rem_c * col_w + 3
        tw = 1885 - tx
        ty = y0_cit + (n_rows - 1) * row_h - 6.6
        trailing_cit = (
            f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="8.8" rx="2" '
            f'fill="#071C2B" stroke="#22F2E6" stroke-opacity="0.45" stroke-width="0.55"/>'
            f'<text x="{tx + tw/2:.1f}" y="{ty + 6.4:.1f}" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="5.3" font-weight="600" fill="#5EEAD4">'
            f'→ Full {total_citations}-source BibTeX &amp; CFF pack in repo · citations/REFERENCES.md</text>'
        )

    # -----------------------------------------------------------------------
    # Key Pixel-Locked Animated Flow Paths (Exact 3D landmarks + DY=+12!)
    # -----------------------------------------------------------------------
    # Layer 3 ACTUAL silver curved pipes
    p_l3_lu = f"M 730,{y(508)} L 800,{y(479)} Q 826,{y(467)} 860,{y(479)}"         # Catena-X -> Factory-X (upper)
    p_l3_ll = f"M 876,{y(512)} L 824,{y(536)} Q 785,{y(554)} 734,{y(536)}"         # Factory-X -> Catena-X (lower)
    p_l3_mid_r = f"M 938,{y(508)} Q 1002,{y(540)} 1066,{y(508)}"                   # Factory-X -> Aerospace-X (center U)
    p_l3_mid_l = f"M 1066,{y(512)} Q 1002,{y(545)} 938,{y(512)}"                   # Aerospace-X -> Factory-X (parallel return)
    p_l3_ru = f"M 1144,{y(479)} Q 1178,{y(467)} 1206,{y(479)} L 1278,{y(510)}"     # Aerospace-X -> energy data-X (upper)
    p_l3_rl = f"M 1268,{y(536)} Q 1226,{y(554)} 1184,{y(538)} L 1130,{y(512)}"     # energy data-X -> Aerospace-X (lower)

    # Layer 2 ACTUAL 3D silver suspension bridge deck (bidirectional golden-amber!)
    p_bridge_out = f"M 1195,{y(689)} L 1421,{y(600)}"
    p_bridge_in = f"M 1424,{y(607)} L 1199,{y(696)}"

    # Layer 2 ZVEI/VDMA/Bitkom -> AAS Crystal (1002, y(616)=628)
    p_gov_zvei = f"M 672,{y(644)} Q 815,{y(612)} 942,{y(615)}"
    p_gov_vdma = f"M 672,{y(676)} Q 820,{y(656)} 944,{y(622)}"
    p_gov_bitkom = f"M 672,{y(708)} Q 832,{y(696)} 952,{y(632)}"

    # Central Digital Thread twin opposing streams (x = 995 UP cyan, x = 1009 DOWN amber)
    p_dt_up = f"M 995,{y(570)} L 995,{y(389)}"
    p_dt_dn = f"M 1009,{y(389)} L 1009,{y(570)}"

    # Vertical L3 <-> L4 City-to-Dataspace streams (dark gap between glass highway & 3 floating cities!)
    p_l34_em_up = f"M 684,{y(488)} L 684,{y(441)}"
    p_l34_em_dn = f"M 704,{y(441)} L 704,{y(488)}"
    p_l34_vi_up = f"M 1299,{y(486)} L 1299,{y(441)}"
    p_l34_vi_dn = f"M 1319,{y(441)} L 1319,{y(486)}"
    # Extra angled L3 -> L4b streams flanking the central Digital Thread
    p_l34_am_l = f"M 904,{y(426)} Q 920,{y(390)} 958,{y(374)}"
    p_l34_am_r = f"M 1100,{y(442)} Q 1084,{y(396)} 1046,{y(374)}"

    # Horizontal Cross-District bi-directional marching-ants arrows (between the 3 floating 3D cities!)
    p_xd_l_to_c = f"M 796,{y(265)} L 860,{y(265)}"
    p_xd_c_to_l = f"M 860,{y(278)} L 796,{y(278)}"
    p_xd_c_to_r = f"M 1142,{y(265)} L 1206,{y(265)}"
    p_xd_r_to_c = f"M 1206,{y(278)} L 1142,{y(278)}"

    # Red Thread 1 -> 2 -> 3 -> 4 ascending trunk + Step 4 collector spanning ALL 3 top city islands!
    rt_x = 352
    p_rt_trunk = f"M {rt_x},852 L {rt_x},111 L 1322,111"
    p_rt_b1 = f"M 682,111 L 682,119"
    p_rt_b2 = f"M 1002,111 L 1002,119"
    p_rt_b3 = f"M 1322,111 L 1322,119"

    # Panel B Electric Cyan Marching-Ants Pointer DIRECTLY FROM 3D Layer 2 AAS Crystal -> Panel B (100% unobstructed!)
    p_aas_to_b = f"M 1058,{y(616)} L 1094,{y(556)} L 1468,{y(556)} L 1516,{y(534)} L 1592,{y(534)}"

    # Panel C Circular Wheel coordinates
    lcx, lcy, lr = 1749.0, 832.0, 69.0

    # Assemble clean live + deterministic HTML/SVG document
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1920, initial-scale=1.0" />
  <title>The German Digital Twin Ecosystem — v2.0 (2026) Live Hybrid 3D Architecture</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: #050912;
      -webkit-font-smoothing: antialiased;
      text-rendering: geometricPrecision;
    }}
    #stage {{
      position: relative;
      width: 1920px;
      height: 1080px;
      background: #050912;
      overflow: hidden;
    }}
    svg {{
      display: block;
      width: 1920px;
      height: 1080px;
    }}
  </style>
</head>
<body>
<div id="stage">
<svg id="scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <defs>
    <!-- Studio Backdrop seamlessly matching measured corner color #050912 of base-diorama-3d.jpg -->
    <radialGradient id="studioBg" cx="52.2%" cy="54%" r="58%">
      <stop offset="0%" stop-color="#0B1B2B"/>
      <stop offset="38%" stop-color="#07111D"/>
      <stop offset="72%" stop-color="#050A14"/>
      <stop offset="100%" stop-color="#040810"/>
    </radialGradient>

    <!-- Soft feathered 4-edge alpha mask so base-diorama-3d.jpg melts with ZERO rectangle seam -->
    <linearGradient id="fadeH" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000000"/>
      <stop offset="11%" stop-color="#FFFFFF"/>
      <stop offset="89%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#000000"/>
    </linearGradient>
    <linearGradient id="fadeV" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000000"/>
      <stop offset="7%" stop-color="#FFFFFF"/>
      <stop offset="91%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#000000"/>
    </linearGradient>
    <mask id="maskH">
      <rect x="{DIO_X}" y="{DIO_Y}" width="{DIO_W}" height="{DIO_H}" fill="url(#fadeH)"/>
    </mask>
    <mask id="maskV">
      <rect x="{DIO_X}" y="{DIO_Y}" width="{DIO_W}" height="{DIO_H}" fill="url(#fadeV)"/>
    </mask>

    <!-- Header & Glass Panel Gradients -->
    <linearGradient id="headerBg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0D1928" stop-opacity="0.96"/>
      <stop offset="100%" stop-color="#070F1B" stop-opacity="0.96"/>
    </linearGradient>
    <linearGradient id="headerRule" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22F2E6" stop-opacity="0"/>
      <stop offset="22%" stop-color="#22F2E6" stop-opacity="0.45"/>
      <stop offset="50%" stop-color="#ECFEFF" stop-opacity="0.95"/>
      <stop offset="78%" stop-color="#22F2E6" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#22F2E6" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="60%" stop-color="#E2EDF8"/>
      <stop offset="100%" stop-color="#96BCD9"/>
    </linearGradient>
    <linearGradient id="glassPanel" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0A1524" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#050C16" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="siRibbon" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#260E18" stop-opacity="0.90"/>
      <stop offset="50%" stop-color="#171126" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#091D29" stop-opacity="0.90"/>
    </linearGradient>

    <!-- Pulsing AAS Crystal Ambient Aura -->
    <radialGradient id="crystalGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#A5F3FC" stop-opacity="0.65"/>
      <stop offset="35%" stop-color="#22F2E6" stop-opacity="0.28"/>
      <stop offset="70%" stop-color="#0EA5E9" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0EA5E9" stop-opacity="0"/>
    </radialGradient>

    <!-- Glowing Packet Gradients -->
    <radialGradient id="orbCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="38%" stop-color="#67E8F9"/>
      <stop offset="75%" stop-color="#14E0D4" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#14E0D4" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbEmerald" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="40%" stop-color="#6EE7B7"/>
      <stop offset="75%" stop-color="#10B981" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbAmber" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="40%" stop-color="#FDE68A"/>
      <stop offset="75%" stop-color="#F59E0B" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbViolet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="40%" stop-color="#DDD6FE"/>
      <stop offset="75%" stop-color="#8B5CF6" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orbCrimson" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="38%" stop-color="#FDA4AF"/>
      <stop offset="74%" stop-color="#FF4D6D" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#FF4D6D" stop-opacity="0"/>
    </radialGradient>

    <!-- Crisp Gaussian Glow Filters -->
    <filter id="glowSm" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="glowSoft" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="4.5"/>
    </filter>
    <filter id="pillShadow" x="-10%" y="-20%" width="120%" height="150%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#000000" flood-opacity="0.65"/>
    </filter>

    <!-- Directional Arrowhead Markers -->
    <marker id="arrCyan" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#67E8F9"/>
    </marker>
    <marker id="arrEmerald" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#34D399"/>
    </marker>
    <marker id="arrAmber" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#FBBF24"/>
    </marker>
    <marker id="arrViolet" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#C4B5FD"/>
    </marker>
    <marker id="arrCrimson" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#FF4D6D"/>
    </marker>
    <marker id="arrIce" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
      <path d="M1,1.8 L8.5,5 L1,8.2 L2.7,5 Z" fill="#BAE6FD"/>
    </marker>
    <marker id="arrSteel" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.2" markerHeight="5.2" orient="auto">
      <path d="M1,1.8 L8.5,5 L1,8.2 L2.7,5 Z" fill="#7DD3FC"/>
    </marker>

    <!-- Subtle coordinate background pattern -->
    <pattern id="microGrid" width="48" height="48" patternUnits="userSpaceOnUse">
      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="#38BDF8" stroke-opacity="0.028" stroke-width="0.7"/>
    </pattern>
  </defs>

  <!-- 1. SEAMLESS DARK STUDIO CANVAS -->
  <rect x="0" y="0" width="1920" height="1080" fill="url(#studioBg)"/>
  <rect x="0" y="0" width="1920" height="1080" fill="url(#microGrid)"/>

  <!-- 2. EMBEDDED 100% TEXT-FREE 3D ISOMETRIC DIORAMA (DUAL-AXIS FEATHERED MASK = ZERO SEAM!) -->
  <g mask="url(#maskH)">
    <g mask="url(#maskV)">
      <image href="base-diorama-3d.jpg" x="{DIO_X}" y="{DIO_Y}" width="{DIO_W}" height="{DIO_H}" preserveAspectRatio="xMidYMid slice"/>
    </g>
  </g>
  <!-- Subtle outer bottom-edge studio vignette so plinth ambient shadow merges smoothly into #050912 -->
  <ellipse cx="1002" cy="952" rx="460" ry="26" fill="#050912" fill-opacity="0.62" filter="url(#glowSoft)"/>

  <!-- Outer Monograph Precision Frame & Corner L-Brackets -->
  <rect x="9" y="8" width="1902" height="1064" rx="10" fill="none" stroke="#1E293B" stroke-width="1.0"/>
  <path d="M9,28 L9,12 Q9,8 13,8 L30,8" fill="none" stroke="#22F2E6" stroke-width="1.9"/>
  <path d="M1890,8 L1907,8 Q1911,8 1911,12 L1911,28" fill="none" stroke="#22F2E6" stroke-width="1.9"/>
  <path d="M9,1052 L9,1068 Q9,1072 13,1072 L30,1072" fill="none" stroke="#22F2E6" stroke-width="1.9"/>
  <path d="M1890,1072 L1907,1072 Q1911,1072 1911,1068 L1911,1052" fill="none" stroke="#22F2E6" stroke-width="1.9"/>

  <!-- =================================================================== -->
  <!-- 3. ANIMATED DYNAMIC GLOWS & MARCHING-ANTS FLOW LAYER (PIXEL-LOCKED!) -->
  <!-- =================================================================== -->
  <g id="animated-flows">

    <!-- 3A. Layer 2 AAS Octahedral Crystal pulsing ambient halo + orbiting sparks -->
    <circle id="crystal-halo" cx="1002" cy="{y(616)}" r="72" fill="url(#crystalGlow)" opacity="0.55"/>
    <ellipse id="crystal-ring" cx="1002" cy="{y(682)}" rx="70" ry="27" fill="none" stroke="#22F2E6" stroke-width="1.8" stroke-opacity="0.5"/>
    <g id="crystal-sparks">
      <circle class="c-spark" data-phase="0.00" r="3.2" fill="#ECFEFF" filter="url(#glowSm)"/>
      <circle class="c-spark" data-phase="0.3333" r="2.7" fill="#67E8F9" filter="url(#glowSm)"/>
      <circle class="c-spark" data-phase="0.6667" r="2.9" fill="#A5F3FC" filter="url(#glowSm)"/>
    </g>

    <!-- 3B. Catena-X LIVE expanding emerald radar ripple rings centered on EV car pad (692, y(522)) -->
    <ellipse class="live-ripple" data-offset="0.0" cx="692" cy="{y(522)}" rx="50" ry="18" fill="none" stroke="#22C55E" stroke-width="2.4"/>
    <ellipse class="live-ripple" data-offset="0.5" cx="692" cy="{y(522)}" rx="50" ry="18" fill="none" stroke="#4ADE80" stroke-width="2.1"/>
    <ellipse cx="692" cy="{y(522)}" rx="52" ry="19" fill="none" stroke="#22C55E" stroke-width="1.9" stroke-opacity="0.88"/>

    <!-- Subtle maturity ring halos on the other 3 holographic hubs -->
    <ellipse cx="904" cy="{y(492)}" rx="50" ry="17.5" fill="none" stroke="#CBD5E1" stroke-width="1.35" stroke-dasharray="5 3" stroke-opacity="0.72"/>
    <ellipse cx="1103" cy="{y(492)}" rx="50" ry="17.5" fill="none" stroke="#CBD5E1" stroke-width="1.35" stroke-dasharray="5 3" stroke-opacity="0.72"/>
    <ellipse cx="1312" cy="{y(522)}" rx="50" ry="18" fill="none" stroke="#CBD5E1" stroke-width="1.35" stroke-dasharray="5 3" stroke-opacity="0.72"/>

    <!-- 3C. Layer 1 Chrome-Pillar Upward Bedrock Flows (all 4 foreground pillars!) -->
    <g id="l1-pillar-flows" opacity="0.88">
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 758,{y(718)} L 758,{y(670)}" fill="none" stroke="#7DD3FC" stroke-width="2.2" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrSteel)"/>
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 856,{y(772)} L 856,{y(716)}" fill="none" stroke="#7DD3FC" stroke-width="2.3" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrSteel)"/>
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 1146,{y(772)} L 1146,{y(716)}" fill="none" stroke="#7DD3FC" stroke-width="2.3" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrSteel)"/>
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 1244,{y(718)} L 1244,{y(670)}" fill="none" stroke="#7DD3FC" stroke-width="2.2" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrSteel)"/>
    </g>

    <!-- 3D. Layer 2 Governance Flows (ZVEI / VDMA / Bitkom -> AAS Octahedral Crystal) -->
    <g id="l2-gov-flows">
      <path d="{p_gov_zvei}" fill="none" stroke="#38BDF8" stroke-width="5.0" stroke-opacity="0.16"/>
      <path id="path-gov-zvei" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_gov_zvei}" fill="none" stroke="#BAE6FD" stroke-width="2.2" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrIce)"/>

      <path d="{p_gov_vdma}" fill="none" stroke="#FBBF24" stroke-width="5.0" stroke-opacity="0.16"/>
      <path id="path-gov-vdma" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_gov_vdma}" fill="none" stroke="#E0F2FE" stroke-width="2.3" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrIce)"/>

      <path d="{p_gov_bitkom}" fill="none" stroke="#22D3EE" stroke-width="5.0" stroke-opacity="0.16"/>
      <path id="path-gov-bitkom" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_gov_bitkom}" fill="none" stroke="#BAE6FD" stroke-width="2.2" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrIce)"/>
    </g>

    <!-- 3E. Layer 2 Golden-Amber Bidirectional Suspension Bridge Flows (riding the ACTUAL 3D bridge!) -->
    <g id="l2-bridge-flows">
      <path d="{p_bridge_out}" fill="none" stroke="#F59E0B" stroke-width="7.0" stroke-opacity="0.24" filter="url(#glowSoft)"/>
      <path id="path-bridge-out" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_bridge_out}" fill="none" stroke="#FDE68A" stroke-width="2.5" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrAmber)"/>
      <path id="path-bridge-in" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_bridge_in}" fill="none" stroke="#F59E0B" stroke-width="2.3" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrAmber)"/>
    </g>

    <!-- 3F. Layer 3 Sovereign Highway Silver-Pipe Flows (EXACT 3D curved pipes!) -->
    <g id="l3-pipe-flows">
      <!-- Soft glow underlays -->
      <path d="{p_l3_lu}" fill="none" stroke="#34D399" stroke-width="6.5" stroke-opacity="0.22"/>
      <path d="{p_l3_ll}" fill="none" stroke="#22F2E6" stroke-width="6.5" stroke-opacity="0.20"/>
      <path d="{p_l3_mid_r}" fill="none" stroke="#22F2E6" stroke-width="7.0" stroke-opacity="0.24"/>
      <path d="{p_l3_ru}" fill="none" stroke="#22F2E6" stroke-width="6.5" stroke-opacity="0.22"/>
      <path d="{p_l3_rl}" fill="none" stroke="#38BDF8" stroke-width="6.5" stroke-opacity="0.20"/>

      <!-- Crisp marching-ants dashed paths -->
      <path id="path-l3-lu" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_lu}" fill="none" stroke="#6EE7B7" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrEmerald)"/>
      <path id="path-l3-ll" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_ll}" fill="none" stroke="#67E8F9" stroke-width="2.4" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <path id="path-l3-mr" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_mid_r}" fill="none" stroke="#22F2E6" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <path id="path-l3-ml" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_mid_l}" fill="none" stroke="#7DD3FC" stroke-width="2.0" stroke-dasharray="7 7" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <path id="path-l3-ru" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_ru}" fill="none" stroke="#22F2E6" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <path id="path-l3-rl" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_l3_rl}" fill="none" stroke="#67E8F9" stroke-width="2.4" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
    </g>

    <!-- 3G. Central Digital Thread Twin Opposing Vertical Telemetry Streams -->
    <g id="digital-thread-streams">
      <path id="path-dt-up" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_dt_up}" fill="none" stroke="#A5F3FC" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <path id="path-dt-dn" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_dt_dn}" fill="none" stroke="#FBBF24" stroke-width="2.4" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrAmber)"/>
      <!-- Compact readable Digital Thread pill -->
      <rect x="955" y="{y(456)}" width="94" height="17" rx="3.5" fill="#041524" fill-opacity="0.88" stroke="#22F2E6" stroke-opacity="0.72" stroke-width="0.8"/>
      <text x="1002" y="{y(467)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" font-weight="700" letter-spacing="0.4" fill="#ECFEFF">DIGITAL THREAD {c_62890}</text>
      <text x="989" y="{y(436)}" text-anchor="end" font-family="{FONT_MONO}" font-size="5.5" font-weight="700" fill="#67E8F9">▲ TYPE→INST</text>
      <text x="1015" y="{y(436)}" text-anchor="start" font-family="{FONT_MONO}" font-size="5.5" font-weight="700" fill="#FDE68A">LIVE OPS ▼</text>
    </g>

    <!-- 3H. Vertical L3 <-> L4 City-to-Dataspace Dashed Arrows -->
    <g id="l3-l4-vertical-flows">
      <path id="path-l34-eu" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_em_up}" fill="none" stroke="#34D399" stroke-width="2.6" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrEmerald)"/>
      <path id="path-l34-ed" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_em_dn}" fill="none" stroke="#6EE7B7" stroke-width="2.1" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrEmerald)"/>

      <path id="path-l34-vu" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_vi_up}" fill="none" stroke="#A78BFA" stroke-width="2.6" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrViolet)"/>
      <path id="path-l34-vd" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_vi_dn}" fill="none" stroke="#DDD6FE" stroke-width="2.1" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrViolet)"/>

      <path id="path-l34-al" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_am_l}" fill="none" stroke="#FBBF24" stroke-width="2.2" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrAmber)"/>
      <path id="path-l34-ar" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_l34_am_r}" fill="none" stroke="#FBBF24" stroke-width="2.2" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#arrAmber)"/>
    </g>

    <!-- 3I. Horizontal Cross-District Marching-Ants Arrows (between floating 3D cities!) -->
    <g id="cross-district-flows">
      <path id="path-xd-lc" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_xd_l_to_c}" fill="none" stroke="#34D399" stroke-width="2.8" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrEmerald)"/>
      <path id="path-xd-cl" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_xd_c_to_l}" fill="none" stroke="#FBBF24" stroke-width="2.4" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrAmber)"/>
      <rect x="805" y="{y(247)}" width="46" height="12.5" rx="2.5" fill="#061918" fill-opacity="0.90" stroke="#34D399" stroke-opacity="0.65" stroke-width="0.65"/>
      <text x="828" y="{y(255.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#6EE7B7">R&amp;D ⇄ OT</text>

      <path id="path-xd-cr" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_xd_c_to_r}" fill="none" stroke="#FBBF24" stroke-width="2.8" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrAmber)"/>
      <path id="path-xd-rc" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_xd_r_to_c}" fill="none" stroke="#A78BFA" stroke-width="2.4" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#arrViolet)"/>
      <rect x="1151" y="{y(247)}" width="46" height="12.5" rx="2.5" fill="#170E2B" fill-opacity="0.90" stroke="#A78BFA" stroke-opacity="0.65" stroke-width="0.65"/>
      <text x="1174" y="{y(255.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#DDD6FE">OT ⇄ IT</text>
    </g>

    <!-- 3J. Electric Cyan Marching-Ants Pointer: 3D L2 AAS Crystal -> Panel B (fixes v1!) -->
    <g id="aas-to-panel-b">
      <circle cx="1058" cy="{y(616)}" r="4.8" fill="#22F2E6" stroke="#FFFFFF" stroke-width="1.2" filter="url(#glowSm)"/>
      <path d="{p_aas_to_b}" fill="none" stroke="#22F2E6" stroke-width="6.5" stroke-opacity="0.20"/>
      <path id="path-aas-b" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_aas_to_b}" fill="none" stroke="#67E8F9" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arrCyan)"/>
      <rect x="1454" y="{y(540)}" width="128" height="13.5" rx="3" fill="#041928" fill-opacity="0.95" stroke="#22F2E6" stroke-opacity="0.82" stroke-width="0.75"/>
      <text x="1518" y="{y(549.2)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.75" font-weight="700" fill="#A5F3FC">L2 AAS CORE → PANEL B</text>
    </g>

    <!-- 3K. Elevated Emerald Open-Source Spine (C-03) with animated vertical rail + horizontal feeds -->
    <g id="oss-spine">
      <rect x="415" y="198" width="21" height="698" rx="5" fill="#051F1A" fill-opacity="0.88" stroke="#34D399" stroke-opacity="0.78" stroke-width="1.25"/>
      <path id="path-oss-rail" class="march" data-period="14" data-cycles="4" data-dir="1" d="M 425.5,888 L 425.5,208" fill="none" stroke="#34D399" stroke-width="2.2" stroke-dasharray="8 6" stroke-opacity="0.8" marker-end="url(#arrEmerald)"/>
      <!-- Crisp rotated labels sitting cleanly on opaque mini pill caps -->
      <rect x="417.5" y="255" width="16" height="174" rx="2.5" fill="#041A15" fill-opacity="0.92"/>
      <text x="428" y="342" text-anchor="middle" transform="rotate(-90 428 342)" font-family="{FONT_MONO}" font-size="6.4" font-weight="700" letter-spacing="0.95" fill="#6EE7B7">OSS SPINE · ECLIPSE DIGITAL TWIN</text>
      <rect x="417.5" y="618" width="16" height="140" rx="2.5" fill="#041A15" fill-opacity="0.92"/>
      <text x="428" y="688" text-anchor="middle" transform="rotate(-90 428 688)" font-family="{FONT_MONO}" font-size="6.2" font-weight="700" letter-spacing="0.85" fill="#A7F3D0">{total_tools} OSS REPOS · C-03 {c_edt}</text>

      <!-- Animated horizontal connection FROM Panel A into OSS Spine (empty corridor y=412) -->
      <path id="path-pa-oss" class="march" data-period="12" data-cycles="2" data-dir="1" d="M 320,412 L 411,412" fill="none" stroke="#34D399" stroke-width="2.4" stroke-dasharray="7 5" marker-end="url(#arrEmerald)"/>
      <rect x="331" y="395" width="70" height="12.5" rx="2.5" fill="#041E18" stroke="#34D399" stroke-opacity="0.68" stroke-width="0.65"/>
      <text x="366" y="403.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.35" font-weight="700" fill="#6EE7B7">TOOLKIT → OSS</text>

      <!-- 3 Animated Horizontal Feed Arrows tapping L4, L3, L2 -->
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 436,{y(340)} L 542,{y(340)}" fill="none" stroke="#34D399" stroke-width="2.1" stroke-dasharray="7 5" marker-end="url(#arrEmerald)"/>
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 436,{y(526)} L 552,{y(526)}" fill="none" stroke="#34D399" stroke-width="2.1" stroke-dasharray="7 5" marker-end="url(#arrEmerald)"/>
      <path class="march" data-period="12" data-cycles="2" data-dir="1" d="M 436,{y(676)} L 460,{y(676)}" fill="none" stroke="#34D399" stroke-width="2.1" stroke-dasharray="7 5" marker-end="url(#arrEmerald)"/>
      <circle cx="436" cy="{y(340)}" r="3.0" fill="#6EE7B7"/>
      <circle cx="436" cy="{y(526)}" r="3.0" fill="#6EE7B7"/>
      <circle cx="436" cy="{y(676)}" r="3.0" fill="#6EE7B7"/>
    </g>

    <!-- 3L. Red Thread 1 -> 2 -> 3 -> 4 (bold crimson marching dashed spine + Step 4 collector!) -->
    <g id="red-thread-flows">
      <path d="{p_rt_trunk}" fill="none" stroke="#FF4D6D" stroke-width="7.0" stroke-opacity="0.20"/>
      <path id="path-rt-trunk" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_rt_trunk}" fill="none" stroke="#FF4D6D" stroke-width="2.7" stroke-dasharray="10 6" stroke-linecap="round"/>
      <!-- Step 4 fan-out arrows to ALL 3 floating city islands (fixing v1 bug!) -->
      <path d="{p_rt_b1}" fill="none" stroke="#FF4D6D" stroke-width="2.2" marker-end="url(#arrCrimson)"/>
      <path d="{p_rt_b2}" fill="none" stroke="#FF4D6D" stroke-width="2.2" marker-end="url(#arrCrimson)"/>
      <path d="{p_rt_b3}" fill="none" stroke="#FF4D6D" stroke-width="2.2" marker-end="url(#arrCrimson)"/>
      <!-- Upward directional pointers on L1, L2, L3 -->
      <path class="march" data-period="10" data-cycles="2" data-dir="1" d="M {rt_x + 12},840 L 444,840" fill="none" stroke="#FF4D6D" stroke-width="1.9" stroke-dasharray="5 5" marker-end="url(#arrCrimson)"/>
      <path class="march" data-period="10" data-cycles="2" data-dir="1" d="M {rt_x + 12},692 L 411,692" fill="none" stroke="#FF4D6D" stroke-width="1.9" stroke-dasharray="5 5" marker-end="url(#arrCrimson)"/>
      <path class="march" data-period="10" data-cycles="2" data-dir="1" d="M {rt_x + 12},534 L 411,534" fill="none" stroke="#FF4D6D" stroke-width="1.9" stroke-dasharray="5 5" marker-end="url(#arrCrimson)"/>
      <!-- Red Thread Badges 1..4 -->
      {"".join(
          f'<g><circle cx="{rt_x}" cy="{by}" r="13.5" fill="#6F1024" stroke="#FF4D6D" stroke-width="2.0" filter="url(#pillShadow)"/>'
          f'<text x="{rt_x}" y="{by + 4.8}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" font-weight="700" fill="#FFFFFF">{bn}</text>'
          f'<rect x="{rt_x - 25}" y="{by + 16}" width="50" height="12" rx="2.5" fill="#1E0810" fill-opacity="0.92" stroke="#FF4D6D" stroke-opacity="0.62" stroke-width="0.6"/>'
          f'<text x="{rt_x}" y="{by + 24.4}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.55" font-weight="700" fill="#FDA4AF">{blbl}</text></g>'
          for bn, by, blbl in [(4, 214, "L4 · CITY"), (3, 534, "L3 · MX"), (2, 692, "L2 · CORE"), (1, 840, "L1 · BASE")]
      )}
      <rect x="{rt_x - 7.5}" y="742" width="15" height="62" rx="2.5" fill="#210811" stroke="#FF4D6D" stroke-opacity="0.7" stroke-width="0.65"/>
      <text x="{rt_x + 2.3}" y="773" text-anchor="middle" transform="rotate(-90 {rt_x + 2.3} 773)" font-family="{FONT_MONO}" font-size="5.7" font-weight="700" letter-spacing="0.8" fill="#FDA4AF">RED THREAD</text>
    </g>

    <!-- 3M. GLIDING GLOWING DATA PACKET ORBS (driven by JS getPointAtLength!) -->
    <g id="data-packets">
      <!-- L3 silver pipes -->
      <circle class="packet" data-path="path-l3-lu" data-cycles="2" data-offset="0.00" r="8.0" fill="url(#orbEmerald)"/>
      <circle class="packet" data-path="path-l3-lu" data-cycles="2" data-offset="0.50" r="6.5" fill="url(#orbEmerald)"/>
      <circle class="packet" data-path="path-l3-ll" data-cycles="2" data-offset="0.25" r="7.0" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-l3-mr" data-cycles="2" data-offset="0.10" r="8.2" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-l3-ml" data-cycles="2" data-offset="0.60" r="6.2" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-l3-ru" data-cycles="2" data-offset="0.30" r="7.8" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-l3-rl" data-cycles="2" data-offset="0.75" r="6.8" fill="url(#orbCyan)"/>

      <!-- L2 suspension bridge bidirectional golden packets -->
      <circle class="packet" data-path="path-bridge-out" data-cycles="2" data-offset="0.00" r="8.5" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-bridge-out" data-cycles="2" data-offset="0.50" r="6.5" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-bridge-in" data-cycles="2" data-offset="0.25" r="8.0" fill="url(#orbAmber)"/>

      <!-- L2 governance intake packets -->
      <circle class="packet" data-path="path-gov-zvei" data-cycles="1" data-offset="0.00" r="7.0" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-gov-vdma" data-cycles="1" data-offset="0.33" r="7.5" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-gov-bitkom" data-cycles="1" data-offset="0.66" r="7.0" fill="url(#orbCyan)"/>

      <!-- Central Digital Thread opposing telemetry orbs -->
      <circle class="packet" data-path="path-dt-up" data-cycles="2" data-offset="0.00" r="8.0" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-dt-up" data-cycles="2" data-offset="0.50" r="6.5" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-dt-dn" data-cycles="2" data-offset="0.25" r="7.5" fill="url(#orbAmber)"/>

      <!-- L3 <-> L4 vertical packets -->
      <circle class="packet" data-path="path-l34-eu" data-cycles="2" data-offset="0.15" r="6.5" fill="url(#orbEmerald)"/>
      <circle class="packet" data-path="path-l34-vu" data-cycles="2" data-offset="0.45" r="6.5" fill="url(#orbViolet)"/>
      <circle class="packet" data-path="path-l34-al" data-cycles="2" data-offset="0.20" r="6.0" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-l34-ar" data-cycles="2" data-offset="0.70" r="6.0" fill="url(#orbAmber)"/>

      <!-- Cross-district horizontal city packets -->
      <circle class="packet" data-path="path-xd-lc" data-cycles="2" data-offset="0.00" r="6.6" fill="url(#orbEmerald)"/>
      <circle class="packet" data-path="path-xd-cl" data-cycles="2" data-offset="0.50" r="6.0" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-xd-cr" data-cycles="2" data-offset="0.25" r="6.6" fill="url(#orbAmber)"/>
      <circle class="packet" data-path="path-xd-rc" data-cycles="2" data-offset="0.75" r="6.0" fill="url(#orbViolet)"/>

      <!-- L2 AAS Crystal -> Panel B pointer orbs -->
      <circle class="packet" data-path="path-aas-b" data-cycles="2" data-offset="0.00" r="8.2" fill="url(#orbCyan)"/>
      <circle class="packet" data-path="path-aas-b" data-cycles="2" data-offset="0.50" r="7.0" fill="url(#orbCyan)"/>

      <!-- Red Thread ascending hero crimson orb -->
      <circle class="packet" data-path="path-rt-trunk" data-cycles="1" data-offset="0.00" r="10.0" fill="url(#orbCrimson)"/>
      <circle class="packet" data-path="path-rt-trunk" data-cycles="1" data-offset="0.50" r="7.5" fill="url(#orbCrimson)"/>

      <!-- OSS Spine ascending emerald orb -->
      <circle class="packet" data-path="path-oss-rail" data-cycles="1" data-offset="0.25" r="7.5" fill="url(#orbEmerald)"/>
    </g>
  </g>

  <!-- =================================================================== -->
  <!-- 4. FLOATING GLASSMORPHIC VECTOR LABELS (NON-OBSTRUCTING, RAZOR-SHARP) -->
  <!-- =================================================================== -->
  <g id="floating-labels" filter="url(#pillShadow)">

    <!-- LAYER 4: 3 Floating District Header + Entity Pills (cleanly ABOVE 3D skylines!) -->
    <!-- 4a. Research Engine (Emerald) -->
    <g>
      <rect x="526" y="120" width="312" height="53" rx="6.5" fill="rgba(5,18,16,0.88)" stroke="#34D399" stroke-opacity="0.84" stroke-width="1.2"/>
      <rect x="526" y="120" width="312" height="3.2" rx="1.6" fill="#34D399"/>
      <text x="682" y="137.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="700" letter-spacing="1.15" fill="#6EE7B7">RESEARCH ENGINE <tspan font-family="{FONT_MONO}" font-size="6.8" font-weight="600" fill="#A7F3D0">({res_total} IN REPO)</tspan></text>
      <text x="682" y="151.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.75" font-weight="600" fill="#F1F5F9">Fraunhofer IOSB · IESE · ISST · IPA · RWTH Aachen</text>
      <text x="682" y="163.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.6" font-weight="600" fill="#CBD5E1">ARENA2036 · TU Munich · TU Dresden · <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="700" fill="#34D399">+{res_rem} in repo</tspan></text>
    </g>

    <!-- 4b. OT Adopters · Hardware (Amber) -->
    <g>
      <rect x="846" y="120" width="312" height="53" rx="6.5" fill="rgba(22,14,5,0.88)" stroke="#F59E0B" stroke-opacity="0.86" stroke-width="1.2"/>
      <rect x="846" y="120" width="312" height="3.2" rx="1.6" fill="#F59E0B"/>
      <text x="1002" y="137.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="700" letter-spacing="1.05" fill="#FDE68A">OT ADOPTERS · HARDWARE <tspan font-family="{FONT_MONO}" font-size="6.8" font-weight="600" fill="#FEF3C7">({ot_total} IN REPO)</tspan></text>
      <text x="1002" y="151.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.75" font-weight="600" fill="#F8FAFC">Festo · Bosch* · Siemens* · Phoenix Contact · SICK</text>
      <text x="1002" y="163.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.6" font-weight="600" fill="#CBD5E1">HARTING · TRUMPF · Lenze · <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="700" fill="#FBBF24">+{ot_rem} in repo</tspan></text>
    </g>

    <!-- 4c. IT Enablers · Software (Violet) -->
    <g>
      <rect x="1166" y="120" width="312" height="53" rx="6.5" fill="rgba(16,10,30,0.88)" stroke="#A78BFA" stroke-opacity="0.86" stroke-width="1.2"/>
      <rect x="1166" y="120" width="312" height="3.2" rx="1.6" fill="#A78BFA"/>
      <text x="1322" y="137.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="700" letter-spacing="1.05" fill="#DDD6FE">IT ENABLERS · SOFTWARE <tspan font-family="{FONT_MONO}" font-size="6.8" font-weight="600" fill="#EDE9FE">({it_total} IN REPO)</tspan></text>
      <text x="1322" y="151.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.6" font-weight="600" fill="#F8FAFC">SAP · Microsoft · Siemens Xcelerator* · Bosch Digital</text>
      <text x="1322" y="163.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.35" font-weight="600" fill="#CBD5E1">XITASO · Cumulocity <tspan font-family="{FONT_MONO}" font-size="6.0" fill="#C4B5FD">(ex-SAG){c_cum}</tspan> · Tomorrow Things · sovity · <tspan font-family="{FONT_MONO}" font-size="6.7" font-weight="700" fill="#A78BFA">+{it_rem}</tspan></text>
    </g>

    <!-- Sleek Horizontal Integrators (C-05) & Global Reach (C-04) Ribbon framing L4 -->
    <g>
      <rect x="526" y="179" width="952" height="22" rx="4.5" fill="url(#siRibbon)" stroke="#FB7185" stroke-opacity="0.72" stroke-width="0.95"/>
      <rect x="531" y="183" width="3.5" height="14" rx="1.2" fill="#FB7185"/>
      <text x="541" y="193.2" font-family="{FONT_MONO}" font-size="6.95" font-weight="700" fill="#FDA4AF">SYSTEM INTEGRATORS <tspan font-weight="500" fill="#CBD5E1">({si_total} · C-05):</tspan></text>
      <text x="698" y="193.2" font-family="{FONT_SANS}" font-size="7.8" font-weight="600" fill="#FFE4E6">Accenture <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#38BDF8">{c_acc}</tspan> · Capgemini · MHP · msg · BearingPoint · Deloitte</text>
      <line x1="1062" y1="183.5" x2="1062" y2="196.5" stroke="#475569" stroke-width="0.9"/>
      <text x="1072" y="193.2" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" fill="#5EEAD4">GLOBAL <tspan font-weight="500" fill="#94A3B8">(C-04):</tspan></text>
      <text x="1152" y="193.2" font-family="{FONT_SANS}" font-size="7.7" font-weight="600" fill="#F1F5F9">IndustryApps (SG) <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#38BDF8">{c_indapp}</tspan> · DTC · RRI (JP) · CESMII</text>
      <text x="1471" y="192.6" text-anchor="end" font-family="{FONT_MONO}" font-size="5.6" fill="#94A3B8">*dual OT+IT</text>
    </g>

    <!-- Floating Crisp IEC 61406 Digital Nameplate QR Badge beside Amber Factory Island -->
    <g>
      <path d="M 1114,{y(258)} Q 1134,{y(236)} 1147,{y(226)}" fill="none" stroke="#FBBF24" stroke-width="1.2" stroke-dasharray="2.5 2"/>
      <circle cx="1114" cy="{y(258)}" r="2.2" fill="#FDE68A"/>
      {draw_qr_mini(1148, y(205), 25.0)}
      <rect x="1132" y="{y(233)}" width="58" height="11.5" rx="2.2" fill="#171005" fill-opacity="0.92" stroke="#FBBF24" stroke-opacity="0.72" stroke-width="0.6"/>
      <text x="1161" y="{y(240.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" font-weight="700" fill="#FDE68A">IEC 61406 {c_61406}</text>
    </g>

    <!-- LAYER 3: 4 Floating Hub Badges (100% clear of the 3D holographic car/robot/turbine/pylon!) -->
    <!-- Catena-X / Cofinity-X (LIVE!) -->
    <g>
      <line x1="654" y1="{y(550)}" x2="622" y2="{y(564)}" stroke="#22C55E" stroke-width="1.2" stroke-opacity="0.85"/>
      <rect x="454" y="{y(552)}" width="174" height="36" rx="5.5" fill="rgba(4,24,18,0.92)" stroke="#22C55E" stroke-width="1.45"/>
      {mat_dot("production", 467, y(565), 3.6)}
      <text x="476" y="{y(568)}" font-family="{FONT_SANS}" font-size="9.2" font-weight="800" fill="#F8FAFC">Catena-X / Cofinity-X <tspan font-family="{FONT_MONO}" font-size="6.4" font-weight="600" fill="#38BDF8">{c_catena}</tspan></text>
      <text x="476" y="{y(580.5)}" font-family="{FONT_MONO}" font-size="6.6" font-weight="700" fill="#4ADE80">LIVE · 1,069 orgs <tspan font-weight="500" fill="#A7F3D0">(+487%)</tspan></text>
    </g>

    <!-- Factory-X -->
    <g>
      <rect x="752" y="{y(567)}" width="150" height="30" rx="5" fill="rgba(5,19,29,0.92)" stroke="#67E8F9" stroke-opacity="0.74" stroke-width="1.05"/>
      {mat_dot("completed", 764, y(578), 3.1)}
      <text x="772" y="{y(581)}" font-family="{FONT_SANS}" font-size="8.9" font-weight="700" fill="#F8FAFC">Factory-X <tspan font-family="{FONT_MONO}" font-size="6.3" fill="#38BDF8">{c_factory}</tspan></text>
      <text x="772" y="{y(591.8)}" font-family="{FONT_MONO}" font-size="6.2" fill="#BAE6FD">Production · ~€153M · Jun '26</text>
    </g>

    <!-- Aerospace-X -->
    <g>
      <rect x="1102" y="{y(567)}" width="152" height="30" rx="5" fill="rgba(5,19,29,0.92)" stroke="#67E8F9" stroke-opacity="0.74" stroke-width="1.05"/>
      {mat_dot("completed", 1114, y(578), 3.1)}
      <text x="1122" y="{y(581)}" font-family="{FONT_SANS}" font-size="8.9" font-weight="700" fill="#F8FAFC">Aerospace-X <tspan font-family="{FONT_MONO}" font-size="6.3" fill="#38BDF8">{c_aero}</tspan></text>
      <text x="1122" y="{y(591.8)}" font-family="{FONT_MONO}" font-size="6.2" fill="#BAE6FD">Aviation · ~€56M · Jun '26</text>
    </g>

    <!-- energy data-X (cleanly docked right of slab, clear of suspension bridge!) -->
    <g>
      <line x1="1364" y1="{y(515)}" x2="1420" y2="{y(490)}" stroke="#67E8F9" stroke-width="1.15" stroke-opacity="0.82"/>
      <rect x="1420" y="{y(467)}" width="166" height="33" rx="5" fill="rgba(5,19,29,0.92)" stroke="#67E8F9" stroke-opacity="0.74" stroke-width="1.05"/>
      {mat_dot("completed", 1432, y(479.5), 3.1)}
      <text x="1440" y="{y(482.5)}" font-family="{FONT_SANS}" font-size="8.8" font-weight="700" fill="#F8FAFC">energy data-X <tspan font-family="{FONT_MONO}" font-size="6.3" fill="#38BDF8">{c_energy}</tspan></text>
      <text x="1440" y="{y(493.5)}" font-family="{FONT_MONO}" font-size="6.1" fill="#BAE6FD">Power Grid · ~€9.5M · Sep '26</text>
    </g>

    <!-- Layer 3 Sovereign Highway Eyebrow + Compact Secondary Dataspaces Card (open studio sky left of L3!) -->
    <g>
      <rect x="444" y="{y(414)}" width="206" height="58" rx="5.5" fill="rgba(4,18,28,0.90)" stroke="#22F2E6" stroke-opacity="0.60" stroke-width="0.95"/>
      <text x="453" y="{y(427)}" font-family="{FONT_MONO}" font-size="6.15" font-weight="700" letter-spacing="0.45" fill="#22F2E6">MANUFACTURING-X HIGHWAY {c_mx}</text>
      <text x="453" y="{y(439)}" font-family="{FONT_SANS}" font-size="6.85" font-weight="600" fill="#E2E8F0"><tspan fill="#4ADE80">●</tspan> HCDP {c_hcdp} · MDS {c_mds}  <tspan fill="#38BDF8">◯</tspan> RoX {c_rox}</text>
      <text x="453" y="{y(450.5)}" font-family="{FONT_SANS}" font-size="6.45" fill="#CBD5E1"><tspan fill="#CBD5E1">◆</tspan> Semiconductor-X · Chem-X · Transfer-X {c_tx}</text>
      <text x="453" y="{y(462)}" font-family="{FONT_SANS}" font-size="6.75" fill="#CBD5E1"><tspan fill="#FBBF24">◐</tspan> Furniture-X {c_furn} · <tspan font-family="{FONT_MONO}" font-size="6.15" font-weight="700" fill="#5EEAD4">+{ds_rem} in repo</tspan></text>
    </g>

    <!-- Layer 3 Protocol Backbone Compact Card (open studio sky right of L3!) -->
    <g>
      <rect x="1398" y="{y(404)}" width="188" height="54" rx="5.5" fill="rgba(4,18,28,0.90)" stroke="#22F2E6" stroke-opacity="0.60" stroke-width="0.95"/>
      <text x="1407" y="{y(417)}" font-family="{FONT_MONO}" font-size="6.0" font-weight="700" letter-spacing="0.4" fill="#22F2E6">DATASPACE PROTOCOL BACKBONE</text>
      <text x="1407" y="{y(428.5)}" font-family="{FONT_MONO}" font-size="6.05" fill="#F1F5F9">Eclipse EDC {c_edc} · Tractus-X {c_trx}</text>
      <text x="1407" y="{y(439.5)}" font-family="{FONT_MONO}" font-size="5.95" fill="#BAE6FD">DSP (ISO DIS 26450) {c_dsp}</text>
      <text x="1407" y="{y(450.5)}" font-family="{FONT_MONO}" font-size="5.85" fill="#BAE6FD">DCP (DIS 26451) {c_dcp} · IDSA {c_idsa} · Gaia-X {c_gaiax}</text>
    </g>

    <!-- LAYER 2: Founding Associations + Floating AAS v3.2 Tag + IDTA Hub Plaque + OPC Foundation Station -->
    <!-- Left Governance Wing Card: ZVEI, VDMA, Bitkom -->
    <g>
      <rect x="462" y="{y(618)}" width="212" height="111" rx="6.5" fill="rgba(7,15,26,0.92)" stroke="#64748B" stroke-opacity="0.82" stroke-width="1.1"/>
      <text x="473" y="{y(632)}" font-family="{FONT_MONO}" font-size="6.2" font-weight="700" letter-spacing="0.6" fill="#94A3B8">L2 · IDTA FOUNDERS {c_found}</text>
      <!-- ZVEI row -->
      <rect x="471" y="{y(638)}" width="194" height="22" rx="3.5" fill="#0B1A2D" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="0.8"/>
      <text x="481" y="{y(652.5)}" font-family="{FONT_DISPLAY}" font-size="11.8" font-weight="700" letter-spacing="0.9" fill="#FFFFFF">ZVEI</text>
      <text x="657" y="{y(651.5)}" text-anchor="end" font-family="{FONT_SANS}" font-size="7.3" font-weight="600" fill="#93C5FD">Electro &amp; Digital</text>
      <!-- VDMA row -->
      <rect x="471" y="{y(664)}" width="194" height="22" rx="3.5" fill="#0B1A2D" stroke="#F59E0B" stroke-opacity="0.55" stroke-width="0.8"/>
      <text x="481" y="{y(678.5)}" font-family="{FONT_DISPLAY}" font-size="11.8" font-weight="700" letter-spacing="0.7" fill="#FFFFFF">VDMA</text>
      <text x="657" y="{y(677.5)}" text-anchor="end" font-family="{FONT_SANS}" font-size="7.3" font-weight="600" fill="#FCD34D">Machinery &amp; umati</text>
      <!-- Bitkom row -->
      <rect x="471" y="{y(690)}" width="194" height="22" rx="3.5" fill="#0B1A2D" stroke="#22D3EE" stroke-opacity="0.55" stroke-width="0.8"/>
      <text x="481" y="{y(704.2)}" font-family="{FONT_SANS}" font-size="10.2" font-weight="800"><tspan fill="#38BDF8">bit</tspan><tspan fill="#FFFFFF">kom</tspan></text>
      <text x="657" y="{y(703.5)}" text-anchor="end" font-family="{FONT_SANS}" font-size="7.3" font-weight="600" fill="#67E8F9">Digital &amp; Cloud</text>
      <text x="568" y="{y(722.5)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.65" fill="#CBD5E1">+ 20 founding companies · SCI 4.0</text>
    </g>

    <!-- Tiny Floating AAS v3.2 Crystal Tag (leaves crystal 100% unobstructed!) -->
    <g>
      <rect x="850" y="{y(598)}" width="84" height="21" rx="4" fill="rgba(4,28,42,0.92)" stroke="#22F2E6" stroke-width="1.15"/>
      <text x="892" y="{y(607.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" fill="#ECFEFF">AAS v3.2</text>
      <text x="892" y="{y(615.5)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.3" fill="#67E8F9">CORE CRYSTAL {c_aas}</text>
      <line x1="934" y1="{y(609)}" x2="948" y2="{y(614)}" stroke="#22F2E6" stroke-width="1.1"/>
    </g>

    <!-- IDTA Central Plaque (just below glowing turbine aperture, above RAMI cube!) -->
    <g>
      <rect x="914" y="{y(712)}" width="176" height="32" rx="5.5" fill="rgba(7,26,56,0.93)" stroke="#38BDF8" stroke-width="1.35"/>
      <text x="1002" y="{y(726.5)}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.5" font-weight="700" letter-spacing="1.4" fill="#FFFFFF">IDTA <tspan font-family="{FONT_MONO}" font-size="6.8" font-weight="600" fill="#7DD3FC">· 142 members {c_idta}</tspan></text>
      <text x="1002" y="{y(738)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#BAE6FD">est. 2020 · +17 partners · Open Governance</text>
    </g>

    <!-- Right OPC Foundation Anchor Pylon Badge (docked cleanly beside 3D silver bridge!) -->
    <g>
      <line x1="1434" y1="{y(638)}" x2="1456" y2="{y(638)}" stroke="#FBBF24" stroke-width="1.4"/>
      <rect x="1454" y="{y(592)}" width="134" height="92" rx="6.5" fill="rgba(9,19,33,0.92)" stroke="#FBBF24" stroke-opacity="0.82" stroke-width="1.2"/>
      <text x="1521" y="{y(608)}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" letter-spacing="0.4" fill="#FFFFFF">OPC Foundation</text>
      <text x="1521" y="{y(619.5)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#7DD3FC">OPC UA · IEC 62541 {c_opc}</text>
      <line x1="1464" y1="{y(627)}" x2="1578" y2="{y(627)}" stroke="#1E3A5F" stroke-width="0.8"/>
      <text x="1464" y="{y(640)}" font-family="{FONT_MONO}" font-size="6.35" font-weight="600" fill="#FDE68A">▸ OPC 30270 I4AAS {c_i4aas}</text>
      <text x="1464" y="{y(652)}" font-family="{FONT_MONO}" font-size="6.35" font-weight="600" fill="#E2E8F0">▸ OPC UA FX {c_opcfx}</text>
      <rect x="1462" y="{y(660)}" width="118" height="17" rx="3" fill="#1F1607" stroke="#FBBF24" stroke-opacity="0.65" stroke-width="0.65"/>
      <text x="1521" y="{y(671)}" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.15" font-weight="700" font-style="italic" fill="#FDE68A">Modeling, Security &amp; Transport</text>
    </g>
    <!-- Small floating bridge tag -->
    <g>
      <rect x="1282" y="{y(674)}" width="102" height="14" rx="2.5" fill="#181105" fill-opacity="0.90" stroke="#F59E0B" stroke-opacity="0.68" stroke-width="0.65"/>
      <text x="1333" y="{y(683.5)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.55" font-weight="700" fill="#FDE68A">I4AAS BRIDGE {c_i4aas}</text>
    </g>

    <!-- LAYER 1: Bedrock Callout Cards cleanly flanking the granite plinth & RAMI 4.0 cube -->
    <!-- RAMI 4.0 Front Cube Tag -->
    <g>
      <line x1="1001" y1="{y(862)}" x2="1001" y2="{y(918)}" stroke="#67E8F9" stroke-width="1.2" stroke-dasharray="2.5 2"/>
      <rect x="890" y="{y(918)}" width="222" height="30" rx="4.5" fill="rgba(7,16,28,0.94)" stroke="#38BDF8" stroke-opacity="0.72" stroke-width="1.0"/>
      <text x="1001" y="{y(930.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.95" font-weight="700" fill="#F8FAFC">RAMI 4.0 · DIN SPEC 91345 <tspan fill="#38BDF8">{c_rami}</tspan></text>
      <text x="1001" y="{y(941.8)}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.65" fill="#94A3B8">IEC PAS 63088 withdrawn 2024 {c_63088}</text>
    </g>

    <!-- Left Plinth Card: German Policy (May 2025 Cabinet) -->
    <g>
      <rect x="448" y="796" width="268" height="72" rx="6" fill="rgba(7,15,26,0.92)" stroke="#475569" stroke-width="1.05"/>
      <rect x="454" y="805" width="3.5" height="11" fill="#0F172A" stroke="#64748B" stroke-width="0.35"/>
      <rect x="454" y="816" width="3.5" height="11" fill="#DC2626"/>
      <rect x="454" y="827" width="3.5" height="11" fill="#FACC15"/>
      <text x="465" y="812" font-family="{FONT_MONO}" font-size="6.7" font-weight="700" letter-spacing="0.7" fill="#93C5FD">GERMAN POLICY · MAY 2025 CABINET</text>
      <text x="465" y="828" font-family="{FONT_SANS}" font-size="9.2" font-weight="700" fill="#F8FAFC">BMWE <tspan font-size="7.1" font-weight="500" fill="#94A3B8">(fka BMWK)</tspan> · BMFTR <tspan font-size="7.1" font-weight="500" fill="#94A3B8">(fka BMBF)</tspan></text>
      <text x="465" y="841.5" font-family="{FONT_SANS}" font-size="8.7" font-weight="700" fill="#F8FAFC">BMDS <tspan font-size="7.1" font-weight="500" fill="#7DD3FC">(new Digital Ministry)</tspan> <tspan font-family="{FONT_MONO}" font-size="6.4" fill="#38BDF8">{c_cab}</tspan></text>
      <text x="465" y="857" font-family="{FONT_SANS}" font-size="8.4" font-weight="700" fill="#E2E8F0">Plattform Industrie 4.0 <tspan font-family="{FONT_MONO}" font-size="6.3" fill="#38BDF8">{c_pi40}</tspan></text>
    </g>

    <!-- Lower-Left Plinth Card: EU Regulation -->
    <g>
      <rect x="448" y="877" width="398" height="74" rx="6" fill="rgba(7,15,26,0.92)" stroke="#3B82F6" stroke-opacity="0.72" stroke-width="1.05"/>
      {draw_eu_stars(463, 891, 5.2)}
      <text x="476" y="893.5" font-family="{FONT_MONO}" font-size="6.7" font-weight="700" letter-spacing="0.7" fill="#FDE047">EU REGULATORY DRIVERS · NEW IN v2</text>
      <text x="458" y="911" font-family="{FONT_SANS}" font-size="8.5" font-weight="700" fill="#F8FAFC">ESPR / DPP <tspan font-family="{FONT_MONO}" font-size="6.3" font-weight="500" fill="#CBD5E1">(EU) 2024/1781 {c_espr}</tspan> · <tspan fill="#E0F2FE">6 JTC 24 ENs</tspan> <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#7DD3FC">(EN 18216, 18219–23) {c_dpp}{c_jtc24}</tspan></text>
      <text x="458" y="926.5" font-family="{FONT_SANS}" font-size="8.4" font-weight="700" fill="#F8FAFC">Battery Reg <tspan font-family="{FONT_MONO}" font-size="6.2" font-weight="500" fill="#CBD5E1">2023/1542 {c_batt}</tspan> <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#FBBF24">(Feb 2027)</tspan> · Data Act <tspan font-family="{FONT_MONO}" font-size="6.2" fill="#38BDF8">{c_dataact}</tspan> · CRA <tspan font-family="{FONT_MONO}" font-size="6.2" fill="#38BDF8">{c_cra}</tspan></text>
      <text x="458" y="941" font-family="{FONT_MONO}" font-size="5.85" fill="#94A3B8">DIN · DKE · SCI 4.0 national standardization alignment</text>
    </g>

    <!-- Right Plinth Card: International Standards & Semantic Dictionaries -->
    <g>
      <rect x="1200" y="810" width="386" height="140" rx="6" fill="rgba(7,15,26,0.92)" stroke="#14E0D4" stroke-opacity="0.62" stroke-width="1.05"/>
      <rect x="1210" y="819" width="21" height="14.5" rx="2" fill="#0369A1" stroke="#38BDF8" stroke-width="0.6"/>
      <text x="1220.5" y="829" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="7.8" font-weight="700" fill="#FFFFFF">IEC</text>
      <rect x="1234" y="819" width="21" height="14.5" rx="2" fill="#1D4ED8" stroke="#60A5FA" stroke-width="0.6"/>
      <text x="1244.5" y="829" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="7.8" font-weight="700" fill="#FFFFFF">ISO</text>
      <text x="1262" y="829.2" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" letter-spacing="0.65" fill="#7DD3FC">INTL. STANDARDS &amp; SEMANTICS</text>
      <line x1="1210" y1="840" x2="1576" y2="840" stroke="#1E293B" stroke-width="0.8"/>
      <text x="1212" y="857" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="#F8FAFC">IEC 63278-1/-4:2026 <tspan font-family="{FONT_SANS}" font-size="7.2" font-weight="500" fill="#94A3B8">AAS Series</tspan> <tspan font-size="6.4" fill="#38BDF8">{c_63278_1}{c_63278_4}</tspan></text>
      <text x="1212" y="874.5" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#F8FAFC">ISO 23247-1..6:2026 <tspan font-family="{FONT_SANS}" font-size="7.0" font-weight="500" fill="#94A3B8">DT Mfg</tspan> <tspan font-size="6.2" fill="#38BDF8">{c_23247_1}{c_23247_5}{c_23247_6}</tspan></text>
      <text x="1212" y="891.5" font-family="{FONT_MONO}" font-size="7.6" font-weight="700" fill="#E2E8F0">IEC 61406 <tspan font-family="{FONT_SANS}" font-size="6.9" font-weight="500" fill="#94A3B8">ID Link {c_61406}</tspan> · IEC 62890 <tspan font-family="{FONT_SANS}" font-size="6.8" font-weight="500" fill="#94A3B8">Lifecycle {c_62890}</tspan></text>
      <!-- Semantic dictionary twin sub-boxes -->
      <rect x="1212" y="903" width="176" height="36" rx="4" fill="#07222A" stroke="#22F2E6" stroke-opacity="0.55" stroke-width="0.8"/>
      <text x="1221" y="918" font-family="{FONT_SANS}" font-size="9.4" font-weight="700" fill="#F8FAFC">ECLASS 17.0 <tspan font-family="{FONT_MONO}" font-size="6.4" fill="#34D399">{c_eclass}</tspan></text>
      <text x="1221" y="930.5" font-family="{FONT_MONO}" font-size="6.1" fill="#99F6E4">Nov 2026 · IRDI · C-02</text>
      <rect x="1398" y="903" width="176" height="36" rx="4" fill="#0A1D31" stroke="#38BDF8" stroke-opacity="0.52" stroke-width="0.8"/>
      <text x="1407" y="918" font-family="{FONT_SANS}" font-size="9.4" font-weight="700" fill="#F8FAFC">IEC CDD <tspan font-family="{FONT_MONO}" font-size="6.4" fill="#38BDF8">{c_cdd}</tspan></text>
      <text x="1407" y="930.5" font-family="{FONT_MONO}" font-size="6.1" fill="#BAE6FD">IEC 61360 global props</text>
    </g>

    <!-- Bottom Plinth Inscription -->
    <text x="1001" y="982" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.2" font-weight="600" font-style="italic" letter-spacing="0.4" fill="#94A3B8">“Built on open consensus, sovereign data spaces, international standards, and verifiable semantics.”</text>
  </g>

  <!-- =================================================================== -->
  <!-- 5. HERO HEADER STRIP (y: 12 .. 101) -->
  <!-- =================================================================== -->
  <g id="hero-header">
    <rect x="18" y="12" width="1884" height="90" rx="8" fill="url(#headerBg)" stroke="#1E3A5F" stroke-width="1.0"/>
    <line x1="210" y1="102" x2="1710" y2="102" stroke="url(#headerRule)" stroke-width="1.5"/>

    <!-- Left stamp -->
    <rect x="32" y="21" width="176" height="29" rx="4.5" fill="#06121F" stroke="#334155" stroke-width="0.85"/>
    <polygon points="47,26.5 55,31 55,40 47,44.5 39,40 39,31" fill="#083344" stroke="#22F2E6" stroke-width="1.1"/>
    <polygon points="47,30.5 51,33 51,38 47,40.5 43,38 43,33" fill="#A5F3FC"/>
    <text x="63" y="34" font-family="{FONT_MONO}" font-size="6.6" font-weight="700" letter-spacing="0.7" fill="#67E8F9">HYBRID 3D MONOGRAPH</text>
    <text x="63" y="43.5" font-family="{FONT_MONO}" font-size="5.7" fill="#94A3B8">DE / EU · 4.0s SEAMLESS LOOP</text>

    <!-- Title -->
    <text x="954" y="46.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="37.5" font-weight="700" letter-spacing="3.0" fill="url(#titleGrad)">THE GERMAN DIGITAL TWIN ECOSYSTEM</text>

    <!-- Right pulsing live pill -->
    <rect x="1604" y="21" width="284" height="29" rx="14.5" fill="#072233" stroke="#22F2E6" stroke-opacity="0.88" stroke-width="1.2"/>
    <circle id="hdr-live-halo" cx="1622" cy="35.5" r="7.5" fill="#22C55E" fill-opacity="0.35"/>
    <circle cx="1622" cy="35.5" r="3.8" fill="#22C55E"/>
    <text x="1752" y="39" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.0" font-weight="700" letter-spacing="0.75" fill="#ECFEFF">v2.0 · DEC 2026 · LIVE ARCHITECTURE</text>

    <!-- 4 Crisp Thesis Subtitle Pills -->
    <g>
      <rect x="200" y="56" width="374" height="21" rx="4" fill="#091625" stroke="#22F2E6" stroke-opacity="0.52" stroke-width="0.85"/>
      <rect x="200" y="56" width="3.5" height="21" rx="1.4" fill="#22F2E6"/>
      <text x="212" y="69.5" font-family="{FONT_MONO}" font-size="6.85" font-weight="700" fill="#22F2E6">FEDERATED STANDARD</text>
      <text x="565" y="69.5" text-anchor="end" font-family="{FONT_SANS}" font-size="8.15" font-weight="600" fill="#F1F5F9">AAS v3.2 / IEC 63278 {c_aas}{c_63278_1}</text>

      <rect x="588" y="56" width="332" height="21" rx="4" fill="#091625" stroke="#34D399" stroke-opacity="0.52" stroke-width="0.85"/>
      <rect x="588" y="56" width="3.5" height="21" rx="1.4" fill="#34D399"/>
      <text x="600" y="69.5" font-family="{FONT_MONO}" font-size="6.85" font-weight="700" fill="#34D399">OPEN GOVERNANCE</text>
      <text x="911" y="69.5" text-anchor="end" font-family="{FONT_SANS}" font-size="8.15" font-weight="600" fill="#F1F5F9">IDTA · 142 Members {c_idta}</text>

      <rect x="934" y="56" width="376" height="21" rx="4" fill="#091625" stroke="#38BDF8" stroke-opacity="0.52" stroke-width="0.85"/>
      <rect x="934" y="56" width="3.5" height="21" rx="1.4" fill="#38BDF8"/>
      <text x="946" y="69.5" font-family="{FONT_MONO}" font-size="6.85" font-weight="700" fill="#38BDF8">SOVEREIGN HIGHWAY</text>
      <text x="1301" y="69.5" text-anchor="end" font-family="{FONT_SANS}" font-size="8.15" font-weight="600" fill="#F1F5F9">Manufacturing-X · EDC/DSP {c_mx}{c_dsp}</text>

      <rect x="1324" y="56" width="396" height="21" rx="4" fill="#091625" stroke="#F59E0B" stroke-opacity="0.52" stroke-width="0.85"/>
      <rect x="1324" y="56" width="3.5" height="21" rx="1.4" fill="#F59E0B"/>
      <text x="1336" y="69.5" font-family="{FONT_MONO}" font-size="6.85" font-weight="700" fill="#FBBF24">FULL LIFECYCLE</text>
      <text x="1711" y="69.5" text-anchor="end" font-family="{FONT_SANS}" font-size="8.15" font-weight="600" fill="#F1F5F9">EU DPP Ready · Type→Batch→Inst {c_espr}{c_62890}</text>
    </g>

    <!-- Stats Bar -->
    <text x="960" y="93.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.6" font-weight="600" letter-spacing="0.95" fill="#94A3B8">
      <tspan font-weight="800" fill="#FFFFFF">{total_entities}</tspan> ENTITIES   ·   <tspan font-weight="800" fill="#67E8F9">{total_standards}</tspan> STANDARDS &amp; LAWS   ·   <tspan font-weight="800" fill="#6EE7B7">{total_smts}</tspan> IDTA TEMPLATES   ·   <tspan font-weight="800" fill="#FDE68A">{total_tools}</tspan> OSS REPOS   ·   <tspan font-weight="800" fill="#DDD6FE">{total_citations}</tspan> CITATIONS   ·   <tspan fill="#64748B">VERIFIED 2026-12-05 · CC BY 4.0</tspan>
    </text>
  </g>

  <!-- =================================================================== -->
  <!-- 6. LEFT GLASSMORPHIC SIDEBAR (Panel A + 2025->2026 Shifts + Key) -->
  <!-- =================================================================== -->
  <g id="left-sidebar">
    <!-- Panel A: Open-Source Toolkit -->
    <rect x="18" y="112" width="302" height="538" rx="8" fill="url(#glassPanel)" stroke="#34D399" stroke-opacity="0.62" stroke-width="1.2"/>
    <circle cx="40" cy="135" r="11.5" fill="#064E3B" stroke="#34D399" stroke-width="1.3"/>
    <text x="40" y="139.4" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" fill="#ECFEFF">A</text>
    <text x="59" y="133.5" font-family="{FONT_DISPLAY}" font-size="13.6" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">OPEN-SOURCE TOOLKIT</text>
    <text x="59" y="144.8" font-family="{FONT_MONO}" font-size="6.45" fill="#6EE7B7">6-stage flow · {total_tools} OSS repos · C-03 {c_edt}</text>
    <line x1="32" y1="154.5" x2="306" y2="154.5" stroke="#1E3A3A" stroke-width="0.9"/>
    {"".join(tk_svg)}
    {ci_loop_svg}
    <text x="169" y="640.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.0" fill="#6EE7B7">v2 fix: Validate moved BEFORE Host (CI/CD)</text>

    <!-- 2025 -> 2026 Shifts Mini-Card -->
    <rect x="18" y="662" width="302" height="250" rx="8" fill="url(#glassPanel)" stroke="#38BDF8" stroke-opacity="0.52" stroke-width="1.1"/>
    <circle cx="40" cy="684" r="11" fill="#0C2D48" stroke="#38BDF8" stroke-width="1.2"/>
    <text x="40" y="688.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.5" font-weight="800" fill="#7DD3FC">Δ</text>
    <text x="58" y="682.5" font-family="{FONT_DISPLAY}" font-size="13.0" font-weight="700" letter-spacing="0.75" fill="#F8FAFC">2025 → 2026 SHIFTS</text>
    <text x="58" y="693.5" font-family="{FONT_MONO}" font-size="6.25" fill="#7DD3FC">Key verified deltas since v1 (Dec 2025)</text>
    <line x1="32" y1="702" x2="306" y2="702" stroke="#1E293B" stroke-width="0.85"/>
    {"".join(shift_svg)}

    <!-- Compact Flow & Maturity Legend -->
    <rect x="18" y="923" width="302" height="62" rx="7" fill="rgba(6,13,22,0.92)" stroke="#334155" stroke-width="0.9"/>
    <text x="31" y="937.5" font-family="{FONT_MONO}" font-size="6.2" font-weight="700" letter-spacing="0.85" fill="#94A3B8">LIVE FLOW &amp; MATURITY KEY (C-02)</text>
    {mat_dot("production", 37, 952, 3.0)}
    <text x="45" y="954.8" font-family="{FONT_MONO}" font-size="6.1" fill="#86EFAC">Live</text>
    {mat_dot("pilot", 82, 952, 3.0)}
    <text x="90" y="954.8" font-family="{FONT_MONO}" font-size="6.1" fill="#FDE68A">Pilot</text>
    {mat_dot("funded", 132, 952, 3.0)}
    <text x="140" y="954.8" font-family="{FONT_MONO}" font-size="6.1" fill="#7DD3FC">Funded</text>
    {mat_dot("completed", 190, 952, 3.0)}
    <text x="198" y="954.8" font-family="{FONT_MONO}" font-size="6.1" fill="#E2E8F0">Concluded ('26)</text>
    <line x1="31" y1="970" x2="54" y2="970" stroke="#22F2E6" stroke-width="2.0" stroke-dasharray="5 3"/>
    <text x="60" y="972.8" font-family="{FONT_MONO}" font-size="5.9" fill="#CBD5E1">Data Flow</text>
    <line x1="117" y1="970" x2="140" y2="970" stroke="#FBBF24" stroke-width="2.0" stroke-dasharray="5 3"/>
    <text x="146" y="972.8" font-family="{FONT_MONO}" font-size="5.9" fill="#CBD5E1">OPC / Telemetry</text>
    <line x1="226" y1="970" x2="249" y2="970" stroke="#FF4D6D" stroke-width="2.0" stroke-dasharray="5 3"/>
    <text x="255" y="972.8" font-family="{FONT_MONO}" font-size="5.9" fill="#FDA4AF">Story 1→4</text>
  </g>

  <!-- =================================================================== -->
  <!-- 7. RIGHT GLASSMORPHIC SIDEBAR (Panel B + Panel C) -->
  <!-- =================================================================== -->
  <g id="right-sidebar">
    <!-- Panel B: AAS v3.2 Metamodel -->
    <rect x="1598" y="112" width="304" height="534" rx="8" fill="url(#glassPanel)" stroke="#22F2E6" stroke-opacity="0.64" stroke-width="1.2"/>
    <circle cx="1620" cy="135" r="11.5" fill="#083344" stroke="#22F2E6" stroke-width="1.3"/>
    <text x="1620" y="139.4" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" fill="#ECFEFF">B</text>
    <text x="1639" y="133.5" font-family="{FONT_DISPLAY}" font-size="13.6" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">AAS v3.2 METAMODEL</text>
    <text x="1639" y="144.8" font-family="{FONT_MONO}" font-size="6.25" fill="#67E8F9">IDTA-01001 · API v3.2.1 {c_aas}{c_api}</text>
    <line x1="1612" y1="154.5" x2="1888" y2="154.5" stroke="#164E63" stroke-width="0.9"/>

    <rect x="1612" y="163" width="276" height="19" rx="3.5" fill="#072234" stroke="#38BDF8" stroke-opacity="0.48" stroke-width="0.7"/>
    <text x="1750" y="175.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.15" font-weight="600" fill="#BAE6FD">Normative Tree (replaces legacy Header/Body)</text>

    <!-- Root Environment Container -->
    <rect x="1612" y="191" width="276" height="232" rx="6" fill="rgba(5,15,26,0.94)" stroke="#38BDF8" stroke-opacity="0.58" stroke-width="1.0"/>
    <rect x="1612" y="191" width="276" height="23" rx="5.5" fill="#0C2A42"/>
    <text x="1623" y="206" font-family="{FONT_MONO}" font-size="8.4" font-weight="700" fill="#ECFEFF">Environment <tspan font-size="6.2" font-weight="400" fill="#7DD3FC">«root container»</tspan></text>
    <line x1="1626" y1="214" x2="1626" y2="396" stroke="#38BDF8" stroke-opacity="0.7" stroke-width="1.25"/>

    <!-- Branch 1: AssetAdministrationShell -->
    <line x1="1626" y1="240" x2="1637" y2="240" stroke="#22F2E6" stroke-width="1.25"/>
    <rect x="1637" y="222" width="240" height="69" rx="4.5" fill="#0A1D30" stroke="#22F2E6" stroke-opacity="0.72" stroke-width="0.95"/>
    <text x="1646" y="237" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="#67E8F9">AssetAdministrationShell</text>
    <text x="1648" y="250.5" font-family="{FONT_MONO}" font-size="6.4" fill="#E2E8F0">├─ <tspan fill="#A5F3FC">id</tspan> : globally unique IRI</text>
    <text x="1648" y="262.5" font-family="{FONT_MONO}" font-size="6.4" fill="#E2E8F0">├─ <tspan fill="#A5F3FC">assetInformation</tspan> → <tspan fill="#FDE68A">globalAssetId</tspan></text>
    <text x="1648" y="274.5" font-family="{FONT_MONO}" font-size="6.0" fill="#CBD5E1">│   <tspan fill="#A5F3FC">assetKind</tspan>: Type | <tspan fill="#34D399" font-weight="700">Batch</tspan> | Instance | Role</text>
    <text x="1648" y="284.5" font-family="{FONT_MONO}" font-size="5.5" fill="#64748B">└─ submodels[] · Batch added in v3.2 (Jul '26)</text>

    <!-- Branch 2: Submodel -->
    <line x1="1626" y1="322" x2="1637" y2="322" stroke="#34D399" stroke-width="1.25"/>
    <rect x="1637" y="300" width="240" height="68" rx="4.5" fill="#071F1C" stroke="#34D399" stroke-opacity="0.72" stroke-width="0.95"/>
    <text x="1646" y="314.5" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="#6EE7B7">Submodel <tspan font-size="6.0" fill="#94A3B8">· domain facet</tspan></text>
    <text x="1648" y="328" font-family="{FONT_MONO}" font-size="6.35" fill="#E2E8F0">├─ <tspan fill="#6EE7B7">semanticId</tspan> → ECLASS / IEC CDD</text>
    <text x="1648" y="340" font-family="{FONT_MONO}" font-size="6.35" fill="#E2E8F0">└─ <tspan fill="#6EE7B7">SubmodelElement</tspan> hierarchy:</text>
    <rect x="1651" y="346" width="214" height="16.5" rx="3" fill="#051615" stroke="#34D399" stroke-opacity="0.45" stroke-width="0.65"/>
    <text x="1758" y="357" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" fill="#A7F3D0">Property · File · SMC · MLP · Entity · Event</text>

    <!-- Branch 3: ConceptDescription -->
    <line x1="1626" y1="396" x2="1637" y2="396" stroke="#A78BFA" stroke-width="1.25"/>
    <rect x="1637" y="377" width="240" height="36" rx="4.5" fill="#131129" stroke="#A78BFA" stroke-opacity="0.72" stroke-width="0.9"/>
    <text x="1646" y="392" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#DDD6FE">ConceptDescription</text>
    <text x="1646" y="404.5" font-family="{FONT_MONO}" font-size="6.1" fill="#C4B5FD">Embedded IEC 61360 data specs &amp; units</text>

    <!-- Top 6 Flagship Submodel Templates -->
    <text x="1612" y="443" font-family="{FONT_DISPLAY}" font-size="11.2" font-weight="700" letter-spacing="0.7" fill="#F8FAFC">TOP 6 SUBMODEL TEMPLATES</text>
    <text x="1888" y="443" text-anchor="end" font-family="{FONT_MONO}" font-size="6.2" fill="#67E8F9">{total_smts} unique IDs {c_smt}</text>
    <line x1="1612" y1="449" x2="1888" y2="449" stroke="#1E293B" stroke-width="0.8"/>
    {"".join(smt_svg)}

    <rect x="1612" y="604" width="276" height="22" rx="4" fill="#071C2B" stroke="#22F2E6" stroke-opacity="0.45" stroke-width="0.75" stroke-dasharray="3 2"/>
    <text x="1750" y="617.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.4" fill="#99F6E4">+ {total_smts - 6} more published IDTA 02xxx templates {c_smt}</text>
    <text x="1750" y="637.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.75" fill="#64748B">56 published top-level dirs · 116 spec PDFs</text>

    <!-- Animated connector Panel B -> Panel C -->
    <path class="march" data-period="8" data-cycles="2" data-dir="1" d="M 1750,646 L 1750,664" fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-dasharray="4.5 3.5"/>
    <polygon points="1750,666 1746,660 1754,660" fill="#38BDF8"/>

    <!-- Panel C: Lifecycle Sync (IEC 62890) with Rotating Dashed Ring & Orbiting Telemetry Bead! -->
    <rect x="1598" y="667" width="304" height="318" rx="8" fill="url(#glassPanel)" stroke="#38BDF8" stroke-opacity="0.58" stroke-width="1.2"/>
    <circle cx="1620" cy="690" r="11.5" fill="#0C2D48" stroke="#38BDF8" stroke-width="1.3"/>
    <text x="1620" y="694.4" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" fill="#ECFEFF">C</text>
    <text x="1639" y="688.5" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" letter-spacing="0.7" fill="#F8FAFC">LIFECYCLE SYNC</text>
    <text x="1639" y="699.8" font-family="{FONT_MONO}" font-size="6.25" fill="#7DD3FC">IEC 62890 · Closed-Loop Thread {c_62890}</text>
    <line x1="1612" y1="710" x2="1888" y2="710" stroke="#1E3A5F" stroke-width="0.9"/>

    <!-- Smoothly marching clockwise dashed circular arcs -->
    <circle cx="{lcx:.0f}" cy="{lcy:.0f}" r="{lr:.0f}" fill="none" stroke="#1E3A5F" stroke-width="10" stroke-opacity="0.35"/>
    <path id="pc-arc-1" class="march" data-period="14" data-cycles="2" data-dir="1" d="{arc_path(lcx, lcy, lr, 12, 78)}" fill="none" stroke="#22F2E6" stroke-width="5.5" stroke-dasharray="9 5" stroke-linecap="round" marker-end="url(#arrCyan)"/>
    <path id="pc-arc-2" class="march" data-period="14" data-cycles="2" data-dir="1" d="{arc_path(lcx, lcy, lr, 102, 168)}" fill="none" stroke="#38BDF8" stroke-width="5.5" stroke-dasharray="9 5" stroke-linecap="round" marker-end="url(#arrCyan)"/>
    <path id="pc-arc-3" class="march" data-period="14" data-cycles="2" data-dir="1" d="{arc_path(lcx, lcy, lr, 192, 258)}" fill="none" stroke="#F59E0B" stroke-width="5.5" stroke-dasharray="9 5" stroke-linecap="round" marker-end="url(#arrAmber)"/>
    <path id="pc-arc-4" class="march" data-period="14" data-cycles="2" data-dir="1" d="{arc_path(lcx, lcy, lr, 282, 348)}" fill="none" stroke="#34D399" stroke-width="5.5" stroke-dasharray="9 5" stroke-linecap="round" marker-end="url(#arrEmerald)"/>

    <!-- Full smooth orbit track for glowing orbiting telemetry bead -->
    <path id="pc-orbit" d="M {lcx:.1f},{lcy - lr:.1f} A {lr:.1f},{lr:.1f} 0 1,1 {lcx - 0.01:.2f},{lcy - lr:.1f} Z" fill="none" stroke="none"/>
    <circle class="packet" data-path="pc-orbit" data-cycles="1" data-offset="0.00" data-nofade="1" r="8.5" fill="url(#orbCyan)"/>
    <circle class="packet" data-path="pc-orbit" data-cycles="1" data-offset="0.50" data-nofade="1" r="7.0" fill="url(#orbEmerald)"/>

    <!-- Inner live telemetry dashed feedback arrow (INSTANCE -> TYPE) -->
    <path id="pc-feedback" class="march" data-period="10" data-cycles="3" data-dir="1"
          d="M {lcx - 10:.1f},{lcy + 40:.1f} C {lcx - 42:.1f},{lcy + 20:.1f} {lcx - 42:.1f},{lcy - 20:.1f} {lcx - 10:.1f},{lcy - 40:.1f}"
          fill="none" stroke="#FBBF24" stroke-width="2.1" stroke-dasharray="6 4" marker-end="url(#arrAmber)"/>
    <circle class="packet" data-path="pc-feedback" data-cycles="2" data-offset="0.15" r="5.8" fill="url(#orbAmber)"/>

    <!-- Mini central AAS hexagon emblem -->
    <g transform="translate({lcx + 12:.0f},{lcy:.0f})">
      <polygon points="0,-16 14,-8 14,8 0,16 -14,8 -14,-8" fill="#082F49" stroke="#67E8F9" stroke-width="1.3"/>
      <polygon points="0,-8 7,-4 7,4 0,8 -7,4 -7,-4" fill="#A5F3FC"/>
      <line x1="0" y1="-16" x2="0" y2="16" stroke="#22F2E6" stroke-width="0.8" stroke-opacity="0.6"/>
    </g>
    <rect x="{lcx - 48:.0f}" y="{lcy - 8.5:.0f}" width="40" height="17" rx="2.5" fill="#1C1306" stroke="#FBBF24" stroke-opacity="0.72" stroke-width="0.65"/>
    <text x="{lcx - 28:.0f}" y="{lcy - 1:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.6" font-weight="700" fill="#FDE68A">LIVE</text>
    <text x="{lcx - 28:.0f}" y="{lcy + 5.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.4" fill="#FCD34D">TELEMETRY</text>

    <!-- 4 Lifecycle Stage Pill Nodes -->
    <rect x="{lcx - 58:.0f}" y="{lcy - 103:.0f}" width="116" height="30" rx="5" fill="#072235" stroke="#22F2E6" stroke-width="1.2"/>
    <text x="{lcx:.0f}" y="{lcy - 89.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="10.8" font-weight="700" letter-spacing="0.8" fill="#ECFEFF">1 · TYPE</text>
    <text x="{lcx:.0f}" y="{lcy - 78.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.9" fill="#67E8F9">Design Blueprint</text>

    <rect x="{lcx + 54:.0f}" y="{lcy - 18:.0f}" width="87" height="36" rx="5" fill="#0B223C" stroke="#38BDF8" stroke-width="1.15"/>
    <text x="{lcx + 97.5:.0f}" y="{lcy - 3.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="10.2" font-weight="700" fill="#F0F9FF">2 · BATCH</text>
    <text x="{lcx + 97.5:.0f}" y="{lcy + 6.0:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.5" fill="#7DD3FC">Lot / Order</text>
    <text x="{lcx + 97.5:.0f}" y="{lcy + 13.8:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.1" font-weight="700" fill="#34D399">NEW AAS v3.2</text>

    <rect x="{lcx - 64:.0f}" y="{lcy + 73:.0f}" width="128" height="30" rx="5" fill="#261706" stroke="#F59E0B" stroke-width="1.2"/>
    <text x="{lcx:.0f}" y="{lcy + 86.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="10.8" font-weight="700" letter-spacing="0.8" fill="#FFFBEB">3 · INSTANCE</text>
    <text x="{lcx:.0f}" y="{lcy + 97.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.9" fill="#FDE68A">As-Built &amp; Live Ops</text>

    <rect x="{lcx - 141:.0f}" y="{lcy - 18:.0f}" width="87" height="36" rx="5" fill="#06241C" stroke="#34D399" stroke-width="1.15"/>
    <text x="{lcx - 97.5:.0f}" y="{lcy - 3.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="9.4" font-weight="700" fill="#ECFDF5">4 · CIRCULAR</text>
    <text x="{lcx - 97.5:.0f}" y="{lcy + 6.0:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.5" fill="#6EE7B7">EU DPP · Reuse</text>
    <text x="{lcx - 97.5:.0f}" y="{lcy + 13.8:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.1" fill="#A7F3D0">Recycle Loop</text>

    <rect x="1612" y="948" width="276" height="25" rx="4" fill="#071422" stroke="#1E3A5F" stroke-width="0.75"/>
    <text x="1750" y="959" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.85" fill="#CBD5E1">Live ops telemetry streams back to engineering</text>
    <text x="1750" y="968.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#64748B">REST API v3.2.1 (IDTA-01002) · Federated .aasx</text>
  </g>

  <!-- =================================================================== -->
  <!-- 8. BOTTOM COMPACT ANCHOR CITATION STRIP (100% 1:1 synced!) -->
  <!-- =================================================================== -->
  <g id="citation-footer">
    <rect x="18" y="996" width="1884" height="69" rx="6" fill="rgba(5,11,20,0.96)" stroke="#1E3A5F" stroke-width="0.95"/>
    <text x="33" y="1008.5" font-family="{FONT_MONO}" font-size="6.5" font-weight="700" letter-spacing="0.85" fill="#67E8F9">
      ANCHOR CITATIONS ({len(used_sorted)} INLINE OF {total_citations} VERIFIED SOURCES)
      <tspan font-weight="400" fill="#94A3B8"> — Exact [N] indices synced 1:1 with citations/REFERENCES.md</tspan>
    </text>
    <text x="1885" y="1008.5" text-anchor="end" font-family="{FONT_MONO}" font-size="6.25" fill="#94A3B8">
      Full {total_citations}-source BibTeX &amp; CFF pack in repo  ·  Verified <tspan font-weight="700" fill="#E2E8F0">2026-12-05</tspan>  ·  © 2026 <tspan font-weight="700" fill="#E2E8F0">Hadi Jannatabadi</tspan>  ·  github.com/hadijannat/german-digital-twin-ecosystem  ·  <tspan font-weight="700" fill="#E2E8F0">CC BY 4.0</tspan>
    </text>
    <line x1="33" y1="1012.5" x2="1885" y2="1012.5" stroke="#1E293B" stroke-width="0.7"/>
    {"".join(cit_cells)}
    {trailing_cit}
  </g>
</svg>
</div>

<script>
(() => {{
  const TAU = Math.PI * 2;
  const LOOP_MS = {int(LOOP_SECONDS * 1000)};

  const marchEls = Array.from(document.querySelectorAll('.march')).map(el => ({{
    el,
    period: parseFloat(el.dataset.period || '12'),
    cycles: parseFloat(el.dataset.cycles || '2'),
    dir: parseFloat(el.dataset.dir || '1'),
  }}));

  const packetEls = Array.from(document.querySelectorAll('.packet')).map(el => {{
    const pEl = document.getElementById(el.dataset.path);
    return {{
      el,
      pEl,
      len: pEl ? pEl.getTotalLength() : 0,
      cycles: parseFloat(el.dataset.cycles || '1'),
      offset: parseFloat(el.dataset.offset || '0'),
      nofade: el.dataset.nofade === '1',
    }};
  }});

  const ripples = Array.from(document.querySelectorAll('.live-ripple')).map(el => ({{
    el,
    offset: parseFloat(el.dataset.offset || '0'),
  }}));

  const sparks = Array.from(document.querySelectorAll('.c-spark')).map(el => ({{
    el,
    phase: parseFloat(el.dataset.phase || '0'),
  }}));

  const tkStages = Array.from(document.querySelectorAll('.tk-stage')).map(g => ({{
    idx: parseInt(g.dataset.stage, 10),
    glow: g.querySelector('.tk-glow'),
    card: g.querySelector('.tk-card'),
    isVal: parseInt(g.dataset.stage, 10) === 2,
  }}));

  const crystalHalo = document.getElementById('crystal-halo');
  const crystalRing = document.getElementById('crystal-ring');
  const hdrLiveHalo = document.getElementById('hdr-live-halo');

  let rafId = null;

  /**
   * Mathematically periodic phase clock: p in [0, 1).
   * Guaranteed exact 0-seam continuity: setPhase(0) === setPhase(1).
   */
  function setPhase(rawP) {{
    const p = ((rawP % 1) + 1) % 1;

    // 1. Marching-ants dashed arrows (integer multiple of period!)
    for (const m of marchEls) {{
      m.el.style.strokeDashoffset = (-m.dir * m.cycles * m.period * p).toFixed(3);
    }}

    // 2. Gliding glowing data packets along SVG curves
    for (const pk of packetEls) {{
      if (!pk.pEl || pk.len <= 0) continue;
      const u = (p * pk.cycles + pk.offset) % 1;
      const pt = pk.pEl.getPointAtLength(u * pk.len);
      pk.el.setAttribute('cx', pt.x.toFixed(2));
      pk.el.setAttribute('cy', pt.y.toFixed(2));
      let op = 0.98;
      if (!pk.nofade) {{
        if (u < 0.09) op = u / 0.09;
        else if (u > 0.91) op = (1 - u) / 0.09;
      }}
      pk.el.setAttribute('opacity', op.toFixed(3));
    }}

    // 3. Catena-X expanding LIVE radar ripple rings
    for (const rp of ripples) {{
      const u = (p * 2 + rp.offset) % 1;
      const scale = 1.0 + u * 0.78;
      rp.el.setAttribute('rx', (50 * scale).toFixed(2));
      rp.el.setAttribute('ry', (18 * scale).toFixed(2));
      const op = Math.pow(1 - u, 1.55) * 0.88;
      rp.el.setAttribute('stroke-opacity', op.toFixed(3));
    }}

    // 4. AAS Octahedral Crystal subtle rhythmic breathing aura + 3 orbiting micro-sparks
    const pulse2 = 0.5 + 0.5 * Math.sin(TAU * 2 * p);
    if (crystalHalo) {{
      crystalHalo.setAttribute('r', (66 + pulse2 * 15).toFixed(2));
      crystalHalo.setAttribute('opacity', (0.38 + pulse2 * 0.34).toFixed(3));
    }}
    if (crystalRing) {{
      crystalRing.setAttribute('rx', (68 + pulse2 * 5).toFixed(2));
      crystalRing.setAttribute('ry', (26 + pulse2 * 2).toFixed(2));
      crystalRing.setAttribute('stroke-opacity', (0.35 + pulse2 * 0.48).toFixed(3));
    }}
    const cx0 = 1002, cy0 = {y(616)};
    for (const sp of sparks) {{
      const a = TAU * (p + sp.phase);
      const sx = cx0 + Math.cos(a) * 62;
      const sy = cy0 + Math.sin(a) * 20 - Math.sin(a * 2) * 5;
      sp.el.setAttribute('cx', sx.toFixed(2));
      sp.el.setAttribute('cy', sy.toFixed(2));
      sp.el.setAttribute('opacity', (0.45 + 0.55 * (0.5 + 0.5 * Math.sin(a))).toFixed(3));
    }}

    // 5. Header LIVE pill breathing halo
    if (hdrLiveHalo) {{
      hdrLiveHalo.setAttribute('r', (5.8 + pulse2 * 3.8).toFixed(2));
      hdrLiveHalo.setAttribute('fill-opacity', (0.18 + pulse2 * 0.36).toFixed(3));
    }}

    // 6. Panel A smooth cyclic highlight wave across stages 0..5
    for (const st of tkStages) {{
      const center = st.idx / 6;
      const rawD = Math.abs(p - center);
      const d = Math.min(rawD, 1 - rawD);
      const w = Math.exp(-(d * d) / (2 * 0.085 * 0.085));
      if (st.glow) st.glow.setAttribute('stroke-opacity', (w * 0.72).toFixed(3));
      if (st.card) {{
        const baseOp = st.isVal ? 0.78 : 0.44;
        st.card.setAttribute('stroke-opacity', (baseOp + w * (1 - baseOp)).toFixed(3));
        st.card.setAttribute('stroke-width', (1.05 + w * 0.95).toFixed(2));
      }}
    }}
  }}

  // Public deterministic hook for headless frame capture
  window.setPhase = function(p) {{
    if (rafId !== null) {{
      cancelAnimationFrame(rafId);
      rafId = null;
    }}
    setPhase(p);
  }};

  const params = new URLSearchParams(window.location.search);
  if (params.has('t')) {{
    setPhase(parseFloat(params.get('t')) || 0);
  }} else {{
    setPhase(0);
    const t0 = performance.now();
    const tick = (now) => {{
      setPhase(((now - t0) % LOOP_MS) / LOOP_MS);
      rafId = requestAnimationFrame(tick);
    }};
    rafId = requestAnimationFrame(tick);
  }}
}})();
</script>
</body>
</html>
"""


def verify_citations(html_text: str, md_map: dict[int, str], reg: Registry) -> None:
    """Confirm every inline [N] in the animated poster SVG matches citations/REFERENCES.md 1:1."""
    # Extract only inside <svg ...>...</svg> so JS array indices like [0] aren't matched
    m = re.search(r"<svg\b.*</svg>", html_text, flags=re.S)
    if not m:
        raise ValueError("Missing <svg> block in animated-ecosystem.html")
    svg_part = m.group(0)
    found = {int(n) for n in re.findall(r"\[(\d+)\]", svg_part)}
    expected = {reg.key_to_num[k] for k in reg.used_keys}
    bad = sorted(n for n in found if n not in md_map)
    if bad:
        raise ValueError(f"Out-of-range citation indices: {bad}")
    unreg = sorted(found - expected)
    if unreg:
        raise ValueError(f"Literal [N] tokens not created via Registry.cite(): {unreg}")
    missing = sorted(expected - found)
    if missing:
        raise ValueError(f"Registered citations missing from SVG: {missing}")
    print(
        f"  [OK] Animated HTML citations: {len(found)} unique inline [N] verified 1:1 against REFERENCES.md "
        f"(range [{min(found)}]..[{max(found)}])"
    )


# ---------------------------------------------------------------------------
# Headless Frame Capture & FFmpeg Encoding
# ---------------------------------------------------------------------------

def launch_browser(p: Any) -> Any:
    chrome = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    try:
        return p.chromium.launch(headless=True)
    except Exception:
        if chrome.exists():
            return p.chromium.launch(headless=True, executable_path=str(chrome))
        raise


def encode_gif_two_pass(
    src_pattern: str,
    fps: int,
    width: int,
    height: int,
    out_path: Path,
    stats_mode: str = "full",
    bayer_scale: int = 3,
    max_colors: int = 256,
) -> int:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        pal_path = Path(tf.name)
    try:
        vf_scale = f"scale={width}:{height}:flags=lanczos"
        cmd_pal = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-vf", f"{vf_scale},palettegen=max_colors={max_colors}:stats_mode={stats_mode}:reserve_transparent=0",
            str(pal_path),
        ]
        subprocess.run(cmd_pal, check=True)
        cmd_gif = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(fps), "-i", src_pattern,
            "-i", str(pal_path),
            "-lavfi", f"{vf_scale}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=rectangle",
            "-loop", "0",
            str(out_path),
        ]
        subprocess.run(cmd_gif, check=True)
        return out_path.stat().st_size
    finally:
        pal_path.unlink(missing_ok=True)


def render_media(still_only: bool = False) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p)

        # 1. Export crisp 4K static still (3840x2160 @ 2x) at vivid peak phase p = 0.25
        ctx_4k = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
        page_4k = ctx_4k.new_page()
        page_4k.goto(f"{OUT_HTML.as_uri()}?t=0.25", wait_until="load")
        page_4k.wait_for_timeout(200)
        page_4k.screenshot(path=str(OUT_STILL_4K), type="png")
        ctx_4k.close()
        print(f"  [OK] 4K still: {OUT_STILL_4K.name} ({OUT_STILL_4K.stat().st_size:,} bytes)")

        if still_only:
            browser.close()
            return

        # 2. Capture mathematically exact periodic frames into /tmp working directory
        tmp_dir = Path(tempfile.mkdtemp(prefix="dt_anim_"))
        gif_dir = tmp_dir / "gif"
        mp4_dir = tmp_dir / "mp4"
        gif_dir.mkdir()
        mp4_dir.mkdir()
        try:
            ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(f"{OUT_HTML.as_uri()}?t=0", wait_until="load")
            page.wait_for_timeout(180)

            # Reuse shared exact phases between 80-frame (GIF) and 120-frame (MP4) grids
            # LCM(80, 120) = 240 -> 40 frames are identical!
            cache: dict[int, Path] = {}

            print(f"  Capturing {MP4_UNIQUE_FRAMES} exact 1080p frames for 30 fps MP4...")
            for i in range(MP4_UNIQUE_FRAMES):
                tick = i * 2  # on 240-tick grid (120 * 2 = 240)
                p_val = i / MP4_UNIQUE_FRAMES
                out_f = mp4_dir / f"frame_{i:04d}.png"
                page.evaluate("p => window.setPhase(p)", p_val)
                page.screenshot(path=str(out_f), type="png")
                cache[tick] = out_f

            print(f"  Capturing {GIF_FRAMES} exact 1080p frames for 20 fps GIF (reusing 40 cached)...")
            for j in range(GIF_FRAMES):
                tick = j * 3  # on 240-tick grid (80 * 3 = 240)
                out_f = gif_dir / f"frame_{j:04d}.png"
                if tick in cache:
                    shutil.copy2(cache[tick], out_f)
                else:
                    p_val = j / GIF_FRAMES
                    page.evaluate("p => window.setPhase(p)", p_val)
                    page.screenshot(path=str(out_f), type="png")

            ctx.close()
            browser.close()

            if not shutil.which("ffmpeg"):
                raise RuntimeError("ffmpeg not found on PATH; cannot encode GIF/MP4.")

            # 3. Encode Full HD MP4 (1920x1080, 30 fps, 12.0s = 3x seamless 4.0s loop)
            print("  Encoding 1920x1080 30 fps 12.0s MP4 (libx264 CRF 18)...")
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-stream_loop", str(MP4_LOOPS - 1),
                "-framerate", str(MP4_FPS),
                "-i", str(mp4_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(OUT_MP4),
            ], check=True)
            print(f"  [OK] {OUT_MP4.name}: {OUT_MP4.stat().st_size:,} bytes ({OUT_MP4.stat().st_size / 1e6:.2f} MB)")

            # 4. Encode Flagship GIF (try 1600x900 first if <= 12 MB, else 1440x810)
            gif_pat = str(gif_dir / "frame_%04d.png")
            print("  Encoding flagship 20 fps 4.0s seamless GIF (two-pass palette, bayer dither)...")
            sz = encode_gif_two_pass(gif_pat, GIF_FPS, 1440, 810, OUT_GIF, stats_mode="full", bayer_scale=3, max_colors=256)
            if sz > 12_200_000:
                sz = encode_gif_two_pass(gif_pat, GIF_FPS, 1440, 810, OUT_GIF, stats_mode="full", bayer_scale=4, max_colors=224)
            elif sz < 8_500_000:
                # Room to check 1600x900!
                test_1600 = tmp_dir / "test1600.gif"
                sz_16 = encode_gif_two_pass(gif_pat, GIF_FPS, 1600, 900, test_1600, stats_mode="full", bayer_scale=3, max_colors=256)
                if sz_16 <= 12_000_000:
                    shutil.move(str(test_1600), str(OUT_GIF))
                    sz = sz_16
                    print(f"  [OK] Upgraded flagship GIF to 1600x900!")
            print(f"  [OK] {OUT_GIF.name}: {sz:,} bytes ({sz / 1e6:.2f} MB)")

            # 5. Encode Lightweight Web README GIF (<= 4.5 MB target; try 1200x675 then 1024x576)
            print("  Encoding lightweight GitHub README web GIF (target <= 4.5 MB)...")
            wsz = encode_gif_two_pass(gif_pat, GIF_FPS, 1200, 675, OUT_GIF_WEB, stats_mode="full", bayer_scale=4, max_colors=192)
            if wsz > 4_500_000:
                wsz = encode_gif_two_pass(gif_pat, GIF_FPS, 1024, 576, OUT_GIF_WEB, stats_mode="full", bayer_scale=4, max_colors=192)
            if wsz > 4_500_000:
                wsz = encode_gif_two_pass(gif_pat, GIF_FPS, 1024, 576, OUT_GIF_WEB, stats_mode="full", bayer_scale=5, max_colors=160)
            print(f"  [OK] {OUT_GIF_WEB.name}: {wsz:,} bytes ({wsz / 1e6:.2f} MB)")

        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # Probe exact output dimensions/durations via ffprobe
    if shutil.which("ffprobe"):
        for fpath in (OUT_STILL_4K, OUT_GIF, OUT_GIF_WEB, OUT_MP4):
            if fpath.exists():
                out = subprocess.check_output([
                    "ffprobe", "-v", "error", "-count_frames",
                    "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration",
                    "-of", "compact=p=0:nk=0", str(fpath),
                ], text=True).strip()
                print(f"  [ffprobe] {fpath.name}: {out}")


def cleanup_pycache() -> None:
    pc = REPO_ROOT / "scripts" / "__pycache__"
    if pc.exists():
        shutil.rmtree(pc, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Hybrid 3D Animated German Digital Twin Ecosystem suite.")
    parser.add_argument("--html-only", action="store_true", help="Only write animated-ecosystem.html & check citations.")
    parser.add_argument("--still-only", action="store_true", help="Write HTML and render 4K still PNG only.")
    args = parser.parse_args()

    if not BASE_DIORAMA.exists():
        raise FileNotFoundError(f"Missing base 3D diorama: {BASE_DIORAMA}")

    reg = Registry()
    md_map = reg.verify_against_references_md()
    print(f"Loaded canonical dataset: {len(reg.ecosystem['entities'])} entities, "
          f"{len(reg.standards['standards'])} standards, {len(reg.toolkit['tools'])} OSS tools, "
          f"{len(reg.citations)} verified citations (100% synced).")

    html_doc = build_animated_html(reg)
    OUT_HTML.write_text(html_doc, encoding="utf-8")
    verify_citations(html_doc, md_map, reg)
    print(f"  [OK] Wrote {OUT_HTML.relative_to(REPO_ROOT)} ({OUT_HTML.stat().st_size:,} bytes)")

    if not args.html_only:
        render_media(still_only=args.still_only)

    cleanup_pycache()
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
