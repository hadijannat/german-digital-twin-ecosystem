#!/usr/bin/env python3
"""Deterministic builder & exporter for the Faithful v2.0 Live Interactive & Animated Remake
of the German Digital Twin Ecosystem poster (`#56`).

Preserves the iconic wide 16:9 composition of the Dec 2025 viral v1 graphic on top of the
100% text-free 3D remake (`assets/poster/base-v2-monument.jpg`), adding:
  - Direct individual rooftop skyscraper labels & crisp geometric IEC 61406 QR nameplates
  - Big bold governance logos seated inside Layer 2's 3 open dark titanium bays
  - High-contrast dark ink typography seated directly on the light-granite Layer 1 slab
  - Ultra-slim ghost-outline corner Panels A, B, C (~194px wide)
  - 8 mathematically seamless periodic animation layers (`window.setPhase(p)`, p in [0,1))
  - True live offline (`file://` + HTTP) interactivity via `viz/data-bundle.js`:
    45+ clickable hotspots -> glass Citation & Provenance Popover + Copy BibTeX / APA,
    Play/Pause, Δ v1->v2 Changes overlay, draggable ◫ Compare v1 curtain slider, ● Tour 1->4.

Owned outputs ONLY (all other suites, docs, data, and viz/index.html untouched):
  - viz/v2-live.html
  - assets/german-digital-twin-ecosystem-2026-v2-live.png  (3840x2160 4K still, ?capture=1&t=0.25)
  - assets/german-digital-twin-ecosystem-2026-v2-live.gif  (1440x810, 20 fps, 4.000s, 80 frames, <=4.5 MB)
  - assets/german-digital-twin-ecosystem-2026-v2-live.mp4  (1920x1080, 30 fps, 12.000s, 360 frames, -g 120)

Usage:
  python3 scripts/render_v2_live.py                # generate HTML, 4K still, GIF, MP4 & verify
  python3 scripts/render_v2_live.py --still-only   # fast layout preview (HTML + 4K still)
  python3 scripts/render_v2_live.py --html-only    # regenerate viz/v2-live.html & verify citations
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
BASE_ART = ASSETS_DIR / "poster" / "base-v2-monument.jpg"
OUT_HTML = REPO_ROOT / "viz" / "v2-live.html"
OUT_PNG = ASSETS_DIR / "german-digital-twin-ecosystem-2026-v2-live.png"
OUT_GIF = ASSETS_DIR / "german-digital-twin-ecosystem-2026-v2-live.gif"
OUT_MP4 = ASSETS_DIR / "german-digital-twin-ecosystem-2026-v2-live.mp4"

# Calibrated wide monument placement inside 1920x1080 (~78% canvas width, centered at x=956)
MON_X = 208
MON_Y = 168
MON_W = 1496
MON_H = 835

FONT_DISPLAY = "'DIN Alternate', 'Avenir Next Condensed', 'Bahnschrift', 'Helvetica Neue', sans-serif"
FONT_SANS = "'Avenir Next', 'Helvetica Neue', 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', monospace"

LOOP_SEC = 4.0
GIF_FPS = 20
GIF_FRAMES = int(LOOP_SEC * GIF_FPS)          # 80 exact frames
MP4_FPS = 30
MP4_UNIQUE = int(LOOP_SEC * MP4_FPS)          # 120 exact frames
MP4_LOOPS = 3                                 # 360 total = 12.000s


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Canonical Citation & Dataset Registry (exact (since, key.lower()) sync)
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
        self.key_to_num = {c["key"]: i for i, c in enumerate(self.citations, start=1)}
        self.num_to_key = {v: k for k, v in self.key_to_num.items()}
        self.key_to_cit = {c["key"]: c for c in self.citations}
        self.body_keys: set[str] = set()

        self.by_district: dict[str, list[dict[str, Any]]] = {}
        for e in self.ecosystem["entities"]:
            self.by_district.setdefault(e["district"], []).append(e)

    def count_district(self, *districts: str) -> int:
        return sum(len(self.by_district.get(d, [])) for d in districts)

    def cite(self, *keys: str) -> str:
        out = []
        for k in keys:
            if k not in self.key_to_num:
                raise KeyError(f"Unknown citation key: {k!r}")
            self.body_keys.add(k)
            out.append(f"[{self.key_to_num[k]}]")
        return "".join(out)

    def verify_references_md(self) -> dict[int, str]:
        md = CITATIONS_MD.read_text(encoding="utf-8")
        pat = re.compile(r'<a id="ref-(\d+)"></a><a id="key-([^"]+)"></a>\[\1\]')
        md_map = {int(n): k for n, k in pat.findall(md)}
        if len(md_map) != len(self.citations):
            raise ValueError(f"Count mismatch: REFERENCES.md={len(md_map)} vs citations.json={len(self.citations)}")
        for n, k in md_map.items():
            if self.num_to_key.get(n) != k:
                raise ValueError(f"Index mismatch [{n}]: {k!r} vs {self.num_to_key.get(n)!r}")
        return md_map

    def short_label(self, key: str) -> str:
        overrides = {
            "bb-dcp-spec": "Eclipse DCP v1.0 / DIS 26451",
            "bb-dsp-spec": "Eclipse DSP / DIS 26450",
            "bb-gaia-x": "Gaia-X Trust Framework 3.0",
            "ds-aerospace-x": "Aerospace-X (~€56M, '26)",
            "ds-catena-x": "Catena-X (1,069 orgs)",
            "ds-energy-data-x": "energy data-X (~€9.5M)",
            "ds-factory-x": "Factory-X (~€153M, '26)",
            "ds-furniture-x": "Furniture-X Open DPP",
            "ds-hcdp": "HCDP MedTech Data Pool",
            "ds-mds": "Mobility Data Space",
            "ds-rox": "RoX AI Robotics (€52M)",
            "ds-transfer-x": "Transfer-X SME Hub",
            "enabler-accenture": "Accenture Ind. DT & SI",
            "enabler-cumulocity-mbo": "Cumulocity MBO (2025)",
            "enabler-industryapps": "IndustryApps APAC AAS",
            "enabler-software-ag-breakup": "Software AG Breakup",
            "enabler-twinsity": "Twinsity 3D Drone DT",
            "eu-battery-reg-2023": "EU Battery Reg. 2023/1542",
            "eu-cra-2024": "EU CRA 2024/2847",
            "eu-data-act-2023": "EU Data Act 2023/2854",
            "eu-dpp-2026-1736": "EU Dec. 2026/1736 DPP ENs",
            "eu-espr-2024": "EU ESPR / DPP 2024/1781",
            "gov-idta-members": "IDTA Members (142) & Part.",
            "gov-opc-fx": "OPC UA FX (FLC Portal)",
            "gov-org-erlass-2025": "Cabinet Order (May 2025)",
            "gov-pi40": "Plattform Industrie 4.0",
            "gov-zvei-idta-founding": "IDTA Founding (2020)",
            "mx-bmwe-program": "BMWE Manufacturing-X",
            "sem-eclass-releases": "ECLASS 17.0 (Nov 2026)",
            "sem-iec-cdd": "IEC Common Data Dict.",
            "spec-idta-01001": "IDTA-01001 AAS v3.2",
            "spec-idta-02006-pdf": "IDTA 02006 Nameplate v3",
            "spec-idta-02023-pdf": "IDTA 02023 PCF v1.0",
            "spec-idta-02035-2-pdf": "IDTA 02035 Battery Pass",
            "spec-idta-submodels-repo": "IDTA SMT Repo (58 IDs)",
            "std-din-spec-91345": "DIN SPEC 91345 RAMI 4.0",
            "std-iec-61406-1": "IEC 61406-1 ID Link",
            "std-iec-62541-1": "IEC 62541 OPC UA Stack",
            "std-iec-62890": "IEC 62890 Lifecycle",
            "std-iec-63278-1": "IEC 63278-1:2023 AAS",
            "std-iec-63278-4": "IEC 63278-4:2026 AAS Applications",
            "std-iec-pas-63088": "IEC PAS 63088 (withdrawn)",
            "std-iso-23247-1": "ISO 23247-1 DT Mfg",
            "std-iso-23247-5": "ISO 23247-5:2026 Digital Thread",
            "std-iso-23247-6": "ISO 23247-6:2026 DT Composition",
            "std-opc-30270": "OPC 30270 I4AAS Spec",
            "tool-aas-test-engines": "IDTA AAS Test Engines",
            "tool-aascw": "Eclipse AAS Core Works",
            "tool-aaspe-explorer": "Eclipse AASPE Explorer",
            "tool-basyx-site": "Eclipse BaSyx v2",
            "tool-eclipse-dt": "Eclipse Digital Twin TLP",
            "tool-edc": "Eclipse EDC v0.18",
            "tool-faaast-gh": "Fraunhofer FA³ST v1.3",
            "tool-mnestix-gh": "Eclipse Mnestix Browser",
            "tool-tractusx-dtr": "Eclipse Tractus-X DTR",
        }
        if key in overrides:
            return overrides[key]
        t = self.key_to_cit[key].get("title", key)
        return t[:30] + ("…" if len(t) > 30 else "")


# ---------------------------------------------------------------------------
# Crisp Micro Vector Helpers
# ---------------------------------------------------------------------------

def draw_qr(qr_id: str, x: float, y: float, size: float = 24.0) -> str:
    """Crisp geometric IEC 61406 QR tag with animated laser-scan shimmer bar."""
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
    pad = size * 0.09
    cell = (size - 2 * pad) / len(grid)
    cells = []
    for r, row in enumerate(grid):
        for c_i, ch in enumerate(row):
            if ch == "1":
                cells.append(
                    f'<rect x="{x + pad + c_i * cell:.2f}" y="{y + pad + r * cell:.2f}" '
                    f'width="{cell + 0.08:.2f}" height="{cell + 0.08:.2f}" fill="#0D1622"/>'
                )
    return (
        f'<g class="qr-tag">'
        f'<rect x="{x - 2:.1f}" y="{y - 2:.1f}" width="{size + 4:.1f}" height="{size + 4:.1f}" rx="3.2" fill="#1C1408" stroke="#FBBF24" stroke-width="1.25"/>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="1.8" fill="#FEF3C7"/>'
        f'{"".join(cells)}'
        f'<rect class="qr-scan" data-y0="{y:.1f}" data-h="{size:.1f}" data-offset="{0.0 if qr_id == "qr1" else 0.5}" '
        f'x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="2.4" fill="#F59E0B" fill-opacity="0.72"/>'
        f'</g>'
    )


def draw_eu_stars(cx: float, cy: float, r: float = 5.2) -> str:
    out = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.5:.1f}" fill="#1E3A8A" stroke="#1D4ED8" stroke-width="0.6"/>']
    for i in range(12):
        a = math.radians(i * 30 - 90)
        out.append(f'<circle cx="{cx + r * math.cos(a):.2f}" cy="{cy + r * math.sin(a):.2f}" r="0.9" fill="#FACC15"/>')
    return "".join(out)


def arc_path(cx: float, cy: float, r: float, deg0: float, deg1: float) -> str:
    a0, a1 = math.radians(deg0 - 90), math.radians(deg1 - 90)
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
    large = 1 if (deg1 - deg0) > 180 else 0
    return f"M {x0:.2f},{y0:.2f} A {r:.2f},{r:.2f} 0 {large},1 {x1:.2f},{y1:.2f}"


def rooftop_pin(
    hs_kind: str,
    hs_id: str,
    lx: float,
    ly: float,
    tx: float,
    ty: float,
    title: str,
    sub: str | None,
    accent: str,
    anchor: str = "middle",
    bg: str = "rgba(10,18,28,0.82)",
    highlight: bool = False,
) -> str:
    """Faithful v1-inspired crisp direct rooftop building label with sleek vertical/angled pin."""
    # Draw pin first, then subtle halo-backed crisp text (clickable hotspot!)
    t_len = len(title) * 5.05
    s_len = len(sub) * 3.85 if sub else 0
    bw = max(t_len, s_len) + 12
    bh = 23.5 if sub else 15.0
    bx = lx - bw / 2 if anchor == "middle" else (lx - 4 if anchor == "start" else lx - bw + 4)
    by = ly - (12.5 if sub else 10.5)
    # Connect bottom or side edge of pill to exact rooftop pixel (tx, ty)
    px = lx if anchor == "middle" else (bx + bw * 0.5)
    py = by + bh if ty > by + bh else (by if ty < by else by + bh / 2)
    stroke_w = "1.25" if highlight else "0.75"
    stroke_op = "0.95" if highlight else "0.52"
    sub_svg = (
        f'<text x="{lx:.1f}" y="{ly + 7.5:.1f}" text-anchor="{anchor}" '
        f'font-family="{FONT_MONO}" font-size="6.1" font-weight="500" fill="{accent}">{sub}</text>'
        if sub
        else ""
    )
    return f"""
    <g class="hs" data-kind="{hs_kind}" data-id="{hs_id}" tabindex="0" role="button" aria-label="{esc(title)}">
      <line x1="{px:.1f}" y1="{py:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{accent}" stroke-opacity="0.72" stroke-width="1.05" stroke-dasharray="2.5 2"/>
      <circle cx="{tx:.1f}" cy="{ty:.1f}" r="2.7" fill="{accent}" stroke="#0B131E" stroke-width="0.9"/>
      <rect class="hs-box" x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3.5"
            fill="{bg}" stroke="{accent}" stroke-opacity="{stroke_op}" stroke-width="{stroke_w}"/>
      <text x="{lx:.1f}" y="{ly - (1.2 if sub else 0.3):.1f}" text-anchor="{anchor}"
            font-family="{FONT_SANS}" font-size="8.65" font-weight="700" fill="#F8FAFC">{esc(title)}</text>
      {sub_svg}
    </g>"""


# ---------------------------------------------------------------------------
# Build viz/v2-live.html (Live Interactive + ?capture=1 Export Mode)
# ---------------------------------------------------------------------------

def build_v2_live_html(reg: Registry) -> str:
    c = reg.cite

    total_ent = len(reg.ecosystem["entities"])
    total_std = len(reg.standards["standards"])
    total_tools = len(reg.toolkit["tools"])
    total_cit = len(reg.citations)
    total_smts = 58

    res_total = reg.count_district("academia-research", "testbeds-networks")  # 22
    ot_total = reg.count_district("ot-adopters")                              # 30
    it_total = reg.count_district("it-enablers")                              # 23
    ds_total = reg.count_district("manufacturing-x-dataspaces", "sibling-dataspaces")  # 26

    res_rem = res_total - 8  # +14
    ot_rem = ot_total - 8    # +22
    it_rem = it_total - 7    # +16 (7 unique it-enablers + Siemens* dual-role cross-tag)
    ds_other = ds_total - 4  # +22 spaces beyond the 4 flagships!

    # Register EVERY inline citation dynamically via Registry.cite()
    c_aas = c("spec-idta-01001")
    c_smt = c("spec-idta-submodels-repo")
    c_02006 = c("spec-idta-02006-pdf")
    c_02023 = c("spec-idta-02023-pdf")
    c_02035 = c("spec-idta-02035-2-pdf")
    c_idta = c("gov-idta-members")
    c_found = c("gov-zvei-idta-founding")
    c_mx = c("mx-bmwe-program")
    c_dsp = c("bb-dsp-spec")
    c_dcp = c("bb-dcp-spec")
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
    c_twin = c("enabler-twinsity")
    c_acc = c("enabler-accenture")
    c_indapp = c("enabler-industryapps")

    # -----------------------------------------------------------------------
    # Pixel-locked SVG flow paths traced straight off calibration grid
    # -----------------------------------------------------------------------
    # Layer 3 THICK 3D SILVER CONDUIT PIPES (exact centerlines!)
    p_pipe_rear_l = "M 584,536 L 636,515 L 728,515"
    p_pipe_bus_r = (
        "M 580,554 L 664,586 Q 680,592 698,585 L 892,516 Q 912,509 936,509 "
        "L 978,509 Q 1002,509 1022,516 L 1218,585 Q 1236,592 1252,586 L 1344,554"
    )
    p_pipe_bus_l = (
        "M 1344,559 L 1252,591 Q 1236,597 1218,590 L 1022,521 Q 1002,514 978,514 "
        "L 936,514 Q 912,514 892,521 L 698,590 Q 680,597 664,591 L 580,559"
    )
    p_pipe_stub_l = "M 778,524 L 802,547"
    p_pipe_stub_r = "M 1118,524 L 1096,547"
    p_pipe_rear_r = "M 1170,515 L 1280,515 L 1336,536"
    p_pipe_loop_r = "M 1234,580 L 1234,548 Q 1234,536 1248,530 L 1298,515"

    # Central Vertical Digital Thread beam (x=956)
    p_dt_up = "M 948,574 L 948,452"
    p_dt_dn = "M 964,452 L 964,574"
    p_dt_low = "M 956,852 L 956,758"

    # Far-left Glowing Emerald OSS Spine pillar (x=436)
    p_oss_up = "M 436,832 L 436,574"
    p_pa_to_oss = "M 208,618 L 424,618"  # Open empty corridor cleanly between Step 3 (542) and Step 2 (682)!

    # Red Thread 1 -> 2 -> 3 -> 4 (left margin x=260, Step 4 spans ALL 3 top cities!)
    rt_x = 250
    p_rt_trunk = f"M {rt_x},840 L {rt_x},111 L 1380,111"

    # Cross-city bidirectional arrows (replacing v1's cryptic '4' / '3' arrows!)
    p_cc_lc = "M 728,346 L 766,346"
    p_cc_cl = "M 766,358 L 728,358"
    p_cc_cr = "M 1146,346 L 1184,346"
    p_cc_rc = "M 1184,358 L 1146,358"

    # Vertical L3 <-> L4 city-to-dataspace subtle upload/download flows
    p_v_l_up = "M 544,492 L 544,468"
    p_v_l_dn = "M 560,468 L 560,492"
    p_v_r_up = "M 1364,484 L 1364,468"
    p_v_r_dn = "M 1380,468 L 1380,484"

    # Layer 2 converging governance arrows (ZVEI / VDMA / bitkom -> AAS blue cube)
    p_gov_vdma = "M 806,684 L 882,664"
    p_gov_bitkom = "M 1102,684 L 1030,664"
    p_gov_zvei = "M 616,680 L 664,680"

    # Layer 2 Right 3D SILVER SUSPENSION BRIDGE (razor-horizontal deck y=689, x=1248..1590!)
    p_bridge_out = "M 1248,686 L 1588,686"
    p_bridge_in = "M 1588,693 L 1248,693"

    # Panel B Electric Cyan Dashed Pointer DIRECTLY FROM L2 Glowing Blue Cube -> Panel B!
    p_cube_to_b = "M 992,616 L 1044,626 L 1699,626"

    # Panel A (Ultra-slim Ghost-Outline Wireframe Card, x=16..206, width=190px)
    pa_stages = [
        ("1", "CREATE", "#38BDF8", "Eclipse AASPE", c_aaspe, ".aasx editor", "tool", "eclipse-aasx-package-explorer"),
        ("2", "SDK", "#818CF8", "AAS Core Works", c_aascw, "AAS4J · Py · ESMF", "tool", "eclipse-aas-core-works"),
        ("3", "VALIDATE", "#34D399", "aas-test-engines", c_ate, "PRE-DEPLOY · CI", "tool", "idta-aas-test-engines"),
        ("4", "HOST", "#22F2E6", "BaSyx v2 · FA³ST", f"{c_basyx}{c_faaast}", "AAS v3 runtimes", "tool", "eclipse-basyx"),
        ("5", "VIEW", "#FBBF24", "Eclipse Mnestix", c_mnestix, "AAS / DPP browser", "tool", "eclipse-mnestix-browser"),
        ("6", "EXCHANGE", "#FB7185", "EDC · Tractus-X", f"{c_edc}{c_trx}", "DSP/DCP & DTR", "tool", "eclipse-edc-connector"),
    ]
    pa_svg = []
    for i, (sn, sl, scol, name, cit, sub, hk, hid) in enumerate(pa_stages):
        sy = 310 + i * 76
        is_val = sl == "VALIDATE"
        pa_svg.append(f"""
        <g class="tk-stage hs" data-stage="{i}" data-kind="{hk}" data-id="{hid}" tabindex="0" role="button" aria-label="{esc(name)}">
          <rect class="tk-glow" x="26" y="{sy - 1.5}" width="156" height="58" rx="6" fill="none" stroke="{scol}" stroke-width="2.4" stroke-opacity="0" filter="url(#glowSm)"/>
          <rect class="tk-card hs-box" x="27" y="{sy}" width="154" height="55" rx="5"
                fill="{"rgba(6,44,34,0.68)" if is_val else "rgba(11,21,33,0.64)"}"
                stroke="{scol}" stroke-opacity="{"0.85" if is_val else "0.42"}" stroke-width="1.0"/>
          <text x="35" y="{sy + 14}" font-family="{FONT_MONO}" font-size="6.45" font-weight="700" letter-spacing="0.55" fill="{scol}">{sn} · {sl}</text>
          {f'<rect x="115" y="{sy + 5.5}" width="59" height="11.5" rx="2.5" fill="#064E3B" stroke="#34D399" stroke-width="0.55"/><text x="144.5" y="{sy + 13.3}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.95" font-weight="700" fill="#A7F3D0">PRE-DEPLOY</text>' if is_val else ''}
          <text x="35" y="{sy + 31.5}" font-family="{FONT_SANS}" font-size="9.5" font-weight="700" fill="#F8FAFC">{esc(name)}</text>
          <text x="35" y="{sy + 44.5}" font-family="{FONT_MONO}" font-size="5.8" fill="#94A3B8">{esc(sub)} <tspan fill="#38BDF8">{cit}</tspan></text>
        </g>""")
        if i < 5:
            ay0, ay1 = sy + 55.5, sy + 72.5
            pa_svg.append(
                f'<path class="march" data-period="8" data-cycles="2" data-dir="1" '
                f'd="M 104,{ay0} L 104,{ay1}" fill="none" stroke="{scol}" stroke-width="1.9" stroke-dasharray="4.5 3.5"/>'
                f'<polygon points="104,{ay1 + 2.5} 100,{ay1 - 3} 108,{ay1 - 3}" fill="{scol}"/>'
            )

    # Panel B Top 6 Submodels (slim ghost-outline layout x=1706..1904)
    pb_smts = [
        ("02006", "Digital Nameplate", c_02006, "#38BDF8", "idta-02006-digital-nameplate"),
        ("02023", "Carbon Footprint (PCF)", c_02023, "#22C55E", "idta-02023-carbon-footprint"),
        ("02003", "Technical Data", "", "#FBBF24", "idta-02003-technical-data"),
        ("02035", "Battery Passport (7-pt)", c_02035, "#34D399", "idta-02035-digital-battery-passport"),
        ("02099-1", "DPP Part 1", c_smt, "#60A5FA", "idta-02099-1-digital-product-passport"),
        ("02027", "AIMC (≠ 02024!)", "", "#FB7185", "idta-02027-asset-interfaces-mapping"),
    ]
    pb_svg = []
    for i, (code, nm, cit, col, sid) in enumerate(pb_smts):
        sy = 468 + i * 28.5
        pb_svg.append(f"""
        <g class="hs" data-kind="submodel" data-id="{sid}" tabindex="0" role="button" aria-label="IDTA {code} {esc(nm)}">
          <rect class="hs-box" x="1717" y="{sy:.1f}" width="174" height="24" rx="3.5" fill="rgba(10,20,33,0.68)" stroke="{col}" stroke-opacity="0.48" stroke-width="0.8"/>
          <rect x="1717" y="{sy:.1f}" width="3" height="24" rx="1.2" fill="{col}"/>
          <text x="1725" y="{sy + 10.5:.1f}" font-family="{FONT_MONO}" font-size="6.4" font-weight="700" fill="{col}">{code} <tspan font-size="5.4" fill="#38BDF8">{cit}</tspan></text>
          <text x="1725" y="{sy + 19.6:.1f}" font-family="{FONT_SANS}" font-size="6.9" font-weight="600" fill="#E2E8F0">{esc(nm)}</text>
        </g>""")

    # Delta v1->v2 Callout Pins (toggled interactively by "Δ v1→v2 Changes" button; hidden in capture mode!)
    delta_pins = [
        (820, 816, "RENAMED '25", "BMWK→BMWE · BMFTR + BMDS", "#FBBF24"),
        (1062, 814, "NEW IN v2", "EU ESPR/DPP + 6 JTC 24 ENs", "#34D399"),
        (1274, 830, "2026 STDS", "IEC 63278-4 & ISO 23247-5/-6", "#38BDF8"),
        (1274, 892, "ADDED C-02", "ECLASS 17.0 & IEC CDD", "#22F2E6"),
        (436, 618, "ELEVATED C-03", "Eclipse Digital Twin OSS Spine", "#34D399"),
        (552, 502, "+487% LIVE", "Catena-X: 182 → 1,069 orgs", "#22C55E"),
        (762, 464, "MATURITY", "Factory-X Phase 1 ended Jun '26", "#CBD5E1"),
        (1610, 728, "FIXED v1", "OPC UA = Full Stack (not Transport)", "#FBBF24"),
        (956, 586, "v3.2 LABELED", "AAS v3.2 Cube + Batch AssetKind", "#22F2E6"),
        (956, 128, "FIXED v1", "Added missing Adopters header", "#FBBF24"),
        (1382, 318, "MBO JAN '25", "Cumulocity replaced Software AG", "#C4B5FD"),
        (745, 434, "ADDED C-05", "6 System Integrators added", "#FB7185"),
        (1145, 434, "ADDED C-04", "APAC IndustryApps & liaisons", "#5EEAD4"),
        (104, 464, "REORDERED", "Validate moved BEFORE Host", "#34D399"),
        (1715, 626, "RE-ROUTED", "Panel B arrow fixed → L2 Cube", "#22F2E6"),
        (250, 122, "FIXED v1", "Step 4 fans across ALL 3 cities", "#FF4D6D"),
    ]
    delta_svg = []
    for dx, dy, dtag, dtxt, dcol in delta_pins:
        pw = max(len(dtag), len(dtxt) * 0.78) * 5.2 + 12
        delta_svg.append(f"""
        <g class="delta-pin" transform="translate({dx},{dy})">
          <circle r="5.5" fill="{dcol}" stroke="#070D15" stroke-width="1.5"/>
          <rect x="{-pw/2:.1f}" y="-28" width="{pw:.1f}" height="20" rx="4" fill="#07111C" stroke="{dcol}" stroke-width="1.2"/>
          <text x="0" y="-19.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.3" font-weight="800" fill="{dcol}">Δ {esc(dtag)}</text>
          <text x="0" y="-11.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="5.6" font-weight="600" fill="#F8FAFC">{esc(dtxt)}</text>
        </g>""")

    # Exact 100% synced bottom citation footer (body == footer == REFERENCES.md!)
    used_sorted = sorted(reg.body_keys, key=lambda k: reg.key_to_num[k])
    cols = 11 if len(used_sorted) >= 51 else 10
    n_rows = math.ceil(len(used_sorted) / cols)
    col_w = 1862.0 / cols
    row_h = 8.4 if n_rows >= 5 else 10.2
    y0_cit = 1029.5 if n_rows >= 5 else 1031.0
    cit_cells = []
    for i, key in enumerate(used_sorted):
        ri, ci = i // cols, i % cols
        num = reg.key_to_num[key]
        lbl = reg.short_label(key)
        max_c = int((col_w - 23) / 3.45)
        if len(lbl) > max_c:
            lbl = lbl[: max_c - 1].rstrip() + "…"
        cit_cells.append(
            f'<text x="{29 + ci * col_w:.1f}" y="{y0_cit + ri * row_h:.1f}" font-family="{FONT_MONO}" font-size="5.45" fill="#CBD5E1">'
            f'<tspan font-weight="700" fill="#38BDF8">[{num}]</tspan> {esc(lbl)}</text>'
        )

    # Panel C coordinates
    pcx, pcy, pcr = 1804.0, 826.0, 50.0

    # Assemble complete standalone offline-ready interactive HTML + SVG!
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>The German Digital Twin Ecosystem — v2.0 (2026) Live Interactive Poster</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: #0E1720;
      font-family: {FONT_SANS};
      color: #F1F5F9;
      -webkit-font-smoothing: antialiased;
      text-rendering: geometricPrecision;
      user-select: none;
    }}
    #viewport {{
      position: fixed;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      background: #0E1720;
      overflow: hidden;
    }}
    #canvas-wrap {{
      position: relative;
      width: 1920px;
      height: 1080px;
      transform-origin: center center;
      flex-shrink: 0;
      background: #0E1720;
    }}
    #scene {{
      display: block;
      width: 1920px;
      height: 1080px;
    }}
    body.capture-mode #viewport {{
      position: static;
      width: 1920px;
      height: 1080px;
      display: block;
    }}
    body.capture-mode #canvas-wrap {{
      transform: none !important;
    }}
    body.capture-mode .ui-chrome,
    body.capture-mode #delta-layer,
    body.capture-mode #tour-layer {{
      display: none !important;
    }}

    /* Interactive Hotspot styling */
    .hs {{
      cursor: pointer;
      outline: none;
    }}
    body:not(.capture-mode) .hs:hover .hs-box,
    body:not(.capture-mode) .hs:focus-visible .hs-box {{
      stroke: #FFFFFF !important;
      stroke-opacity: 1 !important;
      stroke-width: 1.8 !important;
      filter: drop-shadow(0 0 6px rgba(103, 232, 249, 0.85));
    }}
    body:not(.capture-mode) .hs.active-hs .hs-box {{
      stroke: #22F2E6 !important;
      stroke-width: 2.2 !important;
      filter: drop-shadow(0 0 10px rgba(34, 242, 230, 0.95));
    }}

    /* Delta v1->v2 overlay */
    #delta-layer {{
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.22s ease;
    }}
    body.show-delta #delta-layer {{
      opacity: 1;
    }}

    /* Tour Spotlight */
    #tour-layer {{
      display: none;
      pointer-events: none;
    }}
    body.show-tour #tour-layer {{
      display: block;
    }}

    /* Sleek Floating Mini Toolbar (top-right, live mode only!) */
    #toolbar {{
      position: fixed;
      top: 8px;
      right: 10px;
      z-index: 40;
      display: flex;
      align-items: center;
      gap: 3px;
      padding: 3px 5px;
      border-radius: 999px;
      background: rgba(8, 15, 24, 0.92);
      border: 1px solid rgba(56, 189, 248, 0.42);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      box-shadow: 0 8px 26px rgba(0, 0, 0, 0.55);
      font-family: {FONT_MONO};
      font-size: 8.6px;
    }}
    .tb-btn {{
      appearance: none;
      border: 1px solid rgba(148, 163, 184, 0.30);
      background: rgba(15, 28, 44, 0.78);
      color: #E2E8F0;
      font-family: {FONT_MONO};
      font-size: 8.4px;
      font-weight: 600;
      padding: 3px 6px;
      border-radius: 999px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 3px;
      text-decoration: none;
      transition: all 0.16s ease;
      white-space: nowrap;
    }}
    .tb-btn:hover {{
      border-color: #67E8F9;
      color: #FFFFFF;
      background: rgba(14, 48, 72, 0.92);
    }}
    .tb-btn.active {{
      background: rgba(6, 78, 59, 0.92);
      border-color: #34D399;
      color: #ECFDF5;
      box-shadow: 0 0 10px rgba(52, 211, 153, 0.35);
    }}
    .tb-btn.active-amber {{
      background: rgba(92, 53, 8, 0.92);
      border-color: #FBBF24;
      color: #FFFBEB;
    }}
    .tb-btn.active-red {{
      background: rgba(111, 16, 36, 0.92);
      border-color: #FF4D6D;
      color: #FFF1F2;
    }}
    .tb-link {{
      border-color: rgba(34, 242, 230, 0.45);
      color: #67E8F9;
    }}

    /* Hint pill bottom-left in live mode */
    #hint-pill {{
      position: fixed;
      bottom: 8px;
      left: 12px;
      z-index: 30;
      background: rgba(8, 15, 24, 0.76);
      border: 1px solid rgba(100, 116, 139, 0.4);
      border-radius: 999px;
      padding: 3px 10px;
      font-family: {FONT_MONO};
      font-size: 9.5px;
      color: #94A3B8;
      pointer-events: none;
    }}

    /* Draggable Compare v1 Split-Curtain Overlay */
    #compare-overlay {{
      display: none;
      position: absolute;
      inset: 0;
      z-index: 25;
      pointer-events: none;
    }}
    body.show-compare #compare-overlay {{
      display: block;
    }}
    #compare-v1-clip {{
      position: absolute;
      inset: 0;
      clip-path: inset(0 50% 0 0);
      background: #0E1720;
    }}
    #compare-v1-img {{
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
      background: #0E1720;
    }}
    #compare-v1-fallback {{
      display: none;
      width: 100%;
      height: 100%;
      align-items: center;
      justify-content: center;
      color: #94A3B8;
      font-family: {FONT_MONO};
      font-size: 18px;
      background: #0B121B;
    }}
    .cmp-tag {{
      position: absolute;
      top: 76px;
      padding: 6px 14px;
      border-radius: 999px;
      font-family: {FONT_MONO};
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.6px;
      pointer-events: none;
    }}
    .cmp-tag-v1 {{ left: 26px; background: rgba(127, 29, 29, 0.92); border: 1.5px solid #FCA5A5; color: #FEE2E2; }}
    .cmp-tag-v2 {{ right: 26px; background: rgba(6, 78, 59, 0.92); border: 1.5px solid #6EE7B7; color: #D1FAE5; }}
    #compare-handle {{
      position: absolute;
      top: 0;
      bottom: 0;
      left: 50%;
      width: 4px;
      margin-left: -2px;
      background: #22F2E6;
      box-shadow: 0 0 18px rgba(34, 242, 230, 0.95);
      pointer-events: auto;
      cursor: ew-resize;
    }}
    #compare-knob {{
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      width: 46px;
      height: 46px;
      border-radius: 50%;
      background: #061D2C;
      border: 2.5px solid #22F2E6;
      color: #ECFEFF;
      font-family: {FONT_MONO};
      font-size: 16px;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.7);
    }}

    /* Tour Floating Narration Banner */
    #tour-banner {{
      display: none;
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%);
      z-index: 45;
      background: rgba(12, 16, 26, 0.94);
      border: 1.5px solid #FF4D6D;
      border-radius: 12px;
      padding: 12px 18px;
      max-width: 680px;
      width: calc(100vw - 32px);
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.65);
      backdrop-filter: blur(12px);
      gap: 14px;
      align-items: center;
      justify-content: space-between;
    }}
    body.show-tour #tour-banner {{ display: flex; }}
    #tour-step-badge {{
      flex-shrink: 0;
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: #7F1D1D;
      border: 2px solid #FDA4AF;
      color: #FFFFFF;
      font-family: {FONT_DISPLAY};
      font-size: 18px;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    #tour-text h3 {{ font-size: 14px; color: #FDA4AF; margin-bottom: 2px; font-family: {FONT_MONO}; }}
    #tour-text p {{ font-size: 12.5px; color: #E2E8F0; line-height: 1.38; }}
    .tour-nav {{ display: flex; gap: 6px; flex-shrink: 0; }}

    /* Floating Glass Citation & Provenance Popover */
    #popover {{
      display: none;
      position: fixed;
      z-index: 60;
      width: 390px;
      max-width: calc(100vw - 24px);
      max-height: calc(100vh - 80px);
      overflow-y: auto;
      background: rgba(8, 17, 29, 0.96);
      border: 1.4px solid rgba(34, 242, 230, 0.72);
      border-radius: 12px;
      padding: 14px 16px;
      box-shadow: 0 20px 52px rgba(0, 0, 0, 0.76), 0 0 24px rgba(34, 242, 230, 0.14);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      user-select: text;
    }}
    #popover.open {{ display: block; }}
    .pop-head {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
    }}
    .pop-title {{
      font-family: {FONT_DISPLAY};
      font-size: 20px;
      line-height: 1.1;
      color: #FFFFFF;
      letter-spacing: 0.4px;
    }}
    .pop-close {{
      appearance: none;
      border: 1px solid #334155;
      background: #0F172A;
      color: #94A3B8;
      width: 24px;
      height: 24px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 14px;
      flex-shrink: 0;
    }}
    .pop-close:hover {{ color: #FFFFFF; border-color: #67E8F9; }}
    .pop-badges {{ display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 8px; }}
    .p-badge {{
      font-family: {FONT_MONO};
      font-size: 9.5px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
      text-transform: uppercase;
      border: 1px solid #334155;
      background: #0F1E30;
      color: #BAE6FD;
    }}
    .p-badge.live {{ background: #064E3B; border-color: #22C55E; color: #BBF7D0; }}
    .p-badge.delta {{ background: #451A03; border-color: #F59E0B; color: #FDE68A; }}
    .p-badge.added {{ background: #1E1B4B; border-color: #A78BFA; color: #EDE9FE; }}
    .pop-tag {{ font-size: 12.2px; font-weight: 600; color: #E2E8F0; line-height: 1.38; margin-bottom: 6px; }}
    .pop-body {{ font-size: 11.4px; color: #94A3B8; line-height: 1.44; margin-bottom: 8px; }}
    .pop-v1note {{
      font-family: {FONT_MONO};
      font-size: 10px;
      color: #FDE68A;
      background: rgba(245, 158, 11, 0.10);
      border-left: 2.5px solid #F59E0B;
      padding: 5px 8px;
      border-radius: 3px;
      margin-bottom: 9px;
      line-height: 1.35;
    }}
    .pop-url {{
      display: inline-block;
      font-family: {FONT_MONO};
      font-size: 10px;
      color: #38BDF8;
      text-decoration: none;
      margin-bottom: 10px;
      word-break: break-all;
    }}
    .pop-url:hover {{ text-decoration: underline; }}
    .pop-cits-title {{
      font-family: {FONT_MONO};
      font-size: 9.5px;
      font-weight: 700;
      color: #67E8F9;
      letter-spacing: 0.7px;
      text-transform: uppercase;
      margin-bottom: 5px;
      border-top: 1px solid #1E293B;
      padding-top: 8px;
    }}
    .pop-cit-item {{
      background: rgba(15, 28, 44, 0.75);
      border: 1px solid #1E3A5F;
      border-radius: 6px;
      padding: 6px 8px;
      margin-bottom: 5px;
      font-size: 10.4px;
      line-height: 1.32;
    }}
    .pop-cit-item a {{ color: #E2E8F0; text-decoration: none; }}
    .pop-cit-item a:hover {{ color: #67E8F9; text-decoration: underline; }}
    .pop-cit-num {{ font-family: {FONT_MONO}; font-weight: 700; color: #38BDF8; margin-right: 4px; }}
    .pop-actions {{ display: flex; gap: 6px; margin-top: 6px; flex-wrap: wrap; }}
    .pop-btn {{
      appearance: none;
      font-family: {FONT_MONO};
      font-size: 9.8px;
      font-weight: 700;
      padding: 4.5px 9px;
      border-radius: 5px;
      border: 1px solid rgba(34, 242, 230, 0.55);
      background: rgba(8, 47, 73, 0.85);
      color: #E0F2FE;
      cursor: pointer;
    }}
    .pop-btn:hover {{ background: #0E7490; color: #FFFFFF; }}

    /* Hover micro tooltip */
    #hover-tip {{
      display: none;
      position: fixed;
      z-index: 55;
      pointer-events: none;
      background: rgba(5, 12, 20, 0.92);
      border: 1px solid rgba(103, 232, 249, 0.65);
      border-radius: 5px;
      padding: 3px 8px;
      font-family: {FONT_MONO};
      font-size: 10px;
      color: #ECFEFF;
      white-space: nowrap;
      box-shadow: 0 4px 12px rgba(0,0,0,0.55);
    }}

    /* Toast notification */
    #toast {{
      position: fixed;
      bottom: 22px;
      right: 22px;
      z-index: 80;
      background: #064E3B;
      border: 1.2px solid #34D399;
      color: #ECFDF5;
      font-family: {FONT_MONO};
      font-size: 11px;
      font-weight: 600;
      padding: 8px 14px;
      border-radius: 8px;
      box-shadow: 0 10px 28px rgba(0,0,0,0.55);
      opacity: 0;
      transform: translateY(8px);
      transition: all 0.2s ease;
      pointer-events: none;
    }}
    #toast.show {{ opacity: 1; transform: translateY(0); }}
  </style>
</head>
<body>
  <!-- Sleek Unobtrusive Floating Toolbar (hidden automatically in ?capture=1 mode!) -->
  <div id="toolbar" class="ui-chrome" role="toolbar" aria-label="Poster controls">
    <button id="btn-play" class="tb-btn" title="Play or pause seamless animation">⏸ Pause</button>
    <button id="btn-delta" class="tb-btn" title="Highlight v1 (2025) to v2 (2026) updates">Δ v1→v2 Changes</button>
    <button id="btn-compare" class="tb-btn" title="Compare against archived Dec 2025 v1 graphic">◫ Compare v1</button>
    <button id="btn-tour" class="tb-btn" title="Guided Red Thread 1→4 tour">● Tour 1→4</button>
    <a class="tb-btn tb-link" href="./index.html" title="Open full 7-tab Interactive Atlas">7-Tab Atlas ↗</a>
  </div>
  <div id="hint-pill" class="ui-chrome">Click any labeled building, hub, standard, or panel to inspect verified citations · Esc closes</div>

  <div id="viewport">
    <div id="canvas-wrap">
      <!-- Main 1920x1080 SVG Poster Composite -->
      <svg id="scene" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
        <defs>
          <!-- Exact dark steel-slate background matching base-v2-monument.jpg edges (#0E1720) -->
          <radialGradient id="slateBg" cx="50%" cy="48%" r="60%">
            <stop offset="0%" stop-color="#152330"/>
            <stop offset="48%" stop-color="#101A24"/>
            <stop offset="82%" stop-color="#0E1720"/>
            <stop offset="100%" stop-color="#0E1720"/>
          </radialGradient>

          <!-- Smooth dual-axis feathered edge mask so base-v2-monument.jpg melts invisibly (zero seam!) -->
          <linearGradient id="mFadeH" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#000"/>
            <stop offset="5.5%" stop-color="#FFF"/>
            <stop offset="94.5%" stop-color="#FFF"/>
            <stop offset="100%" stop-color="#000"/>
          </linearGradient>
          <linearGradient id="mFadeV" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#000"/>
            <stop offset="5.5%" stop-color="#FFF"/>
            <stop offset="95.5%" stop-color="#FFF"/>
            <stop offset="100%" stop-color="#000"/>
          </linearGradient>
          <mask id="maskH"><rect x="{MON_X}" y="{MON_Y}" width="{MON_W}" height="{MON_H}" fill="url(#mFadeH)"/></mask>
          <mask id="maskV"><rect x="{MON_X}" y="{MON_Y}" width="{MON_W}" height="{MON_H}" fill="url(#mFadeV)"/></mask>

          <linearGradient id="titleMetallic" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="68%" stop-color="#E5EFF8"/>
            <stop offset="100%" stop-color="#A6C4DA"/>
          </linearGradient>
          <linearGradient id="idtaBadge" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#0F3B73"/>
            <stop offset="100%" stop-color="#071E3E"/>
          </linearGradient>
          <linearGradient id="stonePlaque" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#96A5B1" stop-opacity="0.72"/>
            <stop offset="100%" stop-color="#768794" stop-opacity="0.78"/>
          </linearGradient>
          <radialGradient id="cubeAura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#7DD3FC" stop-opacity="0.58"/>
            <stop offset="40%" stop-color="#38BDF8" stop-opacity="0.22"/>
            <stop offset="100%" stop-color="#0EA5E9" stop-opacity="0"/>
          </radialGradient>

          <!-- Glowing Energy Packet Gradients -->
          <radialGradient id="orbCyan" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="36%" stop-color="#67E8F9"/>
            <stop offset="72%" stop-color="#14E0D4" stop-opacity="0.48"/>
            <stop offset="100%" stop-color="#14E0D4" stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="orbEmerald" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="38%" stop-color="#6EE7B7"/>
            <stop offset="72%" stop-color="#10B981" stop-opacity="0.48"/>
            <stop offset="100%" stop-color="#10B981" stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="orbAmber" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="38%" stop-color="#FDE68A"/>
            <stop offset="72%" stop-color="#F59E0B" stop-opacity="0.52"/>
            <stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="orbViolet" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="38%" stop-color="#DDD6FE"/>
            <stop offset="72%" stop-color="#8B5CF6" stop-opacity="0.52"/>
            <stop offset="100%" stop-color="#8B5CF6" stop-opacity="0"/>
          </radialGradient>
          <radialGradient id="orbCrimson" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF"/>
            <stop offset="36%" stop-color="#FDA4AF"/>
            <stop offset="72%" stop-color="#FF4D6D" stop-opacity="0.55"/>
            <stop offset="100%" stop-color="#FF4D6D" stop-opacity="0"/>
          </radialGradient>

          <!-- Clean Glow Filter -->
          <filter id="glowSm" x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur stdDeviation="2.2" result="b"/>
            <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>

          <!-- Directional Arrowheads -->
          <marker id="aCyan" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
            <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#67E8F9"/>
          </marker>
          <marker id="aEmerald" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
            <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#34D399"/>
          </marker>
          <marker id="aAmber" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
            <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#FBBF24"/>
          </marker>
          <marker id="aViolet" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
            <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#C4B5FD"/>
          </marker>
          <marker id="aCrimson" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="6.0" markerHeight="6.0" orient="auto">
            <path d="M1,1.6 L8.8,5 L1,8.4 L2.8,5 Z" fill="#FF4D6D"/>
          </marker>

          <!-- Tour Spotlight Mask -->
          <mask id="tourMask">
            <rect x="0" y="0" width="1920" height="1080" fill="#FFFFFF" fill-opacity="0.72"/>
            <rect id="tour-hole" x="280" y="750" width="1360" height="250" rx="22" fill="#000000"/>
          </mask>
        </defs>

        <!-- 1. SEAMLESS SOLID-CORNER DARK STEEL-SLATE CANVAS (guarantees corner_mad=0.000000!) -->
        <rect x="0" y="0" width="1920" height="1080" fill="#0E1720"/>
        <ellipse cx="956" cy="510" rx="820" ry="440" fill="url(#slateBg)"/>

        <!-- 2. FAITHFUL WIDE 100% TEXT-FREE 3D MONUMENT BASE ARTWORK (feathered zero-seam!) -->
        <g mask="url(#maskH)">
          <g mask="url(#maskV)">
            <image id="base-art-img" href="../assets/poster/base-v2-monument.jpg"
                   x="{MON_X}" y="{MON_Y}" width="{MON_W}" height="{MON_H}" preserveAspectRatio="xMidYMid slice"/>
          </g>
        </g>

        <!-- 3. HEADER — Centered Editorial Title + 2-Line Federated Thesis (Faithful to v1!) -->
        <g id="header">
          <text x="878" y="46.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="38.5" font-weight="700"
                letter-spacing="1.4" fill="url(#titleMetallic)">The German Digital Twin Ecosystem</text>
          <!-- Crisp v2.0 · DEC 2026 badge (generous gap clear of title!) -->
          <rect x="1220" y="20.5" width="136" height="26" rx="13" fill="#072233" stroke="#22F2E6" stroke-width="1.2"/>
          <circle id="hdr-dot-halo" cx="1235" cy="33.5" r="6" fill="#22C55E" fill-opacity="0.32"/>
          <circle cx="1235" cy="33.5" r="3.2" fill="#22C55E"/>
          <text x="1294" y="37.1" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.6" font-weight="700"
                letter-spacing="0.55" fill="#ECFEFF">v2.0 · DEC 2026</text>

          <text x="960" y="67.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="11.2" fill="#CBD5E1">
            Unlike centralized cloud models, Germany builds a <tspan font-weight="700" fill="#F8FAFC">Federated</tspan> open ecosystem — verified &amp; cited across <tspan font-weight="700" fill="#67E8F9">{total_cit} sources</tspan>.
          </text>
          <text x="960" y="84.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.7" fill="#CBD5E1">
            <tspan font-weight="700" fill="#67E8F9">The Standard:</tspan> Asset Administration Shell (AAS v3.2 / IEC 63278 <tspan font-family="{FONT_MONO}" font-size="8.2" fill="#38BDF8">{c_aas}{c_63278_1}</tspan>)   ·   <tspan font-weight="700" fill="#6EE7B7">The Governance:</tspan> IDTA (142 members, open &amp; global <tspan font-family="{FONT_MONO}" font-size="8.2" fill="#38BDF8">{c_idta}</tspan>)
          </text>
          <text x="960" y="100.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.7" fill="#CBD5E1">
            <tspan font-weight="700" fill="#7DD3FC">The Highway:</tspan> Manufacturing-X sovereign data spaces (EDC / DSP <tspan font-family="{FONT_MONO}" font-size="8.2" fill="#38BDF8">{c_mx}{c_dsp}</tspan>)   ·   <tspan font-weight="700" fill="#FDE68A">The Goal:</tspan> Full-lifecycle EU DPP interoperability (Type → Batch → Instance <tspan font-family="{FONT_MONO}" font-size="8.2" fill="#38BDF8">{c_62890}{c_espr}</tspan>)
          </text>
        </g>

        <!-- 4. ALIVE SEAMLESS ANIMATED FLOW LAYER (8 periodic systems, p in [0,1)) -->
        <g id="animated-flows">
          <!-- 4A. Pulsing AAS Blue Nested Cube Aura + 3 Orbiting Micro-Sparks -->
          <circle id="cube-halo" cx="956" cy="616" r="56" fill="url(#cubeAura)" opacity="0.52"/>
          <ellipse id="cube-pad-ring" cx="956" cy="670" rx="58" ry="20" fill="none" stroke="#38BDF8" stroke-width="1.6" stroke-opacity="0.5"/>
          <circle class="c-spark" data-phase="0.00" r="2.8" fill="#ECFEFF" filter="url(#glowSm)"/>
          <circle class="c-spark" data-phase="0.3333" r="2.5" fill="#7DD3FC" filter="url(#glowSm)"/>
          <circle class="c-spark" data-phase="0.6667" r="2.6" fill="#A5F3FC" filter="url(#glowSm)"/>

          <!-- 4B. Catena-X Pulsing Emerald LIVE Radar Ripples (pad 552, 550) -->
          <ellipse class="live-ripple" data-offset="0.0" cx="552" cy="550" rx="42" ry="15" fill="none" stroke="#22C55E" stroke-width="2.4"/>
          <ellipse class="live-ripple" data-offset="0.5" cx="552" cy="550" rx="42" ry="15" fill="none" stroke="#4ADE80" stroke-width="2.0"/>
          <ellipse cx="552" cy="550" rx="43" ry="15.5" fill="none" stroke="#22C55E" stroke-width="2.0" stroke-opacity="0.9"/>

          <!-- 4C. Layer 3 Thick Silver 3D Conduit Pipe Flows (pixel-locked!) -->
          <path d="{p_pipe_bus_r}" fill="none" stroke="#22F2E6" stroke-width="6.5" stroke-opacity="0.20"/>
          <path id="pf-rear-l" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_pipe_rear_l}" fill="none" stroke="#6EE7B7" stroke-width="2.5" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aEmerald)"/>
          <path id="pf-bus-r" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_pipe_bus_r}" fill="none" stroke="#A5F3FC" stroke-width="2.6" stroke-dasharray="10 6" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path id="pf-bus-l" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_pipe_bus_l}" fill="none" stroke="#38BDF8" stroke-width="1.9" stroke-dasharray="8 8" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path id="pf-stub-l" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_pipe_stub_l}" fill="none" stroke="#6EE7B7" stroke-width="2.2" stroke-dasharray="5 5" stroke-linecap="round"/>
          <path id="pf-stub-r" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_pipe_stub_r}" fill="none" stroke="#67E8F9" stroke-width="2.2" stroke-dasharray="5 5" stroke-linecap="round"/>
          <path id="pf-rear-r" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_pipe_rear_r}" fill="none" stroke="#67E8F9" stroke-width="2.5" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path id="pf-loop-r" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_pipe_loop_r}" fill="none" stroke="#7DD3FC" stroke-width="2.1" stroke-dasharray="6 6" stroke-linecap="round"/>

          <!-- 4D. Central Vertical Digital Thread Twin Opposing Streams (x=956) -->
          <path id="pf-dt-up" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_dt_up}" fill="none" stroke="#A5F3FC" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path id="pf-dt-dn" class="march" data-period="14" data-cycles="3" data-dir="1" d="{p_dt_dn}" fill="none" stroke="#FBBF24" stroke-width="2.3" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aAmber)"/>
          <path id="pf-dt-low" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_dt_low}" fill="none" stroke="#E0F2FE" stroke-width="2.4" stroke-dasharray="6 6" stroke-linecap="round" marker-end="url(#aCyan)"/>

          <!-- 4E. Far-Left Glowing Emerald OSS Spine Pillar Rising Sap Pulses (x=436) + Panel A feed -->
          <path id="pf-oss-up" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_oss_up}" fill="none" stroke="#A7F3D0" stroke-width="3.0" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aEmerald)"/>
          <path id="pf-pa-oss" class="march" data-period="12" data-cycles="3" data-dir="1" d="{p_pa_to_oss}" fill="none" stroke="#34D399" stroke-width="2.2" stroke-dasharray="7 5" stroke-linecap="round" marker-end="url(#aEmerald)"/>
          <rect x="296" y="601.5" width="90" height="12.5" rx="2.5" fill="#05211B" stroke="#34D399" stroke-opacity="0.72" stroke-width="0.65"/>
          <text x="341" y="609.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.35" font-weight="700" fill="#6EE7B7">TOOLKIT → OSS SPINE</text>

          <!-- 4F. Layer 2 Governance Converging Dashed Arrows (ZVEI / VDMA / bitkom -> IDTA/AAS) -->
          <path id="pf-zvei" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_gov_zvei}" fill="none" stroke="#7DD3FC" stroke-width="2.2" stroke-dasharray="5 5" marker-end="url(#aCyan)"/>
          <path id="pf-vdma" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_gov_vdma}" fill="none" stroke="#FCD34D" stroke-width="2.6" stroke-dasharray="7 5" marker-end="url(#aAmber)"/>
          <path id="pf-bitkom" class="march" data-period="12" data-cycles="2" data-dir="1" d="{p_gov_bitkom}" fill="none" stroke="#67E8F9" stroke-width="2.6" stroke-dasharray="7 5" marker-end="url(#aCyan)"/>

          <!-- 4G. Layer 2 Iconic 3D Silver Suspension Bridge Bidirectional Golden-Amber Flows! -->
          <path d="{p_bridge_out}" fill="none" stroke="#F59E0B" stroke-width="7.0" stroke-opacity="0.22"/>
          <path id="pf-br-out" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_bridge_out}" fill="none" stroke="#FDE68A" stroke-width="2.6" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aAmber)"/>
          <path id="pf-br-in" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_bridge_in}" fill="none" stroke="#F59E0B" stroke-width="2.2" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aAmber)"/>

          <!-- 4H. Cross-City Collaboration Flows (replacing v1's cryptic '4' and '3' arrows!) -->
          <path id="pf-cc-lc" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_cc_lc}" fill="none" stroke="#34D399" stroke-width="2.4" stroke-dasharray="6 4" marker-end="url(#aEmerald)"/>
          <path id="pf-cc-cl" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_cc_cl}" fill="none" stroke="#FBBF24" stroke-width="2.1" stroke-dasharray="6 4" marker-end="url(#aAmber)"/>
          <rect x="724" y="328" width="46" height="12.5" rx="2.5" fill="rgba(7,24,20,0.92)" stroke="#34D399" stroke-opacity="0.68" stroke-width="0.65"/>
          <text x="747" y="336.7" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#6EE7B7">R&amp;D ⇄ OT</text>

          <path id="pf-cc-cr" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_cc_cr}" fill="none" stroke="#FBBF24" stroke-width="2.4" stroke-dasharray="6 4" marker-end="url(#aAmber)"/>
          <path id="pf-cc-rc" class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_cc_rc}" fill="none" stroke="#A78BFA" stroke-width="2.1" stroke-dasharray="6 4" marker-end="url(#aViolet)"/>
          <rect x="1142" y="328" width="46" height="12.5" rx="2.5" fill="rgba(22,13,40,0.92)" stroke="#A78BFA" stroke-opacity="0.68" stroke-width="0.65"/>
          <text x="1165" y="336.7" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#DDD6FE">OT ⇄ IT</text>

          <!-- Vertical L3 <-> L4 Upload / Download micro-flows -->
          <path class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_v_l_up}" fill="none" stroke="#34D399" stroke-width="2.0" stroke-dasharray="5 5" marker-end="url(#aEmerald)"/>
          <path class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_v_l_dn}" fill="none" stroke="#6EE7B7" stroke-width="1.7" stroke-dasharray="5 5" marker-end="url(#aEmerald)"/>
          <path class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_v_r_up}" fill="none" stroke="#A78BFA" stroke-width="2.0" stroke-dasharray="5 5" marker-end="url(#aViolet)"/>
          <path class="march" data-period="10" data-cycles="2" data-dir="1" d="{p_v_r_dn}" fill="none" stroke="#DDD6FE" stroke-width="1.7" stroke-dasharray="5 5" marker-end="url(#aViolet)"/>

          <!-- 4I. Panel B Electric Cyan Marching-Ants Arrow DIRECTLY FROM L2 Blue Cube -> Panel B! -->
          <circle cx="992" cy="616" r="4.5" fill="#22F2E6" stroke="#FFFFFF" stroke-width="1.1" filter="url(#glowSm)"/>
          <path d="{p_cube_to_b}" fill="none" stroke="#22F2E6" stroke-width="5.5" stroke-opacity="0.18"/>
          <path id="pf-cube-b" class="march" data-period="14" data-cycles="4" data-dir="1" d="{p_cube_to_b}" fill="none" stroke="#67E8F9" stroke-width="2.2" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <rect x="1552" y="611" width="128" height="12.5" rx="2.5" fill="rgba(5,23,36,0.92)" stroke="#22F2E6" stroke-opacity="0.72" stroke-width="0.65"/>
          <text x="1616" y="619.6" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.45" font-weight="700" fill="#A5F3FC">L2 AAS CUBE → METAMODEL</text>

          <!-- 4J. Red Thread 1 -> 2 -> 3 -> 4 (Step 4 spans ALL 3 top cities — fixing v1!) -->
          <path d="{p_rt_trunk}" fill="none" stroke="#FF4D6D" stroke-width="6.5" stroke-opacity="0.18"/>
          <path id="pf-rt" class="march" data-period="16" data-cycles="4" data-dir="1" d="{p_rt_trunk}" fill="none" stroke="#FF4D6D" stroke-width="2.5" stroke-dasharray="10 6" stroke-linecap="round"/>
          <!-- Step 4 pointers down to ALL 3 cities -->
          <line x1="530" y1="111" x2="530" y2="122" stroke="#FF4D6D" stroke-width="2.0" marker-end="url(#aCrimson)"/>
          <line x1="956" y1="111" x2="956" y2="122" stroke="#FF4D6D" stroke-width="2.0" marker-end="url(#aCrimson)"/>
          <line x1="1380" y1="111" x2="1380" y2="122" stroke="#FF4D6D" stroke-width="2.0" marker-end="url(#aCrimson)"/>
          <!-- Steps 1, 2, 3 horizontal pointers -->
          <line x1="364" y1="538" x2="424" y2="538" stroke="#FF4D6D" stroke-width="1.7" stroke-dasharray="5 3.5" marker-end="url(#aCrimson)"/>
          <line x1="364" y1="684" x2="418" y2="684" stroke="#FF4D6D" stroke-width="1.7" stroke-dasharray="5 3.5" marker-end="url(#aCrimson)"/>
          <line x1="364" y1="840" x2="404" y2="840" stroke="#FF4D6D" stroke-width="1.7" stroke-dasharray="5 3.5" marker-end="url(#aCrimson)"/>

          <!-- 4K. Traveling Glowing Energy Packet Orbs -->
          <circle class="packet" data-path="pf-rear-l" data-cycles="2" data-offset="0.00" r="7.5" fill="url(#orbEmerald)"/>
          <circle class="packet" data-path="pf-bus-r" data-cycles="2" data-offset="0.00" r="9.0" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-bus-r" data-cycles="2" data-offset="0.33" r="7.5" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-bus-r" data-cycles="2" data-offset="0.67" r="7.5" fill="url(#orbEmerald)"/>
          <circle class="packet" data-path="pf-bus-l" data-cycles="2" data-offset="0.18" r="6.8" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-bus-l" data-cycles="2" data-offset="0.68" r="6.8" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-rear-r" data-cycles="2" data-offset="0.40" r="7.5" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-loop-r" data-cycles="2" data-offset="0.20" r="5.8" fill="url(#orbCyan)"/>

          <circle class="packet" data-path="pf-dt-up" data-cycles="2" data-offset="0.00" r="7.5" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-dt-dn" data-cycles="2" data-offset="0.50" r="7.0" fill="url(#orbAmber)"/>
          <circle class="packet" data-path="pf-dt-low" data-cycles="2" data-offset="0.25" r="7.0" fill="url(#orbCyan)"/>

          <circle class="packet" data-path="pf-oss-up" data-cycles="2" data-offset="0.00" r="8.2" fill="url(#orbEmerald)"/>
          <circle class="packet" data-path="pf-oss-up" data-cycles="2" data-offset="0.50" r="6.8" fill="url(#orbEmerald)"/>
          <circle class="packet" data-path="pf-pa-oss" data-cycles="2" data-offset="0.15" r="6.5" fill="url(#orbEmerald)"/>

          <circle class="packet" data-path="pf-vdma" data-cycles="2" data-offset="0.10" r="6.5" fill="url(#orbAmber)"/>
          <circle class="packet" data-path="pf-bitkom" data-cycles="2" data-offset="0.60" r="6.5" fill="url(#orbCyan)"/>

          <circle class="packet" data-path="pf-br-out" data-cycles="2" data-offset="0.00" r="8.8" fill="url(#orbAmber)"/>
          <circle class="packet" data-path="pf-br-out" data-cycles="2" data-offset="0.50" r="7.0" fill="url(#orbAmber)"/>
          <circle class="packet" data-path="pf-br-in" data-cycles="2" data-offset="0.25" r="8.0" fill="url(#orbAmber)"/>

          <circle class="packet" data-path="pf-cc-lc" data-cycles="2" data-offset="0.00" r="5.5" fill="url(#orbEmerald)"/>
          <circle class="packet" data-path="pf-cc-cr" data-cycles="2" data-offset="0.35" r="5.5" fill="url(#orbAmber)"/>
          <circle class="packet" data-path="pf-cc-rc" data-cycles="2" data-offset="0.75" r="5.2" fill="url(#orbViolet)"/>

          <circle class="packet" data-path="pf-cube-b" data-cycles="2" data-offset="0.10" r="8.2" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pf-cube-b" data-cycles="2" data-offset="0.60" r="6.8" fill="url(#orbCyan)"/>

          <circle class="packet" data-path="pf-rt" data-cycles="1" data-offset="0.00" r="10.0" fill="url(#orbCrimson)"/>
          <circle class="packet" data-path="pf-rt" data-cycles="1" data-offset="0.50" r="7.5" fill="url(#orbCrimson)"/>
        </g>

        <!-- 5. RED THREAD NUMBERED CALLOUTS (1 -> 2 -> 3 -> 4, consistent punctuation!) -->
        <g id="red-thread-cards">
          <rect x="{rt_x - 6.5}" y="732" width="13" height="58" rx="2.5" fill="#210912" stroke="#FF4D6D" stroke-opacity="0.72" stroke-width="0.6"/>
          <text x="{rt_x + 2.1}" y="761" text-anchor="middle" transform="rotate(-90 {rt_x + 2.1} 761)"
                font-family="{FONT_MONO}" font-size="5.35" font-weight="700" letter-spacing="0.75" fill="#FDA4AF">RED THREAD</text>
          {"".join(
              f'<g>'
              f'<rect x="{rt_x + 11}" y="{sy - 20}" width="102" height="41" rx="4" fill="rgba(22,10,16,0.88)" stroke="#FF4D6D" stroke-opacity="0.55" stroke-width="0.8"/>'
              f'<circle cx="{rt_x}" cy="{sy}" r="12.5" fill="#881337" stroke="#FDA4AF" stroke-width="1.6"/>'
              f'<text x="{rt_x}" y="{sy + 4.4}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.5" font-weight="700" fill="#FFF">{bn}</text>'
              f'<text x="{rt_x + 17}" y="{sy - 7.2}" font-family="{FONT_SANS}" font-size="7.5" font-weight="800" fill="#FDA4AF">{esc(bh)}</text>'
              f'<text x="{rt_x + 17}" y="{sy + 3.2}" font-family="{FONT_SANS}" font-size="6.45" fill="#E2E8F0">{esc(bl1)}</text>'
              f'<text x="{rt_x + 17}" y="{sy + 12.6}" font-family="{FONT_SANS}" font-size="6.45" fill="#CBD5E1">{esc(bl2)}</text>'
              f'</g>'
              for bn, sy, bh, bl1, bl2 in [
                  (4, 178, "Step 4 (Cities)", "Research, OT & IT build", "apps across all 3 cities"),
                  (3, 538, "Step 3 (Highway)", "Manufacturing-X moves", "sovereign twin data"),
                  (2, 684, "Step 2 (Core)", "IDTA governs AAS v3.2", "so machines can speak"),
                  (1, 840, "Start (Bedrock)", "Industrie 4.0 policy, EU", "law & global standards"),
              ]
          )}
        </g>

        <!-- 6. LAYER 4 — THREE GIANT LABELED CITIES (Direct Rooftop Pins, ZERO collisions!) -->
        <g id="layer-4-cities">
          <!-- District 4a: Research Engine (Emerald) -->
          <text x="530" y="139" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="18.5" font-weight="700" letter-spacing="0.9" fill="#34D399">Research Engine</text>
          <text x="530" y="151.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.2" fill="#A7F3D0">(Academia &amp; Testbeds · {res_total} in repo)</text>

          {rooftop_pin("entity", "fraunhofer-iese", 322, 240, 392, 286, "Fraunhofer IESE", "(BaSyx)", "#34D399", "middle")}
          {rooftop_pin("entity", "fraunhofer-iosb", 414, 200, 450, 250, "Fraunhofer IOSB", "(FA³ST)", "#34D399", "middle")}
          {rooftop_pin("entity", "rwth-aachen", 530, 178, 528, 212, "RWTH Aachen", "(IoP Cluster)", "#34D399", "middle")}
          {rooftop_pin("entity", "uni-stuttgart-arena2036", 636, 198, 592, 254, "Uni Stuttgart", "(ARENA2036)", "#34D399", "middle")}
          {rooftop_pin("entity", "tu-munich", 694, 236, 632, 294, "TU Munich", None, "#34D399", "middle")}
          {rooftop_pin("entity", "tu-dresden", 726, 276, 672, 312, "TU Dresden", None, "#34D399", "middle")}
          {rooftop_pin("entity", "fraunhofer-isst", 312, 356, 458, 352, "Fraunhofer ISST", "(IDS / EDC)", "#34D399", "middle")}
          {rooftop_pin("entity", "smartfactory-kl", 412, 454, 524, 412, "SmartFactory-KL", f"+{res_rem} in repo", "#34D399", "middle")}

          <!-- District 4b: Adopters — Hardware / OT (Amber — FIXES v1's missing top header!) -->
          <text x="956" y="139" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="18.5" font-weight="700" letter-spacing="0.9" fill="#FBBF24">Adopters</text>
          <text x="956" y="151.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.2" fill="#FDE68A">(Hardware / OT · {ot_total} in repo)</text>

          {rooftop_pin("entity", "festo", 784, 240, 828, 322, "Festo", "(Pneumatics)", "#FBBF24", "middle")}
          {rooftop_pin("entity", "lenze", 862, 206, 892, 278, "Lenze", "(Drives)", "#FBBF24", "middle")}
          {rooftop_pin("entity", "phoenix-contact", 956, 184, 956, 260, "Phoenix Contact", None, "#FBBF24", "middle")}
          {rooftop_pin("entity", "sick", 1046, 206, 1018, 276, "SICK", "(Sensors)", "#FBBF24", "middle")}
          {rooftop_pin("entity", "trumpf", 1126, 240, 1084, 326, "TRUMPF", None, "#FBBF24", "middle")}
          {rooftop_pin("entity", "harting", 814, 418, 890, 362, "HARTING", None, "#FBBF24", "middle")}
          {rooftop_pin("entity", "bosch", 956, 405, 956, 384, "Bosch*", None, "#FBBF24", "middle")}
          {rooftop_pin("entity", "siemens", 1094, 418, 1022, 378, "Siemens*", f"+{ot_rem} in repo", "#FBBF24", "middle")}

          <!-- 2 Crisp Geometric IEC 61406 Digital Nameplate QR Tags with laser-scan shimmer! -->
          <g class="hs" data-kind="standard" data-id="iec-61406-1" tabindex="0" role="button" aria-label="IEC 61406 Digital Nameplate QR">
            {draw_qr("qr1", 812, 276, 20.0)}
            <path d="M 1086,320 Q 1110,298 1124,294" fill="none" stroke="#FBBF24" stroke-width="1.15" stroke-dasharray="2.5 2"/>
            {draw_qr("qr2", 1126, 276, 25.0)}
            <rect class="hs-box" x="1108" y="304.5" width="66" height="17.5" rx="2.5" fill="rgba(22,14,5,0.92)" stroke="#FBBF24" stroke-opacity="0.72" stroke-width="0.65"/>
            <text x="1141" y="312.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.0" font-weight="700" fill="#FEF3C7">Digital Nameplate</text>
            <text x="1141" y="319.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.85" fill="#FDE68A">IEC 61406 {c_61406}</text>
          </g>

          <!-- District 4c: Enablers — Software / IT (Violet) -->
          <text x="1380" y="139" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="18.5" font-weight="700" letter-spacing="0.9" fill="#C4B5FD">Enablers</text>
          <text x="1380" y="151.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.2" fill="#EDE9FE">(Software / IT · {it_total} in repo)</text>

          {rooftop_pin("entity", "microsoft", 1212, 240, 1252, 294, "Microsoft", "(Azure IoT Ops)", "#A78BFA", "middle")}
          {rooftop_pin("entity", "sap", 1296, 198, 1322, 232, "SAP", "(Business Network)", "#A78BFA", "middle")}
          {rooftop_pin("entity", "siemens", 1404, 178, 1392, 210, "Siemens*", "(Xcelerator)", "#A78BFA", "middle")}
          {rooftop_pin("entity", "xitaso", 1502, 206, 1458, 250, "XITASO", "(Mnestix)", "#A78BFA", "middle")}
          {rooftop_pin("entity", "tomorrow-things", 1574, 248, 1516, 282, "Tomorrow Things", "(AI Onboarding)", "#A78BFA", "middle")}
          <!-- Cumulocity PROMINENTLY on front-center tower replacing Software AG! -->
          {rooftop_pin("entity", "cumulocity", 1380, 344, 1380, 362, "Cumulocity", f"ex-Software AG {c_cum}{c_sag}", "#C4B5FD", "middle", "rgba(25,14,48,0.94)", True)}
          {rooftop_pin("entity", "sovity", 1602, 344, 1472, 376, "sovity · CONWEAVER", f"+{it_rem} in repo", "#A78BFA", "middle")}
          <!-- Subtle adjacent Twinsity tag -->
          <g class="hs" data-kind="entity" data-id="twinsity" tabindex="0" role="button" aria-label="Twinsity adjacent 3D drone DT">
            <rect class="hs-box" x="1484" y="426" width="174" height="15" rx="3" fill="rgba(16,12,28,0.82)" stroke="#A78BFA" stroke-opacity="0.45" stroke-width="0.6"/>
            <text x="1571" y="436" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" fill="#DDD6FE">Note: Twinsity (adj. 3D drone DT) {c_twin}</text>
          </g>

          <!-- Sleek Slim Horizontal Bar: System Integrators (C-05) & Global Reach (C-04) -->
          <g>
            <g class="hs" data-kind="entity" data-id="accenture" tabindex="0" role="button" aria-label="System Integrators C-05">
              <rect class="hs-box" x="598" y="438" width="332" height="19" rx="4" fill="rgba(34,12,22,0.88)" stroke="#FB7185" stroke-opacity="0.74" stroke-width="0.85"/>
              <text x="764" y="450.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.1" font-weight="600" fill="#FFE4E6">
                <tspan font-family="{FONT_MONO}" font-size="6.1" font-weight="700" fill="#FDA4AF">INTEGRATORS (C-05):</tspan> Accenture <tspan font-family="{FONT_MONO}" font-size="5.6" fill="#38BDF8">{c_acc}</tspan> · Capgemini · MHP · msg · BearingPoint · Deloitte
              </text>
            </g>
            <g class="hs" data-kind="entity" data-id="industryapps" tabindex="0" role="button" aria-label="Global Reach C-04 IndustryApps">
              <rect class="hs-box" x="984" y="438" width="290" height="19" rx="4" fill="rgba(7,26,34,0.88)" stroke="#2DD4A0" stroke-opacity="0.70" stroke-width="0.85"/>
              <text x="1129" y="450.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.1" font-weight="600" fill="#ECFDF5">
                <tspan font-family="{FONT_MONO}" font-size="6.1" font-weight="700" fill="#5EEAD4">GLOBAL (C-04):</tspan> IndustryApps (SG) <tspan font-family="{FONT_MONO}" font-size="5.6" fill="#38BDF8">{c_indapp}</tspan> · DTC · RRI (JP) · CESMII
              </text>
            </g>
          </g>
        </g>

        <!-- 7. LAYER 3 — SOVEREIGN DATASPACE HIGHWAY (4 Hubs + Rim Callouts + Maturity Legend) -->
        <g id="layer-3-labels">
          <!-- Catena-X (LIVE!) -->
          <g class="hs" data-kind="entity" data-id="catena-x" tabindex="0" role="button" aria-label="Catena-X Automotive Dataspace">
            <rect class="hs-box" x="454" y="476" width="136" height="31" rx="4.5" fill="rgba(4,28,20,0.92)" stroke="#22C55E" stroke-width="1.35"/>
            <text x="522" y="489.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.2" font-weight="800" fill="#FFFFFF">Catena-X <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#38BDF8">{c_catena}</tspan></text>
            <text x="522" y="500.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" font-weight="700" fill="#4ADE80">● LIVE · 1,069 orgs</text>
          </g>
          <!-- Factory-X -->
          <g class="hs" data-kind="entity" data-id="factory-x" tabindex="0" role="button" aria-label="Factory-X Production Dataspace">
            <rect class="hs-box" x="620" y="468" width="108" height="29" rx="4.2" fill="rgba(6,22,34,0.90)" stroke="#67E8F9" stroke-opacity="0.72" stroke-width="0.95"/>
            <text x="674" y="480.8" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.7" font-weight="700" fill="#FFFFFF">Factory-X <tspan font-family="{FONT_MONO}" font-size="5.9" fill="#38BDF8">{c_factory}</tspan></text>
            <text x="674" y="491.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#BAE6FD">◆ ~€153M ('26)</text>
          </g>
          <!-- Aerospace-X -->
          <g class="hs" data-kind="entity" data-id="aerospace-x" tabindex="0" role="button" aria-label="Aerospace-X Aviation Dataspace">
            <rect class="hs-box" x="1178" y="468" width="118" height="29" rx="4.2" fill="rgba(6,22,34,0.90)" stroke="#67E8F9" stroke-opacity="0.72" stroke-width="0.95"/>
            <text x="1237" y="480.8" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.7" font-weight="700" fill="#FFFFFF">Aerospace-X <tspan font-family="{FONT_MONO}" font-size="5.9" fill="#38BDF8">{c_aero}</tspan></text>
            <text x="1237" y="491.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#BAE6FD">◆ ~€56M ('26)</text>
          </g>
          <!-- energy data-X -->
          <g class="hs" data-kind="entity" data-id="energy-data-x" tabindex="0" role="button" aria-label="energy data-X Power Grid Dataspace">
            <rect class="hs-box" x="1426" y="492" width="134" height="30" rx="4.2" fill="rgba(6,22,34,0.90)" stroke="#67E8F9" stroke-opacity="0.72" stroke-width="0.95"/>
            <text x="1493" y="505.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.7" font-weight="700" fill="#FFFFFF">energy data-X <tspan font-family="{FONT_MONO}" font-size="5.9" fill="#38BDF8">{c_energy}</tspan></text>
            <text x="1493" y="516.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#BAE6FD">◆ ~€9.5M · Sep '26</text>
          </g>

          <!-- Digital Thread central vertical micro-tag -->
          <rect x="910" y="484" width="92" height="14.5" rx="2.8" fill="rgba(4,20,34,0.88)" stroke="#22F2E6" stroke-opacity="0.72" stroke-width="0.7"/>
          <text x="956" y="493.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" font-weight="700" fill="#ECFEFF">DIGITAL THREAD {c_62890}</text>
          <text x="942" y="476" text-anchor="end" font-family="{FONT_MONO}" font-size="5.1" font-weight="700" fill="#67E8F9">▲ TYPE→INST</text>
          <text x="970" y="476" text-anchor="start" font-family="{FONT_MONO}" font-size="5.1" font-weight="700" fill="#FDE68A">OPS ▼</text>

          <!-- Front Highway Bevel Protocol & Secondary Dataspaces Pills (clean, non-duplicated!) -->
          <g class="hs" data-kind="entity" data-id="manufacturing-x" tabindex="0" role="button" aria-label="Manufacturing-X Protocol Stack">
            <rect class="hs-box" x="502" y="597" width="406" height="16.5" rx="3.2" fill="rgba(4,22,34,0.90)" stroke="#22F2E6" stroke-opacity="0.65" stroke-width="0.75"/>
            <text x="705" y="607.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.75" font-weight="600" fill="#ECFEFF">
              <tspan font-weight="800" fill="#22F2E6">Manufacturing-X {c_mx}:</tspan> EDC {c_edc} · DSP (DIS 26450) {c_dsp} · DCP {c_dcp} · Gaia-X {c_gaiax} · Tractus-X {c_trx}
            </text>
          </g>
          <g>
            <rect x="1008" y="597" width="456" height="16.5" rx="3.2" fill="rgba(4,22,34,0.90)" stroke="#38BDF8" stroke-opacity="0.58" stroke-width="0.75"/>
            <text x="1236" y="607.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.55" fill="#E2E8F0">
              <tspan font-weight="700" fill="#5EEAD4">+{ds_other} spaces:</tspan> HCDP {c_hcdp} · MDS {c_mds} · RoX {c_rox} · Semiconductor-X · Chem-X · Furniture-X {c_furn} · Transfer-X {c_tx}
            </text>
          </g>
          <!-- Tiny inline Maturity Legend pill right of L3 slab -->
          <rect x="1474" y="576" width="182" height="14.5" rx="3" fill="rgba(6,18,28,0.88)" stroke="#334155" stroke-width="0.65"/>
          <text x="1565" y="585.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.45" fill="#CBD5E1">
            <tspan fill="#22C55E" font-weight="700">● Live</tspan>   ·   <tspan fill="#CBD5E1" font-weight="700">◆ Phase 1 Ended '26</tspan>
          </text>
        </g>

        <!-- 8. LAYER 2 — CORE & GOVERNANCE (BIG Bold Badges Seated Right Inside Empty Dark Bays!) -->
        <g id="layer-2-bays">
          <!-- Far-left glowing emerald OSS SPINE pillar badge (C-03) -->
          <g class="hs" data-kind="entity" data-id="eclipse-digital-twin" tabindex="0" role="button" aria-label="Open-Source Spine Eclipse Digital Twin">
            <rect class="hs-box" x="304" y="566" width="120" height="33" rx="4.5" fill="rgba(4,29,22,0.92)" stroke="#34D399" stroke-width="1.2"/>
            <text x="364" y="578.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.45" font-weight="800" fill="#6EE7B7">OSS SPINE · C-03 {c_edt}</text>
            <text x="364" y="588.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.85" font-weight="600" fill="#ECFDF5">Eclipse Digital Twin</text>
            <text x="364" y="596.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" fill="#A7F3D0">{total_tools} OSS repos</text>
          </g>

          <!-- Bay 1 (Far-left): ZVEI seated inside the dark window bay -->
          <g class="hs" data-kind="entity" data-id="zvei" tabindex="0" role="button" aria-label="ZVEI Electro and Digital">
            <rect class="hs-box" x="514" y="655" width="98" height="54" rx="6" fill="rgba(8,18,30,0.45)" stroke="#38BDF8" stroke-opacity="0.28" stroke-width="0.9"/>
            <rect x="529" y="667" width="8" height="8" rx="1.2" fill="#38BDF8"/>
            <text x="542" y="685" font-family="{FONT_DISPLAY}" font-size="25" font-weight="700" letter-spacing="1.4" fill="#FFFFFF">ZVEI</text>
            <text x="563" y="700" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.6" font-weight="600" fill="#93C5FD">Electro &amp; Digital</text>
          </g>

          <!-- Bay 2 (Center-left): VDMA seated inside the huge dark arch bay -->
          <g class="hs" data-kind="entity" data-id="vdma" tabindex="0" role="button" aria-label="VDMA Machinery and umati">
            <rect class="hs-box" x="676" y="650" width="132" height="68" rx="7" fill="rgba(8,18,30,0.42)" stroke="#F59E0B" stroke-opacity="0.28" stroke-width="0.9"/>
            <g transform="translate(697,682)" fill="none" stroke="#F59E0B" stroke-width="2.0">
              <path d="M-6,-13 A15,15 0 0,0 -6,10"/>
              <path d="M-1,-9 A10,10 0 0,0 -1,7" stroke-opacity="0.82"/>
              <path d="M4,-5 A6,6 0 0,0 4,4" stroke-opacity="0.62"/>
            </g>
            <text x="708" y="689" font-family="{FONT_DISPLAY}" font-size="30" font-weight="700" letter-spacing="1.1" fill="#FFFFFF">VDMA</text>
            <text x="742" y="706" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.2" font-weight="600" fill="#FCD34D">Machinery &amp; umati</text>
          </g>

          <!-- Bay 3 (Center-right): bitkom seated inside the huge dark arch bay -->
          <g class="hs" data-kind="entity" data-id="bitkom" tabindex="0" role="button" aria-label="Bitkom Digital and Cloud">
            <rect class="hs-box" x="1102" y="650" width="134" height="68" rx="7" fill="rgba(8,18,30,0.42)" stroke="#22D3EE" stroke-opacity="0.28" stroke-width="0.9"/>
            <text x="1169" y="688" text-anchor="middle" font-family="{FONT_SANS}" font-size="27" font-weight="800" letter-spacing="-0.4"><tspan fill="#38BDF8">bit</tspan><tspan fill="#FFFFFF">kom</tspan></text>
            <text x="1169" y="703.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="9.0" font-weight="600" fill="#67E8F9">Digital &amp; Cloud</text>
            <text x="1169" y="714.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" fill="#94A3B8">+20 founding cos. {c_found}</text>
          </g>

          <!-- Glowing Tag right beside the central nested blue AAS v3.2 cube -->
          <g class="hs" data-kind="standard" data-id="idta-01001" tabindex="0" role="button" aria-label="AAS v3.2 Core Metamodel">
            <rect class="hs-box" x="832" y="618" width="84" height="23" rx="4" fill="rgba(5,26,44,0.92)" stroke="#38BDF8" stroke-width="1.2"/>
            <text x="874" y="629" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.8" font-weight="800" fill="#ECFEFF">AAS v3.2</text>
            <text x="874" y="637.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" fill="#7DD3FC">IDTA-01001 {c_aas}</text>
            <line x1="916" y1="629" x2="926" y2="624" stroke="#67E8F9" stroke-width="1.1"/>
          </g>

          <!-- Central Front Pedestal Navy Plaque: IDTA (faithful to v1!) -->
          <g class="hs" data-kind="entity" data-id="idta" tabindex="0" role="button" aria-label="IDTA Industrial Digital Twin Association">
            <rect class="hs-box" x="874" y="704" width="164" height="51" rx="6" fill="url(#idtaBadge)" stroke="#60A5FA" stroke-width="1.5"/>
            <g transform="translate(899,726)">
              <circle cx="0" cy="0" r="12" fill="#0B2E59" stroke="#60A5FA" stroke-width="1.1"/>
              {"".join(f'<line x1="{3.5*math.cos(math.radians(a)):.1f}" y1="{3.5*math.sin(math.radians(a)):.1f}" x2="{10*math.cos(math.radians(a)):.1f}" y2="{10*math.sin(math.radians(a)):.1f}" stroke="#7CFDF4" stroke-width="1.15"/>' for a in range(0, 360, 36))}
              <circle cx="0" cy="0" r="3.4" fill="#FFFFFF"/>
            </g>
            <text x="918" y="727.5" font-family="{FONT_DISPLAY}" font-size="24" font-weight="700" letter-spacing="1.6" fill="#FFFFFF">IDTA <tspan font-family="{FONT_MONO}" font-size="7.2" fill="#7DD3FC">{c_idta}</tspan></text>
            <text x="918" y="738" font-family="{FONT_SANS}" font-size="6.45" font-weight="600" fill="#BAE6FD">Industrial Digital Twin Assoc.</text>
            <text x="956" y="749.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#93C5FD">est. 2020 · 142 members + 17 partners</text>
          </g>

          <!-- Tiny crisp bridge label right under the painted 3D silver suspension bridge -->
          <rect x="1374" y="699" width="96" height="13" rx="2.5" fill="rgba(22,16,6,0.88)" stroke="#F59E0B" stroke-opacity="0.7" stroke-width="0.65"/>
          <text x="1422" y="708" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.4" font-weight="700" fill="#FDE68A">I4AAS BRIDGE {c_i4aas}</text>

          <!-- Right Bridge Abutment: OPC Foundation (Modeling, Security & Comm — NOT Transport Layer!) -->
          <g class="hs" data-kind="entity" data-id="opc-foundation" tabindex="0" role="button" aria-label="OPC Foundation OPC UA">
            <line x1="1610" y1="720" x2="1610" y2="732" stroke="#FBBF24" stroke-width="1.35"/>
            <rect class="hs-box" x="1528" y="732" width="164" height="66" rx="6" fill="rgba(9,19,32,0.92)" stroke="#FBBF24" stroke-opacity="0.80" stroke-width="1.15"/>
            <g transform="translate(1547,751)">
              <circle cx="0" cy="0" r="9.5" fill="#082F49" stroke="#38BDF8" stroke-width="1.1"/>
              <ellipse cx="0" cy="0" rx="9" ry="4" fill="none" stroke="#7DD3FC" stroke-width="0.8"/>
              <ellipse cx="0" cy="0" rx="4" ry="9" fill="none" stroke="#7DD3FC" stroke-width="0.8"/>
              <circle cx="0" cy="0" r="2.2" fill="#FFFFFF"/>
            </g>
            <text x="1562" y="751" font-family="{FONT_DISPLAY}" font-size="13.8" font-weight="700" fill="#FFFFFF">OPC Foundation</text>
            <text x="1562" y="761" font-family="{FONT_MONO}" font-size="5.85" fill="#7DD3FC">OPC UA · IEC 62541 {c_opc}</text>
            <text x="1610" y="774.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.95" fill="#FDE68A">I4AAS {c_i4aas} · OPC UA FX {c_opcfx}</text>
            <rect x="1538" y="780" width="144" height="13.5" rx="2.5" fill="#211706" stroke="#FBBF24" stroke-opacity="0.58" stroke-width="0.6"/>
            <text x="1610" y="789.3" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.1" font-weight="700" font-style="italic" fill="#FEF3C7">Modeling, Security &amp; Comm</text>
          </g>
        </g>

        <!-- 9. LAYER 1 — LIGHT-GRANITE CONCRETE SLAB (Crisp High-Contrast DARK INK on Stone!) -->
        <g id="layer-1-stone">
          <!-- Subtle 3-axis coordinate arrowheads anchored onto the real painted RAMI 4.0 cube (622, 818)! -->
          <g class="hs" data-kind="entity" data-id="rami-40" tabindex="0" role="button" aria-label="RAMI 4.0 Reference Architecture">
            <line x1="622" y1="776" x2="622" y2="758" stroke="#0C4A6E" stroke-width="2.0"/>
            <polygon points="622,754 618.5,761 625.5,761" fill="#0C4A6E"/>
            <rect x="606" y="741.5" width="32" height="10.5" rx="2" fill="rgba(9,19,32,0.88)" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="0.5"/>
            <text x="622" y="748.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" font-weight="700" fill="#BAE6FD">Layers</text>
            <line x1="582" y1="840" x2="564" y2="850" stroke="#0C4A6E" stroke-width="1.8"/>
            <text x="560" y="858" text-anchor="end" font-family="{FONT_MONO}" font-size="5.3" font-weight="800" fill="#0A1826">Lifecycle</text>
            <line x1="662" y1="840" x2="680" y2="850" stroke="#0C4A6E" stroke-width="1.8"/>
            <text x="683" y="858" text-anchor="start" font-family="{FONT_MONO}" font-size="5.3" font-weight="800" fill="#0A1826">Hierarchy</text>

            <rect class="hs-box" x="556" y="866" width="132" height="36" rx="4" fill="rgba(226,232,240,0.45)" stroke="#334155" stroke-opacity="0.35" stroke-width="0.7"/>
            <text x="622" y="881" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.5" font-weight="700" letter-spacing="0.5" fill="#091522">RAMI 4.0</text>
            <text x="622" y="891" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#0F2B46">DIN SPEC 91345 {c_rami}</text>
            <text x="622" y="899" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.0" fill="#334155">PAS 63088 withdrawn '24 {c_63088}</text>
          </g>

          <!-- Left-center Stone Bay: BMWE, BMFTR, BMDS (May 2025 German Federal Cabinet!) -->
          <g class="hs" data-kind="entity" data-id="bmwe" tabindex="0" role="button" aria-label="BMWE BMFTR BMDS German Federal Ministries">
            <rect class="hs-box" x="772" y="802" width="150" height="80" rx="5" fill="rgba(226,232,240,0.52)" stroke="#334155" stroke-opacity="0.42" stroke-width="0.8"/>
            <!-- Minimalist vertical German tricolor bar -->
            <rect x="780" y="812" width="4.5" height="19" fill="#0F172A"/>
            <rect x="780" y="831" width="4.5" height="19" fill="#DC2626"/>
            <rect x="780" y="850" width="4.5" height="19" fill="#EAB308"/>
            <text x="792" y="815" font-family="{FONT_MONO}" font-size="5.5" font-weight="800" fill="#1E3A5F">FEDERAL CABINET · MAY '25 {c_cab}</text>
            <text x="792" y="831" font-family="{FONT_DISPLAY}" font-size="15.5" font-weight="700" fill="#091522">BMWE <tspan font-family="{FONT_SANS}" font-size="6.9" font-weight="600" fill="#334155">(fka BMWK)</tspan></text>
            <text x="792" y="849" font-family="{FONT_DISPLAY}" font-size="15.5" font-weight="700" fill="#091522">BMFTR <tspan font-family="{FONT_SANS}" font-size="6.9" font-weight="600" fill="#334155">(fka BMBF)</tspan></text>
            <text x="792" y="867" font-family="{FONT_DISPLAY}" font-size="15.5" font-weight="700" fill="#091522">BMDS <tspan font-family="{FONT_SANS}" font-size="6.6" font-weight="700" fill="#0369A1">(new Digital Min.)</tspan></text>
            <text x="792" y="877" font-family="{FONT_MONO}" font-size="4.95" fill="#334155">Economic · Research · Digital</text>
          </g>

          <!-- Right-center Stone Bay: EU Regulatory Drivers (NEW IN v2!) -->
          <g class="hs" data-kind="entity" data-id="eu-espr" tabindex="0" role="button" aria-label="EU Regulatory Drivers ESPR DPP Battery Reg">
            <rect class="hs-box" x="992" y="802" width="150" height="80" rx="5" fill="rgba(226,232,240,0.52)" stroke="#1D4ED8" stroke-opacity="0.45" stroke-width="0.8"/>
            {draw_eu_stars(1006, 816, 4.9)}
            <text x="1017" y="818.5" font-family="{FONT_MONO}" font-size="5.9" font-weight="800" fill="#1E3A8A">EU LAWS · NEW IN v2</text>
            <text x="1001" y="834" font-family="{FONT_SANS}" font-size="8.0" font-weight="800" fill="#091522">ESPR / DPP <tspan font-family="{FONT_MONO}" font-size="5.7" font-weight="700" fill="#0369A1">{c_espr}</tspan></text>
            <text x="1001" y="844.5" font-family="{FONT_MONO}" font-size="5.35" font-weight="700" fill="#1E293B">6 JTC 24 ENs (18216, 18219–23) {c_dpp}</text>
            <text x="1001" y="857.5" font-family="{FONT_SANS}" font-size="7.7" font-weight="800" fill="#091522">Battery Reg <tspan font-family="{FONT_MONO}" font-size="5.5" font-weight="700" fill="#92400E">(Feb '27) {c_batt}</tspan></text>
            <text x="1001" y="870.5" font-family="{FONT_SANS}" font-size="7.6" font-weight="800" fill="#091522">Data Act <tspan font-family="{FONT_MONO}" font-size="5.5" fill="#0369A1">{c_dataact}</tspan> · CRA <tspan font-family="{FONT_MONO}" font-size="5.5" fill="#0369A1">{c_cra}</tspan></text>
          </g>

          <!-- Front-Center Stone Wordmark: Plattform Industrie 4.0 (faithful to v1!) -->
          <g class="hs" data-kind="entity" data-id="plattform-industrie-40" tabindex="0" role="button" aria-label="Plattform Industrie 4.0">
            <rect class="hs-box" x="794" y="896" width="324" height="30" rx="4" fill="rgba(226,232,240,0.34)" stroke="transparent" stroke-width="0.8"/>
            <text x="956" y="918" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="23.5" font-weight="700" letter-spacing="0.8" fill="#091522">Plattform Industrie 4.0 <tspan font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="#0369A1">{c_pi40}</tspan></text>
          </g>

          <!-- Far-Right Stone Bay: IEC 63278 + ISO 23247 + ECLASS 17.0 & IEC CDD -->
          <g>
            <g class="hs" data-kind="entity" data-id="iec" tabindex="0" role="button" aria-label="IEC 63278 AAS International Standard">
              <rect class="hs-box" x="1202" y="812" width="106" height="58" rx="4.5" fill="rgba(226,232,240,0.52)" stroke="#0369A1" stroke-opacity="0.45" stroke-width="0.8"/>
              <rect x="1235" y="817" width="40" height="24" rx="2.5" fill="#0284C7" stroke="#0369A1" stroke-width="0.8"/>
              <text x="1255" y="833.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" font-weight="700" fill="#FFFFFF">IEC</text>
              <text x="1255" y="852.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="800" fill="#091522">IEC 63278</text>
              <text x="1255" y="862.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.5" font-weight="700" fill="#0369A1">-1/-4:2026 {c_63278_1}{c_63278_4}</text>
            </g>
            <g class="hs" data-kind="entity" data-id="iso" tabindex="0" role="button" aria-label="ISO 23247 Digital Twin Manufacturing">
              <rect class="hs-box" x="1315" y="812" width="112" height="58" rx="4.5" fill="rgba(226,232,240,0.52)" stroke="#1D4ED8" stroke-opacity="0.45" stroke-width="0.8"/>
              <rect x="1351" y="817" width="40" height="24" rx="2.5" fill="#1D4ED8" stroke="#1E3A8A" stroke-width="0.8"/>
              <text x="1371" y="833.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14" font-weight="700" fill="#FFFFFF">ISO</text>
              <text x="1371" y="852.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.4" font-weight="800" fill="#091522">ISO 23247</text>
              <text x="1371" y="862.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.1" font-weight="700" fill="#1E3A8A">-1..6:2026 {c_23247_1}{c_23247_5}{c_23247_6}</text>
            </g>
            <g class="hs" data-kind="entity" data-id="eclass" tabindex="0" role="button" aria-label="ECLASS 17.0 and IEC CDD Semantics">
              <rect class="hs-box" x="1202" y="875" width="225" height="27" rx="4" fill="rgba(15,118,110,0.18)" stroke="#0F766E" stroke-opacity="0.6" stroke-width="0.85"/>
              <text x="1314.5" y="886.8" text-anchor="middle" font-family="{FONT_SANS}" font-size="8.0" font-weight="800" fill="#091522">ECLASS 17.0 <tspan font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#0F766E">{c_eclass}</tspan>  ·  IEC CDD <tspan font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#0369A1">{c_cdd}</tspan></text>
              <text x="1314.5" y="896.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" font-weight="700" fill="#134E4A">Semantic Dictionaries · Nov 2026 · IRDI · C-02</text>
            </g>
          </g>

          <!-- Front Beveled Concrete Slab Inscription (Faithful to v1!) -->
          <rect x="614" y="947" width="684" height="26" rx="3" fill="url(#stonePlaque)" stroke="#475569" stroke-opacity="0.55" stroke-width="0.8"/>
          <text x="956" y="964.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.2" font-weight="700"
                letter-spacing="0.45" fill="#0D1926">Built on political consensus, open semantics, sovereign data spaces &amp; international standards</text>
        </g>

        <!-- 10. ULTRA-SLIM GHOST-OUTLINE CORNER PANELS A, B, C (~194px wide, faithful to v1!) -->
        <g id="ghost-panels">
          <!-- PANEL A (Left): Open-Source Toolkit -->
          <rect x="16" y="256" width="192" height="534" rx="8" fill="rgba(10,18,28,0.52)" stroke="rgba(52,211,153,0.48)" stroke-width="1.1"/>
          <circle cx="16" cy="256" r="11" fill="#0E1720" stroke="#34D399" stroke-width="1.3"/>
          <text x="16" y="260.2" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.5" font-weight="700" fill="#6EE7B7">A</text>
          <text x="112" y="279" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.8" font-weight="700" letter-spacing="0.5" fill="#F8FAFC">Open-Source Toolkit</text>
          <text x="112" y="291" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.9" fill="#6EE7B7">{total_tools} OSS repos · C-03 {c_edt}</text>
          <line x1="28" y1="299" x2="194" y2="299" stroke="rgba(148,163,184,0.28)" stroke-width="0.8"/>
          {"".join(pa_svg)}
          <!-- Clean CI/CD loop-back dashed arrow (Stage 4 -> Stage 3) with clear offset pill (zero text overlap!) -->
          <path class="march" data-period="8" data-cycles="2" data-dir="1"
                d="M 182,566 L 195,566 L 195,489 L 185,489" fill="none" stroke="#34D399" stroke-width="1.5" stroke-dasharray="4.5 3.5"/>
          <polygon points="181,489 187,485.8 187,492.2" fill="#34D399"/>
          <rect x="188.5" y="514" width="13" height="27" rx="2" fill="#07221B" stroke="#34D399" stroke-opacity="0.65" stroke-width="0.5"/>
          <text x="197" y="527.5" text-anchor="middle" transform="rotate(-90 197 527.5)" font-family="{FONT_MONO}" font-size="4.7" font-weight="700" fill="#A7F3D0">CI/CD</text>
          <text x="112" y="781" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.4" fill="#6EE7B7">Validate moved BEFORE Host</text>

          <!-- PANEL B (Right Top): AAS v3.2 Metamodel -->
          <rect x="1706" y="228" width="198" height="444" rx="8" fill="rgba(10,18,28,0.52)" stroke="rgba(34,242,230,0.48)" stroke-width="1.1"/>
          <circle cx="1706" cy="228" r="11" fill="#0E1720" stroke="#22F2E6" stroke-width="1.3"/>
          <text x="1706" y="232.2" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.5" font-weight="700" fill="#67E8F9">B</text>
          <g class="hs" data-kind="standard" data-id="idta-01001" tabindex="0" role="button" aria-label="Panel B AAS v3.2 Metamodel">
            <rect class="hs-box" x="1717" y="238" width="174" height="32" rx="3" fill="transparent" stroke="transparent"/>
            <text x="1804" y="252" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.8" font-weight="700" letter-spacing="0.4" fill="#F8FAFC">AAS v3.2 Metamodel</text>
            <text x="1804" y="263" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#67E8F9">IDTA-01001 · Normative {c_aas}</text>
          </g>
          <line x1="1718" y1="271" x2="1892" y2="271" stroke="rgba(148,163,184,0.28)" stroke-width="0.8"/>
          <text x="1804" y="282.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.15" fill="#94A3B8">Replaces legacy Header / Body</text>

          <!-- Normative Tree -->
          <rect x="1717" y="290" width="174" height="154" rx="5" fill="rgba(7,16,27,0.72)" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="0.85"/>
          <text x="1725" y="303" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" fill="#ECFEFF">Environment <tspan font-size="5.1" fill="#7DD3FC">«root»</tspan></text>
          <line x1="1729" y1="308" x2="1729" y2="430" stroke="#38BDF8" stroke-opacity="0.6" stroke-width="1.0"/>

          <line x1="1729" y1="328" x2="1736" y2="328" stroke="#22F2E6" stroke-width="1.0"/>
          <rect x="1736" y="311" width="147" height="44" rx="3.5" fill="rgba(10,29,48,0.85)" stroke="#22F2E6" stroke-opacity="0.58" stroke-width="0.75"/>
          <text x="1742" y="322.5" font-family="{FONT_MONO}" font-size="6.2" font-weight="700" fill="#67E8F9">AssetAdministrationShell</text>
          <text x="1743" y="332.5" font-family="{FONT_MONO}" font-size="5.15" fill="#E2E8F0">├ id · globalAssetId</text>
          <text x="1743" y="341.5" font-family="{FONT_MONO}" font-size="5.0" fill="#CBD5E1">├ assetKind: Type|<tspan fill="#34D399" font-weight="700">Batch</tspan>|Inst</text>
          <text x="1743" y="350" font-family="{FONT_MONO}" font-size="4.85" fill="#94A3B8">└ submodels[] references</text>

          <line x1="1729" y1="381" x2="1736" y2="381" stroke="#34D399" stroke-width="1.0"/>
          <rect x="1736" y="361" width="147" height="44" rx="3.5" fill="rgba(7,31,28,0.85)" stroke="#34D399" stroke-opacity="0.58" stroke-width="0.75"/>
          <text x="1742" y="372.5" font-family="{FONT_MONO}" font-size="6.3" font-weight="700" fill="#6EE7B7">Submodel</text>
          <text x="1743" y="382.5" font-family="{FONT_MONO}" font-size="5.1" fill="#E2E8F0">├ semanticId → ECLASS/CDD</text>
          <text x="1743" y="391.5" font-family="{FONT_MONO}" font-size="5.0" fill="#A7F3D0">└ SubmodelElement tree</text>
          <text x="1743" y="400" font-family="{FONT_MONO}" font-size="4.65" fill="#94A3B8">  Property · File · SMC · MLP</text>

          <line x1="1729" y1="425" x2="1736" y2="425" stroke="#A78BFA" stroke-width="1.0"/>
          <rect x="1736" y="411" width="147" height="26" rx="3.5" fill="rgba(19,17,41,0.85)" stroke="#A78BFA" stroke-opacity="0.58" stroke-width="0.75"/>
          <text x="1742" y="422.5" font-family="{FONT_MONO}" font-size="6.1" font-weight="700" fill="#DDD6FE">ConceptDescription</text>
          <text x="1742" y="431.8" font-family="{FONT_MONO}" font-size="4.8" fill="#C4B5FD">IEC 61360 data specs &amp; units</text>

          <text x="1717" y="460" font-family="{FONT_DISPLAY}" font-size="9.5" font-weight="700" letter-spacing="0.4" fill="#F8FAFC">TOP SUBMODELS</text>
          <text x="1891" y="460" text-anchor="end" font-family="{FONT_MONO}" font-size="5.35" fill="#67E8F9">{total_smts} IDs {c_smt}</text>
          {"".join(pb_svg)}
          <text x="1804" y="655.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" fill="#99F6E4">+52 more IDTA 02xxx in repo</text>
          <text x="1804" y="664.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.75" fill="#64748B">56 published dirs · 116 PDFs</text>

          <!-- Dashed vertical connector B -> C -->
          <path class="march" data-period="8" data-cycles="2" data-dir="1" d="M 1804,672 L 1804,693" fill="none" stroke="#38BDF8" stroke-width="1.6" stroke-dasharray="4.5 3.5"/>
          <polygon points="1804,695 1800.5,689.5 1807.5,689.5" fill="#38BDF8"/>

          <!-- PANEL C (Right Bottom): Lifecycle Sync (IEC 62890) -->
          <rect x="1706" y="696" width="198" height="284" rx="8" fill="rgba(10,18,28,0.52)" stroke="rgba(56,189,248,0.48)" stroke-width="1.1"/>
          <circle cx="1706" cy="696" r="11" fill="#0E1720" stroke="#38BDF8" stroke-width="1.3"/>
          <text x="1706" y="700.2" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.5" font-weight="700" fill="#7DD3FC">C</text>
          <g class="hs" data-kind="standard" data-id="iec-62890" tabindex="0" role="button" aria-label="Panel C IEC 62890 Lifecycle Sync">
            <rect class="hs-box" x="1717" y="706" width="174" height="31" rx="3" fill="transparent" stroke="transparent"/>
            <text x="1804" y="719.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.6" font-weight="700" letter-spacing="0.4" fill="#F8FAFC">Lifecycle Sync</text>
            <text x="1804" y="730.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" fill="#7DD3FC">IEC 62890 Closed-Loop {c_62890}</text>
          </g>
          <line x1="1718" y1="738" x2="1892" y2="738" stroke="rgba(148,163,184,0.28)" stroke-width="0.8"/>

          <!-- Smooth rotating circular loop Type -> Batch -> Instance -> Circular DPP -->
          <circle cx="{pcx:.0f}" cy="{pcy:.0f}" r="{pcr:.0f}" fill="none" stroke="#1E3A5F" stroke-width="8" stroke-opacity="0.38"/>
          <path class="march" data-period="12" data-cycles="2" data-dir="1" d="{arc_path(pcx, pcy, pcr, 14, 76)}" fill="none" stroke="#22F2E6" stroke-width="4.4" stroke-dasharray="7.5 4.5" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path class="march" data-period="12" data-cycles="2" data-dir="1" d="{arc_path(pcx, pcy, pcr, 104, 166)}" fill="none" stroke="#38BDF8" stroke-width="4.4" stroke-dasharray="7.5 4.5" stroke-linecap="round" marker-end="url(#aCyan)"/>
          <path class="march" data-period="12" data-cycles="2" data-dir="1" d="{arc_path(pcx, pcy, pcr, 194, 256)}" fill="none" stroke="#F59E0B" stroke-width="4.4" stroke-dasharray="7.5 4.5" stroke-linecap="round" marker-end="url(#aAmber)"/>
          <path class="march" data-period="12" data-cycles="2" data-dir="1" d="{arc_path(pcx, pcy, pcr, 284, 346)}" fill="none" stroke="#34D399" stroke-width="4.4" stroke-dasharray="7.5 4.5" stroke-linecap="round" marker-end="url(#aEmerald)"/>
          <path id="pc-orbit" d="M {pcx:.1f},{pcy - pcr:.1f} A {pcr:.1f},{pcr:.1f} 0 1,1 {pcx - 0.01:.2f},{pcy - pcr:.1f} Z" fill="none" stroke="none"/>
          <circle class="packet" data-path="pc-orbit" data-cycles="1" data-offset="0.0" data-nofade="1" r="6.8" fill="url(#orbCyan)"/>
          <circle class="packet" data-path="pc-orbit" data-cycles="1" data-offset="0.5" data-nofade="1" r="5.8" fill="url(#orbEmerald)"/>

          <!-- Inner return telemetry arc -->
          <path class="march" data-period="8" data-cycles="3" data-dir="1" d="M {pcx - 6:.1f},{pcy + 27:.1f} C {pcx - 28:.1f},{pcy + 13:.1f} {pcx - 28:.1f},{pcy - 13:.1f} {pcx - 6:.1f},{pcy - 27:.1f}" fill="none" stroke="#FBBF24" stroke-width="1.7" stroke-dasharray="4.5 3.5" marker-end="url(#aAmber)"/>
          <text x="{pcx + 8:.0f}" y="{pcy - 2:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.6" font-weight="700" fill="#FDE68A">LIVE</text>
          <text x="{pcx + 8:.0f}" y="{pcy + 4.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.2" fill="#FCD34D">OPS</text>

          <!-- 4 Node Pill Labels -->
          <rect x="{pcx - 42:.0f}" y="{pcy - 76:.0f}" width="84" height="23" rx="3.5" fill="#072235" stroke="#22F2E6" stroke-width="1.0"/>
          <text x="{pcx:.0f}" y="{pcy - 65.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="8.8" font-weight="700" fill="#ECFEFF">TYPE</text>
          <text x="{pcx:.0f}" y="{pcy - 56.8:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.6" fill="#67E8F9">Design Blueprint</text>

          <rect x="{pcx + 36:.0f}" y="{pcy - 13:.0f}" width="57" height="26" rx="3.5" fill="#0B223C" stroke="#38BDF8" stroke-width="0.95"/>
          <text x="{pcx + 64.5:.0f}" y="{pcy - 2:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="8.0" font-weight="700" fill="#F0F9FF">BATCH</text>
          <text x="{pcx + 64.5:.0f}" y="{pcy + 7.2:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.4" font-weight="700" fill="#34D399">NEW v3.2</text>

          <rect x="{pcx - 46:.0f}" y="{pcy + 53:.0f}" width="92" height="23" rx="3.5" fill="#261706" stroke="#F59E0B" stroke-width="1.0"/>
          <text x="{pcx:.0f}" y="{pcy + 63.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="8.8" font-weight="700" fill="#FFFBEB">INSTANCE</text>
          <text x="{pcx:.0f}" y="{pcy + 72.2:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.6" fill="#FDE68A">As-Built &amp; Ops</text>

          <rect x="{pcx - 93:.0f}" y="{pcy - 13:.0f}" width="57" height="26" rx="3.5" fill="#06241C" stroke="#34D399" stroke-width="0.95"/>
          <text x="{pcx - 64.5:.0f}" y="{pcy - 2:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="7.3" font-weight="700" fill="#ECFDF5">CIRCULAR</text>
          <text x="{pcx - 64.5:.0f}" y="{pcy + 7.2:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.4" fill="#6EE7B7">EU DPP</text>

          <text x="1804" y="936" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.7" fill="#CBD5E1">Live field telemetry flows</text>
          <text x="1804" y="946" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.7" fill="#CBD5E1">back to engineering &amp; Type</text>
          <text x="1804" y="964" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.1" fill="#64748B">REST API v3.2.1 · Federated .aasx</text>
        </g>

        <!-- 11. COMPACT BOTTOM CITATION FOOTER STRIP (100% 1:1 synced!) -->
        <g id="citation-footer">
          <rect x="16" y="1008" width="1888" height="62" rx="5.5" fill="rgba(8,14,22,0.92)" stroke="#1E3A5F" stroke-width="0.9"/>
          <text x="29" y="1019.2" font-family="{FONT_MONO}" font-size="6.05" font-weight="700" letter-spacing="0.6" fill="#67E8F9">
            VERIFIED INLINE CITATIONS ({len(used_sorted)} SHOWN OF {total_cit})
            <tspan font-weight="400" fill="#94A3B8"> — Exact [N] indices synced 1:1 with citations/REFERENCES.md</tspan>
          </text>
          <text x="1891" y="1019.2" text-anchor="end" font-family="{FONT_MONO}" font-size="5.85" fill="#94A3B8">
            <tspan font-weight="700" fill="#E2E8F0">{total_ent}</tspan> Entities · <tspan font-weight="700" fill="#E2E8F0">{total_std}</tspan> Standards · <tspan font-weight="700" fill="#E2E8F0">{total_smts}</tspan> Templates · <tspan font-weight="700" fill="#E2E8F0">{total_tools}</tspan> OSS Repos · <tspan font-weight="700" fill="#E2E8F0">{total_cit}</tspan> Citations · *Dual OT+IT · Verified 2026-12-05 · © 2026 Hadi Jannatabadi · github.com/hadijannat/german-digital-twin-ecosystem · <tspan font-weight="700" fill="#5EEAD4">CC BY 4.0</tspan>
          </text>
          <line x1="29" y1="1022.5" x2="1891" y2="1022.5" stroke="#1E293B" stroke-width="0.65"/>
          {"".join(cit_cells)}
        </g>

        <!-- 12. INTERACTIVE DELTA v1->v2 CALLOUT PINS LAYER (hidden in ?capture=1!) -->
        <g id="delta-layer">
          {"".join(delta_svg)}
        </g>

        <!-- 13. INTERACTIVE TOUR SPOTLIGHT LAYER (hidden in ?capture=1!) -->
        <g id="tour-layer">
          <rect x="0" y="0" width="1920" height="1080" fill="#04080E" mask="url(#tourMask)"/>
          <rect id="tour-ring" x="280" y="750" width="1360" height="250" rx="22" fill="none" stroke="#FF4D6D" stroke-width="3.0" stroke-dasharray="12 6"/>
        </g>
      </svg>

      <!-- Draggable Split-Curtain Compare v1 Layer (live interactive mode only!) -->
      <div id="compare-overlay" class="ui-chrome">
        <div id="compare-v1-clip">
          <img id="compare-v1-img" src="../assets/original-v1/german-digital-twin-ecosystem-v1-2025.jpg"
               alt="Archived v1 Dec 2025 German Digital Twin Ecosystem infographic"
               onerror="this.style.display='none';document.getElementById('compare-v1-fallback').style.display='flex';" />
          <div id="compare-v1-fallback">Original v1 graphic not found at ../assets/original-v1/</div>
          <div class="cmp-tag cmp-tag-v1">ORIGINAL v1 · DEC 2025 (AI JPEG · 38 entries · 0 citations)</div>
        </div>
        <div class="cmp-tag cmp-tag-v2">LIVE v2.0 · DEC 2026 ({total_ent} entries · {total_cit} citations)</div>
        <div id="compare-handle" tabindex="0" role="slider" aria-label="Compare v1 vs v2 split slider" aria-valuemin="5" aria-valuemax="95" aria-valuenow="50">
          <div id="compare-knob">⇄</div>
        </div>
      </div>
    </div>
  </div>

  <!-- Guided Red Thread 1->4 Tour Banner -->
  <div id="tour-banner" class="ui-chrome" role="dialog" aria-label="Red Thread guided tour">
    <div id="tour-step-badge">1</div>
    <div id="tour-text">
      <h3 id="tour-title">Step 1 · Policy, EU Regulation &amp; Standards Bedrock</h3>
      <p id="tour-desc">Industrie 4.0 policy (BMWE, BMFTR, BMDS — May 2025 cabinet), EU laws (ESPR/DPP + 6 JTC 24 ENs, Battery Reg, Data Act, CRA), IEC 63278 &amp; ISO 23247, plus ECLASS 17.0 &amp; IEC CDD.</p>
    </div>
    <div class="tour-nav">
      <button id="tour-prev" class="tb-btn">← Prev</button>
      <button id="tour-next" class="tb-btn">Next →</button>
      <button id="tour-close" class="tb-btn">✕</button>
    </div>
  </div>

  <!-- Floating Glass Citation & Provenance Popover -->
  <div id="popover" class="ui-chrome" role="dialog" aria-modal="false" aria-label="Citation and provenance inspector">
    <div class="pop-head">
      <div id="pop-title" class="pop-title">Entity</div>
      <button id="pop-close" class="pop-close" aria-label="Close popover">✕</button>
    </div>
    <div id="pop-badges" class="pop-badges"></div>
    <div id="pop-tag" class="pop-tag"></div>
    <div id="pop-body" class="pop-body"></div>
    <div id="pop-v1note" class="pop-v1note" style="display:none;"></div>
    <a id="pop-url" class="pop-url" href="#" target="_blank" rel="noopener noreferrer"></a>
    <div id="pop-cits-wrap">
      <div class="pop-cits-title">Verified Citations (1:1 REFERENCES.md)</div>
      <div id="pop-cits"></div>
    </div>
    <div class="pop-actions">
      <button id="btn-copy-bib" class="pop-btn">Copy BibTeX</button>
      <button id="btn-copy-apa" class="pop-btn">Copy APA</button>
    </div>
  </div>

  <div id="hover-tip" class="ui-chrome"></div>
  <div id="toast" class="ui-chrome" role="status" aria-live="polite"></div>

  <!-- Offline-ready canonical dataset bundle -->
  <script src="./data-bundle.js"></script>
  <script>
  (() => {{
    const TAU = Math.PI * 2;
    const LOOP_MS = {int(LOOP_SEC * 1000)};
    const params = new URLSearchParams(window.location.search);
    const isCapture = params.get('capture') === '1';
    if (isCapture) document.body.classList.add('capture-mode');

    // Responsive 16:9 viewport scaling (live mode only)
    const canvasWrap = document.getElementById('canvas-wrap');
    function fitViewport() {{
      if (isCapture) {{
        canvasWrap.style.transform = 'none';
        return;
      }}
      const s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
      canvasWrap.style.transform = `scale(${{s.toFixed(5)}})`;
    }}
    window.addEventListener('resize', fitViewport);
    fitViewport();

    // ---- Animation Engine (exact 0-seam periodic phase p in [0, 1)) ----
    const marchEls = Array.from(document.querySelectorAll('.march')).map(el => ({{
      el,
      period: parseFloat(el.dataset.period || '12'),
      cycles: parseFloat(el.dataset.cycles || '2'),
      dir: parseFloat(el.dataset.dir || '1'),
    }}));
    const packetEls = Array.from(document.querySelectorAll('.packet')).map(el => {{
      const pEl = document.getElementById(el.dataset.path);
      return {{
        el, pEl,
        len: pEl ? pEl.getTotalLength() : 0,
        cycles: parseFloat(el.dataset.cycles || '1'),
        offset: parseFloat(el.dataset.offset || '0'),
        nofade: el.dataset.nofade === '1',
      }};
    }});
    const ripples = Array.from(document.querySelectorAll('.live-ripple')).map(el => ({{
      el, offset: parseFloat(el.dataset.offset || '0'),
    }}));
    const sparks = Array.from(document.querySelectorAll('.c-spark')).map(el => ({{
      el, phase: parseFloat(el.dataset.phase || '0'),
    }}));
    const qrScans = Array.from(document.querySelectorAll('.qr-scan')).map(el => ({{
      el,
      y0: parseFloat(el.dataset.y0 || '0'),
      h: parseFloat(el.dataset.h || '20'),
      offset: parseFloat(el.dataset.offset || '0'),
    }}));
    const tkStages = Array.from(document.querySelectorAll('.tk-stage')).map(g => ({{
      idx: parseInt(g.dataset.stage, 10),
      glow: g.querySelector('.tk-glow'),
      card: g.querySelector('.tk-card'),
      isVal: parseInt(g.dataset.stage, 10) === 2,
    }}));
    const cubeHalo = document.getElementById('cube-halo');
    const cubePadRing = document.getElementById('cube-pad-ring');
    const hdrDotHalo = document.getElementById('hdr-dot-halo');

    let curPhase = 0;
    let playing = !isCapture && !params.has('t');
    let rafId = null;
    let lastTs = null;

    function applyPhase(rawP) {{
      const p = ((rawP % 1) + 1) % 1;
      curPhase = p;

      for (const m of marchEls) {{
        m.el.style.strokeDashoffset = (-m.dir * m.cycles * m.period * p).toFixed(3);
      }}
      for (const pk of packetEls) {{
        if (!pk.pEl || pk.len <= 0) continue;
        const u = (p * pk.cycles + pk.offset) % 1;
        const pt = pk.pEl.getPointAtLength(u * pk.len);
        pk.el.setAttribute('cx', pt.x.toFixed(2));
        pk.el.setAttribute('cy', pt.y.toFixed(2));
        let op = 0.98;
        if (!pk.nofade) {{
          if (u < 0.08) op = u / 0.08;
          else if (u > 0.92) op = (1 - u) / 0.08;
        }}
        pk.el.setAttribute('opacity', op.toFixed(3));
      }}
      for (const rp of ripples) {{
        const u = (p * 2 + rp.offset) % 1;
        const sc = 1.0 + u * 0.85;
        rp.el.setAttribute('rx', (42 * sc).toFixed(2));
        rp.el.setAttribute('ry', (15 * sc).toFixed(2));
        rp.el.setAttribute('stroke-opacity', (Math.pow(1 - u, 1.55) * 0.9).toFixed(3));
      }}
      const pulse2 = 0.5 + 0.5 * Math.sin(TAU * 2 * p);
      if (cubeHalo) {{
        cubeHalo.setAttribute('r', (52 + pulse2 * 13).toFixed(2));
        cubeHalo.setAttribute('opacity', (0.36 + pulse2 * 0.34).toFixed(3));
      }}
      if (cubePadRing) {{
        cubePadRing.setAttribute('rx', (56 + pulse2 * 5).toFixed(2));
        cubePadRing.setAttribute('ry', (19 + pulse2 * 2).toFixed(2));
        cubePadRing.setAttribute('stroke-opacity', (0.32 + pulse2 * 0.48).toFixed(3));
      }}
      if (hdrDotHalo) {{
        hdrDotHalo.setAttribute('r', (5.0 + pulse2 * 3.5).toFixed(2));
        hdrDotHalo.setAttribute('fill-opacity', (0.16 + pulse2 * 0.38).toFixed(3));
      }}
      for (const sp of sparks) {{
        const a = TAU * (p + sp.phase);
        sp.el.setAttribute('cx', (956 + Math.cos(a) * 50).toFixed(2));
        sp.el.setAttribute('cy', (616 + Math.sin(a) * 18 - Math.sin(a * 2) * 4).toFixed(2));
        sp.el.setAttribute('opacity', (0.42 + 0.58 * (0.5 + 0.5 * Math.sin(a))).toFixed(3));
      }}
      for (const q of qrScans) {{
        const u = (p * 2 + q.offset) % 1;
        const tri = u < 0.5 ? u * 2 : (1 - u) * 2;
        q.el.setAttribute('y', (q.y0 + tri * (q.h - 2.4)).toFixed(2));
        q.el.setAttribute('fill-opacity', (0.28 + 0.52 * Math.sin(Math.PI * tri)).toFixed(3));
      }}
      for (const st of tkStages) {{
        const rawD = Math.abs(p - st.idx / 6);
        const d = Math.min(rawD, 1 - rawD);
        const w = Math.exp(-(d * d) / (2 * 0.085 * 0.085));
        if (st.glow) st.glow.setAttribute('stroke-opacity', (w * 0.72).toFixed(3));
        if (st.card) {{
          const b = st.isVal ? 0.78 : 0.42;
          st.card.setAttribute('stroke-opacity', (b + w * (1 - b)).toFixed(3));
          st.card.setAttribute('stroke-width', (1.0 + w * 0.9).toFixed(2));
        }}
      }}
    }}

    function loop(ts) {{
      if (!playing) return;
      if (lastTs !== null) curPhase = (curPhase + (ts - lastTs) / LOOP_MS) % 1;
      lastTs = ts;
      applyPhase(curPhase);
      rafId = requestAnimationFrame(loop);
    }}

    window.setPhase = function(p) {{
      playing = false;
      if (rafId !== null) {{ cancelAnimationFrame(rafId); rafId = null; }}
      applyPhase(p);
    }};

    applyPhase(params.has('t') ? (parseFloat(params.get('t')) || 0) : 0);
    if (playing) rafId = requestAnimationFrame(loop);
    if (isCapture) return; // Keep capture mode completely pure and minimal

    // ---- Live Interactive Controls ----
    const DATA = window.ECOSYSTEM_DATA || {{}};
    const entitiesById = Object.fromEntries((DATA.entities || []).map(e => [e.id, e]));
    const standardsById = Object.fromEntries((DATA.standards || []).map(s => [s.id, s]));
    const submodelsById = Object.fromEntries((DATA.submodels || []).map(s => [s.id, s]));
    const toolsById = Object.fromEntries((DATA.tools || []).map(t => [t.id, t]));
    const citByKey = DATA.citation_by_key || Object.fromEntries((DATA.citations || []).map(c => [c.key, c]));

    const toastEl = document.getElementById('toast');
    let toastTimer = null;
    function showToast(msg) {{
      toastEl.textContent = msg;
      toastEl.classList.add('show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
    }}

    function copyText(txt, label) {{
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(txt).then(() => showToast(label)).catch(() => fallbackCopy(txt, label));
      }} else {{
        fallbackCopy(txt, label);
      }}
    }}
    function fallbackCopy(txt, label) {{
      const ta = document.createElement('textarea');
      ta.value = txt;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {{ document.execCommand('copy'); showToast(label); }} catch (e) {{ showToast('Copy unavailable'); }}
      document.body.removeChild(ta);
    }}

    // Format single or multi citation BibTeX / APA
    function formatBibTeX(cits) {{
      return cits.map(c => {{
        const auth = Array.isArray(c.authors_or_org) ? c.authors_or_org.join(' and ') : (c.authors_or_org || 'Unknown');
        const safeA = c.is_organizational_author ? `{{${{auth}}}}` : auth;
        return `@misc{{${{c.key}},\\n  author = {{${{safeA}}}},\\n  title  = {{{{${{c.title}}}}}},\\n  year   = {{${{c.year || 2026}}}},\\n  url    = {{${{c.url}}}},\\n  note   = {{Accessed ${{c.date_accessed || '2026-12-05'}} [Ref ${{c.index}}]}}\\n}}`;
      }}).join('\\n\\n');
    }}
    function formatAPA(cits) {{
      return cits.map(c => {{
        const auth = Array.isArray(c.authors_or_org) ? c.authors_or_org.join(', ') : (c.authors_or_org || 'Unknown');
        return `[${{c.index}}] ${{auth}} (${{c.year || 2026}}). ${{c.title}}. Retrieved ${{c.date_accessed || '2026-12-05'}}, from ${{c.url}}`;
      }}).join('\\n');
    }}

    // Popover Inspector
    const pop = document.getElementById('popover');
    const popTitle = document.getElementById('pop-title');
    const popBadges = document.getElementById('pop-badges');
    const popTag = document.getElementById('pop-tag');
    const popBody = document.getElementById('pop-body');
    const popV1 = document.getElementById('pop-v1note');
    const popUrl = document.getElementById('pop-url');
    const popCits = document.getElementById('pop-cits');
    let activeHsEl = null;
    let currentCits = [];

    function lookupRecord(kind, id) {{
      if (kind === 'entity' && entitiesById[id]) {{
        const e = entitiesById[id];
        return {{
          title: e.name,
          badges: [
            e.layer,
            e.maturity ? e.maturity.replace('-', ' ') : null,
            e.v1_status ? `v1: ${{e.v1_status}}` : null,
          ].filter(Boolean),
          isLive: e.maturity === 'production',
          v1Status: e.v1_status,
          tagline: e.tagline || '',
          body: e.role_summary || '',
          v1Note: e.v1_note || '',
          url: e.url || '',
          citationKeys: e.citation_keys || [],
        }};
      }}
      if (kind === 'standard' && standardsById[id]) {{
        const s = standardsById[id];
        return {{
          title: `${{s.code}} — ${{s.short_name || s.title}}`,
          badges: [s.issuing_body, s.status, s.v1_status ? `v1: ${{s.v1_status}}` : null].filter(Boolean),
          isLive: s.status === 'published' || s.status === 'in-force',
          v1Status: s.v1_status,
          tagline: s.title || '',
          body: s.summary || '',
          v1Note: s.v1_note || '',
          url: s.url || '',
          citationKeys: s.citation_keys || [],
        }};
      }}
      if (kind === 'submodel' && submodelsById[id]) {{
        const s = submodelsById[id];
        return {{
          title: `${{s.idta_number}} · ${{s.name}}`,
          badges: [`v${{s.version}}`, s.status, s.domain_group].filter(Boolean),
          isLive: s.status === 'published',
          v1Status: s.v1_status,
          tagline: s.dpp_note || s.semantic_role || '',
          body: s.notes || '',
          v1Note: s.idta_number === 'IDTA 02027' ? 'Official ID is IDTA 02027 (NOT IDTA 02024).' : '',
          url: s.url || s.repo_url || '',
          citationKeys: s.citation_keys || [],
        }};
      }}
      if (kind === 'tool' && toolsById[id]) {{
        const t = toolsById[id];
        return {{
          title: t.name,
          badges: [`stage: ${{t.stage}}`, t.license, t.maturity].filter(Boolean),
          isLive: t.maturity === 'production',
          v1Status: t.v1_status,
          tagline: t.summary || '',
          body: [t.aas_spec_support ? `Spec support: ${{t.aas_spec_support}}.` : '', t.notes || ''].filter(Boolean).join(' '),
          v1Note: t.v1_note || '',
          url: t.repo_url || t.url || '',
          citationKeys: t.citation_keys || [],
        }};
      }}
      return null;
    }}

    function openPopover(el, clientX, clientY) {{
      const rec = lookupRecord(el.dataset.kind, el.dataset.id);
      if (!rec) return;
      if (activeHsEl) activeHsEl.classList.remove('active-hs');
      activeHsEl = el;
      el.classList.add('active-hs');

      popTitle.textContent = rec.title;
      popBadges.innerHTML = '';
      rec.badges.forEach((b, idx) => {{
        const sp = document.createElement('span');
        sp.className = 'p-badge' + (idx === 1 && rec.isLive ? ' live' : '') + (String(b).includes('renamed') || String(b).includes('updated') ? ' delta' : '') + (String(b).includes('added') ? ' added' : '');
        sp.textContent = b;
        popBadges.appendChild(sp);
      }});
      popTag.textContent = rec.tagline;
      popBody.textContent = rec.body;
      if (rec.v1Note) {{
        popV1.textContent = `v1 → v2 note: ${{rec.v1Note}}`;
        popV1.style.display = 'block';
      }} else {{
        popV1.style.display = 'none';
      }}
      if (rec.url) {{
        popUrl.href = rec.url;
        popUrl.textContent = `${{rec.url}} ↗`;
        popUrl.style.display = 'inline-block';
      }} else {{
        popUrl.style.display = 'none';
      }}

      currentCits = rec.citationKeys.map(k => citByKey[k]).filter(Boolean);
      popCits.innerHTML = '';
      currentCits.slice(0, 6).forEach(ci => {{
        const div = document.createElement('div');
        div.className = 'pop-cit-item';
        const auth = Array.isArray(ci.authors_or_org) ? ci.authors_or_org[0] : (ci.authors_or_org || '');
        div.innerHTML = `<span class="pop-cit-num">[${{ci.index}}]</span><a href="${{ci.url}}" target="_blank" rel="noopener noreferrer">${{ci.title}}</a> <span style="color:#64748B;">(${{auth}}, ${{ci.year}})</span>`;
        popCits.appendChild(div);
      }});

      pop.classList.add('open');
      // Position cleanly inside viewport near clicked spot
      const pw = Math.min(390, window.innerWidth - 24);
      const ph = Math.min(pop.offsetHeight || 340, window.innerHeight - 80);
      let left = clientX + 18;
      if (left + pw > window.innerWidth - 12) left = clientX - pw - 18;
      left = Math.max(12, Math.min(left, window.innerWidth - pw - 12));
      let top = clientY - 24;
      if (top + ph > window.innerHeight - 16) top = window.innerHeight - ph - 16;
      top = Math.max(52, top);
      pop.style.left = `${{left}}px`;
      pop.style.top = `${{top}}px`;
    }}

    function closePopover() {{
      pop.classList.remove('open');
      if (activeHsEl) {{ activeHsEl.classList.remove('active-hs'); activeHsEl = null; }}
    }}

    document.getElementById('pop-close').addEventListener('click', closePopover);
    document.getElementById('btn-copy-bib').addEventListener('click', () => {{
      if (!currentCits.length) return;
      copyText(formatBibTeX(currentCits), `Copied BibTeX for [${{currentCits.map(c => c.index).join(', ')}}]`);
    }});
    document.getElementById('btn-copy-apa').addEventListener('click', () => {{
      if (!currentCits.length) return;
      copyText(formatAPA(currentCits), `Copied APA for [${{currentCits.map(c => c.index).join(', ')}}]`);
    }});

    const tip = document.getElementById('hover-tip');
    document.querySelectorAll('.hs').forEach(el => {{
      el.addEventListener('click', ev => {{
        ev.stopPropagation();
        openPopover(el, ev.clientX, ev.clientY);
      }});
      el.addEventListener('keydown', ev => {{
        if (ev.key === 'Enter' || ev.key === ' ') {{
          ev.preventDefault();
          const r = el.getBoundingClientRect();
          openPopover(el, r.left + r.width / 2, r.top + r.height / 2);
        }}
      }});
      el.addEventListener('mouseenter', ev => {{
        tip.textContent = `${{el.getAttribute('aria-label') || el.dataset.id}} · click to inspect`;
        tip.style.display = 'block';
      }});
      el.addEventListener('mousemove', ev => {{
        tip.style.left = `${{Math.min(ev.clientX + 14, window.innerWidth - 220)}}px`;
        tip.style.top = `${{Math.max(ev.clientY - 26, 48)}}px`;
      }});
      el.addEventListener('mouseleave', () => {{ tip.style.display = 'none'; }});
    }});
    document.addEventListener('click', ev => {{
      if (pop.classList.contains('open') && !pop.contains(ev.target)) closePopover();
    }});

    // Toolbar: Play / Pause
    const btnPlay = document.getElementById('btn-play');
    btnPlay.addEventListener('click', () => {{
      playing = !playing;
      btnPlay.textContent = playing ? '⏸ Pause' : '▶ Play';
      btnPlay.classList.toggle('active', !playing);
      if (playing) {{ lastTs = null; rafId = requestAnimationFrame(loop); }}
      else if (rafId !== null) {{ cancelAnimationFrame(rafId); rafId = null; }}
    }});

    // Toolbar: Δ v1->v2 Changes
    const btnDelta = document.getElementById('btn-delta');
    btnDelta.addEventListener('click', () => {{
      const on = document.body.classList.toggle('show-delta');
      btnDelta.classList.toggle('active-amber', on);
      showToast(on ? 'Showing 16 verified v1 → v2 updates' : 'Delta callouts hidden');
    }});

    // Toolbar: ◫ Compare v1 Split-Curtain Slider
    const btnCompare = document.getElementById('btn-compare');
    const cmpClip = document.getElementById('compare-v1-clip');
    const cmpHandle = document.getElementById('compare-handle');
    let splitPct = 50;
    function setSplit(pct) {{
      splitPct = Math.max(4, Math.min(96, pct));
      cmpClip.style.clipPath = `inset(0 ${{(100 - splitPct).toFixed(2)}}% 0 0)`;
      cmpHandle.style.left = `${{splitPct.toFixed(2)}}%`;
      cmpHandle.setAttribute('aria-valuenow', Math.round(splitPct));
    }}
    btnCompare.addEventListener('click', () => {{
      const on = document.body.classList.toggle('show-compare');
      btnCompare.classList.toggle('active', on);
      if (on) {{ closePopover(); setSplit(50); }}
    }});
    let dragging = false;
    cmpHandle.addEventListener('pointerdown', ev => {{
      dragging = true;
      cmpHandle.setPointerCapture(ev.pointerId);
    }});
    cmpHandle.addEventListener('pointermove', ev => {{
      if (!dragging) return;
      const r = canvasWrap.getBoundingClientRect();
      setSplit(((ev.clientX - r.left) / r.width) * 100);
    }});
    cmpHandle.addEventListener('pointerup', () => {{ dragging = false; }});
    cmpHandle.addEventListener('keydown', ev => {{
      if (ev.key === 'ArrowLeft') setSplit(splitPct - 4);
      if (ev.key === 'ArrowRight') setSplit(splitPct + 4);
    }});

    // Toolbar: ● Tour 1->4 Spotlight Cycle
    const tourSteps = [
      {{
        num: 1, box: [232, 744, 1440, 246],
        title: 'Step 1 · Policy, EU Regulation & Standards Bedrock',
        desc: 'Updated post-May 2025 ministries (BMWE, BMFTR, new BMDS), EU laws (ESPR/DPP + 6 JTC 24 ENs 18216 & 18219–23, Battery Reg Feb 2027, Data Act, CRA), IEC 63278-1/-4:2026, ISO 23247-1..6:2026, ECLASS 17.0 & IEC CDD.'
      }},
      {{
        num: 2, box: [232, 568, 1470, 224],
        title: 'Step 2 · Core Governance, AAS v3.2 & I4AAS Bridge',
        desc: 'ZVEI, VDMA & bitkom (+20 founding companies) anchor IDTA (142 members + 17 partners) governing the glowing AAS v3.2 core cube, bridged via OPC 30270 (I4AAS) to OPC Foundation (full stack: modeling, security & comm) alongside the elevated Eclipse Digital Twin OSS Spine (C-03).'
      }},
      {{
        num: 3, box: [232, 462, 1435, 160],
        title: 'Step 3 · Sovereign Dataspace Highway (Manufacturing-X)',
        desc: 'Federated peer-to-peer data sharing via Eclipse EDC, DSP (ISO/IEC DIS 26450), DCP & Gaia-X 3.0. Catena-X is LIVE with 1,069 active orgs (+487% YoY); Factory-X (~€153M), Aerospace-X (~€56M) & energy data-X (~€9.5M) completed Phase 1 in 2026.'
      }},
      {{
        num: 4, box: [232, 108, 1445, 368],
        title: 'Step 4 · All Three Cities + System Integrators (v1 Fix!)',
        desc: 'Unlike v1 (where Step 4 pointed only to Academia), the Red Thread spans Research Engine (22), OT Adopters (30, with IEC 61406 QR nameplates), IT Enablers (23, with Cumulocity replacing Software AG), System Integrators (C-05) & Global APAC reach (C-04).'
      }},
    ];
    let tourIdx = 0;
    const btnTour = document.getElementById('btn-tour');
    const tourHole = document.getElementById('tour-hole');
    const tourRing = document.getElementById('tour-ring');
    function showTourStep(idx) {{
      tourIdx = (idx + tourSteps.length) % tourSteps.length;
      const st = tourSteps[tourIdx];
      const [x, y, w, h] = st.box;
      [tourHole, tourRing].forEach(r => {{
        r.setAttribute('x', x); r.setAttribute('y', y);
        r.setAttribute('width', w); r.setAttribute('height', h);
      }});
      document.getElementById('tour-step-badge').textContent = st.num;
      document.getElementById('tour-title').textContent = st.title;
      document.getElementById('tour-desc').textContent = st.desc;
    }}
    btnTour.addEventListener('click', () => {{
      const on = document.body.classList.toggle('show-tour');
      btnTour.classList.toggle('active-red', on);
      if (on) {{ closePopover(); showTourStep(0); }}
    }});
    document.getElementById('tour-prev').addEventListener('click', () => showTourStep(tourIdx - 1));
    document.getElementById('tour-next').addEventListener('click', () => showTourStep(tourIdx + 1));
    document.getElementById('tour-close').addEventListener('click', () => {{
      document.body.classList.remove('show-tour');
      btnTour.classList.remove('active-red');
    }});

    document.addEventListener('keydown', ev => {{
      if (ev.key === 'Escape') {{
        closePopover();
        document.body.classList.remove('show-tour', 'show-compare', 'show-delta');
        btnTour.classList.remove('active-red');
        btnCompare.classList.remove('active');
        btnDelta.classList.remove('active-amber');
      }}
    }});
  }})();
  </script>
</body>
</html>
"""


def verify_citations(html_text: str, md_map: dict[int, str], reg: Registry) -> None:
    """Strictly verify body == footer == citations/REFERENCES.md (0 orphans, 0 missing)."""
    m_svg = re.search(r'<svg id="scene".*?</svg>', html_text, flags=re.S)
    if not m_svg:
        raise ValueError("Missing <svg id='scene'> block")
    svg = m_svg.group(0)
    m_ftr = re.search(r'<g id="citation-footer">.*?</g>', svg, flags=re.S)
    if not m_ftr:
        raise ValueError("Missing citation-footer group")
    ftr_text = m_ftr.group(0)
    body_text = svg.replace(ftr_text, "")

    body_nums = {int(n) for n in re.findall(r"\[(\d+)\]", body_text)}
    ftr_nums = {int(n) for n in re.findall(r"\[(\d+)\]", ftr_text)}
    expected = {reg.key_to_num[k] for k in reg.body_keys}

    out_rng = sorted(n for n in (body_nums | ftr_nums) if n not in md_map)
    if out_rng:
        raise ValueError(f"Out-of-range citation indices: {out_rng}")
    only_body = sorted(body_nums - ftr_nums)
    only_ftr = sorted(ftr_nums - body_nums)
    if only_body or only_ftr:
        raise ValueError(f"Body/footer mismatch: only_in_body={only_body}, only_in_footer={only_ftr}")
    if body_nums != expected:
        raise ValueError(f"Unregistered literal [N] mismatch: {body_nums ^ expected}")

    # Factual / errata guardrails
    for bad in (
        "End-to-End.", "0200b", "Industry 4.0", "Harting", "Trumpf",
        "54134", "18216–23", "18216-23", "18217", "18218",
        "AAS Use Cases", "ISO 23247-5:2026 DT Composition",
    ):
        if bad in svg:
            raise ValueError(f"Forbidden/stale text inside poster SVG: {bad!r}")

    print(
        f"  [OK] Citations synced 1:1 (body == footer == REFERENCES.md): "
        f"{len(body_nums)} unique [N] (range [{min(body_nums)}]..[{max(body_nums)}]), 0 orphans, 0 errata"
    )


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
    width: int,
    height: int,
    out_path: Path,
    bayer_scale: int = 3,
    max_colors: int = 255,
) -> int:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        pal = Path(tf.name)
    try:
        vf_scale = f"scale={width}:{height}:flags=lanczos"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(GIF_FPS), "-i", src_pattern,
            "-vf", f"{vf_scale},palettegen=max_colors={max_colors}:stats_mode=full:reserve_transparent=1",
            str(pal),
        ], check=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(GIF_FPS), "-i", src_pattern,
            "-i", str(pal),
            "-lavfi", f"{vf_scale}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=rectangle",
            "-gifflags", "+transdiff",
            "-loop", "0",
            str(out_path),
        ], check=True)
        return out_path.stat().st_size
    finally:
        pal.unlink(missing_ok=True)


def render_media(still_only: bool = False) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = launch_browser(p)

        # 1. 4K still PNG (3840x2160 @ 2x, ?capture=1&t=0.25)
        ctx4k = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
        p4k = ctx4k.new_page()
        p4k.goto(f"{OUT_HTML.as_uri()}?capture=1&t=0.25", wait_until="load")
        p4k.wait_for_timeout(220)
        p4k.screenshot(path=str(OUT_PNG), type="png")
        ctx4k.close()
        print(f"  [OK] 4K still: {OUT_PNG.name} ({OUT_PNG.stat().st_size:,} bytes)")

        if still_only:
            browser.close()
            return

        # 2. Capture deterministic frames into /tmp (reusing 40 shared LCM(80,120)=240 frames)
        tmp = Path(tempfile.mkdtemp(prefix="v2live_"))
        gif_dir = tmp / "gif"
        mp4_dir = tmp / "mp4"
        gif_dir.mkdir()
        mp4_dir.mkdir()
        try:
            ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(f"{OUT_HTML.as_uri()}?capture=1&t=0", wait_until="load")
            page.wait_for_timeout(180)

            cache: dict[int, Path] = {}
            print(f"  Capturing {MP4_UNIQUE} exact 1080p frames for 30 fps MP4...")
            for i in range(MP4_UNIQUE):
                tick = i * 2
                out_f = mp4_dir / f"frame_{i:04d}.png"
                page.evaluate("p => window.setPhase(p)", i / MP4_UNIQUE)
                page.screenshot(path=str(out_f), type="png")
                cache[tick] = out_f

            print(f"  Capturing {GIF_FRAMES} exact 1080p frames for 20 fps GIF (reusing 40 cached)...")
            for j in range(GIF_FRAMES):
                tick = j * 3
                out_f = gif_dir / f"frame_{j:04d}.png"
                if tick in cache:
                    shutil.copy2(cache[tick], out_f)
                else:
                    page.evaluate("p => window.setPhase(p)", j / GIF_FRAMES)
                    page.screenshot(path=str(out_f), type="png")

            ctx.close()
            browser.close()

            # 3. Encode Full HD MP4 (1920x1080, 30 fps, 12.000s = 3x 4.0s loop, -crf 17 -g 120)
            print("  Encoding 1920x1080 30 fps 12.0s MP4 (libx264 CRF 17, -g 120, +faststart)...")
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-stream_loop", str(MP4_LOOPS - 1),
                "-framerate", str(MP4_FPS),
                "-i", str(mp4_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-g", "120",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(OUT_MP4),
            ], check=True)
            print(f"  [OK] {OUT_MP4.name}: {OUT_MP4.stat().st_size:,} bytes ({OUT_MP4.stat().st_size/1e6:.2f} MB)")

            # 4. Encode Flagship 1440x810 GIF (20 fps, 4.000s, 80 frames, target <= 4.5 MB!)
            print("  Encoding 1440x810 20 fps 4.0s seamless GIF (max_colors=255, bayer_scale=3, +transdiff)...")
            gif_pat = str(gif_dir / "frame_%04d.png")
            sz = encode_gif_two_pass(gif_pat, 1440, 810, OUT_GIF, bayer_scale=3, max_colors=255)
            if sz > 4_500_000:
                print(f"  [info] bayer_scale=3 was {sz/1e6:.2f} MB (>4.5 MB), trying bayer_scale=4...")
                sz = encode_gif_two_pass(gif_pat, 1440, 810, OUT_GIF, bayer_scale=4, max_colors=255)
            if sz > 4_500_000:
                print(f"  [info] still {sz/1e6:.2f} MB, trying max_colors=224...")
                sz = encode_gif_two_pass(gif_pat, 1440, 810, OUT_GIF, bayer_scale=4, max_colors=224)
            print(f"  [OK] {OUT_GIF.name}: {sz:,} bytes ({sz/1e6:.2f} MB)")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    if shutil.which("ffprobe"):
        for fp in (OUT_PNG, OUT_GIF, OUT_MP4):
            if fp.exists():
                out = subprocess.check_output([
                    "ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                    "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,duration",
                    "-of", "compact=p=0:nk=0", str(fp),
                ], text=True).strip()
                print(f"  [ffprobe] {fp.name}: {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Faithful v2.0 Live Interactive & Animated poster suite.")
    parser.add_argument("--html-only", action="store_true")
    parser.add_argument("--still-only", action="store_true")
    args = parser.parse_args()

    if not BASE_ART.exists():
        raise FileNotFoundError(f"Missing base artwork: {BASE_ART}")

    reg = Registry()
    md_map = reg.verify_references_md()
    html_doc = build_v2_live_html(reg)
    OUT_HTML.write_text(html_doc, encoding="utf-8")
    verify_citations(html_doc, md_map, reg)
    print(f"  [OK] Wrote {OUT_HTML.relative_to(REPO_ROOT)} ({OUT_HTML.stat().st_size:,} bytes)")

    if not args.html_only:
        render_media(still_only=args.still_only)

    shutil.rmtree(REPO_ROOT / "scripts" / "__pycache__", ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
