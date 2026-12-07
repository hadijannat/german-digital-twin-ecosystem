#!/usr/bin/env python3
"""Deterministic builder & exporter for the German Digital Twin Ecosystem v2.0 static poster suite.

Reads canonical JSON datasets in `data/*.json` (and cross-checks `citations/REFERENCES.md`)
so every single entity count, submodel count, and `[N]` inline citation stays automatically
synchronized with the verified bibliography (`(since, key.lower())` sort order).

Outputs (owned paths only):
  - assets/german-digital-twin-ecosystem-2026.svg  (standalone pure vector SVG, 1920x1080)
  - assets/poster/poster-16x9.html                 (exact 1920x1080 print/render wrapper)
  - assets/poster/delta-card.html                  (exact 960x1200 companion 4:5 slide)
  - assets/german-digital-twin-ecosystem-2026.png  (3840x2160 4K 16:9 hero poster)
  - assets/german-digital-twin-ecosystem-2026.pdf  (vector text-selectable landscape PDF)
  - assets/v1-to-v2-delta-card.png                 (1920x2400 4:5 LinkedIn companion slide)

Usage:
  python3 scripts/render_poster.py                 # build all SVG, HTML, PNG, PDF & verify
  python3 scripts/render_poster.py --no-browser    # regenerate SVG + HTML with the standard library

For PNG/PDF export, install Playwright in the same Python environment:
  python3 -m pip install playwright
  python3 -m playwright install chromium
OS fonts and Chromium versions can affect rasterization and text metrics.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
CITATIONS_MD = REPO_ROOT / "citations" / "REFERENCES.md"
ASSETS_DIR = REPO_ROOT / "assets"
POSTER_SRC_DIR = ASSETS_DIR / "poster"

OUT_SVG = ASSETS_DIR / "german-digital-twin-ecosystem-2026.svg"
OUT_POSTER_HTML = POSTER_SRC_DIR / "poster-16x9.html"
OUT_DELTA_HTML = POSTER_SRC_DIR / "delta-card.html"
OUT_PNG = ASSETS_DIR / "german-digital-twin-ecosystem-2026.png"
OUT_PDF = ASSETS_DIR / "german-digital-twin-ecosystem-2026.pdf"
OUT_DELTA_PNG = ASSETS_DIR / "v1-to-v2-delta-card.png"

# Distinctive German industrial monograph typography (installed locally on macOS, crisp fallbacks)
FONT_DISPLAY = "'DIN Alternate', 'Avenir Next Condensed', 'Bahnschrift', 'Helvetica Neue', sans-serif"
FONT_SANS = "'Avenir Next', 'Helvetica Neue', 'Segoe UI', sans-serif"
FONT_MONO = "'JetBrains Mono', 'SF Mono', 'Menlo', 'Consolas', monospace"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Data Loading & Citation Registry
# ---------------------------------------------------------------------------

class Registry:
    """Loads canonical datasets and guarantees exact [N] sync with REFERENCES.md."""

    def __init__(self) -> None:
        self.ecosystem = json.loads((DATA_DIR / "ecosystem.json").read_text(encoding="utf-8"))
        self.standards = json.loads((DATA_DIR / "standards.json").read_text(encoding="utf-8"))
        self.submodels = json.loads((DATA_DIR / "submodels.json").read_text(encoding="utf-8"))
        self.toolkit = json.loads((DATA_DIR / "toolkit.json").read_text(encoding="utf-8"))
        self.feedback = json.loads((DATA_DIR / "feedback.json").read_text(encoding="utf-8"))
        cits_raw = json.loads((DATA_DIR / "citations.json").read_text(encoding="utf-8"))
        cits = cits_raw["citations"] if isinstance(cits_raw, dict) else cits_raw
        self.citations: list[dict[str, Any]] = sorted(cits, key=lambda c: (c.get("since") or "", c["key"].lower()))
        self.key_to_num: dict[str, int] = {
            c["key"]: idx for idx, c in enumerate(self.citations, start=1)
        }
        self.num_to_key: dict[int, str] = {v: k for k, v in self.key_to_num.items()}
        self.key_to_cit: dict[str, dict[str, Any]] = {c["key"]: c for c in self.citations}
        self.used_keys_poster: set[str] = set()
        self.used_keys_delta: set[str] = set()

        self.entities_by_district: dict[str, list[dict[str, Any]]] = {}
        for ent in self.ecosystem["entities"]:
            self.entities_by_district.setdefault(ent["district"], []).append(ent)

    def count_district(self, *districts: str) -> int:
        return sum(len(self.entities_by_district.get(d, [])) for d in districts)

    def cn(self, key: str, target: str = "poster") -> int:
        if key not in self.key_to_num:
            raise KeyError(f"Unknown citation key: {key!r}")
        if target == "poster":
            self.used_keys_poster.add(key)
        else:
            self.used_keys_delta.add(key)
        return self.key_to_num[key]

    def cite(self, *keys: str, target: str = "poster") -> str:
        return "".join(f"[{self.cn(k, target=target)}]" for k in keys)

    def verify_against_references_md(self) -> dict[int, str]:
        if not CITATIONS_MD.exists():
            raise FileNotFoundError(f"Missing {CITATIONS_MD}")
        md = CITATIONS_MD.read_text(encoding="utf-8")
        pattern = re.compile(r'<a id="ref-(\d+)"></a><a id="key-([^"]+)"></a>\[\1\]')
        md_map = {int(n): k for n, k in pattern.findall(md)}
        if len(md_map) != len(self.citations):
            raise ValueError(
                f"Citation count mismatch: REFERENCES.md has {len(md_map)}, "
                f"data/citations.json has {len(self.citations)}"
            )
        for num, key in md_map.items():
            if self.num_to_key.get(num) != key:
                raise ValueError(
                    f"Citation index mismatch at [{num}]: REFERENCES.md={key!r} "
                    f"vs citations.json={self.num_to_key.get(num)!r}"
                )
        return md_map

    def short_ref_label(self, key: str) -> str:
        """Concise human-readable anchor citation label (verified against citations.json)."""
        overrides = {
            "bb-dcp-spec": "Eclipse DCP v1.0 / ISO DIS 26451 (2025)",
            "bb-dsp-spec": "Eclipse DSP / ISO DIS 26450 (2026)",
            "bb-gaia-x": "Gaia-X Trust Framework 3.0 (2025)",
            "bb-idsa": "IDSA Rulebook & RAM (2026)",
            "ds-aerospace-x": "Aerospace-X Portal · ~€56M (2026)",
            "ds-catena-x": "Catena-X Network · 1,069 orgs (2026)",
            "ds-energy-data-x": "energy data-X · ~€9.5M (2026)",
            "ds-factory-x": "Factory-X Portal · ~€153M (2026)",
            "ds-furniture-x": "Furniture-X Open DPP Space (2026)",
            "ds-hcdp": "HCDP MedTech Master-Data Pool (2026)",
            "ds-mds": "Mobility Data Space Portal (2026)",
            "ds-rox": "RoX AI Robotics Dataspace · €52M (2026)",
            "ds-transfer-x": "Transfer-X SME Learning Hub (2025)",
            "enabler-accenture": "Accenture Industrial DT & SI (2026)",
            "enabler-cumulocity-mbo": "Cumulocity MBO Independence (2025)",
            "enabler-industryapps": "IndustryApps APAC AAS Store (2026)",
            "enabler-software-ag-breakup": "Software AG Restructuring (2025)",
            "enabler-twinsity": "Twinsity 3D Drone Inspection (2026)",
            "eu-battery-reg-2023": "EU Battery Reg. 2023/1542",
            "eu-cra-2024": "EU Cyber Resilience Act 2024/2847",
            "eu-data-act-2023": "EU Data Act 2023/2854",
            "eu-dpp-2026-1736": "EU Dec. 2026/1736 · DPP ENs (2026)",
            "eu-espr-2024": "EU ESPR / DPP Reg. 2024/1781",
            "gov-idta-members": "IDTA Members (142) & Partners (17)",
            "gov-opc-fx": "OPC Foundation · OPC UA FX (2026)",
            "gov-org-erlass-2025": "German Cabinet Order · May 2025",
            "gov-pi40": "Plattform Industrie 4.0 Portal (2026)",
            "gov-zvei-idta-founding": "ZVEI/VDMA/Bitkom IDTA Founding (2020)",
            "linkedin-v1-post-2025": "LinkedIn v1 Poster Post (Dec 2025)",
            "mx-bmwe-program": "BMWE Manufacturing-X Program (2026)",
            "sem-eclass-releases": "ECLASS Release 17.0 · Nov 2026",
            "sem-iec-cdd": "IEC Common Data Dictionary (CDD)",
            "spec-idta-01001": "IDTA-01001 AAS Metamodel v3.2.0",
            "spec-idta-01002": "IDTA-01002 AAS REST API v3.2.1",
            "spec-idta-02006-pdf": "IDTA 02006 Digital Nameplate v3.0",
            "spec-idta-02023-pdf": "IDTA 02023 Carbon Footprint v1.0",
            "spec-idta-02035-2-pdf": "IDTA 02035 Battery Passport Suite",
            "spec-idta-submodels-repo": "IDTA SMT Repo · 58 02xxx IDs (2026)",
            "std-din-spec-91345": "DIN SPEC 91345 · RAMI 4.0 (2016)",
            "std-iec-61406-1": "IEC 61406-1 Identification Link",
            "std-iec-62541-1": "IEC 62541 OPC UA Architecture",
            "std-iec-62890": "IEC 62890 Lifecycle Value-Stream",
            "std-iec-63278-1": "IEC 63278-1:2023 AAS Part 1",
            "std-iec-63278-4": "IEC 63278-4:2026 AAS Applications",
            "std-iec-pas-63088": "IEC PAS 63088 (withdrawn 2024)",
            "std-iso-23247-1": "ISO 23247-1 DT Mfg Framework (2021)",
            "std-iso-23247-5": "ISO 23247-5:2026 Digital Thread",
            "std-iso-23247-6": "ISO 23247-6:2026 DT Composition",
            "std-jtc24-dpp": "CEN/CLC JTC 24 DPP Standards (2026)",
            "std-opc-30270": "OPC 30270 I4AAS Spec (2021)",
            "tool-aas-test-engines": "IDTA AAS Test Engines v1.0.3",
            "tool-aascw": "Eclipse AAS Core Works (aascw)",
            "tool-aaspe-explorer": "Eclipse AASPE Package Explorer",
            "tool-basyx-site": "Eclipse BaSyx v2 Middleware",
            "tool-eclipse-dt": "Eclipse Digital Twin TLP (2026)",
            "tool-edc": "Eclipse EDC Connector v0.18.2",
            "tool-faaast-gh": "Fraunhofer FA³ST Service v1.3",
            "tool-mnestix-gh": "Eclipse Mnestix Browser v2.4.1",
            "tool-tractusx-dtr": "Eclipse Tractus-X DTR & Stack",
        }
        if key in overrides:
            return overrides[key]
        c = self.key_to_cit[key]
        t = c.get("title", key)
        return t[:38] + ("…" if len(t) > 38 else "")


# ---------------------------------------------------------------------------
# SVG Geometry & Isometric Drawing Helpers (Pure SVG, Zero foreignObject)
# ---------------------------------------------------------------------------

def pts(coords: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)


def iso_box(
    cx: float,
    by: float,
    w_left: float,
    w_right: float,
    h: float,
    slope: float = 0.44,
    top_fill: str = "#3EE8B5",
    left_fill: str = "#114B3F",
    right_fill: str = "#0B2F29",
    stroke: str = "#5FF5C9",
    stroke_w: float = 0.7,
    windows: bool = True,
    win_color: str = "#99FCE0",
    taper: float = 0.0,
) -> str:
    """Render a crisp 2.5D isometric architectural tower/building anchored at front-bottom (cx, by)."""
    # Base corners
    b_front = (cx, by)
    b_left = (cx - w_left, by - w_left * slope)
    b_right = (cx + w_right, by - w_right * slope)

    # Top corners (optional architectural taper)
    tl = w_left * (1.0 - taper)
    tr = w_right * (1.0 - taper)
    t_front = (cx, by - h)
    t_left = (cx - tl, by - h - tl * slope)
    t_right = (cx + tr, by - h - tr * slope)
    t_back = (cx - tl + tr, by - h - (tl + tr) * slope)

    out = [
        f'<polygon points="{pts([b_front, b_left, t_left, t_front])}" fill="{left_fill}" stroke="{stroke}" stroke-opacity="0.45" stroke-width="{stroke_w}"/>',
        f'<polygon points="{pts([b_front, b_right, t_right, t_front])}" fill="{right_fill}" stroke="{stroke}" stroke-opacity="0.35" stroke-width="{stroke_w}"/>',
        f'<polygon points="{pts([t_front, t_left, t_back, t_right])}" fill="{top_fill}" stroke="{stroke}" stroke-opacity="0.85" stroke-width="{stroke_w}"/>',
    ]

    if windows and h >= 18:
        rows = max(2, int((h - 8) // 7))
        for r in range(rows):
            frac = 0.16 + (r / max(rows, 1)) * 0.72
            y_f = by - h * frac
            # Left facade horizontal lit window bands
            cols_l = max(1, int(w_left // 8))
            for c_idx in range(cols_l):
                u0 = (c_idx + 0.22) / cols_l
                u1 = (c_idx + 0.78) / cols_l
                wl_cur = w_left * (1.0 - taper * frac)
                x0 = cx - wl_cur * u0
                x1 = cx - wl_cur * u1
                y0 = y_f - wl_cur * u0 * slope
                y1 = y_f - wl_cur * u1 * slope
                op = 0.62 if (r + c_idx) % 3 != 0 else 0.24
                out.append(
                    f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                    f'stroke="{win_color}" stroke-width="1.6" stroke-opacity="{op:.2f}"/>'
                )
            # Right facade horizontal lit window bands (dimmer shaded side)
            cols_r = max(1, int(w_right // 8))
            for c_idx in range(cols_r):
                u0 = (c_idx + 0.22) / cols_r
                u1 = (c_idx + 0.78) / cols_r
                wr_cur = w_right * (1.0 - taper * frac)
                x0 = cx + wr_cur * u0
                x1 = cx + wr_cur * u1
                y0 = y_f - wr_cur * u0 * slope
                y1 = y_f - wr_cur * u1 * slope
                op = 0.36 if (r + c_idx) % 2 == 0 else 0.14
                out.append(
                    f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
                    f'stroke="{win_color}" stroke-width="1.4" stroke-opacity="{op:.2f}"/>'
                )

    # Crisp specular front vertical ridge highlight
    out.append(
        f'<line x1="{cx:.1f}" y1="{by - h:.1f}" x2="{cx:.1f}" y2="{by:.1f}" '
        f'stroke="{stroke}" stroke-opacity="0.72" stroke-width="{stroke_w + 0.25:.2f}"/>'
    )
    return "\n".join(out)


def chamfer_slab(
    cx: float,
    y_top: float,
    y_bot: float,
    w_back: float,
    w_mid: float,
    w_front: float,
    y_mid: float,
    thickness: float,
    top_fill: str,
    left_bevel_fill: str,
    front_fill: str,
    right_bevel_fill: str,
    edge_stroke: str,
    edge_opacity: float = 0.75,
    edge_width: float = 1.4,
) -> str:
    """Draw a wide symmetrical 2.5D octagonal-chamfer architectural monument platform."""
    bl = (cx - w_back / 2, y_top)
    br = (cx + w_back / 2, y_top)
    ml = (cx - w_mid / 2, y_mid)
    mr = (cx + w_mid / 2, y_mid)
    fl = (cx - w_front / 2, y_bot)
    fr = (cx + w_front / 2, y_bot)

    ml_d = (ml[0], ml[1] + thickness)
    fl_d = (fl[0], fl[1] + thickness)
    fr_d = (fr[0], fr[1] + thickness)
    mr_d = (mr[0], mr[1] + thickness)

    return "\n".join([
        # Under-shadow soft silhouette
        f'<polygon points="{pts([(ml[0]+4, ml[1]+thickness+10), (fl[0]+2, fl[1]+thickness+14), (fr[0]-2, fr[1]+thickness+14), (mr[0]-4, mr[1]+thickness+10)])}" fill="#000000" fill-opacity="0.45" filter="url(#softShadow)"/>',
        # Side & front vertical skirts
        f'<polygon points="{pts([ml, fl, fl_d, ml_d])}" fill="{left_bevel_fill}" stroke="{edge_stroke}" stroke-opacity="{edge_opacity*0.65:.2f}" stroke-width="0.9"/>',
        f'<polygon points="{pts([mr, fr, fr_d, mr_d])}" fill="{right_bevel_fill}" stroke="{edge_stroke}" stroke-opacity="{edge_opacity*0.55:.2f}" stroke-width="0.9"/>',
        f'<polygon points="{pts([fl, fr, fr_d, fl_d])}" fill="{front_fill}" stroke="{edge_stroke}" stroke-opacity="{edge_opacity*0.8:.2f}" stroke-width="1.0"/>',
        # Top deck
        f'<polygon points="{pts([bl, br, mr, fr, fl, ml])}" fill="{top_fill}" stroke="{edge_stroke}" stroke-opacity="{edge_opacity:.2f}" stroke-width="{edge_width}"/>',
        # Luminous front deck bevel highlight line
        f'<polyline points="{pts([ml, fl, fr, mr])}" fill="none" stroke="{edge_stroke}" stroke-opacity="0.95" stroke-width="{edge_width + 0.4:.1f}"/>',
    ])


def draw_fluted_pillar(x: float, y_top: float, y_bot: float, radius: float = 11.5) -> str:
    """Architectural brushed-steel support column with glowing cyan vertical light slit."""
    h = y_bot - y_top
    return f"""
    <g>
      <!-- Base pedestal shadow & flange -->
      <ellipse cx="{x:.1f}" cy="{y_bot + 3:.1f}" rx="{radius * 1.75:.1f}" ry="6.2" fill="#03070D" fill-opacity="0.7"/>
      <ellipse cx="{x:.1f}" cy="{y_bot:.1f}" rx="{radius * 1.55:.1f}" ry="5.5" fill="#1E2D3D" stroke="#64748B" stroke-width="0.9"/>
      <ellipse cx="{x:.1f}" cy="{y_bot - 3.5:.1f}" rx="{radius * 1.28:.1f}" ry="4.4" fill="#334155" stroke="#94A3B8" stroke-width="0.7"/>
      <!-- Fluted cylinder body -->
      <rect x="{x - radius:.1f}" y="{y_top:.1f}" width="{radius * 2:.1f}" height="{h - 2:.1f}" fill="url(#pillarSteel)" stroke="#475569" stroke-width="0.6"/>
      <line x1="{x - radius * 0.55:.1f}" y1="{y_top:.1f}" x2="{x - radius * 0.55:.1f}" y2="{y_bot - 3:.1f}" stroke="#CBD5E1" stroke-opacity="0.35" stroke-width="0.8"/>
      <line x1="{x + radius * 0.55:.1f}" y1="{y_top:.1f}" x2="{x + radius * 0.55:.1f}" y2="{y_bot - 3:.1f}" stroke="#0F172A" stroke-opacity="0.6" stroke-width="1.0"/>
      <!-- Glowing cyan vertical channel -->
      <rect x="{x - 2.0:.1f}" y="{y_top + 6:.1f}" width="4.0" height="{h - 15:.1f}" rx="1.8" fill="#14E0D4" fill-opacity="0.32" filter="url(#glowSm)"/>
      <rect x="{x - 1.0:.1f}" y="{y_top + 6:.1f}" width="2.0" height="{h - 15:.1f}" rx="1.0" fill="#7CFDF4"/>
      <!-- Top capital collar -->
      <rect x="{x - radius * 1.32:.1f}" y="{y_top - 2:.1f}" width="{radius * 2.64:.1f}" height="6" rx="1.5" fill="#334155" stroke="#94A3B8" stroke-width="0.7"/>
    </g>"""


def draw_qr_iec61406(x: int, y: int) -> str:
    """Vector QR of Siemens' published SIMATIC Drive Controller ID Link example."""
    # Equipment Manual A5E46600370-AD, section 3.7, page 44:
    # https://cache.industry.siemens.com/dl/files/666/109766666/att_1007125/v2/simatic_drive_controller_manual_en-US_en-US.pdf
    # Fixed v4-L matrix keeps text-only builds independent of image libraries.
    url = "https://i.siemens.com/1P6ES7615-4DF10-0AB0+ST-R79000214+23S001FF88D08DB"
    rows = (
        "111111101001100111111110101111111",
        "100000100110000010111001101000001",
        "101110100010100110110010101011101",
        "101110100000100010101011101011101",
        "101110100101001111001101001011101",
        "100000100010100111100111101000001",
        "111111101010101010101010101111111",
        "000000001011010110111011100000000",
        "110110100111010011100011101000001",
        "011110000100110010001111000110110",
        "010001101011010101111011010000011",
        "011100011111110000010011001111100",
        "110110100101110100011000101100011",
        "100000000000011010111010100100000",
        "111001110111110110111011110010000",
        "000010000101000110000110110100101",
        "110100101000001101000101001111011",
        "010001001111111001111001101110011",
        "111101110111000110101000000010001",
        "010011010110101001110001010100111",
        "101111111110111110110110000100000",
        "110100000100001001101010100111010",
        "100011110000101111011100001000011",
        "101001000010001001110001111000100",
        "111010101000011001111001111111010",
        "000000001000100010101100100010010",
        "111111100100001110100001101011100",
        "100000100010111100101000100010111",
        "101110101111100111101001111111011",
        "101110101111000001110000110000010",
        "101110100000111100100100010011011",
        "100000101101010011011010000111111",
        "111111101011010110001011101111000",
    )
    quiet_zone = 4
    size = len(rows) + 2 * quiet_zone
    runs = []
    for row_index, row in enumerate(rows):
        for run in re.finditer("1+", row):
            left = quiet_zone + run.start()
            top = quiet_zone + row_index
            length = run.end() - run.start()
            runs.append(f"M{left},{top}h{length}v1h-{length}z")
    return f'''<g transform="translate({x} {y})" shape-rendering="crispEdges">
      <title>Siemens SIMATIC digital nameplate example: {esc(url)}</title>
      <rect width="{size}" height="{size}" fill="#FFF"/>
      <path d="{' '.join(runs)}" fill="#0A1016"/>
    </g>'''

def draw_rami40_3axis(cx: float, cy: float) -> str:
    """True 3-axis RAMI 4.0 coordinate miniature diagram (Layers x Life Cycle x Hierarchy)."""
    # Origin bottom-front (cx, cy+16)
    ox, oy = cx - 4, cy + 16
    # Axis tips
    ax_up = (ox, oy - 34)          # 6 Architecture Layers
    ax_left = (ox - 28, oy - 13)   # Life Cycle & Value Stream (IEC 62890)
    ax_right = (ox + 30, oy - 13)  # Hierarchy Levels (IEC 62264/61512)
    out = []
    # 6 stacked horizontal translucent slices representing Asset..Business layers
    colors = ["#38BDF8", "#22D3EE", "#14E0D4", "#2DD4A0", "#60A5FA", "#818CF8"]
    for i in range(6):
        z = i * 4.8
        p0 = (ox, oy - z)
        p1 = (ox - 22, oy - 10 - z)
        p2 = (ox + 2, oy - 20 - z)
        p3 = (ox + 24, oy - 10 - z)
        out.append(
            f'<polygon points="{pts([p0, p1, p2, p3])}" fill="{colors[i]}" fill-opacity="0.18" '
            f'stroke="{colors[i]}" stroke-opacity="0.72" stroke-width="0.65"/>'
        )
    # 3 crisp coordinate axis arrows
    out.extend([
        f'<line x1="{ox}" y1="{oy}" x2="{ax_up[0]}" y2="{ax_up[1]}" stroke="#E2E8F0" stroke-width="1.2"/>',
        f'<line x1="{ox}" y1="{oy}" x2="{ax_left[0]}" y2="{ax_left[1]}" stroke="#38BDF8" stroke-width="1.2"/>',
        f'<line x1="{ox}" y1="{oy}" x2="{ax_right[0]}" y2="{ax_right[1]}" stroke="#2DD4A0" stroke-width="1.2"/>',
        # Micro arrowheads
        f'<polygon points="{ox},{ax_up[1]-2} {ox-2.5},{ax_up[1]+3} {ox+2.5},{ax_up[1]+3}" fill="#E2E8F0"/>',
        f'<text x="{ox}" y="{ax_up[1]-4}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" fill="#CBD5E1">6 Layers</text>',
        f'<text x="{ax_left[0]-2}" y="{ax_left[1]+10}" text-anchor="end" font-family="{FONT_MONO}" font-size="5.3" fill="#7DD3FC">Lifecycle</text>',
        f'<text x="{ax_right[0]+1}" y="{ax_right[1]+10}" text-anchor="start" font-family="{FONT_MONO}" font-size="5.3" fill="#6EE7B7">Hierarchy</text>',
    ])
    return "\n".join(out)


def draw_aas_crystal(cx: float, cy: float, r: float = 34.0) -> str:
    """Floating glowing octahedral + nested isometric cube AAS v3.2 Core Crystal."""
    dx = r * 0.866
    dy = r * 0.48
    # Outer isometric wireframe cube vertices
    top = (cx, cy - r * 1.02)
    ul = (cx - dx, cy - dy)
    ur = (cx + dx, cy - dy)
    mid = (cx, cy + 0.04 * r)
    ll = (cx - dx, cy + dy)
    lr = (cx + dx, cy + dy)
    bot = (cx, cy + r * 1.02)

    # Inner glowing faceted octahedron/cube
    ir = r * 0.54
    idx = ir * 0.866
    idy = ir * 0.48
    i_top = (cx, cy - ir * 1.05)
    i_ul = (cx - idx, cy - idy)
    i_ur = (cx + idx, cy - idy)
    i_mid = (cx, cy + 0.02 * ir)
    i_ll = (cx - idx, cy + idy)
    i_lr = (cx + idx, cy + idy)
    i_bot = (cx, cy + ir * 1.05)

    return f"""
    <g>
      <!-- Intense bioluminescent core aura -->
      <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 2.15:.1f}" fill="url(#aasAura)"/>
      <!-- Outer translucent glass cube faces -->
      <polygon points="{pts([top, ur, lr, bot, ll, ul])}" fill="#083344" fill-opacity="0.45"/>
      <polygon points="{pts([top, ul, mid, ur])}" fill="#38BDF8" fill-opacity="0.22"/>
      <polygon points="{pts([ul, ll, bot, mid])}" fill="#0EA5E9" fill-opacity="0.18"/>
      <polygon points="{pts([ur, lr, bot, mid])}" fill="#0284C7" fill-opacity="0.28"/>
      <!-- Struts connecting outer and inner vertices -->
      <line x1="{top[0]:.1f}" y1="{top[1]:.1f}" x2="{i_top[0]:.1f}" y2="{i_top[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.65" stroke-width="1.0"/>
      <line x1="{ul[0]:.1f}" y1="{ul[1]:.1f}" x2="{i_ul[0]:.1f}" y2="{i_ul[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.55" stroke-width="1.0"/>
      <line x1="{ur[0]:.1f}" y1="{ur[1]:.1f}" x2="{i_ur[0]:.1f}" y2="{i_ur[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.55" stroke-width="1.0"/>
      <line x1="{ll[0]:.1f}" y1="{ll[1]:.1f}" x2="{i_ll[0]:.1f}" y2="{i_ll[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.55" stroke-width="1.0"/>
      <line x1="{lr[0]:.1f}" y1="{lr[1]:.1f}" x2="{i_lr[0]:.1f}" y2="{i_lr[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.55" stroke-width="1.0"/>
      <line x1="{bot[0]:.1f}" y1="{bot[1]:.1f}" x2="{i_bot[0]:.1f}" y2="{i_bot[1]:.1f}" stroke="#7CFDF4" stroke-opacity="0.65" stroke-width="1.0"/>
      <!-- Inner bright glowing crystal -->
      <polygon points="{pts([i_top, i_ul, i_mid, i_ur])}" fill="#E0F2FE" fill-opacity="0.92" stroke="#FFFFFF" stroke-width="1.0"/>
      <polygon points="{pts([i_ul, i_ll, i_bot, i_mid])}" fill="#22D3EE" fill-opacity="0.88" stroke="#A5F3FC" stroke-width="0.9"/>
      <polygon points="{pts([i_ur, i_lr, i_bot, i_mid])}" fill="#0284C7" fill-opacity="0.92" stroke="#7DD3FC" stroke-width="0.9"/>
      <!-- Glowing white core sparkle -->
      <circle cx="{cx:.1f}" cy="{cy - 1:.1f}" r="5.5" fill="#FFFFFF" fill-opacity="0.92" filter="url(#glowSm)"/>
      <!-- Outer crisp bevel wireframe edges -->
      <polygon points="{pts([top, ur, lr, bot, ll, ul])}" fill="none" stroke="#67E8F9" stroke-width="2.0" filter="url(#glowSm)"/>
      <polygon points="{pts([top, ur, lr, bot, ll, ul])}" fill="none" stroke="#ECFEFF" stroke-width="1.2"/>
      <polyline points="{pts([ul, mid, ur])}" fill="none" stroke="#A5F3FC" stroke-width="1.25"/>
      <line x1="{mid[0]:.1f}" y1="{mid[1]:.1f}" x2="{bot[0]:.1f}" y2="{bot[1]:.1f}" stroke="#A5F3FC" stroke-width="1.25"/>
      <!-- Tiny glowing corner vertices -->
      {"".join(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="2.2" fill="#ECFEFF"/>' for vx, vy in [top, ul, ur, mid, ll, lr, bot])}
    </g>"""


def draw_hub_icon(kind: str, cx: float, cy: float, color: str = "#A5F3FC") -> str:
    """Crisp custom wireframe vector icons for the 4 flagship Layer 3 dataspace orbs."""
    if kind == "car":
        return f"""
        <g transform="translate({cx:.1f},{cy:.1f})" stroke="{color}" fill="none" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M-13,3 L-11,-2 L-6,-6 L5,-6 L10,-1 L13,1 L13,5 L-13,5 Z" fill="{color}" fill-opacity="0.16"/>
          <path d="M-7,-2 L-4,-5 L4,-5 L7,-2 Z"/>
          <circle cx="-7.5" cy="5.5" r="2.7" fill="#062026"/>
          <circle cx="7.5" cy="5.5" r="2.7" fill="#062026"/>
          <line x1="-1" y1="-5" x2="-1" y2="-2"/>
        </g>"""
    if kind == "robot":
        return f"""
        <g transform="translate({cx:.1f},{cy:.1f})" stroke="{color}" fill="none" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <rect x="-9" y="5" width="18" height="3.5" rx="1" fill="{color}" fill-opacity="0.22"/>
          <path d="M-3,5 L-3,1 L-8,-5 L2,-10 L8,-6"/>
          <circle cx="-3" cy="1" r="2" fill="#062026"/>
          <circle cx="-8" cy="-5" r="2.1" fill="#062026"/>
          <circle cx="2" cy="-10" r="1.9" fill="#062026"/>
          <path d="M7,-7 L11,-4 M8,-5 L11,-2 M6,-4 L9,-1" stroke-width="1.2"/>
        </g>"""
    if kind == "turbine":
        blades = []
        for deg in range(0, 360, 40):
            rad = math.radians(deg)
            x1, y1 = 2.5 * math.cos(rad), 2.5 * math.sin(rad)
            x2, y2 = 9.5 * math.cos(rad + 0.35), 9.5 * math.sin(rad + 0.35)
            blades.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="1.25"/>')
        return f"""
        <g transform="translate({cx:.1f},{cy:.1f})">
          <ellipse cx="0" cy="0" rx="11.5" ry="11" fill="{color}" fill-opacity="0.14" stroke="{color}" stroke-width="1.6"/>
          {"".join(blades)}
          <circle cx="0" cy="0" r="3.0" fill="#062026" stroke="{color}" stroke-width="1.4"/>
          <circle cx="0" cy="0" r="1.1" fill="#ECFEFF"/>
        </g>"""
    # pylon
    return f"""
    <g transform="translate({cx:.1f},{cy:.1f})" stroke="{color}" fill="none" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">
      <path d="M0,-12 L-7,9 M0,-12 L7,9"/>
      <line x1="-10" y1="-6" x2="10" y2="-6"/>
      <line x1="-12" y1="0" x2="12" y2="0"/>
      <line x1="-5" y1="4" x2="5" y2="4"/>
      <path d="M-10,-6 L0,-10 L10,-6 M-12,0 L0,-5 L12,0" stroke-width="1.05"/>
      <path d="M-3,-2 L4,4 M3,-2 L-4,4" stroke-width="0.95"/>
    </g>"""


def draw_maturity_glyph(maturity: str, cx: float, cy: float, r: float = 4.2) -> str:
    """Explicit color-coded maturity indicator (C-02)."""
    if maturity == "production":
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 1.8:.1f}" fill="#22C55E" fill-opacity="0.28"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#22C55E" stroke="#DCFCE7" stroke-width="0.7"/>'
        )
    if maturity == "pilot-lighthouse":
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#0B1929" stroke="#FBBF24" stroke-width="1.2"/>'
            f'<path d="M{cx:.1f},{cy - r:.1f} A{r:.1f},{r:.1f} 0 0,0 {cx:.1f},{cy + r:.1f} Z" fill="#FBBF24"/>'
        )
    if maturity == "funded-consortium":
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#082032" stroke="#38BDF8" stroke-width="1.45"/>'
    # completed (diamond)
    d = r * 1.15
    return (
        f'<polygon points="{cx:.1f},{cy - d:.1f} {cx + d:.1f},{cy:.1f} {cx:.1f},{cy + d:.1f} {cx - d:.1f},{cy:.1f}" '
        f'fill="#CBD5E1" stroke="#F8FAFC" stroke-width="0.6"/>'
    )


def draw_chip_grid(
    items: list[tuple[str, str | None]],
    x_start: float,
    y_start: float,
    max_width: float,
    chip_h: float,
    gap_x: float,
    gap_y: float,
    bg: str,
    border: str,
    text_color: str = "#F1F5F9",
    sub_color: str = "#94A3B8",
    font_size: float = 8.4,
    sub_size: float = 7.0,
    center_rows: bool = True,
) -> str:
    """Deterministic greedy-wrapped rounded pill chip rows (zero overlap guaranteed)."""
    def chip_width(label: str, sub: str | None) -> float:
        # Calibrated width estimate for Avenir Next Demi/Medium + JetBrains Mono sub
        w = len(label) * (font_size * 0.56) + 12.0
        if sub:
            w += len(sub) * (sub_size * 0.55) + 4.5
        return max(w, 34.0)

    rows: list[list[tuple[str, str | None, float]]] = []
    cur: list[tuple[str, str | None, float]] = []
    cur_w = 0.0
    for label, sub in items:
        cw = chip_width(label, sub)
        if cur and cur_w + gap_x + cw > max_width:
            rows.append(cur)
            cur = [(label, sub, cw)]
            cur_w = cw
        else:
            if cur:
                cur_w += gap_x
            cur.append((label, sub, cw))
            cur_w += cw
    if cur:
        rows.append(cur)

    out = []
    for r_idx, row in enumerate(rows):
        row_total = sum(c[2] for c in row) + gap_x * (len(row) - 1)
        x = x_start + ((max_width - row_total) / 2.0 if center_rows else 0.0)
        y = y_start + r_idx * (chip_h + gap_y)
        for label, sub, cw in row:
            is_more = label.startswith("+") and "in repo" in label
            fill_use = "rgba(15,23,42,0.45)" if is_more else bg
            dash_attr = ' stroke-dasharray="2.5,2"' if is_more else ""
            out.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw:.1f}" height="{chip_h:.1f}" '
                f'rx="3.8" fill="{fill_use}" stroke="{border}" stroke-opacity="{"0.55" if is_more else "0.62"}" '
                f'stroke-width="0.8"{dash_attr}/>'
            )
            ty = y + chip_h * 0.67
            if sub:
                out.append(
                    f'<text x="{x + cw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                    f'font-family="{FONT_SANS}" font-size="{font_size:.1f}" font-weight="600" fill="{text_color}">'
                    f'{esc(label)} <tspan font-family="{FONT_MONO}" font-size="{sub_size:.1f}" '
                    f'font-weight="500" fill="{sub_color}">{esc(sub)}</tspan></text>'
                )
            else:
                fw = "500" if is_more else "600"
                ff = FONT_MONO if is_more else FONT_SANS
                fs = sub_size + 0.3 if is_more else font_size
                fc = sub_color if is_more else text_color
                out.append(
                    f'<text x="{x + cw / 2:.1f}" y="{ty:.1f}" text-anchor="middle" '
                    f'font-family="{ff}" font-size="{fs:.1f}" font-weight="{fw}" fill="{fc}">'
                    f'{esc(label)}</text>'
                )
            x += cw + gap_x
    return "\n".join(out)


def draw_suspension_bridge(x0: float, x1: float, y_deck: float, tower_h: float = 52.0) -> str:
    """Iconic machined twin-tower steel suspension bridge linking IDTA to OPC Foundation."""
    span = x1 - x0
    t1 = x0 + span * 0.27
    t2 = x0 + span * 0.73
    yt = y_deck - tower_h
    parts = []

    # Under-deck ambient cyan glow strip
    parts.append(
        f'<line x1="{x0:.1f}" y1="{y_deck + 3:.1f}" x2="{x1:.1f}" y2="{y_deck + 3:.1f}" '
        f'stroke="#14E0D4" stroke-opacity="0.45" stroke-width="5" filter="url(#glowSm)"/>'
    )

    # Back secondary cable (gives 2.5D depth!)
    parts.append(
        f'<path d="M{x0:.1f},{y_deck - 4:.1f} Q{(x0+t1)/2:.1f},{y_deck-12:.1f} {t1+4:.1f},{yt+3:.1f} '
        f'Q{(t1+t2)/2:.1f},{y_deck-8:.1f} {t2+4:.1f},{yt+3:.1f} '
        f'Q{(t2+x1)/2:.1f},{y_deck-12:.1f} {x1:.1f},{y_deck-4:.1f}" '
        f'fill="none" stroke="#64748B" stroke-width="1.1" stroke-opacity="0.65"/>'
    )

    # Vertical suspender cables across main span & side spans
    for i in range(1, 14):
        u = i / 14.0
        sx = t1 + (t2 - t1) * u
        # Quadratic Bezier height from t1..t2 control at (mid, y_deck - 5)
        ym = y_deck - 5.0
        sy = (1 - u) ** 2 * yt + 2 * (1 - u) * u * ym + u ** 2 * yt
        parts.append(
            f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{sx:.1f}" y2="{y_deck - 2:.1f}" '
            f'stroke="#94A3B8" stroke-opacity="0.68" stroke-width="0.75"/>'
        )
    for side_x0, side_x1, left_side in [(x0 + 6, t1 - 4, True), (t2 + 4, x1 - 6, False)]:
        for i in range(1, 5):
            u = i / 5.0
            sx = side_x0 + (side_x1 - side_x0) * u
            t_param = u if left_side else (1.0 - u)
            sy = (y_deck - 2) * (1 - t_param ** 1.35) + yt * (t_param ** 1.35)
            parts.append(
                f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{sx:.1f}" y2="{y_deck - 2:.1f}" '
                f'stroke="#94A3B8" stroke-opacity="0.58" stroke-width="0.7"/>'
            )

    # Twin steel H-frame towers
    for tx in (t1, t2):
        parts.extend([
            f'<rect x="{tx - 4.5:.1f}" y="{yt:.1f}" width="3.2" height="{tower_h + 13:.1f}" fill="url(#pillarSteel)" stroke="#CBD5E1" stroke-width="0.5"/>',
            f'<rect x="{tx + 1.5:.1f}" y="{yt + 2:.1f}" width="2.8" height="{tower_h + 11:.1f}" fill="#475569" stroke="#94A3B8" stroke-width="0.45"/>',
            f'<rect x="{tx - 5.2:.1f}" y="{yt + 5:.1f}" width="10.4" height="2.6" fill="#CBD5E1"/>',
            f'<rect x="{tx - 4.8:.1f}" y="{yt + 19:.1f}" width="9.6" height="2.2" fill="#94A3B8"/>',
            f'<rect x="{tx - 4.8:.1f}" y="{yt + 34:.1f}" width="9.6" height="2.2" fill="#94A3B8"/>',
            f'<circle cx="{tx - 2.9:.1f}" cy="{yt - 1.5:.1f}" r="1.9" fill="#67E8F9"/>',
        ])

    # Primary sweeping parabolic suspension cable
    parts.append(
        f'<path d="M{x0:.1f},{y_deck - 2:.1f} Q{(x0+t1)/2:.1f},{y_deck-10:.1f} {t1-2.9:.1f},{yt:.1f} '
        f'Q{(t1+t2)/2:.1f},{y_deck-5:.1f} {t2-2.9:.1f},{yt:.1f} '
        f'Q{(t2+x1)/2:.1f},{y_deck-10:.1f} {x1:.1f},{y_deck-2:.1f}" '
        f'fill="none" stroke="#E2E8F0" stroke-width="2.0"/>'
    )

    # Truss roadway deck + glowing cyan deck edge + Warren truss diagonals
    parts.append(
        f'<rect x="{x0:.1f}" y="{y_deck - 3:.1f}" width="{span:.1f}" height="8.5" rx="1" fill="#1E293B" stroke="#94A3B8" stroke-width="0.9"/>'
    )
    parts.append(
        f'<line x1="{x0:.1f}" y1="{y_deck - 2.2:.1f}" x2="{x1:.1f}" y2="{y_deck - 2.2:.1f}" stroke="#67E8F9" stroke-width="1.35"/>'
    )
    steps = 18
    step_w = span / steps
    zig = []
    for s in range(steps + 1):
        zx = x0 + s * step_w
        zy = y_deck - 1.2 if s % 2 == 0 else y_deck + 4.4
        zig.append((zx, zy))
    parts.append(
        f'<polyline points="{pts(zig)}" fill="none" stroke="#64748B" stroke-width="0.75"/>'
    )
    # Glowing deck data lamps
    for lx_i in range(1, 10):
        lx = x0 + span * (lx_i / 10.0)
        parts.append(f'<circle cx="{lx:.1f}" cy="{y_deck - 3.0:.1f}" r="1.2" fill="#A5F3FC"/>')

    return "\n".join(parts)


def draw_eu_stars(cx: float, cy: float, r: float = 7.5) -> str:
    """Clean 12-star European Union emblem."""
    out = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3:.1f}" fill="#1D3A7A" stroke="#60A5FA" stroke-width="0.65"/>']
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        sx = cx + r * math.cos(ang)
        sy = cy + r * math.sin(ang)
        out.append(f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="1.05" fill="#FACC15"/>')
    return "\n".join(out)


def draw_arc_arrow(
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float,
    deg_start: float,
    deg_end: float,
    fill: str,
    stroke: str,
) -> str:
    """Thick sleek clockwise circular ring segment arrow (0 deg = 12 o'clock)."""
    head_span = 11.0
    body_end = deg_end - head_span

    def pol(r: float, deg: float) -> tuple[float, float]:
        rad = math.radians(deg - 90.0)
        return (cx + r * math.cos(rad), cy + r * math.sin(rad))

    p_os = pol(r_outer, deg_start)
    p_oe = pol(r_outer, body_end)
    p_fl_out = pol(r_outer + 3.8, body_end - 1.2)
    p_tip = pol((r_outer + r_inner) / 2.0, deg_end)
    p_fl_in = pol(r_inner - 3.8, body_end - 1.2)
    p_ie = pol(r_inner, body_end)
    p_is = pol(r_inner, deg_start)
    large = 1 if (body_end - deg_start) > 180 else 0

    d = (
        f"M {p_os[0]:.2f},{p_os[1]:.2f} "
        f"A {r_outer:.2f},{r_outer:.2f} 0 {large},1 {p_oe[0]:.2f},{p_oe[1]:.2f} "
        f"L {p_fl_out[0]:.2f},{p_fl_out[1]:.2f} "
        f"L {p_tip[0]:.2f},{p_tip[1]:.2f} "
        f"L {p_fl_in[0]:.2f},{p_fl_in[1]:.2f} "
        f"L {p_ie[0]:.2f},{p_ie[1]:.2f} "
        f"A {r_inner:.2f},{r_inner:.2f} 0 {large},0 {p_is[0]:.2f},{p_is[1]:.2f} Z"
    )
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>'


# ---------------------------------------------------------------------------
# Hero 16:9 Poster Pure-SVG Builder (1920 x 1080)
# ---------------------------------------------------------------------------

def build_hero_svg(reg: Registry) -> str:
    W, H = 1920, 1080
    CX = 1026.0  # Optical center of the 4-layer isometric monument

    # Dynamic canonical counts
    total_entities = len(reg.ecosystem["entities"])
    total_standards = len(reg.standards["standards"])
    total_tools = len(reg.toolkit["tools"])
    total_citations = len(reg.citations)
    total_smt_ids = 58  # 56 published top-level dirs spanning 58 unique IDTA 02xxx base IDs
    l4_total = reg.count_district(
        "academia-research",
        "testbeds-networks",
        "ot-adopters",
        "it-enablers",
        "consultants-integrators",
    )
    res_total = reg.count_district("academia-research", "testbeds-networks")
    ot_total = reg.count_district("ot-adopters")
    it_total = reg.count_district("it-enablers")
    si_total = reg.count_district("consultants-integrators")
    ds_total = reg.count_district("manufacturing-x-dataspaces", "sibling-dataspaces")

    # Pre-register shortcut for cleaner SVG template code
    def c(*keys: str) -> str:
        return reg.cite(*keys, target="poster")

    # -----------------------------------------------------------------------
    # Background Architectural Isometric Gridlines (subtle Bauhaus blueprint)
    # -----------------------------------------------------------------------
    iso_grid_lines = []
    for k in range(-14, 24):
        x0 = 360 + k * 58
        iso_grid_lines.append(
            f'<line x1="{x0}" y1="120" x2="{x0 + 520}" y2="990" stroke="#38BDF8" stroke-opacity="0.028" stroke-width="0.7"/>'
        )
        iso_grid_lines.append(
            f'<line x1="{x0 + 520}" y1="120" x2="{x0}" y2="990" stroke="#38BDF8" stroke-opacity="0.028" stroke-width="0.7"/>'
        )

    # -----------------------------------------------------------------------
    # Layer 1 — Policy, EU Regulation & International Standards Bedrock
    # -----------------------------------------------------------------------
    l1_slab = chamfer_slab(
        cx=CX,
        y_top=796,
        y_mid=868,
        y_bot=942,
        w_back=890,
        w_mid=1012,
        w_front=868,
        thickness=36,
        top_fill="url(#l1TopGrad)",
        left_bevel_fill="#121D2B",
        front_fill="url(#l1FrontGrad)",
        right_bevel_fill="#0D1622",
        edge_stroke="#64748B",
        edge_opacity=0.82,
        edge_width=1.45,
    )

    c_cabinet = c("gov-org-erlass-2025")
    c_pi40 = c("gov-pi40")
    c_rami = c("std-din-spec-91345")
    c_63088 = c("std-iec-pas-63088")
    c_espr = c("eu-espr-2024")
    c_batt = c("eu-battery-reg-2023")
    c_dataact = c("eu-data-act-2023")
    c_cra = c("eu-cra-2024")
    c_63278_1 = c("std-iec-63278-1")
    c_63278_4 = c("std-iec-63278-4")
    c_23247_1 = c("std-iso-23247-1")
    c_23247 = c("std-iso-23247-5")
    c_23247_6 = c("std-iso-23247-6")
    c_61406 = c("std-iec-61406-1")
    c_62890 = c("std-iec-62890")
    c_jtc24 = c("eu-dpp-2026-1736")
    c_jtc24_std = c("std-jtc24-dpp")
    c_eclass = c("sem-eclass-releases")
    c_cdd = c("sem-iec-cdd")

    l1_ent_cnt = reg.count_district(
        "policy-strategy",
        "eu-regulation",
        "international-standards",
        "semantic-foundations",
    )
    l1_svg = f"""
    <g id="layer-1-bedrock">
      {l1_slab}
      <!-- Subtle machined steel rivets on front skirt -->
      {"".join(f'<circle cx="{rx}" cy="960" r="2.0" fill="#64748B" stroke="#0F172A" stroke-width="0.6"/>' for rx in [606, 622, 1430, 1446])}
      <!-- Engraved layer label split cleanly clear of pillars & Digital Thread pedestal -->
      <rect x="632" y="803.5" width="188" height="13.5" rx="2.5" fill="#0B1522" fill-opacity="0.88" stroke="#334155" stroke-width="0.6"/>
      <text x="726" y="812.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.9" font-weight="700" letter-spacing="0.9" fill="#94A3B8">LAYER 1 · BEDROCK FOUNDATION</text>
      <rect x="1232" y="803.5" width="184" height="13.5" rx="2.5" fill="#0B1522" fill-opacity="0.88" stroke="#334155" stroke-width="0.6"/>
      <text x="1324" y="812.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.7" font-weight="700" letter-spacing="0.7" fill="#94A3B8">{l1_ent_cnt} ENTITIES · {total_standards} STANDARDS &amp; LAWS</text>

      <!-- 4 Structured Bedrock Zones (x: 562 .. 1490 = 928px total) -->
      <!-- Zone 1: German Federal Policy (May 2025 Cabinet) -->
      <rect x="562" y="822" width="276" height="111" rx="6" fill="#0B1522" fill-opacity="0.88" stroke="#475569" stroke-width="0.9"/>
      <!-- German flag vertical precision accent bar -->
      <rect x="568" y="830" width="3.5" height="12" rx="0.6" fill="#0F172A" stroke="#475569" stroke-width="0.4"/>
      <rect x="568" y="842" width="3.5" height="12" fill="#DC2626"/>
      <rect x="568" y="854" width="3.5" height="12" rx="0.6" fill="#FACC15"/>
      <text x="579" y="836" font-family="{FONT_MONO}" font-size="7.6" font-weight="700" letter-spacing="0.9" fill="#93C5FD">GERMAN FEDERAL POLICY · MAY 2025</text>
      <text x="579" y="852" font-family="{FONT_SANS}" font-size="10.2" font-weight="700" fill="#F8FAFC">BMWE <tspan font-size="7.7" font-weight="500" fill="#94A3B8">(fka BMWK)</tspan> · BMFTR <tspan font-size="7.7" font-weight="500" fill="#94A3B8">(fka BMBF)</tspan></text>
      <text x="579" y="866" font-family="{FONT_SANS}" font-size="9.6" font-weight="700" fill="#F8FAFC">BMDS <tspan font-size="7.6" font-weight="500" fill="#7DD3FC">(new Digital Ministry)</tspan> <tspan font-family="{FONT_MONO}" font-size="7.1" fill="#38BDF8">{c_cabinet}</tspan></text>
      <line x1="576" y1="874" x2="730" y2="874" stroke="#334155" stroke-width="0.8"/>
      <text x="576" y="889" font-family="{FONT_SANS}" font-size="9.6" font-weight="700" fill="#E2E8F0">Plattform Industrie 4.0 <tspan font-family="{FONT_MONO}" font-size="6.9" fill="#38BDF8">{c_pi40}</tspan></text>
      <text x="576" y="903" font-family="{FONT_SANS}" font-size="8.6" font-weight="700" fill="#CBD5E1">RAMI 4.0 <tspan font-family="{FONT_MONO}" font-size="6.8" font-weight="500" fill="#7DD3FC">DIN SPEC 91345 {c_rami}</tspan></text>
      <text x="576" y="915" font-family="{FONT_MONO}" font-size="6.4" fill="#94A3B8">IEC PAS 63088 withdrawn '24 {c_63088}</text>
      <text x="576" y="926" font-family="{FONT_MONO}" font-size="6.2" fill="#64748B">3D coord. model (not generic cube)</text>
      <!-- True 3-axis RAMI 4.0 miniature graphic (centered cleanly inside Zone 1 right side) -->
      {draw_rami40_3axis(779, 904)}

      <!-- Zone 2: EU Regulatory Drivers (NEW IN v2) -->
      <rect x="848" y="822" width="210" height="111" rx="6" fill="#0B1522" fill-opacity="0.88" stroke="#3B82F6" stroke-opacity="0.6" stroke-width="0.95"/>
      {draw_eu_stars(864, 836, 6.2)}
      <text x="878" y="836" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" letter-spacing="0.8" fill="#FDE047">EU REGULATORY DRIVERS</text>
      <rect x="1008" y="826" width="43" height="13" rx="3" fill="#1E3A8A" stroke="#60A5FA" stroke-width="0.6"/>
      <text x="1029.5" y="835" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.2" font-weight="700" fill="#DBEAFE">NEW v2</text>
      <text x="858" y="857" font-family="{FONT_SANS}" font-size="9.4" font-weight="700" fill="#F8FAFC">ESPR / DPP <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="500" fill="#CBD5E1">(EU) 2024/1781 {c_espr}</tspan></text>
      <text x="858" y="877" font-family="{FONT_SANS}" font-size="9.4" font-weight="700" fill="#F8FAFC">Battery Reg <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="500" fill="#CBD5E1">2023/1542 {c_batt}</tspan></text>
      <text x="866" y="888" font-family="{FONT_MONO}" font-size="6.4" fill="#FBBF24">▸ Mandatory Passport: Feb 18, 2027</text>
      <text x="858" y="905" font-family="{FONT_SANS}" font-size="9.3" font-weight="700" fill="#F8FAFC">Data Act <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="500" fill="#CBD5E1">(EU) 2023/2854 {c_dataact}</tspan></text>
      <text x="858" y="922" font-family="{FONT_SANS}" font-size="9.3" font-weight="700" fill="#F8FAFC">EU CRA <tspan font-family="{FONT_MONO}" font-size="6.9" font-weight="500" fill="#CBD5E1">(EU) 2024/2847 {c_cra}</tspan></text>

      <!-- Zone 3: International Standards -->
      <rect x="1068" y="822" width="234" height="111" rx="6" fill="#0B1522" fill-opacity="0.88" stroke="#475569" stroke-width="0.9"/>
      <!-- Clean geometric IEC & ISO square stamps -->
      <rect x="1076" y="827" width="22" height="16" rx="2" fill="#0369A1" stroke="#38BDF8" stroke-width="0.6"/>
      <text x="1087" y="838" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="8.4" font-weight="700" fill="#FFFFFF">IEC</text>
      <rect x="1101" y="827" width="22" height="16" rx="2" fill="#1D4ED8" stroke="#60A5FA" stroke-width="0.6"/>
      <text x="1112" y="838" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="8.4" font-weight="700" fill="#FFFFFF">ISO</text>
      <text x="1129" y="838" font-family="{FONT_MONO}" font-size="7.5" font-weight="700" letter-spacing="0.8" fill="#7DD3FC">INTL. STANDARDS</text>
      <text x="1077" y="858" font-family="{FONT_MONO}" font-size="8.2" font-weight="700" fill="#F8FAFC">IEC 63278-1:2023 · -4:2026 <tspan font-size="6.5" fill="#38BDF8">{c_63278_1}{c_63278_4}</tspan></text>
      <text x="1077" y="876.5" font-family="{FONT_MONO}" font-size="7.7" font-weight="700" fill="#F8FAFC">ISO 23247: 1–4 (’21) · 5–6 (’26) <tspan font-size="6.1" fill="#38BDF8">{c_23247_1}{c_23247}{c_23247_6}</tspan></text>
      <text x="1077" y="895" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#E2E8F0">IEC 61406 <tspan font-family="{FONT_SANS}" font-size="7.1" font-weight="500" fill="#94A3B8">ID Link {c_61406}</tspan> · 62890 <tspan font-family="{FONT_SANS}" font-size="6.9" font-weight="500" fill="#94A3B8">{c_62890}</tspan></text>
      <line x1="1077" y1="904" x2="1292" y2="904" stroke="#334155" stroke-width="0.7"/>
      <text x="1077" y="917.5" font-family="{FONT_SANS}" font-size="8.6" font-weight="700" fill="#E0F2FE">CEN/CLC JTC 24 <tspan font-family="{FONT_MONO}" font-size="6.6" fill="#38BDF8">{c_jtc24}{c_jtc24_std}</tspan></text>
      <text x="1077" y="928" font-family="{FONT_MONO}" font-size="6.35" fill="#94A3B8">6 harmonised DPP ENs (EN 18216, 18219–23)</text>

      <!-- Zone 4: Semantic Foundations -->
      <rect x="1312" y="822" width="178" height="111" rx="6" fill="#0B1522" fill-opacity="0.88" stroke="#14E0D4" stroke-opacity="0.48" stroke-width="0.9"/>
      <text x="1322" y="837" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" letter-spacing="0.8" fill="#5EEAD4">SEMANTIC DICTIONARIES</text>
      <rect x="1322" y="846" width="158" height="31" rx="4" fill="#08242D" stroke="#14E0D4" stroke-opacity="0.5" stroke-width="0.75"/>
      <text x="1331" y="860" font-family="{FONT_SANS}" font-size="10.0" font-weight="700" fill="#F8FAFC">ECLASS 17.0 <tspan font-family="{FONT_MONO}" font-size="6.8" fill="#2DD4A0">{c_eclass}</tspan></text>
      <text x="1331" y="872" font-family="{FONT_MONO}" font-size="6.6" fill="#99F6E4">Nov 2026 · IRDI · C-02</text>
      <rect x="1322" y="883" width="158" height="28" rx="4" fill="#0B1E32" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="0.75"/>
      <text x="1331" y="896" font-family="{FONT_SANS}" font-size="9.6" font-weight="700" fill="#F8FAFC">IEC CDD <tspan font-family="{FONT_MONO}" font-size="6.8" fill="#38BDF8">{c_cdd}</tspan></text>
      <text x="1331" y="906" font-family="{FONT_MONO}" font-size="6.5" fill="#BAE6FD">IEC 61360-1/-2 global props</text>
      <text x="1322" y="925.5" font-family="{FONT_MONO}" font-size="6.6" fill="#94A3B8">National SDOs: DIN · DKE · SCI 4.0</text>

      <!-- Bottom Plinth Brushed-Steel Inscription Plaque -->
      <rect x="{CX - 368:.0f}" y="948" width="736" height="24" rx="4" fill="url(#plaqueGrad)" stroke="#94A3B8" stroke-opacity="0.65" stroke-width="0.9"/>
      <circle cx="{CX - 357:.0f}" cy="960" r="1.8" fill="#94A3B8"/>
      <circle cx="{CX + 357:.0f}" cy="960" r="1.8" fill="#94A3B8"/>
      <text x="{CX:.0f}" y="964" text-anchor="middle" font-family="{FONT_SANS}" font-size="10.8" font-weight="600" font-style="italic" letter-spacing="0.45" fill="#E2E8F0">“Built on open consensus, sovereign data spaces, international standards, and verifiable semantics.”</text>
    </g>"""

    # -----------------------------------------------------------------------
    # 4 Fluted Support Columns + Lower Digital Thread Column (L1 -> L2)
    # -----------------------------------------------------------------------
    pillars_svg = "\n".join([
        draw_fluted_pillar(608, 756, 804, 10.5),
        draw_fluted_pillar(842, 758, 804, 11.0),
        draw_fluted_pillar(1210, 758, 804, 11.0),
        draw_fluted_pillar(1436, 756, 804, 10.5),
        # Lower Digital Thread vertical glowing beam
        f'<ellipse cx="{CX:.0f}" cy="804" rx="28" ry="8" fill="#14E0D4" fill-opacity="0.35" filter="url(#glowSm)"/>',
        f'<ellipse cx="{CX:.0f}" cy="803" rx="19" ry="5" fill="#0B2D3C" stroke="#67E8F9" stroke-width="1.2"/>',
        f'<rect x="{CX - 13:.0f}" y="748" width="26" height="56" fill="url(#threadBeam)" fill-opacity="0.9"/>',
        f'<rect x="{CX - 2.5:.0f}" y="748" width="5" height="56" fill="#ECFEFF" fill-opacity="0.72"/>',
    ])

    # -----------------------------------------------------------------------
    # Layer 2 — Core Governance & Semantic Bridge
    # -----------------------------------------------------------------------
    c_idta = c("gov-idta-members")
    c_found = c("gov-zvei-idta-founding")
    c_aas = c("spec-idta-01001")
    c_opc = c("std-iec-62541-1")
    c_i4aas = c("std-opc-30270")
    c_opcfx = c("gov-opc-fx")

    l2_slab = chamfer_slab(
        cx=CX - 34,  # Slightly left so OPC Foundation terminal station docks cleanly on right!
        y_top=626,
        y_mid=686,
        y_bot=744,
        w_back=796,
        w_mid=912,
        w_front=788,
        thickness=20,
        top_fill="url(#l2TopGrad)",
        left_bevel_fill="#253447",
        front_fill="url(#l2FrontGrad)",
        right_bevel_fill="#1A2636",
        edge_stroke="#94A3B8",
        edge_opacity=0.88,
        edge_width=1.55,
    )

    l2_svg = f"""
    <g id="layer-2-core">
      {l2_slab}
      <!-- Diagonal structural X-spokes with subtle glowing cyan inlay channels -->
      <line x1="600" y1="636" x2="{CX - 86:.0f}" y2="682" stroke="#14E0D4" stroke-opacity="0.35" stroke-width="2.2"/>
      <line x1="600" y1="734" x2="{CX - 86:.0f}" y2="692" stroke="#14E0D4" stroke-opacity="0.35" stroke-width="2.2"/>
      <line x1="1380" y1="636" x2="{CX + 86:.0f}" y2="682" stroke="#14E0D4" stroke-opacity="0.35" stroke-width="2.2"/>
      <line x1="1380" y1="734" x2="{CX + 86:.0f}" y2="692" stroke="#14E0D4" stroke-opacity="0.35" stroke-width="2.2"/>
      <!-- Front glowing cyan inlaid beam strip + machined nameplate caps interrupting line cleanly -->
      <line x1="606" y1="754" x2="1378" y2="754" stroke="#14E0D4" stroke-opacity="0.55" stroke-width="1.6"/>

      <!-- Rim Labels (clean, unique, zero line strike-through) -->
      <rect x="634" y="747.5" width="194" height="13" rx="2.5" fill="#172332" stroke="#475569" stroke-width="0.65"/>
      <text x="731" y="756.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.1" font-weight="700" letter-spacing="1.2" fill="#E2E8F0">LAYER 2 · CORE &amp; GOVERNANCE</text>
      <rect x="1226" y="747.5" width="122" height="13" rx="2.5" fill="#132433" stroke="#22D3EE" stroke-opacity="0.5" stroke-width="0.65"/>
      <text x="1287" y="756.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.1" font-weight="700" letter-spacing="1.1" fill="#67E8F9">SEMANTIC BRIDGE</text>

      <!-- LEFT RECESSED WING: Founding Industry Associations (ZVEI, VDMA, Bitkom) -->
      <rect x="572" y="638" width="318" height="96" rx="7" fill="#08121E" fill-opacity="0.92" stroke="#475569" stroke-width="1.1"/>
      <text x="584" y="652" font-family="{FONT_MONO}" font-size="7.1" font-weight="700" letter-spacing="0.9" fill="#94A3B8">FOUNDING ASSOCIATIONS · IDTA CO-FOUNDERS {c_found}</text>

      <!-- ZVEI badge card -->
      <rect x="582" y="659" width="90" height="52" rx="4.5" fill="#0E1C2E" stroke="#38BDF8" stroke-opacity="0.5" stroke-width="0.9"/>
      <rect x="590" y="667" width="8" height="8" rx="1.2" fill="#38BDF8"/>
      <text x="603" y="683" font-family="{FONT_DISPLAY}" font-size="18" font-weight="700" letter-spacing="1.2" fill="#F8FAFC">ZVEI</text>
      <text x="627" y="696" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.4" font-weight="600" fill="#93C5FD">Electro &amp; Digital</text>
      <text x="627" y="706" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#64748B">DPP4.0 · PCF</text>

      <!-- VDMA badge card -->
      <rect x="680" y="659" width="96" height="52" rx="4.5" fill="#0E1C2E" stroke="#F59E0B" stroke-opacity="0.52" stroke-width="0.9"/>
      <!-- Signature VDMA multi-arc amber fan -->
      <g transform="translate(693,679)" fill="none" stroke="#F59E0B" stroke-width="1.4">
        <path d="M-4,-8 A10,10 0 0,0 -4,6"/>
        <path d="M-1,-6 A7,7 0 0,0 -1,4" stroke-opacity="0.8"/>
        <path d="M2,-4 A4,4 0 0,0 2,2" stroke-opacity="0.6"/>
      </g>
      <text x="701" y="683" font-family="{FONT_DISPLAY}" font-size="18" font-weight="700" letter-spacing="0.9" fill="#F8FAFC">VDMA</text>
      <text x="728" y="696" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.4" font-weight="600" fill="#FCD34D">Machinery &amp; umati</text>
      <text x="728" y="706" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#64748B">OPC UA CS lead</text>

      <!-- Bitkom badge card -->
      <rect x="784" y="659" width="96" height="52" rx="4.5" fill="#0E1C2E" stroke="#22D3EE" stroke-opacity="0.5" stroke-width="0.9"/>
      <text x="832" y="683" text-anchor="middle" font-family="{FONT_SANS}" font-size="16" font-weight="800" letter-spacing="-0.2"><tspan fill="#38BDF8">bit</tspan><tspan fill="#F8FAFC">kom</tspan></text>
      <text x="832" y="696" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.4" font-weight="600" fill="#67E8F9">Digital &amp; Cloud</text>
      <text x="832" y="706" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#64748B">IT · Software</text>

      <text x="731" y="726" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.9" fill="#CBD5E1">+ 20 founding companies  ·  SCI 4.0  ·  LNI 4.0</text>

      <!-- Thick glowing cyan governance arrow into central IDTA hub -->
      <path d="M892,684 L919,684 L919,679 L930,686 L919,693 L919,688 L892,688 Z" fill="#22D3EE" filter="url(#glowSm)"/>
      <path d="M892,684 L919,684 L919,679 L930,686 L919,693 L919,688 L892,688 Z" fill="#ECFEFF" fill-opacity="0.85"/>

      <!-- RIGHT RECESSED WING: Iconic Precision Suspension Bridge -->
      <rect x="1128" y="638" width="246" height="96" rx="7" fill="#07111C" fill-opacity="0.94" stroke="#475569" stroke-width="1.1"/>
      <text x="1251" y="651" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" letter-spacing="0.9" fill="#67E8F9">I4AAS INTEROPERABILITY BRIDGE</text>
      {draw_suspension_bridge(1136, 1366, 709, 49.0)}
      <text x="1251" y="728" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.8" fill="#CBD5E1">OPC 30270 (I4AAS) {c_i4aas} · Companion Specs</text>

      <!-- Bidirectional glow stub linking Bridge deck to OPC Foundation station -->
      <line x1="1366" y1="708" x2="1388" y2="708" stroke="#67E8F9" stroke-width="2.6"/>
      <polygon points="1390,708 1383,704 1383,712" fill="#ECFEFF"/>

      <!-- OPC FOUNDATION DOCKING STATION (far right of Layer 2) -->
      <g id="opc-station">
        <rect x="1390" y="640" width="166" height="104" rx="7" fill="#0A1828" stroke="#38BDF8" stroke-opacity="0.72" stroke-width="1.25"/>
        <!-- Clean geometric vector OPC UA emblem (fixing v1's shattered burst!) -->
        <g transform="translate(1414,664)">
          <circle cx="0" cy="0" r="12" fill="#082F49" stroke="#38BDF8" stroke-width="1.2"/>
          <ellipse cx="0" cy="0" rx="11.5" ry="5.2" fill="none" stroke="#7DD3FC" stroke-width="0.9"/>
          <ellipse cx="0" cy="0" rx="5.2" ry="11.5" fill="none" stroke="#7DD3FC" stroke-width="0.9"/>
          <circle cx="0" cy="0" r="2.8" fill="#ECFEFF"/>
          <circle cx="-8.5" cy="0" r="1.5" fill="#22D3EE"/>
          <circle cx="8.5" cy="0" r="1.5" fill="#22D3EE"/>
        </g>
        <text x="1433" y="663" font-family="{FONT_DISPLAY}" font-size="14.5" font-weight="700" letter-spacing="0.4" fill="#F8FAFC">OPC Foundation</text>
        <text x="1433" y="675" font-family="{FONT_MONO}" font-size="6.7" fill="#7DD3FC">OPC UA · IEC 62541 {c_opc}</text>
        <line x1="1401" y1="684" x2="1545" y2="684" stroke="#1E3A5F" stroke-width="0.8"/>
        <text x="1402" y="698" font-family="{FONT_MONO}" font-size="7.1" font-weight="600" fill="#E2E8F0">▸ OPC 30270 (I4AAS) {c_i4aas}</text>
        <text x="1402" y="711" font-family="{FONT_MONO}" font-size="7.1" font-weight="600" fill="#E2E8F0">▸ OPC UA FX <tspan font-weight="400" fill="#94A3B8">(Field eXch.)</tspan> {c_opcfx}</text>
        <rect x="1399" y="719" width="148" height="17" rx="3.5" fill="#0F2942" stroke="#22D3EE" stroke-opacity="0.55" stroke-width="0.75"/>
        <text x="1473" y="730.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="7.1" font-weight="700" font-style="italic" fill="#A5F3FC">Modeling, Security &amp; Transport</text>
      </g>

      <!-- CENTRAL STEPPED CIRCULAR REACTOR HUB + FLOATING AAS v3.2 CORE CRYSTAL -->
      <ellipse cx="{CX:.0f}" cy="689" rx="98" ry="30" fill="#0F1D2E" stroke="#64748B" stroke-width="1.3"/>
      <ellipse cx="{CX:.0f}" cy="686" rx="84" ry="24" fill="#0A2436" stroke="#22D3EE" stroke-opacity="0.75" stroke-width="1.4"/>
      <ellipse cx="{CX:.0f}" cy="684" rx="64" ry="17" fill="#083344" stroke="#67E8F9" stroke-width="1.1"/>
      <ellipse cx="{CX:.0f}" cy="683" rx="44" ry="11" fill="#14E0D4" fill-opacity="0.28" filter="url(#glowSm)"/>

      {draw_aas_crystal(CX, 660, 31.0)}

      <!-- Explicit floating AAS v3.2 Core label (fixing v1's unlabeled cube!) -->
      <rect x="{CX - 102:.0f}" y="625" width="76" height="22" rx="4" fill="#062231" stroke="#67E8F9" stroke-width="1.05"/>
      <text x="{CX - 64:.0f}" y="635.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.9" font-weight="700" fill="#ECFEFF">AAS v3.2</text>
      <text x="{CX - 64:.0f}" y="643.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" fill="#67E8F9">IDTA-01001 {c_aas}</text>
      <line x1="{CX - 26:.0f}" y1="638" x2="{CX - 14:.0f}" y2="646" stroke="#67E8F9" stroke-width="1.0"/>

      <!-- Front Navy Machined IDTA Nameplate Plaque -->
      <rect x="{CX - 94:.0f}" y="704" width="188" height="46" rx="5.5" fill="url(#idtaPlaque)" stroke="#38BDF8" stroke-width="1.35"/>
      <!-- Radial iris IDTA stylized motif -->
      <g transform="translate({CX - 70:.0f},724)">
        <circle cx="0" cy="0" r="11" fill="#0B2E59" stroke="#60A5FA" stroke-width="1.1"/>
        {"".join(f'<line x1="{3.5*math.cos(math.radians(a)):.1f}" y1="{3.5*math.sin(math.radians(a)):.1f}" x2="{9.5*math.cos(math.radians(a)):.1f}" y2="{9.5*math.sin(math.radians(a)):.1f}" stroke="#7CFDF4" stroke-width="1.1"/>' for a in range(0, 360, 36))}
        <circle cx="0" cy="0" r="3.2" fill="#ECFEFF"/>
      </g>
      <text x="{CX - 52:.0f}" y="724" font-family="{FONT_DISPLAY}" font-size="20.5" font-weight="700" letter-spacing="1.6" fill="#FFFFFF">IDTA <tspan font-family="{FONT_MONO}" font-size="7.4" font-weight="500" fill="#7DD3FC">{c_idta}</tspan></text>
      <text x="{CX - 52:.0f}" y="734" font-family="{FONT_SANS}" font-size="6.8" font-weight="600" fill="#BAE6FD">Industrial Digital Twin Association</text>
      <text x="{CX:.0f}" y="745" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.4" fill="#93C5FD">est. 2020 · 142 members + 17 partners</text>

      <!-- Upward subtle curved arcs feeding Layer 3 Highway -->
      <path d="M{CX - 110:.0f},634 Q{CX - 155:.0f},612 {CX - 190:.0f},598" fill="none" stroke="#14E0D4" stroke-opacity="0.55" stroke-width="1.35" stroke-dasharray="3,2.5"/>
      <polygon points="{CX - 192:.0f},596 {CX - 184:.0f},597 {CX - 188:.0f},603" fill="#67E8F9"/>
      <path d="M{CX + 110:.0f},634 Q{CX + 155:.0f},612 {CX + 190:.0f},598" fill="none" stroke="#14E0D4" stroke-opacity="0.55" stroke-width="1.35" stroke-dasharray="3,2.5"/>
      <polygon points="{CX + 192:.0f},596 {CX + 184:.0f},597 {CX + 188:.0f},603" fill="#67E8F9"/>
    </g>"""

    # -----------------------------------------------------------------------
    # Layer 3 — Sovereign Dataspace Highway (Manufacturing-X & X-Ecosystem)
    # -----------------------------------------------------------------------
    c_mx = c("mx-bmwe-program")
    c_edc = c("tool-edc")
    c_dsp = c("bb-dsp-spec")
    c_dcp = c("bb-dcp-spec")
    c_idsa = c("bb-idsa")
    c_gaiax = c("bb-gaia-x")
    c_trx = c("tool-tractusx-dtr")
    c_catena = c("ds-catena-x")
    c_factory = c("ds-factory-x")
    c_aero = c("ds-aerospace-x")
    c_energy = c("ds-energy-data-x")
    c_hcdp = c("ds-hcdp")
    c_mds = c("ds-mds")
    c_rox = c("ds-rox")
    c_furn = c("ds-furniture-x")
    c_tx = c("ds-transfer-x")

    l3_slab = chamfer_slab(
        cx=CX,
        y_top=404,
        y_mid=490,
        y_bot=566,
        w_back=892,
        w_mid=1016,
        w_front=886,
        thickness=28,
        top_fill="url(#l3GlassGrad)",
        left_bevel_fill="#072834",
        front_fill="url(#l3FrontGrad)",
        right_bevel_fill="#06202B",
        edge_stroke="#14E0D4",
        edge_opacity=0.92,
        edge_width=1.7,
    )

    # Procedural glowing triangulated wireframe glass lattice on Layer 3 deck
    mesh_elems = []
    mesh_pts = [
        (560, 488), (618, 434), (696, 420), (776, 444), (848, 420), (938, 432), (992, 466),
        (1060, 466), (1114, 432), (1204, 420), (1276, 444), (1356, 420), (1434, 434), (1492, 488),
        (606, 534), (710, 502), (796, 540), (904, 500), (976, 538),
        (1076, 538), (1148, 500), (1256, 540), (1342, 502), (1446, 534),
    ]
    for i, (ax, ay) in enumerate(mesh_pts):
        for j in range(i + 1, len(mesh_pts)):
            bx, by = mesh_pts[j]
            dist = math.hypot(ax - bx, ay - by)
            if 55 < dist < 138 and not (ax < CX - 10 and bx > CX + 10):
                mesh_elems.append(
                    f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#14E0D4" stroke-opacity="0.18" stroke-width="0.75"/>'
                )
        mesh_elems.append(
            f'<circle cx="{ax}" cy="{ay}" r="1.6" fill="#67E8F9" fill-opacity="0.48"/>'
        )

    # Signature elevated cylindrical metallic pipelines connecting the 4 primary hubs
    pipe_paths = [
        "M 642,468 L 760,468 Q 780,468 796,468 L 866,468",
        "M 866,468 L 966,468 Q 982,468 994,478 L 1058,478 Q 1070,468 1086,468 L 1186,468",
        "M 1186,468 L 1410,468",
        "M 642,468 Q 674,438 746,438 L 814,438 Q 842,438 866,456",
        "M 1410,468 Q 1378,438 1306,438 L 1238,438 Q 1210,438 1186,456",
    ]
    pipes_svg = []
    for d in pipe_paths:
        pipes_svg.extend([
            f'<path d="{d}" fill="none" stroke="#031219" stroke-width="11" stroke-linecap="round"/>',
            f'<path d="{d}" fill="none" stroke="#334155" stroke-width="8.5" stroke-linecap="round"/>',
            f'<path d="{d}" fill="none" stroke="#64748B" stroke-width="5.2" stroke-linecap="round"/>',
            f'<path d="{d}" fill="none" stroke="#A5F3FC" stroke-opacity="0.72" stroke-width="1.6" stroke-linecap="round"/>',
        ])

    # 4 Primary Iconic Glowing Pedestal Hubs
    flagship_hubs = [
        {
            "x": 642, "y": 466, "icon": "car", "title": "Catena-X / Cofinity-X",
            "cit": c_catena, "sub": "Automotive · LIVE · 1,069 orgs",
            "maturity": "production", "ring": "#22C55E", "orb": "#064E3B", "glow": "#4ADE80",
            "badge": "LIVE",
        },
        {
            "x": 866, "y": 466, "icon": "robot", "title": "Factory-X",
            "cit": c_factory, "sub": "Production · ~€153M · Jun '26",
            "maturity": "completed", "ring": "#CBD5E1", "orb": "#083344", "glow": "#67E8F9",
            "badge": "ENDED",
        },
        {
            "x": 1186, "y": 466, "icon": "turbine", "title": "Aerospace-X",
            "cit": c_aero, "sub": "Aviation · ~€56M · Jun '26",
            "maturity": "completed", "ring": "#CBD5E1", "orb": "#0C2D48", "glow": "#7DD3FC",
            "badge": "ENDED",
        },
        {
            "x": 1410, "y": 466, "icon": "pylon", "title": "energy data-X",
            "cit": c_energy, "sub": "Power Grid · ~€9.5M · Sep '26",
            "maturity": "completed", "ring": "#CBD5E1", "orb": "#0B2942", "glow": "#7DD3FC",
            "badge": "ENDED",
        },
    ]

    hubs_svg = []
    for hb in flagship_hubs:
        hx, hy = hb["x"], hb["y"]
        is_live = hb["maturity"] == "production"
        pulse = (
            f'<ellipse cx="{hx}" cy="{hy + 14}" rx="42" ry="13.5" fill="none" stroke="#22C55E" stroke-opacity="0.45" stroke-width="2.2" filter="url(#glowSm)"/>'
            if is_live
            else ""
        )
        hubs_svg.append(f"""
        <g>
          {pulse}
          <!-- Circular metallic isometric pedestal pad -->
          <ellipse cx="{hx}" cy="{hy + 15}" rx="34" ry="10.8" fill="#061722" stroke="#475569" stroke-width="1.2"/>
          <ellipse cx="{hx}" cy="{hy + 12}" rx="30" ry="9.2" fill="#0B2A3A" stroke="{hb['ring']}" stroke-width="{"2.1" if is_live else "1.3"}"/>
          <!-- Glowing glass sphere orb -->
          <circle cx="{hx}" cy="{hy - 2}" r="20.5" fill="{hb['orb']}" fill-opacity="0.92" stroke="{hb['glow']}" stroke-width="{"2.1" if is_live else "1.5"}"/>
          <circle cx="{hx}" cy="{hy - 2}" r="23.5" fill="none" stroke="{hb['ring']}" stroke-opacity="{"0.85" if is_live else "0.52"}" stroke-width="{"1.6" if is_live else "1.0"}" {"" if is_live else 'stroke-dasharray="4,2.5"'}/>
          <ellipse cx="{hx - 5}" cy="{hy - 11}" rx="7.5" ry="3.5" fill="#FFFFFF" fill-opacity="0.16"/>
          {draw_hub_icon(hb['icon'], hx, hy - 2, hb['glow'])}
          <!-- Label plaque cleanly positioned beneath pad -->
          <rect x="{hx - 82}" y="{hy + 22}" width="164" height="27" rx="4" fill="#061622" fill-opacity="0.92" stroke="{hb['ring']}" stroke-opacity="{"0.85" if is_live else "0.48"}" stroke-width="0.9"/>
          {draw_maturity_glyph(hb['maturity'], hx - 71, hy + 32, 3.4)}
          <text x="{hx - 62}" y="{hy + 34.5}" font-family="{FONT_SANS}" font-size="9.0" font-weight="700" fill="#F8FAFC">{esc(hb['title'])} <tspan font-family="{FONT_MONO}" font-size="6.4" font-weight="500" fill="#38BDF8">{hb['cit']}</tspan></text>
          <text x="{hx}" y="{hy + 44.5}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.5" fill="{"#86EFAC" if is_live else "#BAE6FD"}">{esc(hb['sub'])}</text>
        </g>""")

    # Secondary Sectoral Dataspace Pill-Hubs with explicit Maturity Rings
    # Transfer-X accompanies these sector dataspaces as a Layer 4 SME hub.
    ds_shown_count = len(flagship_hubs) + 11
    ds_remaining = ds_total - ds_shown_count

    def draw_ds_pill_row(pills: list[tuple[str, str, str | None]], y: float, x_left: float, x_right: float) -> str:
        # Compute widths & center within [x_left, x_right]
        specs = []
        for mat, label, extra in pills:
            w = 18 + len(label) * 4.95 + (len(extra) * 4.0 + 4 if extra else 0)
            specs.append((mat, label, extra, w))
        gap = 6.0
        total_w = sum(s[3] for s in specs) + gap * (len(specs) - 1)
        x = x_left + (x_right - x_left - total_w) / 2.0
        out = []
        for mat, label, extra, w in specs:
            if mat == "more":
                out.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="17.5" rx="3.5" '
                    f'fill="#061D29" fill-opacity="0.7" stroke="#14E0D4" stroke-opacity="0.55" '
                    f'stroke-width="0.75" stroke-dasharray="2.5,2"/>'
                    f'<text x="{x + w/2:.1f}" y="{y + 11.7:.1f}" text-anchor="middle" '
                    f'font-family="{FONT_MONO}" font-size="6.7" fill="#5EEAD4">{esc(label)}</text>'
                )
            else:
                bc = {
                    "production": "#22C55E",
                    "pilot-lighthouse": "#FBBF24",
                    "funded-consortium": "#38BDF8",
                    "completed": "#94A3B8",
                }[mat]
                out.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="17.5" rx="3.5" '
                    f'fill="#071B28" fill-opacity="0.92" stroke="{bc}" stroke-opacity="0.68" stroke-width="0.8"/>'
                )
                out.append(draw_maturity_glyph(mat, x + 9.0, y + 8.7, 3.0))
                txt = esc(label)
                if extra:
                    txt += f' <tspan font-family="{FONT_MONO}" font-size="6.0" fill="#7DD3FC">{esc(extra)}</tspan>'
                out.append(
                    f'<text x="{x + 15.5:.1f}" y="{y + 11.8:.1f}" font-family="{FONT_SANS}" '
                    f'font-size="7.6" font-weight="600" fill="#F1F5F9">{txt}</text>'
                )
            x += w + gap
        return "\n".join(out)

    l3_sec_svg = "\n".join([
        # Left of Digital Thread (x: 560 .. 994)
        draw_ds_pill_row([
            ("production", "HCDP", f"MedTech {c_hcdp}"),
            ("production", "MDS", f"Mobility {c_mds}"),
            ("funded-consortium", "RoX", f"€52M AI Robotics {c_rox}"),
        ], 521, 558, 994),
        draw_ds_pill_row([
            ("completed", "Semiconductor-X", "~€30M"),
            ("completed", "Chem-X", None),
            ("completed", "Robot-X", "SME"),
            ("completed", "SCALE-MX", None),
        ], 542, 578, 994),
        # Right of Digital Thread (x: 1058 .. 1492)
        draw_ds_pill_row([
            ("funded-consortium", "Construct-X", None),
            ("pilot-lighthouse", "Furniture-X", c_furn),
            ("pilot-lighthouse", "Process-X", None),
            ("completed", "Battery Pass", "€12M"),
        ], 521, 1058, 1494),
        draw_ds_pill_row([
            ("completed", "Transfer-X", f"L4 SME hub {c_tx}"),
            ("more", f"+{ds_remaining} of {ds_total} L3 sectors in atlas", None),
        ], 542, 1058, 1474),
    ])

    l3_svg = f"""
    <g id="layer-3-dataspace">
      {l3_slab}
      <!-- Triangulated bioluminescent wireframe glass lattice -->
      <g clip-path="url(#l3Clip)">
        {"".join(mesh_elems)}
      </g>
      <!-- Top deck header (cleanly stops left of central Digital Thread beam!) & inline Maturity Legend (C-02) -->
      <text x="598" y="420" font-family="{FONT_MONO}" font-size="7.25" font-weight="700" letter-spacing="0.7" fill="#99F6E4">LAYER 3 · SOVEREIGN DATASPACE HIGHWAY · MX {c_mx}</text>
      <!-- Inline Maturity Legend Pill -->
      <rect x="1086" y="408.5" width="366" height="16.5" rx="3.5" fill="#04151F" fill-opacity="0.88" stroke="#14E0D4" stroke-opacity="0.45" stroke-width="0.7"/>
      {draw_maturity_glyph("production", 1097, 416.8, 3.0)}
      <text x="1104" y="419.5" font-family="{FONT_MONO}" font-size="6.4" fill="#86EFAC">Production (Live)</text>
      {draw_maturity_glyph("pilot-lighthouse", 1184, 416.8, 3.0)}
      <text x="1191" y="419.5" font-family="{FONT_MONO}" font-size="6.4" fill="#FDE68A">Pilot / Lighthouse</text>
      {draw_maturity_glyph("funded-consortium", 1277, 416.8, 3.0)}
      <text x="1284" y="419.5" font-family="{FONT_MONO}" font-size="6.4" fill="#7DD3FC">Funded Consortium</text>
      {draw_maturity_glyph("completed", 1368, 416.8, 3.0)}
      <text x="1375" y="419.5" font-family="{FONT_MONO}" font-size="6.4" fill="#E2E8F0">Concluded ('26)</text>

      <!-- Elevated metallic cylindrical data pipes -->
      {"".join(pipes_svg)}

      <!-- Primary 4 glowing pedestal hubs -->
      {"".join(hubs_svg)}

      <!-- Secondary sectoral dataspace pill-hubs -->
      {l3_sec_svg}

      <!-- Front Machined Bevel Protocol Backbone Ribbon (single unified non-duplicated rim!) -->
      <text x="{CX:.0f}" y="583.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" letter-spacing="0.4" fill="#ECFEFF">
        <tspan fill="#2DD4A0">PROTOCOL BACKBONE:</tspan>  Eclipse EDC {c_edc}  ·  DSP <tspan font-weight="500" fill="#BAE6FD">(ISO/IEC DIS 26450)</tspan> {c_dsp}  ·  DCP <tspan font-weight="500" fill="#BAE6FD">(DIS 26451)</tspan> {c_dcp}  ·  IDSA {c_idsa}  ·  Gaia-X 3.0 {c_gaiax}  ·  Tractus-X {c_trx}
      </text>
    </g>"""

    # -----------------------------------------------------------------------
    # Upper Continuous Vertical DIGITAL THREAD Spine (true 3D occlusion behind L3 front lip!)
    # -----------------------------------------------------------------------
    digital_thread_upper = f"""
    <g id="digital-thread-spine">
      <!-- Segment below Layer 3 front bevel skirt (L2 Crystal -> underside of L3) -->
      <rect x="{CX - 20:.0f}" y="594" width="40" height="40" fill="#14E0D4" fill-opacity="0.12" filter="url(#glowSm)"/>
      <rect x="{CX - 12:.0f}" y="594" width="24" height="40" fill="url(#threadBeam)" fill-opacity="0.9"/>
      <line x1="{CX - 12:.0f}" y1="594" x2="{CX - 12:.0f}" y2="634" stroke="#67E8F9" stroke-width="0.9" stroke-opacity="0.85"/>
      <line x1="{CX + 12:.0f}" y1="594" x2="{CX + 12:.0f}" y2="634" stroke="#67E8F9" stroke-width="0.9" stroke-opacity="0.85"/>

      <!-- Segment rising through Layer 3 glass deck up into Layer 4 (stops cleanly at L3 front rim y=566!) -->
      <rect x="{CX - 22:.0f}" y="332" width="44" height="234" fill="#14E0D4" fill-opacity="0.11" filter="url(#glowMd)"/>
      <rect x="{CX - 12:.0f}" y="332" width="24" height="234" fill="url(#threadBeam)" fill-opacity="0.88"/>
      <line x1="{CX - 12:.0f}" y1="332" x2="{CX - 12:.0f}" y2="566" stroke="#67E8F9" stroke-width="0.9" stroke-opacity="0.82"/>
      <line x1="{CX + 12:.0f}" y1="332" x2="{CX + 12:.0f}" y2="566" stroke="#67E8F9" stroke-width="0.9" stroke-opacity="0.82"/>
      <!-- Glowing collar seams entering & exiting Layer 3 glass deck -->
      <ellipse cx="{CX:.0f}" cy="404" rx="22" ry="6" fill="#062231" stroke="#67E8F9" stroke-width="1.2"/>
      <ellipse cx="{CX:.0f}" cy="563" rx="20" ry="5" fill="#062231" stroke="#67E8F9" stroke-width="1.1"/>
      <!-- Crisp dark backing badge for readable vertical label -->
      <rect x="{CX - 8.5:.0f}" y="422" width="17" height="128" rx="3" fill="#041521" fill-opacity="0.78"/>
      <text x="{CX + 2.6:.0f}" y="486" text-anchor="middle" transform="rotate(-90 {CX + 2.6:.0f} 486)"
            font-family="{FONT_MONO}" font-size="6.95" font-weight="700" letter-spacing="0.8" fill="#ECFEFF">DIGITAL THREAD · IEC 62890</text>
      <!-- Upward arrow head entering Layer 4 -->
      <polygon points="{CX:.0f},326 {CX - 10:.0f},340 {CX + 10:.0f},340" fill="#7CFDF4"/>
    </g>"""

    # -----------------------------------------------------------------------
    # Layer 4 — Ecosystem & Applications ("The City" — 3 Districts + Integrators)
    # -----------------------------------------------------------------------
    c_cum = c("enabler-cumulocity-mbo")
    c_sag = c("enabler-software-ag-breakup")
    c_twin = c("enabler-twinsity")
    c_acc = c("enabler-accenture")
    c_indapp = c("enabler-industryapps")

    # Helper for each isometric district card + skyline
    d_centers = [682.0, 1026.0, 1370.0]

    # Skyline 4a: Research Engine (Emerald jade glass towers — peaks strictly below y=184 so title stays 100% clear!)
    sky_4a = "\n".join([
        iso_box(608, 244, 18, 17, 29, top_fill="#34D399", left_fill="#0D4F3E", right_fill="#073128", stroke="#6EE7B7", win_color="#A7F3D0"),
        iso_box(646, 242, 19, 18, 36, top_fill="#2DD4A0", left_fill="#0F5A46", right_fill="#09382D", stroke="#6EE7B7", win_color="#A7F3D0"),
        iso_box(686, 241, 21, 20, 41, top_fill="#6EE7B7", left_fill="#126B53", right_fill="#0A4033", stroke="#A7F3D0", win_color="#D1FAE5"),
        iso_box(726, 242, 19, 18, 35, top_fill="#2DD4A0", left_fill="#0E5643", right_fill="#08352A", stroke="#6EE7B7", win_color="#A7F3D0"),
        iso_box(760, 244, 17, 16, 27, top_fill="#10B981", left_fill="#0C493A", right_fill="#072D25", stroke="#6EE7B7", win_color="#A7F3D0"),
        # Foreground low academic campus pavilion blocks
        iso_box(628, 247, 14, 13, 15, top_fill="#34D399", left_fill="#0B4134", right_fill="#062820", stroke="#6EE7B7", win_color="#A7F3D0"),
        iso_box(708, 247, 15, 14, 17, top_fill="#34D399", left_fill="#0D4C3C", right_fill="#082F26", stroke="#6EE7B7", win_color="#A7F3D0"),
        # Sleek rooftop spire cleanly below subtitle
        '<line x1="686" y1="181" x2="686" y2="191" stroke="#A7F3D0" stroke-width="1.1"/>',
        '<circle cx="686" cy="180.5" r="1.5" fill="#D1FAE5"/>',
    ])

    # Skyline 4b: OT Adopters · Hardware (Copper-amber industrial factories & R&D halls)
    sky_4b = "\n".join([
        iso_box(942, 244, 19, 17, 25, top_fill="#FBBF24", left_fill="#6B3F09", right_fill="#422505", stroke="#FDE68A", win_color="#FEF3C7"),
        iso_box(980, 242, 20, 18, 33, top_fill="#F59E0B", left_fill="#78470A", right_fill="#4B2B06", stroke="#FCD34D", win_color="#FEF3C7"),
        iso_box(1020, 241, 22, 20, 39, top_fill="#FDE68A", left_fill="#8A520B", right_fill="#573207", stroke="#FEF3C7", win_color="#FFFBEB"),
        iso_box(1060, 242, 20, 18, 32, top_fill="#F59E0B", left_fill="#754509", right_fill="#4A2A06", stroke="#FCD34D", win_color="#FEF3C7"),
        iso_box(1096, 244, 19, 16, 22, top_fill="#D97706", left_fill="#5E3608", right_fill="#3B2004", stroke="#FCD34D", win_color="#FEF3C7"),
        # Industrial sawtooth-style low production hall front-left
        iso_box(962, 247, 15, 14, 14, top_fill="#FBBF24", left_fill="#5C3608", right_fill="#381F04", stroke="#FDE68A", win_color="#FEF3C7"),
        iso_box(1042, 247, 16, 14, 16, top_fill="#FBBF24", left_fill="#663C08", right_fill="#3E2305", stroke="#FDE68A", win_color="#FEF3C7"),
        # Floating valid-geometry IEC 61406 Digital Nameplate QR callout with crisp dark pill backing!
        '<path d="M1098,219 Q1112,202 1126,198" fill="none" stroke="#FBBF24" stroke-width="1.15" stroke-dasharray="2.5,2"/>',
        '<circle cx="1098" cy="219" r="2.1" fill="#FDE68A"/>',
        draw_qr_iec61406(1122, 168),
        '<rect x="1113" y="211" width="58" height="19" rx="3" fill="#171005" fill-opacity="0.94" stroke="#FBBF24" stroke-opacity="0.7" stroke-width="0.65"/>',
        f'<text x="1142" y="219.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#FDE68A">IEC 61406 {c_61406}</text>',
        f'<text x="1142" y="226.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.9" fill="#FCD34D">Siemens Nameplate</text>',
    ])

    # Skyline 4c: IT Enablers · Software (Luminous indigo-violet tapered skyscrapers)
    sky_4c = "\n".join([
        iso_box(1294, 244, 18, 16, 30, top_fill="#C4B5FD", left_fill="#3B256B", right_fill="#241545", stroke="#DDD6FE", win_color="#EDE9FE"),
        iso_box(1332, 242, 19, 17, 37, top_fill="#A78BFA", left_fill="#432B7A", right_fill="#28184F", stroke="#DDD6FE", win_color="#EDE9FE", taper=0.14),
        iso_box(1372, 241, 22, 20, 44, top_fill="#DDD6FE", left_fill="#4C308C", right_fill="#2F1C5C", stroke="#EDE9FE", win_color="#F5F3FF", taper=0.22),
        iso_box(1412, 242, 19, 17, 36, top_fill="#A78BFA", left_fill="#402875", right_fill="#27174B", stroke="#DDD6FE", win_color="#EDE9FE", taper=0.10),
        iso_box(1446, 244, 17, 16, 28, top_fill="#8B5CF6", left_fill="#362163", right_fill="#20133D", stroke="#C4B5FD", win_color="#EDE9FE"),
        iso_box(1316, 247, 14, 13, 15, top_fill="#C4B5FD", left_fill="#331F5C", right_fill="#1E1238", stroke="#DDD6FE", win_color="#EDE9FE"),
        iso_box(1395, 247, 15, 14, 17, top_fill="#C4B5FD", left_fill="#382366", right_fill="#221440", stroke="#DDD6FE", win_color="#EDE9FE"),
        '<line x1="1372" y1="180" x2="1372" y2="190" stroke="#EDE9FE" stroke-width="1.1"/>',
        '<circle cx="1372" cy="179.5" r="1.5" fill="#F5F3FF"/>',
    ])

    # Entity lists (strictly synced to canonical counts!)
    res_items: list[tuple[str, str | None]] = [
        ("Fraunhofer IOSB", "FA³ST"),
        ("Fraunhofer IESE", "BaSyx"),
        ("Fraunhofer ISST", "IDS/EDC"),
        ("Fraunhofer IPA", None),
        ("RWTH Aachen", "IoP"),
        ("Uni Stuttgart", "ARENA2036"),
        ("TU Munich", None),
        ("TU Dresden", None),
        ("SmartFactory-KL", None),
        ("DFKI", None),
        (f"+{res_total - 10} in repo", None),
    ]
    ot_items: list[tuple[str, str | None]] = [
        ("Festo", None),
        ("Lenze", None),
        ("Phoenix Contact", None),
        ("SICK", None),
        ("HARTING", None),
        ("TRUMPF", None),
        ("Bosch", "OT+IT"),
        ("Siemens", "OT+IT"),
        ("Endress+Hauser", None),
        ("WAGO", None),
        ("Weidmüller", None),
        ("Rittal", None),
        ("BMW Group", None),
        ("Airbus", None),
        (f"+{ot_total - 14} in repo", None),
    ]
    # 12 unique it-enablers IDs shown as chips (+ Siemens Xcelerator cross-role tag from ot-adopters) -> 23 - 12 = +11 in repo!
    it_items: list[tuple[str, str | None]] = [
        ("SAP", None),
        ("Microsoft", None),
        ("Siemens Xcelerator", "dual"),
        ("Bosch Digital", "dual"),
        ("XITASO", "Mnestix"),
        ("Cumulocity", f"ex-SAG {c_cum}"),
        ("Tomorrow Things", None),
        ("CONWEAVER", None),
        ("Neoception", None),
        ("sovity", None),
        ("Cofinity-X", None),
        ("T-Systems", None),
        ("EPLAN", None),
        (f"+{it_total - 12} in repo", None),
    ]

    def build_district_platform(
        cx: float,
        title: str,
        subtitle: str,
        accent: str,
        top_fill: str,
        front_fill: str,
        skyline_svg: str,
        chips: list[tuple[str, str | None]],
        chip_bg: str,
        sub_color: str,
        extra_note: str | None = None,
    ) -> str:
        slab = chamfer_slab(
            cx=cx,
            y_top=224,
            y_mid=252,
            y_bot=328,
            w_back=256,
            w_mid=324,
            w_front=304,
            thickness=13,
            top_fill=top_fill,
            left_bevel_fill="#0B131E",
            front_fill=front_fill,
            right_bevel_fill="#070D16",
            edge_stroke=accent,
            edge_opacity=0.88,
            edge_width=1.45,
        )
        chips_html = draw_chip_grid(
            items=chips,
            x_start=cx - 147,
            y_start=250.5,
            max_width=294,
            chip_h=15.3,
            gap_x=4.0,
            gap_y=3.1,
            bg=chip_bg,
            border=accent,
            text_color="#F8FAFC",
            sub_color=sub_color,
            font_size=7.65,
            sub_size=6.0,
            center_rows=True,
        )
        note_svg = ""
        if extra_note:
            note_svg = (
                f'<text x="{cx:.0f}" y="337.5" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="5.75" fill="#CBD5E1">{extra_note}</text>'
            )
        else:
            note_svg = (
                f'<text x="{cx:.0f}" y="337.5" text-anchor="middle" font-family="{FONT_MONO}" '
                f'font-size="6.4" font-weight="700" letter-spacing="1.0" fill="{accent}">{esc(title)}</text>'
            )
        return f"""
        <g>
          <!-- Floating District Header (all 3 districts balanced, crisp clearance above towers!) -->
          <text x="{cx:.0f}" y="164" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="14.5" font-weight="700" letter-spacing="1.1" fill="{accent}">{esc(title)}</text>
          <text x="{cx:.0f}" y="174.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.6" fill="#94A3B8">{esc(subtitle)}</text>
          {slab}
          <!-- Isometric Architectural Skyline -->
          {skyline_svg}
          <!-- Frosted dark-glass tray keeping entity chips ultra-legible with generous padding -->
          <rect x="{cx - 151:.0f}" y="246" width="302" height="79" rx="5" fill="#060D17" fill-opacity="0.88" stroke="{accent}" stroke-opacity="0.4" stroke-width="0.75"/>
          {chips_html}
          {note_svg}
        </g>"""

    l4_svg = f"""
    <g id="layer-4-ecosystem">
      <text x="{CX:.0f}" y="135" text-anchor="middle" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" letter-spacing="1.15" fill="#CBD5E1">LAYER 4 · ECOSYSTEM &amp; APPLICATIONS — <tspan fill="#F8FAFC">{l4_total} VERIFIED ENTITIES</tspan> <tspan fill="#94A3B8">(FLAGSHIP SELECTION SHOWN)</tspan></text>

      <!-- Subtle bi-directional horizontal inter-district flow connectors (NO cryptic v1 '3'/'4' numbers!) -->
      <line x1="836" y1="288" x2="872" y2="288" stroke="#2DD4A0" stroke-width="1.8" stroke-opacity="0.78"/>
      <polygon points="873,288 866,284.5 866,291.5" fill="#2DD4A0"/>
      <rect x="837" y="271.5" width="34" height="11.5" rx="2.2" fill="#061D18" stroke="#2DD4A0" stroke-opacity="0.55" stroke-width="0.55"/>
      <text x="854" y="279.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#6EE7B7">R&amp;D→OT</text>

      <line x1="1180" y1="288" x2="1216" y2="288" stroke="#A78BFA" stroke-width="1.8" stroke-opacity="0.78"/>
      <polygon points="1179,288 1186,284.5 1186,291.5" fill="#A78BFA"/>
      <polygon points="1217,288 1210,284.5 1210,291.5" fill="#A78BFA"/>
      <rect x="1181" y="271.5" width="34" height="11.5" rx="2.2" fill="#170E2E" stroke="#A78BFA" stroke-opacity="0.55" stroke-width="0.55"/>
      <text x="1198" y="279.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#DDD6FE">IT↔OT</text>

      {build_district_platform(
          d_centers[0], "RESEARCH ENGINE", f"Academia & Testbeds · {res_total} in repo",
          "#2DD4A0", "url(#d4aTop)", "#0A2A24", sky_4a, res_items, "#092620", "#6EE7B7"
      )}
      {build_district_platform(
          d_centers[1], "OT ADOPTERS · HARDWARE", f"Industrial OEMs & Assets · {ot_total} in repo",
          "#F59E0B", "url(#d4bTop)", "#2A1A08", sky_4b, ot_items, "#241607", "#FDE68A"
      )}
      {build_district_platform(
          d_centers[2], "IT ENABLERS · SOFTWARE", f"Cloud, Platforms & AAS · {it_total} in repo",
          "#A78BFA", "url(#d4cTop)", "#1F1438", sky_4c, it_items, "#1A1130", "#DDD6FE",
          extra_note=f"*Software AG carved up 2024–25 {c_sag} · Twinsity: adj. 3D DT {c_twin}"
      )}

      <!-- Horizontal Lower Ribbon: System Integrators & Consultancies (C-05) + Global Reach (C-04) -->
      <rect x="526" y="349" width="1000" height="29" rx="5.5" fill="url(#siRibbonGrad)" stroke="#FB7185" stroke-opacity="0.78" stroke-width="1.05"/>
      <rect x="532" y="354" width="4" height="19" rx="1.5" fill="#FB7185"/>
      <text x="543" y="366.5" font-family="{FONT_MONO}" font-size="7.4" font-weight="700" letter-spacing="0.7" fill="#FDA4AF">SYSTEM INTEGRATORS &amp; CONSULTANCIES <tspan font-weight="500" fill="#CBD5E1">({si_total} · C-05):</tspan></text>
      {draw_chip_grid(
          [
              ("Accenture", c_acc), ("Capgemini", None), ("MHP", None),
              ("msg", None), ("BearingPoint", None), ("Deloitte", None),
          ],
          x_start=796, y_start=355.2, max_width=366, chip_h=16.5, gap_x=5.0, gap_y=2.0,
          bg="#2A111A", border="#FB7185", text_color="#FFE4E6", sub_color="#FDA4AF",
          font_size=7.6, sub_size=6.0, center_rows=False
      )}
      <line x1="1182" y1="354.5" x2="1182" y2="372.5" stroke="#475569" stroke-width="1.0"/>
      <text x="1192" y="366.5" font-family="{FONT_MONO}" font-size="7.0" font-weight="700" fill="#5EEAD4">GLOBAL REACH <tspan font-weight="500" fill="#94A3B8">(C-04):</tspan></text>
      <text x="1291" y="366.5" font-family="{FONT_SANS}" font-size="7.6" font-weight="600" fill="#F1F5F9">IndustryApps <tspan font-family="{FONT_MONO}" font-size="6.2" fill="#5EEAD4">(SG) {c_indapp}</tspan> · DTC · RRI <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#94A3B8">(JP)</tspan> · CESMII <tspan font-family="{FONT_MONO}" font-size="6.1" fill="#94A3B8">(US)</tspan></text>
    </g>"""

    # -----------------------------------------------------------------------
    # Elevated Emerald OPEN-SOURCE SPINE (C-03) + Conduits from Left Panel A
    # -----------------------------------------------------------------------
    c_edt = c("tool-eclipse-dt")
    oss_x = 498.0
    oss_spine_svg = f"""
    <g id="oss-spine">
      <!-- Vertical ambient emerald glow -->
      <rect x="{oss_x - 13:.0f}" y="186" width="26" height="692" rx="8" fill="#2DD4A0" fill-opacity="0.09" filter="url(#glowMd)"/>
      <!-- Structural double-rail emerald column -->
      <rect x="{oss_x - 8.5:.0f}" y="186" width="17" height="692" rx="4" fill="#06221C" stroke="#2DD4A0" stroke-width="1.35"/>
      <line x1="{oss_x - 4.5:.0f}" y1="194" x2="{oss_x - 4.5:.0f}" y2="870" stroke="#6EE7B7" stroke-opacity="0.35" stroke-width="0.8"/>
      <line x1="{oss_x + 4.5:.0f}" y1="194" x2="{oss_x + 4.5:.0f}" y2="870" stroke="#6EE7B7" stroke-opacity="0.35" stroke-width="0.8"/>
      <!-- Rotated crisp spine labels positioned clear of horizontal Red Thread pointers (y=478, 676, 860) -->
      <text x="{oss_x + 2.6:.0f}" y="332" text-anchor="middle" transform="rotate(-90 {oss_x + 2.6:.0f} 332)"
            font-family="{FONT_MONO}" font-size="6.8" font-weight="700" letter-spacing="1.0" fill="#6EE7B7">OPEN-SOURCE SPINE · ECLIPSE DIGITAL TWIN</text>
      <text x="{oss_x + 2.6:.0f}" y="768" text-anchor="middle" transform="rotate(-90 {oss_x + 2.6:.0f} 768)"
            font-family="{FONT_MONO}" font-size="6.6" font-weight="700" letter-spacing="0.9" fill="#A7F3D0">{total_tools} OSS REPOS · C-03 {c_edt}</text>
      <!-- Docking tap nodes into all 4 architectural layers -->
      {"".join(f'<line x1="{oss_x + 8.5:.0f}" y1="{ty}" x2="{tx}" y2="{ty}" stroke="#2DD4A0" stroke-width="1.6" stroke-dasharray="3,2"/><circle cx="{oss_x + 8.5:.0f}" cy="{ty}" r="2.8" fill="#6EE7B7"/><circle cx="{tx}" cy="{ty}" r="2.6" fill="#2DD4A0"/>' for ty, tx in [(274, 524), (492, 520), (686, 536), (854, 530)])}
      <!-- Top & bottom emerald bridge conduits from Left Panel A (routed ONLY through empty horizontal corridors — zero text crossing!) -->
      <path d="M342,388 L489,388" fill="none" stroke="#2DD4A0" stroke-width="1.35" stroke-dasharray="4,2.5"/>
      <polygon points="489,388 482,384.8 482,391.2" fill="#6EE7B7"/>
      <rect x="378" y="378.5" width="84" height="12.5" rx="2.5" fill="#051E19" stroke="#2DD4A0" stroke-opacity="0.55" stroke-width="0.6"/>
      <text x="420" y="387" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.6" font-weight="700" fill="#6EE7B7">TOOLKIT → SPINE</text>
      <path d="M342,608 L489,608" fill="none" stroke="#2DD4A0" stroke-width="1.15" stroke-dasharray="3,2.5" stroke-opacity="0.72"/>
      <polygon points="489,608 483,605.2 483,610.8" fill="#6EE7B7"/>
    </g>"""

    # -----------------------------------------------------------------------
    # Red Thread Storytelling Sequence (1 -> 2 -> 3 -> 4, bottom-to-top)
    # -----------------------------------------------------------------------
    rt_x = 368.0
    red_thread_steps = [
        (4, 212, "Step 4 · City", "Research, OT, IT &", "integrators build apps", "across all of Layer 4"),
        (3, 478, "Step 3 · Highway", "Manufacturing-X & DSP", "enable sovereign data", "exchange at scale"),
        (2, 676, "Step 2 · Core", "IDTA governs AAS v3.2", "so assets speak one", "semantic language"),
        (1, 860, "Start · Bedrock", "Industrie 4.0 policy,", "EU law & standards", "set the foundation"),
    ]
    rt_parts = [
        # Continuous glowing crimson spine linking 1 -> 2 -> 3 -> 4
        f'<line x1="{rt_x:.0f}" y1="860" x2="{rt_x:.0f}" y2="212" stroke="#EF4444" stroke-opacity="0.32" stroke-width="5.5" filter="url(#glowSm)"/>',
        f'<line x1="{rt_x:.0f}" y1="860" x2="{rt_x:.0f}" y2="212" stroke="#F87171" stroke-width="1.9"/>',
        # Vertical label rotated between 1 and 2
        f'<rect x="{rt_x - 7:.0f}" y="742" width="14" height="66" rx="2.5" fill="#1F0B10" stroke="#EF4444" stroke-opacity="0.65" stroke-width="0.6"/>',
        f'<text x="{rt_x + 2.4:.0f}" y="775" text-anchor="middle" transform="rotate(-90 {rt_x + 2.4:.0f} 775)" font-family="{FONT_MONO}" font-size="6.0" font-weight="700" letter-spacing="0.9" fill="#FCA5A5">RED THREAD</text>',
        # Step 4 horizontal collector bracket spanning ACROSS ALL 3 DISTRICTS + Integrators ribbon (fixes v1's mistake!)
        f'<path d="M{rt_x:.0f},198 L{rt_x:.0f},145 L1370,145" fill="none" stroke="#EF4444" stroke-width="1.65" stroke-opacity="0.92"/>',
        f'<line x1="682" y1="145" x2="682" y2="151" stroke="#F87171" stroke-width="1.5"/>',
        f'<polygon points="682,153 678.5,147.8 685.5,147.8" fill="#F87171"/>',
        f'<line x1="1026" y1="145" x2="1026" y2="151" stroke="#F87171" stroke-width="1.5"/>',
        f'<polygon points="1026,153 1022.5,147.8 1029.5,147.8" fill="#F87171"/>',
        f'<line x1="1370" y1="145" x2="1370" y2="151" stroke="#F87171" stroke-width="1.5"/>',
        f'<polygon points="1370,153 1366.5,147.8 1373.5,147.8" fill="#F87171"/>',
        # Secondary thin dashed Step 4 tap directly into the Integrators & Consultancies ribbon
        '<path d="M479,232 L485,232 L485,363 L523,363" fill="none" stroke="#FB7185" stroke-opacity="0.6" stroke-width="1.0" stroke-dasharray="2.5,2"/>',
        '<polygon points="525,363 519.5,360.2 519.5,365.8" fill="#FB7185"/>',
        # Step 3, 2, 1 clean horizontal red pointers into their layers
        '<line x1="477" y1="478" x2="518" y2="478" stroke="#F87171" stroke-width="1.45"/>',
        '<polygon points="520,478 513.5,474.8 513.5,481.2" fill="#F87171"/>',
        '<line x1="477" y1="676" x2="536" y2="676" stroke="#F87171" stroke-width="1.45"/>',
        '<polygon points="538,676 531.5,672.8 531.5,679.2" fill="#F87171"/>',
        '<line x1="477" y1="860" x2="520" y2="860" stroke="#F87171" stroke-width="1.45"/>',
        '<polygon points="522,860 515.5,856.8 515.5,863.2" fill="#F87171"/>',
        # Upward crimson chevrons along the vertical Red Thread
        f'<polygon points="{rt_x:.0f},574 {rt_x-3.5:.0f},581 {rt_x+3.5:.0f},581" fill="#F87171"/>',
        f'<polygon points="{rt_x:.0f},330 {rt_x-3.5:.0f},337 {rt_x+3.5:.0f},337" fill="#F87171"/>',
    ]
    for num, sy, heading, l1, l2, l3 in red_thread_steps:
        rt_parts.append(f"""
        <g>
          <rect x="379" y="{sy - 24}" width="100" height="50" rx="4.5" fill="#170A0F" fill-opacity="0.92" stroke="#EF4444" stroke-opacity="0.58" stroke-width="0.85"/>
          <circle cx="{rt_x:.0f}" cy="{sy}" r="11.5" fill="#991B1B" stroke="#FCA5A5" stroke-width="1.5"/>
          <text x="{rt_x:.0f}" y="{sy + 4.2}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="12.5" font-weight="700" fill="#FFFFFF">{num}</text>
          <text x="386" y="{sy - 10}" font-family="{FONT_SANS}" font-size="8.0" font-weight="800" fill="#FCA5A5">{esc(heading)}</text>
          <text x="386" y="{sy + 1}" font-family="{FONT_SANS}" font-size="6.95" fill="#E2E8F0">{esc(l1)}</text>
          <text x="386" y="{sy + 10.5}" font-family="{FONT_SANS}" font-size="6.95" fill="#E2E8F0">{esc(l2)}</text>
          <text x="386" y="{sy + 20}" font-family="{FONT_SANS}" font-size="6.95" fill="#CBD5E1">{esc(l3)}</text>
        </g>""")
    red_thread_svg = '<g id="red-thread">\n' + "\n".join(rt_parts) + "\n</g>"

    # -----------------------------------------------------------------------
    # CRITICAL CONNECTOR: Layer 2 AAS v3.2 Crystal -> Right Panel B (fixes v1!)
    # Routed across open unobstructed corridor y = 609 (below L3, above L2)
    # -----------------------------------------------------------------------
    aas_to_b_svg = f"""
    <g id="aas-to-panel-b-connector">
      <circle cx="{CX + 26:.0f}" cy="645" r="3.6" fill="#67E8F9" stroke="#FFFFFF" stroke-width="0.9"/>
      <path d="M{CX + 26:.0f},645 L{CX + 56:.0f},609 L1572,609" fill="none" stroke="#22D3EE" stroke-opacity="0.32" stroke-width="4.5" filter="url(#glowSm)"/>
      <path d="M{CX + 26:.0f},645 L{CX + 56:.0f},609 L1572,609" fill="none" stroke="#67E8F9" stroke-width="1.6" stroke-dasharray="5,3"/>
      <polygon points="1578,609 1569,604.5 1569,613.5" fill="#67E8F9"/>
      <rect x="1392" y="599" width="142" height="14" rx="3" fill="#051B29" stroke="#22D3EE" stroke-opacity="0.65" stroke-width="0.7"/>
      <text x="1463" y="608.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.0" font-weight="700" fill="#A5F3FC">L2 AAS CORE → METAMODEL</text>
    </g>"""

    # -----------------------------------------------------------------------
    # LEFT SIDEBAR: Panel A (Open-Source Toolkit) + Key 2025->2026 Shifts
    # -----------------------------------------------------------------------
    c_aaspe = c("tool-aaspe-explorer")
    c_aascw = c("tool-aascw")
    c_ate = c("tool-aas-test-engines")
    c_basyx = c("tool-basyx-site")
    c_faaast = c("tool-faaast-gh")
    c_mnestix = c("tool-mnestix-gh")
    c_smt = c("spec-idta-submodels-repo")

    other_viewers = " · ".join(
        f"{tool['short_name']} {c(tool['citation_keys'][0])}"
        for tool in reg.toolkit["tools"]
        if tool["stage"] == "view" and tool["id"] != "eclipse-mnestix-browser"
    )
    toolkit_stages = [
        ("1", "CREATE", "#38BDF8", None, "Eclipse AASPE", f"AASX Package Explorer {c_aaspe}", "Desktop GUI editor & .aasx authoring"),
        ("2", "SDK", "#818CF8", None, "AAS Core Works", f"eclipse-aascw {c_aascw}", "Eclipse AAS4J · BaSyx Python · ESMF"),
        ("3", "VALIDATE", "#2DD4A0", "PRE-DEPLOY · CI", "IDTA AAS Test Engines", f"v1.0.3 {c_ate}", f"CLI/CI conformance · 58 SMTs {c_smt}"),
        ("4", "HOST", "#14E0D4", None, "Eclipse BaSyx v2", f"FA³ST v1.3 {c_basyx}{c_faaast}", "Middleware servers · AASX Server"),
        ("5", "VIEW", "#FBBF24", None, "Eclipse Mnestix", f"v2.4.1 {c_mnestix}", other_viewers),
        ("6", "EXCHANGE", "#FB7185", None, "Eclipse EDC v0.18.2", f"Tractus-X DTR {c_edc}{c_trx}", "DSP/DCP connectors · Factory-X EDC"),
    ]
    tk_cards = []
    for idx, (snum, slabel, scol, tag, primary, meta, desc) in enumerate(toolkit_stages):
        cy_top = 182 + idx * 75.5
        is_val = slabel == "VALIDATE"
        tk_cards.append(f"""
        <g>
          <rect x="36" y="{cy_top:.1f}" width="292" height="61" rx="5.5"
                fill="{"#07241D" if is_val else "#0B1624"}"
                stroke="{scol}" stroke-opacity="{"0.88" if is_val else "0.52"}" stroke-width="{"1.25" if is_val else "0.9"}"/>
          <rect x="36" y="{cy_top:.1f}" width="4.5" height="61" rx="2" fill="{scol}"/>
          <rect x="48" y="{cy_top + 7:.1f}" width="72" height="14" rx="2.8" fill="{scol}" fill-opacity="0.18" stroke="{scol}" stroke-opacity="0.6" stroke-width="0.6"/>
          <text x="84" y="{cy_top + 16.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.8" font-weight="700" letter-spacing="0.6" fill="{scol}">{snum} · {slabel}</text>
          {f'<rect x="224" y="{cy_top + 7:.1f}" width="96" height="14" rx="2.8" fill="#064E3B" stroke="#2DD4A0" stroke-width="0.6"/><text x="272" y="{cy_top + 16.5:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" font-weight="700" fill="#A7F3D0">{tag}</text>' if tag else ''}
          <text x="48" y="{cy_top + 35.5:.1f}" font-family="{FONT_SANS}" font-size="10.4" font-weight="700" fill="#F8FAFC">{esc(primary)} <tspan font-family="{FONT_MONO}" font-size="6.6" font-weight="500" fill="#7DD3FC">{esc(meta)}</tspan></text>
          <text x="48" y="{cy_top + 50:.1f}" font-family="{FONT_SANS}" font-size="7.7" fill="#94A3B8">{esc(desc)}</text>
        </g>""")
        if idx < 5:
            ay = cy_top + 61.5
            tk_cards.append(
                f'<line x1="182" y1="{ay:.1f}" x2="182" y2="{ay + 10:.1f}" stroke="{scol}" stroke-width="1.35"/>'
                f'<polygon points="182,{ay + 13:.1f} 178,{ay + 8:.1f} 186,{ay + 8:.1f}" fill="{scol}"/>'
            )

    shifts = [
        ("POLICY", "#38BDF8", "BMWK→BMWE · BMBF→BMFTR + BMDS", f"May 2025 German federal cabinet {c_cabinet}"),
        ("STD", "#14E0D4", "AAS v3.2 + IEC 63278-4:2026", f"+ ISO 23247-5/-6:2026 published {c_aas}{c_63278_4}"),
        ("SCALE", "#22C55E", "Catena-X: 182 → 1,069 live orgs", f"+487% active companies (Sep '26) {c_catena}"),
        ("MARKET", "#A78BFA", "Software AG → Cumulocity MBO", f"Carved up '24–'25; IIoT spun out {c_cum}"),
        ("EU LAW", "#FBBF24", "EU DPP · 6 JTC 24 ENs (Jul '26)", f"Harmonised Dec. (EU) 2026/1736 {c_jtc24}"),
    ]
    shift_rows = []
    for idx, (tag, col, head, sub) in enumerate(shifts):
        ry = 711 + idx * 38.5
        shift_rows.append(f"""
        <g>
          <rect x="36" y="{ry:.1f}" width="292" height="32.5" rx="4" fill="#0B1624" stroke="#1E293B" stroke-width="0.8"/>
          <rect x="43" y="{ry + 6.5:.1f}" width="46" height="19" rx="3" fill="{col}" fill-opacity="0.16" stroke="{col}" stroke-opacity="0.65" stroke-width="0.65"/>
          <text x="66" y="{ry + 18.8:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.4" font-weight="700" fill="{col}">{tag}</text>
          <text x="97" y="{ry + 14.5:.1f}" font-family="{FONT_SANS}" font-size="8.45" font-weight="700" fill="#F8FAFC">{esc(head)}</text>
          <text x="97" y="{ry + 25.5:.1f}" font-family="{FONT_MONO}" font-size="6.3" fill="#94A3B8">{esc(sub)}</text>
        </g>""")

    left_sidebar_svg = f"""
    <g id="left-sidebar">
      <!-- PANEL A: Open-Source Developer Toolkit -->
      <rect x="22" y="128" width="320" height="518" rx="8" fill="url(#panelGrad)" stroke="#2DD4A0" stroke-opacity="0.58" stroke-width="1.2"/>
      <circle cx="44" cy="151" r="12" fill="#064E3B" stroke="#2DD4A0" stroke-width="1.3"/>
      <text x="44" y="155.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.5" font-weight="700" fill="#ECFEFF">A</text>
      <text x="64" y="149.5" font-family="{FONT_DISPLAY}" font-size="13.8" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">OPEN-SOURCE TOOLKIT</text>
      <text x="64" y="161" font-family="{FONT_MONO}" font-size="6.6" fill="#6EE7B7">Eclipse Digital Twin &amp; IDTA · {total_tools} OSS repos {c_edt}</text>
      <line x1="36" y1="171" x2="328" y2="171" stroke="#1E3A3A" stroke-width="0.9"/>
      {"".join(tk_cards)}
      <text x="182" y="637" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#6EE7B7">v2 fix: Validate moved BEFORE Host (CI/CD)</text>

      <!-- MINI-CARD: Key 2025 -> 2026 Shifts -->
      <rect x="22" y="660" width="320" height="252" rx="8" fill="url(#panelGrad)" stroke="#38BDF8" stroke-opacity="0.48" stroke-width="1.1"/>
      <circle cx="44" cy="683" r="11.5" fill="#0C2D48" stroke="#38BDF8" stroke-width="1.2"/>
      <text x="44" y="687.2" text-anchor="middle" font-family="{FONT_SANS}" font-size="12" font-weight="800" fill="#7DD3FC">Δ</text>
      <text x="63" y="681.5" font-family="{FONT_DISPLAY}" font-size="13.2" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">KEY 2025 → 2026 SHIFTS</text>
      <text x="63" y="693" font-family="{FONT_MONO}" font-size="6.5" fill="#7DD3FC">Major verified deltas since v1 (Dec 2025)</text>
      <line x1="36" y1="702" x2="328" y2="702" stroke="#1E293B" stroke-width="0.9"/>
      {"".join(shift_rows)}

      <!-- COMPACT VISUAL LEGEND STRIP -->
      <rect x="22" y="924" width="320" height="58" rx="7" fill="#07101B" stroke="#334155" stroke-width="0.9"/>
      <text x="36" y="939" font-family="{FONT_MONO}" font-size="6.7" font-weight="700" letter-spacing="0.9" fill="#94A3B8">VISUAL READING KEY</text>
      <circle cx="42" cy="954" r="4.2" fill="#991B1B" stroke="#FCA5A5" stroke-width="0.9"/>
      <text x="51" y="957" font-family="{FONT_SANS}" font-size="7.1" fill="#E2E8F0">Red Thread (1→4)</text>
      <rect x="136" y="950.5" width="12" height="6" rx="1.5" fill="#22D3EE"/>
      <text x="153" y="957" font-family="{FONT_SANS}" font-size="7.1" fill="#E2E8F0">Digital Thread</text>
      <rect x="224" y="950.5" width="12" height="6" rx="1.5" fill="#2DD4A0"/>
      <text x="241" y="957" font-family="{FONT_SANS}" font-size="7.1" fill="#E2E8F0">OSS Spine (C-03)</text>
      <text x="36" y="972.5" font-family="{FONT_MONO}" font-size="6.2" fill="#94A3B8">Inline <tspan fill="#38BDF8">[N]</tspan> tags map 1:1 to {total_citations}-source registry</text>
    </g>"""

    # -----------------------------------------------------------------------
    # RIGHT SIDEBAR: Panel B (AAS v3.2 Metamodel) + Panel C (Lifecycle Sync)
    # -----------------------------------------------------------------------
    c_api = c("spec-idta-01002")
    c_02006 = c("spec-idta-02006-pdf")
    c_02023 = c("spec-idta-02023-pdf")
    c_02035 = c("spec-idta-02035-2-pdf")

    submodel_rows = [
        ("02006", "Digital Nameplate", f"v3.0 {c_02006}", "#38BDF8"),
        ("02023", "Carbon Footprint (PCF)", f"v1.0 {c_02023}", "#22C55E"),
        ("02003", "Technical Data", "v2.0", "#FBBF24"),
        ("02035", "Battery Passport", f"7-part {c_02035}", "#2DD4A0"),
        ("02099-1", "Digital Product Passport", "v1.0", "#60A5FA"),
        ("02027", "AIMC (not 02024!)", "v2.0", "#FB7185"),
        ("02008", "Time Series Data", "v1.1", "#A78BFA"),
        ("02011", "Hierarchical BoM", "v1.1", "#F59E0B"),
    ]
    smt_svg = []
    for idx, (code, name, ver, col) in enumerate(submodel_rows):
        col_i = idx % 2
        row_i = idx // 2
        sx = 1592 + col_i * 149
        sy = 456 + row_i * 44
        smt_svg.append(f"""
        <g>
          <rect x="{sx}" y="{sy}" width="143" height="38" rx="4.5" fill="#0B1726" stroke="{col}" stroke-opacity="0.52" stroke-width="0.85"/>
          <rect x="{sx}" y="{sy}" width="3.5" height="38" rx="1.5" fill="{col}"/>
          <text x="{sx + 10}" y="{sy + 14.5}" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="{col}">IDTA {code}</text>
          <text x="{sx + 137}" y="{sy + 14.5}" text-anchor="end" font-family="{FONT_MONO}" font-size="5.8" fill="#94A3B8">{esc(ver)}</text>
          <text x="{sx + 10}" y="{sy + 29.5}" font-family="{FONT_SANS}" font-size="7.7" font-weight="600" fill="#F1F5F9">{esc(name)}</text>
        </g>""")

    # Panel C: 4-Node Circular Lifecycle Synchronization Diagram (IEC 62890)
    lcx, lcy = 1738.0, 836.0
    right_sidebar_svg = f"""
    <g id="right-sidebar">
      <!-- PANEL B: AAS v3.2 Metamodel (IDTA-01001) -->
      <rect x="1578" y="128" width="320" height="534" rx="8" fill="url(#panelGrad)" stroke="#22D3EE" stroke-opacity="0.62" stroke-width="1.25"/>
      <circle cx="1600" cy="151" r="12" fill="#083344" stroke="#22D3EE" stroke-width="1.3"/>
      <text x="1600" y="155.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.5" font-weight="700" fill="#ECFEFF">B</text>
      <text x="1620" y="149.5" font-family="{FONT_DISPLAY}" font-size="13.8" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">AAS v3.2 METAMODEL</text>
      <text x="1620" y="161" font-family="{FONT_MONO}" font-size="6.4" fill="#67E8F9">IDTA-01001-3-2-0 · API v3.2.1 {c_aas}{c_api}</text>
      <line x1="1592" y1="171" x2="1884" y2="171" stroke="#164E63" stroke-width="0.9"/>

      <!-- Normative badge replacing deprecated v1 Header/Body -->
      <rect x="1592" y="179" width="292" height="18" rx="3.5" fill="#082436" stroke="#38BDF8" stroke-opacity="0.45" stroke-width="0.7"/>
      <text x="1738" y="191" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.35" font-weight="600" fill="#BAE6FD">Normative Hierarchy (replaces legacy Header/Body)</text>

      <!-- Root Environment Box -->
      <rect x="1592" y="205" width="292" height="218" rx="6" fill="#06111D" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="1.0"/>
      <rect x="1592" y="205" width="292" height="22" rx="5.5" fill="#0C2A42"/>
      <text x="1603" y="219.5" font-family="{FONT_MONO}" font-size="8.4" font-weight="700" fill="#ECFEFF">Environment <tspan font-size="6.4" font-weight="400" fill="#7DD3FC">«root container»</tspan></text>

      <!-- Tree Trunk -->
      <line x1="1606" y1="227" x2="1606" y2="399" stroke="#38BDF8" stroke-opacity="0.65" stroke-width="1.2"/>

      <!-- Branch 1: AssetAdministrationShell -->
      <line x1="1606" y1="248" x2="1617" y2="248" stroke="#38BDF8" stroke-width="1.2"/>
      <rect x="1617" y="234" width="256" height="63" rx="4.5" fill="#0A1D30" stroke="#22D3EE" stroke-opacity="0.7" stroke-width="0.95"/>
      <text x="1626" y="248" font-family="{FONT_MONO}" font-size="8.1" font-weight="700" fill="#67E8F9">AssetAdministrationShell <tspan font-size="6.1" fill="#94A3B8">[0..*]</tspan></text>
      <text x="1628" y="261" font-family="{FONT_MONO}" font-size="6.5" fill="#E2E8F0">├─ <tspan fill="#A5F3FC">id</tspan> : globally unique IRI</text>
      <text x="1628" y="272.5" font-family="{FONT_MONO}" font-size="6.5" fill="#E2E8F0">├─ <tspan fill="#A5F3FC">assetInformation</tspan> → <tspan fill="#FDE68A">globalAssetId</tspan></text>
      <text x="1628" y="284" font-family="{FONT_MONO}" font-size="6.1" fill="#CBD5E1">│   <tspan fill="#A5F3FC">assetKind</tspan>: Type | <tspan fill="#2DD4A0" font-weight="700">Batch</tspan> | Instance | Role</text>
      <text x="1628" y="293.5" font-family="{FONT_MONO}" font-size="5.7" fill="#64748B">└─ submodels[] references · v3.2 Batch added Jul '26</text>

      <!-- Branch 2: Submodel -->
      <line x1="1606" y1="322" x2="1617" y2="322" stroke="#2DD4A0" stroke-width="1.2"/>
      <rect x="1617" y="305" width="256" height="68" rx="4.5" fill="#081F1D" stroke="#2DD4A0" stroke-opacity="0.7" stroke-width="0.95"/>
      <text x="1626" y="319" font-family="{FONT_MONO}" font-size="8.1" font-weight="700" fill="#6EE7B7">Submodel <tspan font-size="6.1" fill="#94A3B8">[0..*] · domain facet</tspan></text>
      <text x="1628" y="332" font-family="{FONT_MONO}" font-size="6.5" fill="#E2E8F0">├─ <tspan fill="#6EE7B7">semanticId</tspan> → ECLASS / IEC CDD IRDI</text>
      <text x="1628" y="344" font-family="{FONT_MONO}" font-size="6.5" fill="#E2E8F0">└─ <tspan fill="#6EE7B7">SubmodelElement</tspan> tree:</text>
      <rect x="1632" y="349.5" width="232" height="17" rx="3" fill="#051615" stroke="#2DD4A0" stroke-opacity="0.4" stroke-width="0.65"/>
      <text x="1748" y="360.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.0" fill="#A7F3D0">Property · File · Blob · SMC · MLP · Entity · Event</text>

      <!-- Branch 3: ConceptDescription -->
      <line x1="1606" y1="399" x2="1617" y2="399" stroke="#A78BFA" stroke-width="1.2"/>
      <rect x="1617" y="381" width="256" height="34" rx="4.5" fill="#131229" stroke="#A78BFA" stroke-opacity="0.68" stroke-width="0.9"/>
      <text x="1626" y="395.5" font-family="{FONT_MONO}" font-size="8.0" font-weight="700" fill="#DDD6FE">ConceptDescription <tspan font-size="6.0" fill="#94A3B8">[0..*]</tspan></text>
      <text x="1626" y="407.5" font-family="{FONT_MONO}" font-size="6.2" fill="#C4B5FD">Embedded IEC 61360 data specs &amp; units</text>

      <!-- Flagship Published Submodels Section -->
      <text x="1592" y="441" font-family="{FONT_DISPLAY}" font-size="11.2" font-weight="700" letter-spacing="0.8" fill="#F8FAFC">FLAGSHIP SUBMODEL TEMPLATES</text>
      <text x="1884" y="441" text-anchor="end" font-family="{FONT_MONO}" font-size="6.3" fill="#67E8F9">{total_smt_ids} unique 02xxx IDs {c_smt}</text>
      <line x1="1592" y1="447" x2="1884" y2="447" stroke="#1E293B" stroke-width="0.8"/>

      {"".join(smt_svg)}

      <!-- Submodel footer pill -->
      <rect x="1592" y="633" width="292" height="19" rx="3.5" fill="#071B2A" stroke="#14E0D4" stroke-opacity="0.4" stroke-width="0.7" stroke-dasharray="2.5,2"/>
      <text x="1738" y="645.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.4" fill="#99F6E4">{len(reg.submodels["submodels"])} curated in this atlas · {total_smt_ids} IDs in IDTA catalogue {c_smt}</text>

      <!-- Vertical dashed connector Panel B -> Panel C -->
      <line x1="1738" y1="662" x2="1738" y2="680" stroke="#38BDF8" stroke-width="1.35" stroke-dasharray="3,2.5"/>
      <polygon points="1738,681 1734.5,675 1741.5,675" fill="#38BDF8"/>

      <!-- PANEL C: Lifecycle Synchronization (IEC 62890) -->
      <rect x="1578" y="682" width="320" height="300" rx="8" fill="url(#panelGrad)" stroke="#38BDF8" stroke-opacity="0.55" stroke-width="1.2"/>
      <circle cx="1600" cy="705" r="12" fill="#0C2D48" stroke="#38BDF8" stroke-width="1.3"/>
      <text x="1600" y="709.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="13.5" font-weight="700" fill="#ECFEFF">C</text>
      <text x="1620" y="703.5" font-family="{FONT_DISPLAY}" font-size="13.4" font-weight="700" letter-spacing="0.7" fill="#F8FAFC">LIFECYCLE SYNCHRONIZATION</text>
      <text x="1620" y="715" font-family="{FONT_MONO}" font-size="6.4" fill="#7DD3FC">IEC 62890 · Closed-Loop Thread {c_62890}</text>
      <line x1="1592" y1="725" x2="1884" y2="725" stroke="#1E3A5F" stroke-width="0.9"/>

      <!-- Circular Vector Ring Diagram -->
      <circle cx="{lcx:.0f}" cy="{lcy:.0f}" r="74" fill="none" stroke="#1E3A5F" stroke-width="0.8" stroke-dasharray="2,3"/>
      {draw_arc_arrow(lcx, lcy, 72, 57, 16, 76, "url(#arcCyan)", "#67E8F9")}
      {draw_arc_arrow(lcx, lcy, 72, 57, 106, 166, "url(#arcAmber)", "#FDE68A")}
      {draw_arc_arrow(lcx, lcy, 72, 57, 196, 256, "url(#arcEmerald)", "#6EE7B7")}
      {draw_arc_arrow(lcx, lcy, 72, 57, 286, 346, "url(#arcViolet)", "#DDD6FE")}

      <!-- Inner Live Telemetry dashed feedback curve (INSTANCE -> TYPE) -->
      <path d="M {lcx - 16:.1f},{lcy + 44:.1f} C {lcx - 48:.1f},{lcy + 24:.1f} {lcx - 48:.1f},{lcy - 24:.1f} {lcx - 16:.1f},{lcy - 44:.1f}"
            fill="none" stroke="#FBBF24" stroke-width="1.5" stroke-dasharray="3.2,2.2"/>
      <polygon points="{lcx - 12:.1f},{lcy - 46:.1f} {lcx - 20:.1f},{lcy - 46:.1f} {lcx - 16:.1f},{lcy - 39:.1f}" fill="#FBBF24"/>
      <rect x="{lcx - 53:.0f}" y="{lcy - 8:.0f}" width="42" height="16" rx="2.5" fill="#1E1407" stroke="#FBBF24" stroke-opacity="0.7" stroke-width="0.6"/>
      <text x="{lcx - 32:.0f}" y="{lcy - 1:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.8" font-weight="700" fill="#FDE68A">LIVE</text>
      <text x="{lcx - 32:.0f}" y="{lcy + 5.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="4.6" fill="#FCD34D">TELEMETRY</text>

      <!-- Tiny miniature glowing AAS cube at ring center -->
      {draw_aas_crystal(lcx + 12, lcy, 15.0)}

      <!-- 4 Lifecycle Node Pill Plaques -->
      <!-- TOP: TYPE -->
      <rect x="{lcx - 62:.0f}" y="{lcy - 98:.0f}" width="124" height="31" rx="5" fill="#082436" stroke="#22D3EE" stroke-width="1.15"/>
      <text x="{lcx:.0f}" y="{lcy - 84.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="11.0" font-weight="700" letter-spacing="0.9" fill="#ECFEFF">1 · TYPE</text>
      <text x="{lcx:.0f}" y="{lcy - 73.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#67E8F9">Design Blueprint</text>

      <!-- RIGHT: BATCH (v3.2) -->
      <rect x="{lcx + 56:.0f}" y="{lcy - 18:.0f}" width="92" height="36" rx="5" fill="#0B223C" stroke="#38BDF8" stroke-width="1.1"/>
      <text x="{lcx + 102:.0f}" y="{lcy - 3.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="10.4" font-weight="700" letter-spacing="0.7" fill="#F0F9FF">2 · BATCH</text>
      <text x="{lcx + 102:.0f}" y="{lcy + 6.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#7DD3FC">Lot / Order</text>
      <text x="{lcx + 102:.0f}" y="{lcy + 14:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.2" font-weight="700" fill="#2DD4A0">NEW AAS v3.2</text>

      <!-- BOTTOM: INSTANCE -->
      <rect x="{lcx - 68:.0f}" y="{lcy + 67:.0f}" width="136" height="31" rx="5" fill="#261807" stroke="#F59E0B" stroke-width="1.15"/>
      <text x="{lcx:.0f}" y="{lcy + 80.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="11.0" font-weight="700" letter-spacing="0.9" fill="#FFFBEB">3 · INSTANCE</text>
      <text x="{lcx:.0f}" y="{lcy + 91.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="6.1" fill="#FDE68A">As-Built &amp; Live Ops</text>

      <!-- LEFT: CIRCULAR DPP -->
      <rect x="{lcx - 148:.0f}" y="{lcy - 18:.0f}" width="92" height="36" rx="5" fill="#07261E" stroke="#2DD4A0" stroke-width="1.1"/>
      <text x="{lcx - 102:.0f}" y="{lcy - 3.5:.0f}" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="9.6" font-weight="700" letter-spacing="0.5" fill="#ECFDF5">4 · CIRCULAR</text>
      <text x="{lcx - 102:.0f}" y="{lcy + 6.5:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.7" fill="#6EE7B7">EU DPP · Reuse</text>
      <text x="{lcx - 102:.0f}" y="{lcy + 14:.0f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.3" fill="#A7F3D0">Recycle Loop</text>

      <!-- Bottom caption strip inside Panel C -->
      <rect x="1592" y="947" width="292" height="23" rx="4" fill="#081523" stroke="#1E3A5F" stroke-width="0.75"/>
      <text x="1738" y="957.5" text-anchor="middle" font-family="{FONT_SANS}" font-size="6.8" fill="#CBD5E1">Live telemetry flows back to engineering &amp; Type updates</text>
      <text x="1738" y="966.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="5.8" fill="#64748B">REST API v3.2.1 (IDTA-01002) · Federated .aasx</text>
    </g>"""

    # -----------------------------------------------------------------------
    # HERO HEADER STRIP (y: 16 .. 116)
    # -----------------------------------------------------------------------
    thesis_pills = [
        ("FEDERATED STANDARD", f"AAS v3.2 / IEC 63278 {c_aas}{c_63278_1}", "#22D3EE", 218),
        ("OPEN GOVERNANCE", f"IDTA · 142 Members {c_idta}", "#2DD4A0", 596),
        ("SOVEREIGN HIGHWAY", f"Manufacturing-X · EDC/DSP {c_mx}{c_dsp}", "#38BDF8", 944),
        ("FULL LIFECYCLE", f"Type → Batch → Instance → EU DPP {c_62890}{c_espr}", "#F59E0B", 1324),
    ]
    pill_widths = [362, 332, 364, 382]
    pills_svg = []
    for (label, val, col, px), pw in zip(thesis_pills, pill_widths):
        pills_svg.append(f"""
        <g>
          <rect x="{px}" y="65" width="{pw}" height="23" rx="4.5" fill="#0A1625" stroke="{col}" stroke-opacity="0.52" stroke-width="0.85"/>
          <rect x="{px}" y="65" width="3.8" height="23" rx="1.6" fill="{col}"/>
          <circle cx="{px + 13}" cy="76.5" r="2.6" fill="{col}"/>
          <text x="{px + 22}" y="79.5" font-family="{FONT_MONO}" font-size="7.1" font-weight="700" letter-spacing="0.5" fill="{col}">{label}</text>
          <text x="{px + pw - 10}" y="79.5" text-anchor="end" font-family="{FONT_SANS}" font-size="8.4" font-weight="600" fill="#F1F5F9">{esc(val)}</text>
        </g>""")

    header_svg = f"""
    <g id="hero-header">
      <rect x="20" y="16" width="1880" height="101" rx="8" fill="url(#headerGrad)" stroke="#1E3A5F" stroke-width="1.0"/>
      <line x1="220" y1="117" x2="1700" y2="117" stroke="url(#headerRuleGlow)" stroke-width="1.6"/>

      <!-- Left Architectural Monograph Stamp -->
      <rect x="36" y="27" width="170" height="31" rx="4.5" fill="#071320" stroke="#334155" stroke-width="0.8"/>
      <polygon points="51,33 59,37.5 59,46.5 51,51 43,46.5 43,37.5" fill="#083344" stroke="#22D3EE" stroke-width="1.0"/>
      <polygon points="51,37 55,39.5 55,44.5 51,47 47,44.5 47,39.5" fill="#67E8F9"/>
      <text x="66" y="40.5" font-family="{FONT_MONO}" font-size="6.7" font-weight="700" letter-spacing="0.8" fill="#67E8F9">DE / EU MONOGRAPH</text>
      <text x="66" y="51" font-family="{FONT_MONO}" font-size="5.9" fill="#94A3B8">AXONOMETRIC REV 2.0</text>

      <!-- Main Hero Display Title -->
      <text x="954" y="52.5" text-anchor="middle" font-family="{FONT_DISPLAY}" font-size="38.5" font-weight="700" letter-spacing="3.0" fill="url(#titleMetallic)">THE GERMAN DIGITAL TWIN ECOSYSTEM</text>

      <!-- Right Metallic Version Badge -->
      <rect x="1618" y="27" width="266" height="31" rx="15.5" fill="url(#badgeGrad)" stroke="#22D3EE" stroke-opacity="0.88" stroke-width="1.2"/>
      <circle cx="1636" cy="42.5" r="3.8" fill="#22C55E"/>
      <circle cx="1636" cy="42.5" r="6.2" fill="#22C55E" fill-opacity="0.28"/>
      <text x="1757" y="46.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="700" letter-spacing="0.8" fill="#ECFEFF">v2.0 · DEC 2026 · VERIFIED &amp; CITED</text>

      <!-- 4 Federated Thesis Pills -->
      {"".join(pills_svg)}

      <!-- Verified Stats Bar -->
      <rect x="444" y="94" width="1032" height="18" rx="9" fill="#050D17" stroke="#1E3A5F" stroke-width="0.75"/>
      <text x="960" y="106.2" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.7" font-weight="600" letter-spacing="0.9" fill="#94A3B8">
        <tspan font-weight="800" fill="#F8FAFC">{total_entities}</tspan> ENTITIES   ·   <tspan font-weight="800" fill="#67E8F9">{total_standards}</tspan> STANDARDS &amp; LAWS   ·   <tspan font-weight="800" fill="#6EE7B7">{total_smt_ids}</tspan> UPSTREAM IDTA IDS   ·   <tspan font-weight="800" fill="#FDE68A">{total_tools}</tspan> OSS REPOS   ·   <tspan font-weight="800" fill="#DDD6FE">{total_citations}</tspan> CITATIONS   ·   <tspan fill="#64748B">OPEN DATA · CC-BY-4.0</tspan>
      </text>
    </g>"""

    # -----------------------------------------------------------------------
    # BOTTOM CITATION & PROVENANCE FOOTER BAR (100% synced dynamic [N] lookup!)
    # -----------------------------------------------------------------------
    used_sorted = sorted(reg.used_keys_poster, key=lambda k: reg.key_to_num[k])
    cols = 10
    n_rows = math.ceil(len(used_sorted) / cols)
    col_w = 1852.0 / cols
    row_h = 8.95 if n_rows >= 6 else 10.6
    start_y = 1015.2 if n_rows >= 6 else 1017.0

    cit_cells = []
    for idx, key in enumerate(used_sorted):
        r_i = idx // cols
        c_i = idx % cols
        num = reg.key_to_num[key]
        label = reg.short_ref_label(key)
        max_chars = int((col_w - 28) / 3.85)
        if len(label) > max_chars:
            label = label[: max_chars - 1].rstrip() + "…"
        cx_pos = 34.0 + c_i * col_w
        cy_pos = start_y + r_i * row_h
        cit_cells.append(
            f'<text x="{cx_pos:.1f}" y="{cy_pos:.1f}" font-family="{FONT_MONO}" font-size="6.0" fill="#CBD5E1">'
            f'<tspan font-weight="700" fill="#38BDF8">[{num}]</tspan> {esc(label)}</text>'
        )

    # Balance trailing space on final citation row with a sleek repo pointer pill
    remainder = len(used_sorted) % cols
    trailing_note = ""
    if remainder and remainder <= cols - 2:
        tx = 34.0 + remainder * col_w + 4.0
        tw = 1884.0 - tx
        ty = start_y + (n_rows - 1) * row_h - 6.8
        pill_txt = (
            f"→ Full {total_citations}-source verified bibliography: citations/REFERENCES.md · .bib · .json"
            if tw >= 430
            else f"→ Full {total_citations}-source registry: citations/REFERENCES.md · .bib"
        )
        trailing_note = (
            f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="9.2" rx="2.2" '
            f'fill="#091D2C" stroke="#14E0D4" stroke-opacity="0.42" stroke-width="0.55"/>'
            f'<text x="{tx + tw/2:.1f}" y="{ty + 6.7:.1f}" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="5.55" font-weight="600" fill="#5EEAD4">{esc(pill_txt)}</text>'
        )

    footer_svg = f"""
    <g id="citation-footer">
      <rect x="22" y="988" width="1876" height="78" rx="6" fill="#060D16" stroke="#1E3A5F" stroke-width="0.95"/>
      <text x="34" y="1001" font-family="{FONT_MONO}" font-size="6.85" font-weight="700" letter-spacing="0.9" fill="#67E8F9">
        ANCHOR CITATIONS ({len(used_sorted)} INLINE OF {total_citations} VERIFIED SOURCES)
        <tspan font-weight="400" fill="#94A3B8"> — Exact [N] numbers match citations/REFERENCES.md (BibTeX · CSL-JSON · CITATION.cff)</tspan>
      </text>
      <text x="1884" y="1001" text-anchor="end" font-family="{FONT_MONO}" font-size="6.55" fill="#94A3B8">
        DATA VERIFIED <tspan font-weight="700" fill="#E2E8F0">2026-12-05</tspan>  ·  <tspan fill="#E2E8F0">© 2026 Hadi Jannatabadi</tspan>  ·  <tspan fill="#5EEAD4">github.com/hadijannat/german-digital-twin-ecosystem</tspan>  ·  <tspan font-weight="700" fill="#E2E8F0">CC BY 4.0</tspan>
      </text>
      <line x1="34" y1="1005.5" x2="1884" y2="1005.5" stroke="#1E293B" stroke-width="0.7"/>
      {"".join(cit_cells)}
{trailing_note}
    </g>"""

    # -----------------------------------------------------------------------
    # Assemble Complete Standalone Pure-Vector SVG
    # -----------------------------------------------------------------------
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <title>The German Digital Twin Ecosystem — v2.0 (December 2026, Verified &amp; Cited)</title>
  <desc>Federated 4-layer isometric architecture poster of the German Digital Twin Ecosystem ({total_entities} entities, {total_standards} standards &amp; laws, {total_smt_ids} IDTA submodel templates, {total_tools} OSS repos, {total_citations} verified citations). License: CC-BY-4.0.</desc>
  <defs>
    <!-- Canvas Atmospheric Background -->
    <radialGradient id="bgRadial" cx="53.5%" cy="56%" r="64%" fx="53.5%" fy="58%">
      <stop offset="0%" stop-color="#112438"/>
      <stop offset="36%" stop-color="#0B1624"/>
      <stop offset="72%" stop-color="#070E18"/>
      <stop offset="100%" stop-color="#04080E"/>
    </radialGradient>
    <radialGradient id="aasAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#67E8F9" stop-opacity="0.58"/>
      <stop offset="32%" stop-color="#14E0D4" stop-opacity="0.24"/>
      <stop offset="70%" stop-color="#0EA5E9" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0EA5E9" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowEmerald" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#2DD4A0" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#2DD4A0" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowAmber" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="0.17"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowViolet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#A78BFA" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#A78BFA" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowCyanWide" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#14E0D4" stop-opacity="0.18"/>
      <stop offset="65%" stop-color="#06B6D4" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="#06B6D4" stop-opacity="0"/>
    </radialGradient>

    <!-- Header & Typography Gradients -->
    <linearGradient id="headerGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0E1B2B" stop-opacity="0.96"/>
      <stop offset="100%" stop-color="#08111D" stop-opacity="0.96"/>
    </linearGradient>
    <linearGradient id="headerRuleGlow" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0"/>
      <stop offset="25%" stop-color="#22D3EE" stop-opacity="0.45"/>
      <stop offset="50%" stop-color="#A5F3FC" stop-opacity="0.95"/>
      <stop offset="75%" stop-color="#22D3EE" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="titleMetallic" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="58%" stop-color="#E2EDF8"/>
      <stop offset="100%" stop-color="#9BC0DC"/>
    </linearGradient>
    <linearGradient id="badgeGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B2D40"/>
      <stop offset="50%" stop-color="#082032"/>
      <stop offset="100%" stop-color="#0E3449"/>
    </linearGradient>

    <!-- Sidebar Panel Glass -->
    <linearGradient id="panelGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B1624" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#060D17" stop-opacity="0.97"/>
    </linearGradient>

    <!-- Layer 1 Granite & Steel -->
    <linearGradient id="l1TopGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#223246"/>
      <stop offset="55%" stop-color="#192638"/>
      <stop offset="100%" stop-color="#121E2D"/>
    </linearGradient>
    <linearGradient id="l1FrontGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#182434"/>
      <stop offset="50%" stop-color="#26374D"/>
      <stop offset="100%" stop-color="#152030"/>
    </linearGradient>
    <linearGradient id="plaqueGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#273649"/>
      <stop offset="50%" stop-color="#1A2636"/>
      <stop offset="100%" stop-color="#101824"/>
    </linearGradient>

    <!-- Pillars & Metallic Steel -->
    <linearGradient id="pillarSteel" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1E293B"/>
      <stop offset="28%" stop-color="#64748B"/>
      <stop offset="50%" stop-color="#94A3B8"/>
      <stop offset="76%" stop-color="#475569"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>

    <!-- Layer 2 Titanium Frame -->
    <linearGradient id="l2TopGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#35485E"/>
      <stop offset="50%" stop-color="#263649"/>
      <stop offset="100%" stop-color="#1B2838"/>
    </linearGradient>
    <linearGradient id="l2FrontGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1E2D3E"/>
      <stop offset="50%" stop-color="#3A4E66"/>
      <stop offset="100%" stop-color="#1B2838"/>
    </linearGradient>
    <linearGradient id="idtaPlaque" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0D3466"/>
      <stop offset="100%" stop-color="#071D3C"/>
    </linearGradient>

    <!-- Layer 3 Translucent Cyan Glass Mesh -->
    <linearGradient id="l3GlassGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0B3B4B" stop-opacity="0.88"/>
      <stop offset="50%" stop-color="#072736" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#051D2A" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="l3FrontGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#062230"/>
      <stop offset="50%" stop-color="#0A3A4A"/>
      <stop offset="100%" stop-color="#051D29"/>
    </linearGradient>

    <!-- Digital Thread Vertical Beam -->
    <linearGradient id="threadBeam" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0EA5E9" stop-opacity="0.22"/>
      <stop offset="22%" stop-color="#14E0D4" stop-opacity="0.72"/>
      <stop offset="50%" stop-color="#A5F3FC" stop-opacity="0.95"/>
      <stop offset="78%" stop-color="#14E0D4" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#0EA5E9" stop-opacity="0.22"/>
    </linearGradient>

    <!-- Layer 4 District Slabs -->
    <linearGradient id="d4aTop" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#104438"/>
      <stop offset="100%" stop-color="#071F1A"/>
    </linearGradient>
    <linearGradient id="d4bTop" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4A2D09"/>
      <stop offset="100%" stop-color="#1E1306"/>
    </linearGradient>
    <linearGradient id="d4cTop" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2E1C54"/>
      <stop offset="100%" stop-color="#130D24"/>
    </linearGradient>
    <linearGradient id="siRibbonGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#210E16"/>
      <stop offset="50%" stop-color="#181224"/>
      <stop offset="100%" stop-color="#0A1D26"/>
    </linearGradient>

    <!-- Panel C Lifecycle Arcs -->
    <linearGradient id="arcCyan" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#22D3EE"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="arcAmber" x1="1" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#F59E0B"/>
    </linearGradient>
    <linearGradient id="arcEmerald" x1="1" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#F59E0B"/>
      <stop offset="100%" stop-color="#2DD4A0"/>
    </linearGradient>
    <linearGradient id="arcViolet" x1="0" y1="1" x2="1" y2="0">
      <stop offset="0%" stop-color="#2DD4A0"/>
      <stop offset="100%" stop-color="#22D3EE"/>
    </linearGradient>

    <!-- ClipPath for Layer 3 glass wireframe mesh -->
    <clipPath id="l3Clip">
      <polygon points="{pts([(CX-446,404),(CX+446,404),(CX+508,490),(CX+443,566),(CX-443,566),(CX-508,490)])}"/>
    </clipPath>

    <!-- Crisp cross-renderer SVG Gaussian blur filters (compatible with Chromium & librsvg) -->
    <filter id="glowSm" x="-35%" y="-35%" width="170%" height="170%">
      <feGaussianBlur stdDeviation="2.6"/>
    </filter>
    <filter id="glowMd" x="-45%" y="-20%" width="190%" height="140%">
      <feGaussianBlur stdDeviation="7.5"/>
    </filter>
    <filter id="softShadow" x="-15%" y="-25%" width="130%" height="180%">
      <feGaussianBlur stdDeviation="6.5"/>
    </filter>
  </defs>

  <!-- ATMOSPHERIC CANVAS -->
  <rect x="0" y="0" width="{W}" height="{H}" fill="url(#bgRadial)"/>
  <!-- Subtle architectural coordinate gridlines in center stage -->
  <g id="iso-grid">
    {"".join(iso_grid_lines)}
  </g>
  <!-- Ambient radial semantic blooms behind monument districts & core -->
  <ellipse cx="682" cy="240" rx="220" ry="120" fill="url(#glowEmerald)"/>
  <ellipse cx="1026" cy="240" rx="230" ry="120" fill="url(#glowAmber)"/>
  <ellipse cx="1370" cy="240" rx="220" ry="120" fill="url(#glowViolet)"/>
  <ellipse cx="1026" cy="492" rx="540" ry="150" fill="url(#glowCyanWide)"/>
  <ellipse cx="1026" cy="672" rx="340" ry="140" fill="url(#aasAura)" opacity="0.52"/>

  <!-- Outer Monograph Precision Frame & Corner Registration Brackets -->
  <rect x="10" y="9" width="1900" height="1062" rx="10" fill="none" stroke="#1E293B" stroke-width="1.0"/>
  <path d="M10,30 L10,13 Q10,9 14,9 L32,9" fill="none" stroke="#22D3EE" stroke-width="1.8"/>
  <path d="M1888,9 L1906,9 Q1910,9 1910,13 L1910,30" fill="none" stroke="#22D3EE" stroke-width="1.8"/>
  <path d="M10,1050 L10,1067 Q10,1071 14,1071 L32,1071" fill="none" stroke="#22D3EE" stroke-width="1.8"/>
  <path d="M1888,1071 L1906,1071 Q1910,1071 1910,1067 L1910,1050" fill="none" stroke="#22D3EE" stroke-width="1.8"/>

  <!-- Subtle architectural elevation tick labels inside right monument gutter -->
  <g font-family="{FONT_MONO}" font-size="6.0" fill="#475569" letter-spacing="0.8">
    <text x="1552" y="255" text-anchor="middle">L4</text>
    <text x="1552" y="492" text-anchor="middle">L3</text>
    <text x="1564" y="692" text-anchor="middle">L2</text>
    <text x="1552" y="886" text-anchor="middle">L1</text>
  </g>

  <!-- PAINTER'S ORDER: Header -> L1 -> Pillars -> L2 -> L3 -> Upper Thread -> L4 -> OSS Spine -> Red Thread -> Connectors -> Sidebars -> Footer -->
  {header_svg}
  {l1_svg}
  {pillars_svg}
  {l2_svg}
  {l3_svg}
  {digital_thread_upper}
  {l4_svg}
  {oss_spine_svg}
  {red_thread_svg}
  {aas_to_b_svg}
  {left_sidebar_svg}
  {right_sidebar_svg}
  {footer_svg}
</svg>
"""
    return svg


def build_poster_html(svg_content: str) -> str:
    """Exact 1920x1080 HTML wrapper embedding the pure vector SVG for crisp PNG & vector PDF export."""
    # Strip XML declaration for clean HTML5 inline SVG embedding
    svg_inline = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_content, count=1)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1920, initial-scale=1.0" />
  <title>The German Digital Twin Ecosystem — v2.0 (2026) Hero Poster</title>
  <style>
    @page {{
      size: 1920px 1080px;
      margin: 0;
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}
    html, body {{
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: #04080E;
      -webkit-font-smoothing: antialiased;
      text-rendering: geometricPrecision;
      print-color-adjust: exact;
      -webkit-print-color-adjust: exact;
    }}
    svg {{
      display: block;
      width: 1920px;
      height: 1080px;
    }}
  </style>
</head>
<body>
{svg_inline}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Companion 4:5 LinkedIn Slide 2 — v1 -> v2 Delta Card (960x1200 @ 2x = 1920x2400)
# ---------------------------------------------------------------------------

def build_delta_card_html(reg: Registry) -> str:
    def c(*keys: str) -> str:
        return reg.cite(*keys, target="delta")

    total_entities = len(reg.ecosystem["entities"])
    total_standards = len(reg.standards["standards"])
    total_tools = len(reg.toolkit["tools"])
    total_citations = len(reg.citations)

    c_v1 = c("linkedin-v1-post-2025")
    c_cab = c("gov-org-erlass-2025")
    c_aas = c("spec-idta-01001")
    c_api = c("spec-idta-01002")
    c_63278_4 = c("std-iec-63278-4")
    c_23247 = c("std-iso-23247-5")
    c_23247_6 = c("std-iso-23247-6")
    c_catena = c("ds-catena-x")
    c_cum = c("enabler-cumulocity-mbo")
    c_sag = c("enabler-software-ag-breakup")
    c_dpp = c("eu-dpp-2026-1736")
    c_batt = c("eu-battery-reg-2023")
    c_fx = c("ds-factory-x")
    c_ax = c("ds-aerospace-x")
    c_eclass = c("sem-eclass-releases")
    c_i4aas = c("std-opc-30270")
    c_smt = c("spec-idta-submodels-repo")
    c_edt = c("tool-eclipse-dt")
    c_hcdp = c("ds-hcdp")
    c_furn = c("ds-furniture-x")
    c_acc = c("enabler-accenture")
    c_tx = c("ds-transfer-x")
    c_indapp = c("enabler-industryapps")

    # Citation tier breakdown (dynamic from data/citations.json)
    tier_counts: dict[str, int] = {}
    for cit in reg.citations:
        t = cit.get("source_tier", "other")
        tier_counts[t] = tier_counts.get(t, 0) + 1
    v1_ent_count = sum(1 for e in reg.ecosystem["entities"] if e.get("v1_status") != "added")
    v1_std_count = sum(1 for s in reg.standards["standards"] if s.get("v1_status") != "added")
    verified_cit_count = sum(1 for cit in reg.citations if cit.get("verified"))

    used_delta = sorted(reg.used_keys_delta, key=lambda k: reg.key_to_num[k])
    footer_refs = " &nbsp;·&nbsp; ".join(
        f'<span><b class="cit">[{reg.key_to_num[k]}]</b> {esc(reg.short_ref_label(k))}</span>'
        for k in used_delta
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>What Changed: German Digital Twin Ecosystem v1 (2025) → v2 (2026)</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 960px;
      height: 1200px;
      overflow: hidden;
      background: #050A11;
      color: #F1F5F9;
      font-family: {FONT_SANS};
      -webkit-font-smoothing: antialiased;
    }}
    .canvas {{
      position: relative;
      width: 960px;
      height: 1200px;
      padding: 19px 26px 17px;
      background:
        radial-gradient(ellipse 68% 42% at 50% 10%, rgba(20, 224, 212, 0.14), transparent 70%),
        radial-gradient(ellipse 55% 36% at 85% 65%, rgba(167, 139, 250, 0.10), transparent 70%),
        radial-gradient(ellipse 50% 35% at 15% 80%, rgba(45, 212, 160, 0.09), transparent 70%),
        linear-gradient(180deg, #091320 0%, #060D16 55%, #04080F 100%);
      display: flex;
      flex-direction: column;
      gap: 9.5px;
    }}
    /* Subtle architectural gridlines */
    .canvas::before {{
      content: "";
      position: absolute;
      inset: 11px;
      border: 1px solid #1E293B;
      border-radius: 10px;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(56, 189, 248, 0.025) 1px, transparent 1px),
        linear-gradient(90deg, rgba(56, 189, 248, 0.025) 1px, transparent 1px);
      background-size: 40px 40px;
    }}
    .corner {{
      position: absolute;
      width: 22px;
      height: 22px;
      border: 2px solid #22D3EE;
      pointer-events: none;
    }}
    .c-tl {{ top: 11px; left: 11px; border-right: 0; border-bottom: 0; border-top-left-radius: 10px; }}
    .c-tr {{ top: 11px; right: 11px; border-left: 0; border-bottom: 0; border-top-right-radius: 10px; }}
    .c-bl {{ bottom: 11px; left: 11px; border-right: 0; border-top: 0; border-bottom-left-radius: 10px; }}
    .c-br {{ bottom: 11px; right: 11px; border-left: 0; border-top: 0; border-bottom-right-radius: 10px; }}

    .cit {{
      font-family: {FONT_MONO};
      font-size: 0.86em;
      font-weight: 700;
      color: #38BDF8;
    }}
    .mono {{ font-family: {FONT_MONO}; }}

    /* Header */
    .hdr {{
      position: relative;
      z-index: 2;
      background: linear-gradient(180deg, rgba(14,27,43,0.95), rgba(8,17,29,0.95));
      border: 1px solid rgba(34, 211, 238, 0.42);
      border-radius: 9px;
      padding: 12px 18px 11px;
      box-shadow: 0 10px 28px rgba(0,0,0,0.45);
    }}
    .hdr-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 6px;
    }}
    .eyebrow {{
      font-family: {FONT_MONO};
      font-size: 9.8px;
      font-weight: 700;
      letter-spacing: 1.4px;
      color: #67E8F9;
      text-transform: uppercase;
    }}
    .pill-v2 {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 4px 12px;
      border-radius: 999px;
      background: #082334;
      border: 1px solid rgba(34,211,238,0.75);
      font-family: {FONT_MONO};
      font-size: 9.5px;
      font-weight: 700;
      color: #ECFEFF;
      letter-spacing: 0.7px;
    }}
    .dot-live {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #22C55E;
      box-shadow: 0 0 8px #22C55E;
    }}
    h1 {{
      font-family: {FONT_DISPLAY};
      font-size: 37px;
      line-height: 1.04;
      letter-spacing: 1.4px;
      background: linear-gradient(180deg, #FFFFFF 0%, #DCE8F5 68%, #9BC0DC 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      text-transform: uppercase;
    }}
    .hdr-sub {{
      margin-top: 5px;
      font-size: 12.2px;
      color: #CBD5E1;
      line-height: 1.35;
    }}
    .hdr-sub strong {{ color: #F8FAFC; }}

    /* Scale Comparison Bar Strip */
    .kpi-strip {{
      position: relative;
      z-index: 2;
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 9px;
    }}
    .kpi {{
      background: rgba(9, 19, 32, 0.94);
      border: 1px solid #1E3A5F;
      border-top: 2.5px solid var(--acc);
      border-radius: 7px;
      padding: 9px 10px 8px;
      text-align: center;
    }}
    .kpi-val {{
      font-family: {FONT_DISPLAY};
      font-size: 25px;
      font-weight: 700;
      color: #F8FAFC;
      line-height: 1.0;
    }}
    .kpi-val .arr {{
      font-size: 13px;
      color: var(--acc);
      margin: 0 2px;
    }}
    .kpi-old {{
      font-size: 13px;
      color: #64748B;
      font-weight: 600;
    }}
    .kpi-lbl {{
      margin-top: 3px;
      font-family: {FONT_MONO};
      font-size: 8.2px;
      font-weight: 700;
      letter-spacing: 0.6px;
      color: var(--acc);
      text-transform: uppercase;
    }}
    .kpi-bar {{
      margin-top: 5px;
      height: 4px;
      background: #132235;
      border-radius: 2px;
      overflow: hidden;
      display: flex;
    }}
    .kpi-bar span.old {{ background: #475569; height: 100%; }}
    .kpi-bar span.new {{ background: var(--acc); height: 100%; }}

    /* Section Card Base */
    .sec {{
      position: relative;
      z-index: 2;
      background: linear-gradient(180deg, rgba(11,22,36,0.95), rgba(6,13,23,0.97));
      border: 1px solid #1E3A5F;
      border-radius: 8px;
      padding: 9px 13px 9.5px;
    }}
    .sec-hdr {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid #1E293B;
      padding-bottom: 5px;
      margin-bottom: 7px;
    }}
    .sec-title {{
      display: flex;
      align-items: center;
      gap: 7px;
      font-family: {FONT_DISPLAY};
      font-size: 15.5px;
      font-weight: 700;
      letter-spacing: 0.9px;
      text-transform: uppercase;
      color: #F8FAFC;
      white-space: nowrap;
    }}
    .split-2 .sec-title {{
      font-size: 14.0px;
      letter-spacing: 0.65px;
    }}
    .sec-num {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 21px;
      height: 21px;
      border-radius: 50%;
      font-family: {FONT_DISPLAY};
      font-size: 12px;
      font-weight: 700;
      background: var(--sbg);
      border: 1.3px solid var(--scol);
      color: #ECFEFF;
    }}
    .sec-meta {{
      font-family: {FONT_MONO};
      font-size: 8.4px;
      color: #94A3B8;
    }}

    /* 1. Top 6 Verified Ecosystem Updates (2x3 grid) */
    .grid-6 {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 6.5px 9px;
    }}
    .u-card {{
      background: #081220;
      border: 1px solid #1E293B;
      border-left: 3.5px solid var(--c);
      border-radius: 5.5px;
      padding: 6.5px 9.5px;
    }}
    .u-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 2.5px;
    }}
    .u-tag {{
      font-family: {FONT_MONO};
      font-size: 7.8px;
      font-weight: 700;
      letter-spacing: 0.6px;
      color: var(--c);
      background: rgba(255,255,255,0.04);
      border: 1px solid var(--c);
      border-radius: 3px;
      padding: 1px 5px;
    }}
    .u-date {{
      font-family: {FONT_MONO};
      font-size: 7.7px;
      color: #94A3B8;
    }}
    .u-head {{
      font-size: 12.1px;
      font-weight: 700;
      color: #F8FAFC;
      line-height: 1.22;
    }}
    .u-body {{
      margin-top: 2px;
      font-size: 10.1px;
      color: #CBD5E1;
      line-height: 1.32;
    }}

    /* Growth sparkbar inside Catena-X card */
    .cx-bar {{
      margin-top: 5px;
      display: flex;
      align-items: center;
      gap: 7px;
      font-family: {FONT_MONO};
      font-size: 7.7px;
    }}
    .cx-track {{
      flex: 1;
      height: 7px;
      background: #0E2230;
      border-radius: 4px;
      position: relative;
      overflow: hidden;
    }}
    .cx-fill {{
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, #10B981 0%, #22C55E 65%, #86EFAC 100%);
    }}
    .cx-mark {{
      position: absolute;
      left: 17%;
      top: 0;
      bottom: 0;
      width: 2px;
      background: #F8FAFC;
    }}

    /* Middle Two-Column Split: Corrections + Community Feedback */
    .split-2 {{
      position: relative;
      z-index: 2;
      display: grid;
      grid-template-columns: 1.02fr 0.98fr;
      gap: 11px;
    }}

    /* Corrections table */
    table.corr {{
      width: 100%;
      border-collapse: collapse;
      font-size: 9.65px;
      line-height: 1.28;
    }}
    table.corr th {{
      text-align: left;
      font-family: {FONT_MONO};
      font-size: 7.6px;
      letter-spacing: 0.7px;
      color: #94A3B8;
      padding: 0 5px 5px;
      border-bottom: 1px solid #1E293B;
      text-transform: uppercase;
    }}
    table.corr td {{
      padding: 4.1px 4.5px;
      border-bottom: 1px solid rgba(30,41,59,0.65);
      vertical-align: top;
    }}
    table.corr tr:last-child td {{ border-bottom: 0; }}
    .bad {{
      color: #FCA5A5;
      text-decoration: line-through;
      text-decoration-color: rgba(248,113,113,0.7);
      font-family: {FONT_MONO};
      font-size: 8.4px;
    }}
    .good {{
      color: #A7F3D0;
      font-weight: 600;
      font-size: 9.2px;
    }}

    /* Feedback rows */
    .fb-list {{
      display: flex;
      flex-direction: column;
      gap: 4.6px;
    }}
    .fb-row {{
      display: flex;
      align-items: flex-start;
      gap: 7.5px;
      background: #081220;
      border: 1px solid #1E293B;
      border-radius: 5px;
      padding: 4.8px 7.5px;
      font-size: 9.25px;
      line-height: 1.25;
    }}
    .fb-id {{
      flex-shrink: 0;
      font-family: {FONT_MONO};
      font-size: 7.9px;
      font-weight: 700;
      padding: 2px 5px;
      border-radius: 3px;
      background: #0A2538;
      border: 1px solid #38BDF8;
      color: #7DD3FC;
    }}
    .fb-id.top {{
      background: #06392A;
      border-color: #2DD4A0;
      color: #6EE7B7;
    }}
    .fb-row strong {{ color: #F8FAFC; }}
    .fb-row span.note {{ color: #CBD5E1; }}
    .fb-caveat {{
      margin-top: 6px;
      background: rgba(245, 158, 11, 0.09);
      border: 1px dashed rgba(251, 191, 36, 0.55);
      border-radius: 4.5px;
      padding: 5px 8px;
      font-family: {FONT_MONO};
      font-size: 7.7px;
      color: #FDE68A;
      line-height: 1.32;
    }}

    /* Bottom Citation & Repo Card */
    .cite-grid {{
      display: grid;
      grid-template-columns: 1.12fr 0.88fr;
      gap: 12px;
      align-items: stretch;
    }}
    .bib-box {{
      background: #040B13;
      border: 1px solid #1E3A5F;
      border-radius: 5.5px;
      padding: 7px 9.5px;
      font-family: {FONT_MONO};
      font-size: 7.75px;
      line-height: 1.36;
      color: #BAE6FD;
      white-space: pre;
    }}
    .bib-k {{ color: #6EE7B7; font-weight: 700; }}
    .bib-f {{ color: #7DD3FC; }}
    .bib-v {{ color: #E2E8F0; }}
    .repo-pills {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 6px;
    }}
    .tier-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 5px;
    }}
    .tier {{
      background: #081220;
      border: 1px solid #1E293B;
      border-radius: 4.5px;
      padding: 4.5px 7px;
      font-family: {FONT_MONO};
      font-size: 7.7px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      color: #CBD5E1;
    }}
    .tier b {{ color: #67E8F9; font-size: 9.2px; }}
    .exports-line {{
      background: #071E26;
      border: 1px solid rgba(20,224,212,0.45);
      border-radius: 4.5px;
      padding: 5.5px 8px;
      font-family: {FONT_MONO};
      font-size: 7.8px;
      color: #99F6E4;
      text-align: center;
      font-weight: 600;
    }}

    /* Footer anchor citations strip */
    .ftr {{
      position: relative;
      z-index: 2;
      margin-top: auto;
      background: #050C15;
      border: 1px solid #1E293B;
      border-radius: 6px;
      padding: 7px 11px;
      font-family: {FONT_MONO};
      font-size: 6.75px;
      line-height: 1.42;
      color: #94A3B8;
    }}
    .ftr-top {{
      display: flex;
      justify-content: space-between;
      color: #67E8F9;
      font-weight: 700;
      font-size: 7.2px;
      margin-bottom: 3px;
      border-bottom: 1px solid #132235;
      padding-bottom: 2.5px;
    }}
  </style>
</head>
<body>
  <div class="canvas">
    <div class="corner c-tl"></div>
    <div class="corner c-tr"></div>
    <div class="corner c-bl"></div>
    <div class="corner c-br"></div>

    <!-- HEADER -->
    <div class="hdr">
      <div class="hdr-top">
        <div class="eyebrow">SLIDE 2 · COMPANION CHANGELOG &amp; AUDIT · THE GERMAN DIGITAL TWIN ECOSYSTEM</div>
        <div class="pill-v2"><span class="dot-live"></span>v1 (DEC 2025) → v2.0 (DEC 2026)</div>
      </div>
      <h1>WHAT CHANGED: v1 → v2.0 (2026)</h1>
      <div class="hdr-sub">
        From a single viral LinkedIn graphic (<strong>393 reactions · 54 comments</strong> <span class="cit">{c_v1}</span>) to an
        <strong>open, schema-validated atlas</strong> with an interactive explorer and
        <strong>{total_citations} numbered sources</strong>.
      </div>
    </div>

    <!-- KPI GROWTH STRIP -->
    <div class="kpi-strip">
      <div class="kpi" style="--acc:#22D3EE;">
        <div class="kpi-val"><span class="kpi-old">{v1_ent_count}</span><span class="arr">→</span>{total_entities}</div>
        <div class="kpi-lbl">Verified Entities</div>
        <div class="kpi-bar"><span class="old" style="width:26%"></span><span class="new" style="width:74%"></span></div>
      </div>
      <div class="kpi" style="--acc:#38BDF8;">
        <div class="kpi-val"><span class="kpi-old">{v1_std_count}</span><span class="arr">→</span>{total_standards}</div>
        <div class="kpi-lbl">Standards &amp; Laws</div>
        <div class="kpi-bar"><span class="old" style="width:12%"></span><span class="new" style="width:88%"></span></div>
      </div>
      <div class="kpi" style="--acc:#2DD4A0;">
        <div class="kpi-val"><span class="kpi-old">3</span><span class="arr">→</span>{len(reg.submodels["submodels"])}</div>
        <div class="kpi-lbl">Curated IDTA Templates</div>
        <div class="kpi-bar"><span class="old" style="width:5%"></span><span class="new" style="width:95%"></span></div>
      </div>
      <div class="kpi" style="--acc:#F59E0B;">
        <div class="kpi-val"><span class="kpi-old">4</span><span class="arr">→</span>{total_tools}</div>
        <div class="kpi-lbl">Open-Source Repos</div>
        <div class="kpi-bar"><span class="old" style="width:27%"></span><span class="new" style="width:73%"></span></div>
      </div>
      <div class="kpi" style="--acc:#A78BFA;">
        <div class="kpi-val"><span class="kpi-old">0</span><span class="arr">→</span>{total_citations}</div>
        <div class="kpi-lbl">Verified Citations</div>
        <div class="kpi-bar"><span class="new" style="width:100%"></span></div>
      </div>
    </div>

    <!-- SECTION 1: TOP 6 VERIFIED ECOSYSTEM UPDATES -->
    <div class="sec">
      <div class="sec-hdr">
        <div class="sec-title"><span class="sec-num" style="--scol:#22D3EE;--sbg:#083344;">1</span>TOP 6 VERIFIED ECOSYSTEM UPDATES (2025 → 2026)</div>
        <div class="sec-meta">ALL DATES &amp; FIGURES VERIFIED 2026-12-05</div>
      </div>
      <div class="grid-6">
        <div class="u-card" style="--c:#38BDF8;">
          <div class="u-top"><span class="u-tag">FEDERAL POLICY</span><span class="u-date">MAY 2025 CABINET</span></div>
          <div class="u-head">BMWK → BMWE · BMBF → BMFTR + BMDS <span class="cit">{c_cab}</span></div>
          <div class="u-body">Updated to post-May 2025 German federal ministries via the Chancellor's organizational decree, adding the new Federal Digital Ministry (<strong>BMDS</strong>).</div>
        </div>
        <div class="u-card" style="--c:#22C55E;">
          <div class="u-top"><span class="u-tag">PRODUCTION SCALE</span><span class="u-date">+487% ACTIVE ORGS</span></div>
          <div class="u-head">Catena-X Scaled 182 → 1,069 Companies <span class="cit">{c_catena}</span></div>
          <div class="u-body">Live automotive dataspace (via Cofinity-X) expanded nearly 6× between Dec 2025 and Sep 2026, linking &gt;60 of top 100 global auto suppliers.</div>
          <div class="cx-bar">
            <span style="color:#94A3B8;">182 ('25)</span>
            <div class="cx-track"><div class="cx-fill"></div><div class="cx-mark"></div></div>
            <span style="color:#86EFAC;font-weight:700;">1,069 ('26)</span>
          </div>
        </div>
        <div class="u-card" style="--c:#14E0D4;">
          <div class="u-top"><span class="u-tag">CORE STANDARDS</span><span class="u-date">JUL – DEC 2026</span></div>
          <div class="u-head">AAS v3.2 + IEC 63278-4:2026 <span class="cit">{c_aas}{c_api}{c_63278_4}</span></div>
          <div class="u-body">IDTA-01001 v3.2.0 added <strong>Batch</strong> to <code>assetKind</code>; API v3.2.1 shipped Dec 2026. Plus <strong>IEC 63278-4:2026</strong> (Sep) &amp; <strong>ISO 23247-5/-6:2026</strong> <span class="cit">{c_23247}{c_23247_6}</span>.</div>
        </div>
        <div class="u-card" style="--c:#F59E0B;">
          <div class="u-top"><span class="u-tag">EU REGULATION</span><span class="u-date">JUL 2026 / FEB 2027</span></div>
          <div class="u-head">EU DPP &amp; 6 Harmonised JTC 24 ENs <span class="cit">{c_dpp}{c_batt}</span></div>
          <div class="u-body">Added ESPR, Data Act, CRA &amp; Battery Reg. (mandatory passport <strong>Feb 18, 2027</strong>). Commission Dec. (EU) 2026/1736 cited EN 18216 &amp; 18219–18223.</div>
        </div>
        <div class="u-card" style="--c:#A78BFA;">
          <div class="u-top"><span class="u-tag">MARKET SHIFT</span><span class="u-date">2024 – JAN 2025</span></div>
          <div class="u-head">Software AG Carve-Up → Cumulocity MBO <span class="cit">{c_cum}{c_sag}</span></div>
          <div class="u-body">Replaced central v1 <em>Software AG</em> tower with independent <strong>Cumulocity</strong> (Jan 2025 MBO) after Silver Lake buyout &amp; divestitures.</div>
        </div>
        <div class="u-card" style="--c:#FB7185;">
          <div class="u-top"><span class="u-tag">LIGHTHOUSE STATUS</span><span class="u-date">JUN – NOV 2026</span></div>
          <div class="u-head">Manufacturing-X Initial Phases Concluded <span class="cit">{c_fx}{c_ax}</span></div>
          <div class="u-body">Initial funded phases ended for <strong>Factory-X</strong> (~€153M, Jun '26), <strong>Aerospace-X</strong> (~€56M, Jun '26), energy data-X, Semiconductor-X &amp; Chem-X; marked with explicit maturity rings.</div>
        </div>
      </div>
    </div>

    <!-- MIDDLE 2-COL SPLIT: TECHNICAL CORRECTIONS + COMMUNITY FEEDBACK -->
    <div class="split-2">
      <!-- SECTION 2: TECHNICAL & VISUAL CORRECTIONS -->
      <div class="sec">
        <div class="sec-hdr">
          <div class="sec-title"><span class="sec-num" style="--scol:#FB7185;--sbg:#3B111C;">2</span>TECHNICAL CORRECTIONS FROM v1</div>
          <div class="sec-meta">8 DEFECTS FIXED</div>
        </div>
        <table class="corr">
          <thead>
            <tr><th style="width:41%">v1 Issue / Artifact</th><th>v2.0 Verified Fix</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><span class="bad">OPC (Transport Layer)</span></td>
              <td class="good">Full stack: Modeling, Security &amp; Transport (IEC 62541 / OPC 30270) <span class="cit">{c_i4aas}</span></td>
            </tr>
            <tr>
              <td><span class="bad">AAS Header / Body</span></td>
              <td class="good">Environment holds shells and submodels. Shells reference submodels. <span class="cit">{c_aas}</span></td>
            </tr>
            <tr>
              <td><span class="bad">Panel B arrow → Layer 3</span></td>
              <td class="good">Re-routed directly to Layer 2 AAS v3.2 Core Crystal (now labeled!)</td>
            </tr>
            <tr>
              <td><span class="bad">Step 4 arrow → Academia</span></td>
              <td class="good">Horizontal collector bracket spans ALL Layer 4 districts</td>
            </tr>
            <tr>
              <td><span class="bad">Validate after View</span></td>
              <td class="good">Moved BEFORE Host (pre-deploy / CI/CD conformance)</td>
            </tr>
            <tr>
              <td><span class="bad">End-to-End. IoT / 0200b</span></td>
              <td class="good">100% vector text: HARTING, TRUMPF, IDTA 02006, 02027 (not 02024!) <span class="cit">{c_smt}</span></td>
            </tr>
            <tr>
              <td><span class="bad">Generic RAMI 4.0 cube</span></td>
              <td class="good">True 3-axis coordinate graphic (6 Layers × Lifecycle × Hierarchy)</td>
            </tr>
            <tr>
              <td><span class="bad">Missing L4b header / '3','4'</span></td>
              <td class="good">All 3 district titles balanced; replaced cryptic numbers with R&amp;D→OT / IT↔OT</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- SECTION 3: COMMUNITY FEEDBACK ADDRESSED -->
      <div class="sec">
        <div class="sec-hdr">
          <div class="sec-title"><span class="sec-num" style="--scol:#2DD4A0;--sbg:#063A2C;">3</span>COMMUNITY FEEDBACK ADDRESSED</div>
          <div class="sec-meta">6 EXAMPLES</div>
        </div>
        <div class="fb-list">
          <div class="fb-row">
            <span class="fb-id">C-01</span>
            <div><strong>Federated Durability Validated</strong> — <span class="note">Retained 4-layer separation of standard, governance &amp; sovereign highway.</span></div>
          </div>
          <div class="fb-row">
            <span class="fb-id">C-02</span>
            <div><strong>Semantics, Maturity &amp; Sectors</strong> — <span class="note">Added <strong>ECLASS 17.0</strong> <span class="cit">{c_eclass}</span>, <strong>HCDP</strong> <span class="cit">{c_hcdp}</span>, <strong>Furniture-X</strong> <span class="cit">{c_furn}</span>, plus explicit 4-state maturity rings (Live vs Pilot vs Funded vs Concluded).</span></div>
          </div>
          <div class="fb-row">
            <span class="fb-id top">C-03 ★</span>
            <div><strong>Make open source visible</strong> — <span class="note">Added an <strong>Open-Source Spine</strong> through the layers and a toolkit of {total_tools} repositories, including <strong>Eclipse Digital Twin</strong> projects <span class="cit">{c_edt}</span>.</span></div>
          </div>
          <div class="fb-row">
            <span class="fb-id">C-04</span>
            <div><strong>Global Reach Beyond Germany</strong> — <span class="note">Added <strong>IndustryApps</strong> (SG) <span class="cit">{c_indapp}</span>, DTC, RRI (JP) &amp; CESMII (US) plus dual-role OT+IT badges (Bosch, Siemens).</span></div>
          </div>
          <div class="fb-row">
            <span class="fb-id">C-05</span>
            <div><strong>System Integrators &amp; Consultants</strong> — <span class="note">Added dedicated ribbon: <strong>Accenture</strong> <span class="cit">{c_acc}</span>, Capgemini, MHP, msg, BearingPoint &amp; Deloitte.</span></div>
          </div>
          <div class="fb-row">
            <span class="fb-id">C-06</span>
            <div><strong>SME Transfer &amp; Free Learning</strong> — <span class="note">Added <strong>Transfer-X</strong> <span class="cit">{c_tx}</span> &amp; SCALE-MX hubs for accessible SME AAS/DPP adoption.</span></div>
          </div>
        </div>
        <div class="fb-caveat">
          All 54 comments and replies were reviewed. This card shows six examples. See <code>docs/feedback-resolution.md</code> for the full review.
        </div>
      </div>
    </div>

    <!-- SECTION 4: REPOSITORY STATS & HOW TO CITE -->
    <div class="sec">
      <div class="sec-hdr">
        <div class="sec-title"><span class="sec-num" style="--scol:#A78BFA;--sbg:#241545;">4</span>OPEN-SOURCE REPOSITORY &amp; HOW TO CITE ({total_citations} SOURCES)</div>
        <div class="sec-meta">LICENSE: CC-BY-4.0 · SCHEMA-VALIDATED JSON</div>
      </div>
      <div class="cite-grid">
        <div class="bib-box"><span class="bib-k">@misc</span>{{jannatabadi2026german_dt_ecosystem,
  <span class="bib-f">author</span>  = {{<span class="bib-v">Jannatabadi, Hadi</span>}},
  <span class="bib-f">title</span>   = {{{{<span class="bib-v">The German Digital Twin Ecosystem (v2.0, 2026)</span>}}}},
  <span class="bib-f">year</span>    = {{<span class="bib-v">2026</span>}}, <span class="bib-f">month</span> = {{<span class="bib-v">12</span>}}, <span class="bib-f">version</span> = {{<span class="bib-v">2.0.0</span>}},
  <span class="bib-f">note</span>    = {{<span class="bib-v">{total_entities} entities, {total_standards} stds, {total_citations} cited sources</span>}},
  <span class="bib-f">license</span> = {{<span class="bib-v">CC-BY-4.0 (data/visuals) · MIT (code)</span>}}
}}</div>
        <div class="repo-pills">
          <div class="tier-grid">
            <div class="tier"><span>Sources Verified</span><b>{verified_cit_count}/{total_citations}</b></div>
            <div class="tier"><span>Official / SDO</span><b>{tier_counts.get('primary-official', 0)} / {tier_counts.get('standards-body', 0)}</b></div>
            <div class="tier"><span>Consortia / OSS</span><b>{tier_counts.get('industry-consortium', 0)} / {tier_counts.get('open-source-repo', 0)}</b></div>
            <div class="tier"><span>Published SMTs</span><b>56 (58 IDs)</b></div>
          </div>
          <div class="exports-line">
            4K PNG · Vector PDF · Pure SVG · 7-Tab Explorer
          </div>
          <div class="exports-line" style="border-color:rgba(167,139,250,0.45);color:#DDD6FE;background:#150E29;">
            BibTeX · CSL-JSON · CITATION.cff · CSV · JSON Schema
          </div>
        </div>
      </div>
    </div>

    <!-- FOOTER ANCHOR CITATIONS -->
    <div class="ftr">
      <div class="ftr-top">
        <span>INLINE CITATION KEY ({len(used_delta)} SHOWN OF {total_citations} VERIFIED SOURCES IN citations/REFERENCES.md)</span>
        <span>DATA VERIFIED 2026-12-05 · © 2026 Hadi Jannatabadi · github.com/hadijannat/german-digital-twin-ecosystem · CC BY 4.0</span>
      </div>
      <div>{footer_refs}</div>
    </div>
  </div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Strict Citation & XML Verification
# ---------------------------------------------------------------------------

def verify_inline_citations(
    content: str,
    label: str,
    md_map: dict[int, str],
    expected_keys: set[str],
    reg: Registry,
) -> None:
    """Verify every single [N] token in the generated artifact against citations/REFERENCES.md."""
    # Remove XML/CSS syntax like [0..*] by stripping brackets around non-pure integers
    found_nums = {int(m) for m in re.findall(r"\[(\d+)\]", content)}
    expected_nums = {reg.key_to_num[k] for k in expected_keys}

    out_of_range = sorted(n for n in found_nums if n not in md_map)
    if out_of_range:
        raise ValueError(f"{label}: out-of-range citation indices {out_of_range}")

    unregistered = sorted(found_nums - expected_nums)
    if unregistered:
        raise ValueError(
            f"{label}: found literal [N] tokens not produced via Registry.cite(): {unregistered}"
        )

    missing = sorted(expected_nums - found_nums)
    if missing:
        raise ValueError(f"{label}: registered citation keys absent from output: {missing}")

    print(
        f"  [OK] {label}: {len(found_nums)} unique inline citations verified 1:1 against REFERENCES.md "
        f"(range [{min(found_nums)}]..[{max(found_nums)}])"
    )


def verify_svg_xml(svg_path: Path) -> None:
    """Verify SVG is well-formed standalone XML with zero <foreignObject> or external http(s) hrefs."""
    text = svg_path.read_text(encoding="utf-8")
    root = ET.fromstring(text)
    if not root.tag.endswith("svg"):
        raise ValueError(f"Root tag is not <svg>: {root.tag}")
    if "<foreignObject" in text:
        raise ValueError("Standalone SVG must not contain <foreignObject>")
    if re.search(r'(?:xlink:)?href\s*=\s*["\']https?://', text):
        raise ValueError("Standalone SVG must not reference external http(s) assets")
    print(f"  [OK] XML check passed: {svg_path.name} ({svg_path.stat().st_size:,} bytes, viewBox={root.attrib.get('viewBox')})")


# ---------------------------------------------------------------------------
# Headless Playwright Export (4K PNG, Vector PDF, 4:5 Delta Card PNG)
# ---------------------------------------------------------------------------

def render_with_playwright() -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError as exc:
        if exc.name != "playwright":
            raise
        raise SystemExit(
            "PNG/PDF export requires Playwright. In this Python environment, run "
            "'python3 -m pip install playwright' and 'python3 -m playwright install chromium'. "
            "Use --no-browser for the SVG and HTML outputs."
        ) from exc

    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {"headless": True}
        chrome_path = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        try:
            browser = p.chromium.launch(**launch_kwargs)
        except Exception:
            if chrome_path.exists():
                launch_kwargs["executable_path"] = str(chrome_path)
                browser = p.chromium.launch(**launch_kwargs)
            else:
                raise

        # 1. Hero 4K PNG (1920x1080 @ 2x = 3840x2160) & Vector Landscape PDF
        ctx_hero = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=2,
        )
        page = ctx_hero.new_page()
        page.goto(OUT_POSTER_HTML.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(OUT_PNG), full_page=False, type="png")
        page.emulate_media(media="print")
        page.pdf(
            path=str(OUT_PDF),
            width="1920px",
            height="1080px",
            print_background=True,
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            prefer_css_page_size=True,
        )
        ctx_hero.close()

        # 2. Companion 4:5 Delta Card PNG (960x1200 @ 2x = 1920x2400)
        ctx_delta = browser.new_context(
            viewport={"width": 960, "height": 1200},
            device_scale_factor=2,
        )
        dpage = ctx_delta.new_page()
        dpage.goto(OUT_DELTA_HTML.as_uri(), wait_until="load")
        dpage.evaluate("document.fonts.ready")
        ftr_bottom = dpage.evaluate(
            "() => document.querySelector('.ftr')?.getBoundingClientRect().bottom || 0"
        )
        if ftr_bottom > 1190:
            raise RuntimeError(f"Delta card footer overflows canvas: bottom={ftr_bottom:.1f}px (>1190)")
        print(f"  [OK] Delta card layout check: footer bottom={ftr_bottom:.1f}px / 1200px")
        dpage.screenshot(path=str(OUT_DELTA_PNG), full_page=False, type="png")
        ctx_delta.close()

        browser.close()

    for path, expected in ((OUT_PNG, (3840, 2160)), (OUT_DELTA_PNG, (1920, 2400))):
        with path.open("rb") as stream:
            header = stream.read(24)
        if header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR":
            raise ValueError(f"{path.name} is missing its PNG header")
        dimensions = struct.unpack(">II", header[16:24])
        if dimensions != expected:
            raise ValueError(f"{path.name}: expected {expected}, found {dimensions}")
        print(f"  [OK] {path.name}: {dimensions[0]}x{dimensions[1]} px ({path.stat().st_size:,} bytes)")
    print(f"  [OK] {OUT_PDF.name}: {OUT_PDF.stat().st_size:,} bytes")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & export German Digital Twin Ecosystem v2.0 posters.")
    parser.add_argument("--no-browser", action="store_true", help="Only write SVG and HTML; skip PNG/PDF rendering.")
    args = parser.parse_args()

    POSTER_SRC_DIR.mkdir(parents=True, exist_ok=True)
    reg = Registry()
    md_map = reg.verify_against_references_md()
    print(f"Loaded canonical dataset: {len(reg.ecosystem['entities'])} entities, "
          f"{len(reg.standards['standards'])} standards, {len(reg.toolkit['tools'])} OSS tools, "
          f"{len(reg.citations)} verified citations (100% synced with REFERENCES.md).")

    # Build Hero SVG + HTML
    svg_content = build_hero_svg(reg)
    OUT_SVG.write_text(svg_content, encoding="utf-8")
    verify_svg_xml(OUT_SVG)
    verify_inline_citations(svg_content, "Hero SVG", md_map, reg.used_keys_poster, reg)

    poster_html = build_poster_html(svg_content)
    OUT_POSTER_HTML.write_text(poster_html, encoding="utf-8")
    print(f"  [OK] Wrote {OUT_POSTER_HTML.relative_to(REPO_ROOT)}")

    # Build Delta Card HTML
    delta_html = build_delta_card_html(reg)
    OUT_DELTA_HTML.write_text(delta_html, encoding="utf-8")
    verify_inline_citations(delta_html, "Delta Card HTML", md_map, reg.used_keys_delta, reg)
    print(f"  [OK] Wrote {OUT_DELTA_HTML.relative_to(REPO_ROOT)}")

    if not args.no_browser:
        print("Rendering PNG (4K & 4:5) and vector PDF via headless Playwright Chromium...")
        render_with_playwright()

    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
