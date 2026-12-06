"""Procedural 48 kHz soundscape for the German Digital Twin Ecosystem 2026 Bionic 3D Film.

Sonic direction: Modern German Precision Bionics (Festo Bionic x Dieter Rams Museum Film).
Single coherent harmonic center (D Dorian -> open Dadd9 resolution), restrained architectural
bed, and razor-aligned micro-mechanical, pneumatic, and crystalline engineering accents driven
strictly by `bionic-sim/bionic-film/timeline.json`.

Usage:
    python3 "$SKILL_DIR/run_sfx.py" bionic-sim/bionic-shared/score.py
"""

import math
import os
import shutil

from sfx import synth
from sfx.dsp import add, biquad, hp, lp, reverb, svf, zeros
from sfx.score_kit import airy, env_fade, hz, thud
from sfx.synth import SR, bandnoise, bass, blip, chime, click, envelope, epiano, pad, sample, whoosh

# Ensure CC0 OGG samples decode cleanly on macOS / Linux / Windows.
synth.FFMPEG = os.environ.get("FFMPEG") or shutil.which("ffmpeg") or synth.FFMPEG

TIMELINE = "../bionic-film/timeline.json"
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "bionic-score.wav"))
TARGET_LUFS = -14.0
SEED = 2026


# ------------------------------------------------------------------ custom bionic voices


def glass_note(freq, dur=1.4, tau=0.45, shimmer=0.22):
    """Crystalline architectural glass / resonant harmonic tone (pure fundamental + glass partials)."""
    n = max(1, int(dur * SR))
    out = [0.0] * n
    w1 = 2.0 * math.pi * freq / SR
    w2 = 2.0 * math.pi * (freq * 2.0) / SR
    w3 = 2.0 * math.pi * (freq * 2.998) / SR
    w4 = 2.0 * math.pi * (freq * 4.012) / SR
    sin = math.sin
    exp = math.exp
    atk = 0.008
    for k in range(n):
        t = k / SR
        a = (t / atk if t < atk else 1.0) * exp(-t / tau)
        tone = (
            sin(w1 * k)
            + 0.24 * sin(w2 * k) * exp(-t / (tau * 0.6))
            + shimmer * sin(w3 * k) * exp(-t / (tau * 0.35))
            + (shimmer * 0.45) * sin(w4 * k) * exp(-t / (tau * 0.22))
        )
        out[k] = a * tone
    return env_fade(out, 0.004, min(0.12, dur * 0.25))


def marimba_glass(freq, dur=0.38):
    """Tactile German precision marimba-glass pulse for ascending helix data boluses."""
    n = max(1, int(dur * SR))
    out = [0.0] * n
    w1 = 2.0 * math.pi * freq / SR
    w2 = 2.0 * math.pi * (freq * 3.98) / SR
    sin = math.sin
    exp = math.exp
    for k in range(n):
        t = k / SR
        atk = min(1.0, t / 0.0025)
        body = sin(w1 * k) * exp(-t / 0.115)
        wood = 0.32 * sin(w2 * k) * exp(-t / 0.022)
        out[k] = atk * (body + wood)
    return env_fade(out, 0.002, 0.04)


def bionic_breath(dur, f_base=73.42, rate=0.45):
    """Subtle organic diaphragm pulse (D2 fundamental + filtered air)."""
    n = max(1, int(dur * SR))
    w1 = 2.0 * math.pi * f_base / SR
    w2 = 2.0 * math.pi * (f_base * 2.0) / SR
    wr = 2.0 * math.pi * rate / SR
    sin = math.sin
    air = bandnoise(n, lambda k: 340.0 + 140.0 * sin(wr * k), q=1.1)
    out = []
    for k in range(n):
        lfo = 0.55 + 0.45 * sin(wr * k - math.pi / 2.0)
        sub = 0.65 * sin(w1 * k) + 0.22 * sin(w2 * k)
        out.append(lfo * (0.42 * sub + 0.18 * air[k]))
    return env_fade(out, min(0.45, dur * 0.25), min(0.55, dur * 0.3))


def gimbal_tick(freq=3100.0):
    """Crisp micro-mechanical titanium gimbal detent tick (RAMI 4.0)."""
    n = int(0.036 * SR)
    w1 = 2.0 * math.pi * freq / SR
    w2 = 2.0 * math.pi * (freq * 1.47) / SR
    sin = math.sin
    exp = math.exp
    noise = bandnoise(n, lambda k: freq * 1.2, q=1.4)
    out = [
        (0.75 * sin(w1 * k) + 0.35 * sin(w2 * k)) * exp(-(k / SR) / 0.0055)
        + 0.65 * noise[k] * exp(-(k / SR) / 0.0022)
        for k in range(n)
    ]
    return out


def servo_step(dur=0.22, f0=320.0, f1=540.0):
    """Clean precision micro-servo actuation glide (Factory-X articulated arm)."""
    n = max(1, int(dur * SR))
    out = [0.0] * n
    ph = 0.0
    grit = bandnoise(n, lambda k: 1800.0 + 900.0 * (k / n), q=1.6)
    sin = math.sin
    for k in range(n):
        u = k / n
        f = f0 + (f1 - f0) * (3.0 * u * u - 2.0 * u * u * u)
        ph += 2.0 * math.pi * f / SR
        env = math.sin(math.pi * u) ** 0.8
        tone = 0.55 * sin(ph) + 0.22 * sin(2.0 * ph) + 0.10 * sin(3.0 * ph)
        out[k] = env * (tone * 0.5 + grit[k] * 0.45)
    return out


def turbine_swell(dur=1.6, f_root=146.83):
    """Silky airy turbofan rotor harmonic swell (Aerospace-X) tuned in D Dorian."""
    n = max(1, int(dur * SR))
    air = bandnoise(n, lambda k: 420.0 + 1350.0 * math.sin(math.pi * k / n), q=0.9)
    out = [0.0] * n
    ph = 0.0
    sin = math.sin
    for k in range(n):
        u = k / n
        env = math.sin(math.pi * u) ** 1.35
        f = f_root * (1.0 + 0.25 * math.sin(math.pi * u))
        ph += 2.0 * math.pi * f / SR
        hum = 0.55 * sin(ph) + 0.30 * sin(2.0 * ph) + 0.14 * sin(3.0 * ph)
        out[k] = env * (0.45 * hum + 0.65 * air[k])
    return env_fade(out, 0.12, 0.22)


def titanium_lock():
    """Crisp precision titanium mechanical lock-in click + damped chassis seat."""
    n = int(0.24 * SR)
    out = zeros(n)
    # Two micro-staged latch transients (22 ms apart) + warm damped housing resonance
    add(out, click(3600, 0.022), 0, 0.72)
    add(out, click(2150, 0.032), int(0.022 * SR), 0.95)
    add(out, thud(73.42, 0.055, 0.22), int(0.020 * SR), 0.68)
    add(out, glass_note(hz("D5"), 0.18, tau=0.055, shimmer=0.18), int(0.022 * SR), 0.32)
    return out


def triangle_shimmer(dur=1.5):
    """Subtle acoustic metallic shimmer extracted from the CC0 triangle sample."""
    raw = sample("fs-349504-triangle-open-04.ogg", start=0.0, dur=dur)
    # Trim harsh attack slightly and keep luminous upper shimmer
    clean = biquad(raw, hp(1800.0, q=0.7071))
    return env_fade(clean, 0.015, min(0.35, dur * 0.4))


def stereo_reverb_put(mix, t, mono_sig, gain=1.0, pan=0.0, wet=0.35, size=0.68):
    """Place a mono accent with stereo architectural hall reflection."""
    mix.put(t, mono_sig, gain=gain, pan=pan)
    pad_tail = mono_sig + zeros(int(0.9 * SR))
    wl, wr = reverb(pad_tail, size=size, damp=0.45, scale=0.85)
    mix.put_stereo(t, wl, wr, gain=gain * wet)


# ------------------------------------------------------------------ main timeline score


def score(mix, tl):
    dur = float(tl["duration"])
    beats = tl["beats"]

    # Read EVERY beat timestamp strictly from timeline.json.
    t_hero = float(beats["hero_intro"])
    t_roots = float(beats["roots_govern"])
    t_heart = float(beats["heart_cutaway"])
    t_spine = float(beats["oss_spine"])
    t_highway = float(beats["highway_exchange"])
    t_canopy = float(beats["canopy_explode"])
    t_finale = float(beats["reassemble_finale"])

    # Derived spans between beats (no hardcoded durations).
    d_hero = max(0.2, t_roots - t_hero)
    d_roots = max(0.2, t_heart - t_roots)
    d_heart = max(0.2, t_spine - t_heart)
    d_spine = max(0.2, t_highway - t_spine)
    d_highway = max(0.2, t_canopy - t_highway)
    d_canopy = max(0.2, t_finale - t_canopy)
    d_finale = max(0.2, dur - t_finale)

    # -------------------------------------------------------------- 0. Architectural harmonic bed
    # Coherent D Dorian harmonic progression resolving to serene open Dadd9 at finale.
    pad_chords = [
        (t_hero, [hz("D3"), hz("A3"), hz("C4"), hz("E4")]),                 # Dm9 luminous studio opening
        (t_roots, [hz("D2"), hz("A2"), hz("D3"), hz("G3"), hz("E4")]),     # D-G architectural foundation
        (t_heart, [hz("F2"), hz("C3"), hz("E3"), hz("A3"), hz("G4")]),     # Fmaj9 glass transparency
        (t_spine, [hz("C3"), hz("G3"), hz("D4"), hz("E4"), hz("A4")]),     # C6/9 ascending emerald clarity
        (t_highway, [hz("A2"), hz("E3"), hz("G3"), hz("B3"), hz("D4")]),   # Am11 sovereign industrial poise
        (t_canopy, [hz("G2"), hz("D3"), hz("A3"), hz("C4"), hz("E4")]),    # G13sus4 expansive bloom
        (t_finale, [hz("D2"), hz("A2"), hz("D3"), hz("E3"), hz("A3")]),    # Open Dadd9 serene resolution
    ]

    # Dynamic breathing envelope: gentle swell at start, restrained under accents, smooth silence before end.
    t_lock = t_finale + 0.48 * d_finale
    t_end_fade = dur - 0.24 * d_finale
    t_silence = dur - 0.07 * d_finale
    pad_env = envelope([
        (t_hero, 0.0),
        (t_hero + 0.28 * d_hero, 0.68),
        (t_roots, 0.72),
        (t_heart, 0.68),
        (t_spine, 0.62),
        (t_highway, 0.70),
        (t_canopy, 0.80),
        (t_canopy + 0.35 * d_canopy, 0.82),
        (t_finale, 0.60),
        (t_lock, 0.76),
        (t_end_fade, 0.18),
        (t_silence, 0.0),
        (dur, 0.0),
    ])

    pl, pr = pad(dur, pad_chords, volume=pad_env, detune=0.42, tremolo=0.07, xfade=0.45)
    # Sculpt pad warmth: gentle low-pass so high glass & mechanical accents cut through effortlessly.
    pl = svf(pl, 2400.0, 0.65, "lp")
    pr = svf(pr, 2400.0, 0.65, "lp")
    mix.put_stereo(0.0, pl, pr, gain=0.145)

    # Subtle gallery room tone floor (CC0 recorded room ambience, ultra-quiet, cleanly faded).
    room_dur = min(19.5, t_silence - 0.2)
    room = biquad(sample("fs-426767-apartment-room-tone-wav.ogg", start=0.2, dur=room_dur), lp(1500.0))
    room = env_fade(room, 0.8, 1.6)
    mix.put(t_hero, room, gain=0.012, pan=0.0)

    # Warm restrained e-piano architectural harmonic anchors on each major beat (museum film feel).
    ep_bus = zeros(int(dur * SR))
    ep_voicings = [
        (t_hero + 0.03 * d_hero, ["D3", "A3", "E4", "F4"], 0.66, d_hero * 0.95),
        (t_roots + 0.015 * d_roots, ["D3", "G3", "A3", "E4"], 0.62, d_roots * 0.78),
        (t_heart + 0.015 * d_heart, ["F3", "A3", "C4", "E4"], 0.60, d_heart * 0.68),
        (t_spine + 0.015 * d_spine, ["C3", "G3", "D4", "E4"], 0.58, d_spine * 0.68),
        (t_highway + 0.015 * d_highway, ["A2", "E3", "B3", "C4"], 0.64, d_highway * 0.72),
        (t_canopy + 0.015 * d_canopy, ["G3", "C4", "D4", "A4"], 0.70, d_canopy * 0.80),
        (t_lock, ["D3", "A3", "E4", "A4"], 0.74, max(0.35, t_silence - t_lock)),
    ]
    for bt, notes, vel, ndur in ep_voicings:
        for idx, note in enumerate(notes):
            t_note = bt + idx * 0.016
            if t_note < t_silence - 0.15:
                clip_dur = min(ndur, max(0.18, t_silence - t_note))
                add(ep_bus, epiano(hz(note), clip_dur, vel=vel, decay=min(1.25, clip_dur * 0.58)), int(t_note * SR))
    ep_bus = svf(ep_bus, 3100.0, 0.65, "lp")
    ep_wl, ep_wr = reverb(ep_bus, size=0.62, damp=0.52, scale=0.88)
    ep_l = [0.65 * d + 0.38 * w for d, w in zip(ep_bus, ep_wl)]
    ep_r = [0.65 * d + 0.38 * w for d, w in zip(ep_bus, ep_wr)]
    # Taper e-piano bus cleanly to zero by t_silence
    sil_idx = min(len(ep_l), int(t_silence * SR))
    fade_start = min(sil_idx, int(t_end_fade * SR))
    for i in range(fade_start, sil_idx):
        g = (sil_idx - i) / max(1, sil_idx - fade_start)
        ep_l[i] *= g * g
        ep_r[i] *= g * g
    for i in range(sil_idx, len(ep_l)):
        ep_l[i] = 0.0
        ep_r[i] = 0.0
    env_fade(ep_l, 0.06, 0.01)
    env_fade(ep_r, 0.06, 0.01)
    mix.put_stereo(0.0, ep_l, ep_r, gain=0.125)

    # -------------------------------------------------------------- 1. hero_intro (0.0 -> 2.5)
    # Soft luminous architectural studio chord swell + subtle breathing organic pulse.
    mix.put(t_hero, bionic_breath(d_hero * 1.1, f_base=hz("D2"), rate=0.42), gain=0.18, pan=0.0)
    mix.put(t_hero + 0.04 * d_hero, airy(d_hero * 0.65, 280.0, 920.0, level=0.45), gain=0.08, pan=0.0)
    stereo_reverb_put(
        mix,
        t_hero + 0.06 * d_hero,
        chime([hz("D4"), hz("A4"), hz("E5")], dur=min(2.1, d_hero * 0.9), tau=0.65),
        gain=0.13,
        pan=0.0,
        wet=0.42,
        size=0.72,
    )

    # -------------------------------------------------------------- 2. roots_govern (2.5 -> 6.0)
    # Deep warm resonant foundation sub-tone + crisp precision micro-mechanical RAMI 4.0 gimbal ticks.
    mix.put(t_roots, airy(d_roots * 0.28, 860.0, 320.0, level=0.55), gain=0.09, pan=0.0)
    mix.put(t_roots + 0.02 * d_roots, bass(hz("D2"), dur=min(2.2, d_roots * 0.65), vel=0.85), gain=0.30, pan=0.0)
    mix.put(t_roots + 0.03 * d_roots, thud(hz("D2"), decay=0.16, dur=0.48), gain=0.20, pan=0.0)
    mix.put(t_roots + 0.45 * d_roots, bass(hz("G2"), dur=min(1.6, d_roots * 0.48), vel=0.65), gain=0.22, pan=0.0)

    # 3-axis RAMI 4.0 precision gimbal detent ticks (6 calibrated micro-ticks across the sweep).
    gimbal_fracs = (0.06, 0.19, 0.34, 0.50, 0.66, 0.80)
    gimbal_freqs = (2900.0, 3250.0, 3550.0, 3100.0, 3450.0, 3850.0)
    gimbal_pans = (-0.32, 0.0, 0.32, -0.22, 0.22, 0.0)
    for frac, gf, gp in zip(gimbal_fracs, gimbal_freqs, gimbal_pans):
        tg = t_roots + frac * d_roots
        mix.put(tg, gimbal_tick(gf), gain=0.22, pan=gp)
        # Subtle sympathetic resonant glass harmonic on every 2nd axis detent
        if frac in (0.19, 0.50, 0.80):
            mix.put(tg, blip(hz("A4") if frac < 0.6 else hz("D5"), dur=0.24, tau=0.07), gain=0.08, pan=gp)

    # -------------------------------------------------------------- 3. heart_cutaway (6.0 -> 10.5)
    # Smooth pneumatic bionic air-release hiss on glass cutaway + 5 AAS v3.2 crystalline iris petals
    # + golden-metallic chime pulses crossing the OPC UA / I4AAS bridge.
    t_cutaway_open = t_heart + 0.04 * d_heart  # aligns with cutaway engagement (~6.18s)
    mix.put(t_heart, click(2800.0, 0.035), gain=0.24, pan=0.0)
    mix.put(t_cutaway_open, whoosh(d_heart * 0.24, 1800.0, 5200.0, peak=0.35, q=0.75), gain=0.16, pan=0.0)
    mix.put(t_cutaway_open + 0.02 * d_heart, airy(d_heart * 0.28, 3200.0, 1400.0, level=0.55), gain=0.11, pan=0.0)

    # 5 AAS v3.2 Submodel Iris Petals unfolding (02006 / 02023 / 02035 / 02099-1 / 02027)
    petal_notes = ("D5", "E5", "A5", "C6", "E6")
    petal_pans = (-0.42, -0.21, 0.0, 0.21, 0.42)
    for idx, (note, ppan) in enumerate(zip(petal_notes, petal_pans)):
        tp = t_cutaway_open + (0.02 + idx * 0.055) * d_heart
        mix.put(tp, gimbal_tick(3600.0 + idx * 180.0), gain=0.13, pan=ppan)
        stereo_reverb_put(
            mix,
            tp,
            glass_note(hz(note), dur=1.25, tau=0.38, shimmer=0.26),
            gain=0.15,
            pan=ppan,
            wet=0.45,
            size=0.72,
        )

    # Subtle CC0 real triangle crystalline resonance kissing the 5th petal bloom
    mix.put(t_cutaway_open + 0.24 * d_heart, triangle_shimmer(min(1.6, d_heart * 0.36)), gain=0.055, pan=0.18)

    # Golden-metallic OPC UA / I4AAS suspension bridge pulses crossing left -> center -> right
    bridge_pulses = (
        (0.46, ("A5", "E6"), -0.45),
        (0.64, ("C6", "G6"), 0.0),
        (0.82, ("D6", "A6"), 0.45),
    )
    for bfrac, bnotes, bpan in bridge_pulses:
        tb = t_heart + bfrac * d_heart
        mix.put(tb, click(4200.0, 0.022), gain=0.14, pan=bpan)
        stereo_reverb_put(
            mix,
            tb,
            chime([hz(n) for n in bnotes], dur=1.1, tau=0.34),
            gain=0.13,
            pan=bpan,
            wet=0.40,
            size=0.66,
        )

    # -------------------------------------------------------------- 4. oss_spine (10.5 -> 14.0)
    # Smooth vertical air glide + 4 clean ascending tactile marimba/glass pulse clicks:
    # Create -> Validate -> Host -> View climbing the emerald helix.
    mix.put(t_spine, airy(d_spine * 0.30, 520.0, 1750.0, level=0.50), gain=0.10, pan=0.0)
    mix.put(t_spine + 0.01 * d_spine, bass(hz("C2"), dur=min(1.8, d_spine * 0.55), vel=0.72), gain=0.22, pan=0.0)

    helix_stages = (
        (0.10, "A4", -0.30),  # Create
        (0.32, "C5", -0.10),  # Validate
        (0.54, "D5", 0.10),   # Host
        (0.76, "E5", 0.30),   # View
    )
    for idx, (hfrac, hnote, hpan) in enumerate(helix_stages):
        th = t_spine + hfrac * d_spine
        mix.put(th, click(2500.0 + idx * 350.0, 0.024), gain=0.28, pan=hpan)
        stereo_reverb_put(
            mix,
            th,
            marimba_glass(hz(hnote), dur=0.46),
            gain=0.34,
            pan=hpan,
            wet=0.32,
            size=0.58,
        )
        # Delicate ascending arterial harmonic echo on stage 4 (View)
        if idx == 3:
            stereo_reverb_put(
                mix,
                th + 0.05 * d_spine,
                glass_note(hz("A5"), dur=0.9, tau=0.28, shimmer=0.22),
                gain=0.11,
                pan=0.35,
                wet=0.42,
                size=0.68,
            )

    # -------------------------------------------------------------- 5. highway_exchange (14.0 -> 18.0)
    # Factory-X precision servo clicks + Aerospace-X airy turbine hum swell + Catena-X LIVE 1,069 harmonic surge.
    mix.put(t_highway, whoosh(d_highway * 0.20, 480.0, 1900.0, peak=0.45, q=0.85), gain=0.11, pan=-0.15)

    # Catena-X LIVE 1,069 confident harmonic surge pulse (centered hero accent on entry + secondary confirmation)
    t_catena = t_highway + 0.08 * d_highway
    mix.put(t_catena, bass(hz("A2"), dur=min(1.6, d_highway * 0.45), vel=0.88), gain=0.26, pan=0.0)
    mix.put(t_catena, thud(hz("A2"), decay=0.11, dur=0.34), gain=0.18, pan=0.0)
    stereo_reverb_put(
        mix,
        t_catena,
        chime([hz("A4"), hz("E5"), hz("A5"), hz("B5")], dur=1.6, tau=0.48),
        gain=0.17,
        pan=0.0,
        wet=0.38,
        size=0.68,
    )

    # Factory-X 3-joint articulated arm precision servo actuations (left-stage mechanical choreography)
    servo_cues = (
        (0.24, 310.0, 480.0, -0.35),
        (0.36, 480.0, 390.0, -0.25),
        (0.49, 390.0, 560.0, -0.18),
    )
    for sfrac, f0, f1, span in servo_cues:
        ts = t_highway + sfrac * d_highway
        mix.put(ts, gimbal_tick(3400.0), gain=0.22, pan=span)
        mix.put(ts + 0.012, servo_step(dur=0.24, f0=f0, f1=f1), gain=0.11, pan=span)

    # Aerospace-X smooth airy turbofan rotor swell (right-stage airflow)
    t_aero = t_highway + 0.44 * d_highway
    mix.put(t_aero, turbine_swell(dur=d_highway * 0.46, f_root=hz("D3")), gain=0.16, pan=0.28)

    # energy data-X clean harmonic induction chime accent near end of highway sweep
    t_energy = t_highway + 0.78 * d_highway
    stereo_reverb_put(
        mix,
        t_energy,
        glass_note(hz("E5"), dur=0.85, tau=0.28, shimmer=0.24),
        gain=0.13,
        pan=0.22,
        wet=0.35,
        size=0.62,
    )

    # -------------------------------------------------------------- 6. canopy_explode (18.0 -> 21.5)
    # Multi-stage bionic pneumatic bloom whoosh + lush opening harmonic shimmer across all 5 strata
    # + 4 canopy petals + descending IEC 62890 golden feedback motes.
    mix.put(t_canopy, whoosh(d_canopy * 0.44, 240.0, 3600.0, peak=0.42, q=0.72), gain=0.22, pan=0.0)
    mix.put(t_canopy + 0.02 * d_canopy, bass(hz("G2"), dur=min(2.2, d_canopy * 0.65), vel=0.85), gain=0.26, pan=0.0)

    # 5 staggered strata pneumatic separation micro-vents + crystalline open chord bloom
    strata_notes = ("D4", "A4", "C5", "E5", "A5")
    strata_pans = (-0.50, -0.25, 0.0, 0.25, 0.50)
    for idx, (snote, span) in enumerate(zip(strata_notes, strata_pans)):
        te = t_canopy + (0.02 + idx * 0.075) * d_canopy
        mix.put(te, click(2900.0 + idx * 240.0, 0.026), gain=0.16, pan=span)
        mix.put(te + 0.01, airy(0.28, 900.0 + idx * 320.0, 2400.0 + idx * 420.0, level=0.45), gain=0.09, pan=span)
        stereo_reverb_put(
            mix,
            te,
            glass_note(hz(snote), dur=1.65, tau=0.58, shimmer=0.28),
            gain=0.14,
            pan=span,
            wet=0.48,
            size=0.76,
        )

    # CC0 real triangle shimmer blooming on canopy apex
    mix.put(t_canopy + 0.34 * d_canopy, triangle_shimmer(min(1.8, d_canopy * 0.52)), gain=0.065, pan=-0.15)

    # 4 delicate descending IEC 62890 golden feedback motes floating downward
    mote_notes = ("E6", "D6", "C6", "A5")
    mote_pans = (0.36, 0.12, -0.12, -0.36)
    for idx, (mnote, mpan) in enumerate(zip(mote_notes, mote_pans)):
        tm = t_canopy + (0.56 + idx * 0.09) * d_canopy
        mix.put(tm, blip(hz(mnote), dur=0.28, tau=0.085), gain=0.095, pan=mpan)

    # -------------------------------------------------------------- 7. reassemble_finale (21.5 -> 24.0)
    # Reverse pneumatic draw-in + crisp precision titanium mechanical lock-in click
    # + serene warm resolving final chord tapering smoothly to silence before 24.0s.
    draw_dur = max(0.35, t_lock - t_finale)
    mix.put(t_finale, whoosh(draw_dur, 3200.0, 320.0, peak=0.72, q=0.78), gain=0.20, pan=0.0)

    # Subtle accelerating guide clicks converging inward into the lock-in
    for idx, frac in enumerate((0.12, 0.26, 0.38)):
        tc = t_finale + frac * d_finale
        mix.put(tc, gimbal_tick(2700.0 + idx * 350.0), gain=0.15, pan=(-0.28 + idx * 0.14))

    # Crisp precision titanium mechanical lock-in right at unified snap (~22.70s)
    mix.put(t_lock, titanium_lock(), gain=0.44, pan=0.0)
    mix.put(t_lock, env_fade(bass(hz("D2"), dur=max(0.35, t_silence - t_lock), vel=0.80), 0.01, 0.35), gain=0.24, pan=0.0)

    # Serene warm resolving final Dadd9 harmonic chime tapering cleanly to silence before 24.0s
    resolve_dur = max(0.35, t_silence - t_lock)
    resolve_chime = env_fade(
        chime([hz("D4"), hz("A4"), hz("E5"), hz("A5")], dur=resolve_dur, tau=resolve_dur * 0.36),
        0.012,
        resolve_dur * 0.55,
    )
    wl, wr = reverb(resolve_chime, size=0.62, damp=0.55, scale=0.82)
    env_fade(wl, 0.01, resolve_dur * 0.58)
    env_fade(wr, 0.01, resolve_dur * 0.58)
    mix.put(t_lock, resolve_chime, gain=0.20, pan=0.0)
    mix.put_stereo(t_lock, wl, wr, gain=0.11)
