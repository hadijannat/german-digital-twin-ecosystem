"""Render the LinkedIn film from the atlas poster and its directed relationships.

Requires Pillow, Playwright with Chromium, FFmpeg with libx264, and Arial or DejaVu Sans.
"""
import argparse
import json
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from poster_motion_artwork import open_chromium, open_poster, sync_playwright
from poster_motion_overlay import SCENE_PAIRS, draw_overlay, layer_lifts


ROOT = Path(__file__).resolve().parents[1]
POSTER = ROOT / 'assets/german-digital-twin-ecosystem-2026.png'
VECTOR_POSTER = POSTER.with_suffix('.svg')
OUTPUT = ROOT / 'assets/german-digital-twin-full-poster-motion.mp4'
WIDTH, POSTER_HEIGHT, FPS = 1440, 810, 24
DURATIONS = (4, 7, 7, 7, 7, 4)
BACKGROUND = '#0a1421'
WHITE, INK, MUTED = '#f2f7fa', '#d8e7ef', '#a8c3d1'
LINE, MINT = '#354b5c', '#5ee3d7'
ACCENTS = {1: '#acc9e5', 2: '#65ddff', 3: '#62e0cb', 4: '#ffc56b'}

# Boxes are in the original SVG's 1920 x 1080 coordinate system. They show
# the printed label in context, enlarged from the 4K publication artwork.
DETAILS = {
    'eclass': ('ECLASS', (1316, 832, 1499, 898)),
    'idta': ('IDTA', (919, 679, 1135, 757)),
    'eclipse-tractus-x': ('Tractus-X', (1302, 565, 1391, 597)),
    'catena-x': ('Catena-X', (548, 447, 752, 520)),
    'bmw-group': ('BMW Group', (963, 272, 1089, 317)),
}
LAYERS = ('Policy and standards', 'AAS governance', 'Data spaces', 'Industry applications')
# Text is burned into the video so it can be watched in a muted feed.
CHAPTERS = {
    1: ('Shared vocabulary', 'An Asset Administration Shell (AAS) can use ECLASS identifiers to give properties a shared meaning.', '126, 129', 'supplies_semantics'),
    2: ('A registry interface', 'The Tractus-X Digital Twin Registry implements the AAS registry interface.', '180, 130', 'implements'),
    3: ('Open-source software', 'Tractus-X develops open-source reference software for Catena-X.', '181, 25', 'implements'),
    4: ('Industry participation', 'BMW Group participates in Catena-X as a vehicle manufacturer.', '25', 'participates_in'),
}


@lru_cache(maxsize=None)
def font(size, bold=False):
    basename = 'Arial Bold.ttf' if bold else 'Arial.ttf'
    dejavu = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    for path in (Path('/System/Library/Fonts/Supplemental') / basename,
                 Path('C:/Windows/Fonts') / ('arialbd.ttf' if bold else 'arial.ttf'),
                 Path('/usr/share/fonts/truetype/dejavu') / dejavu, Path(dejavu)):
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            continue
    raise RuntimeError('Install Arial or DejaVu Sans to render the captions.')


def write(draw, xy, value, size, fill=WHITE, bold=False, anchor='lt'):
    draw.text(xy, value, fill=fill, font=font(size, bold), anchor=anchor)


def wrapped(draw, value, y, size=46):
    lines = ['']
    for word in value.split():
        candidate = (lines[-1] + ' ' + word).strip()
        if draw.textlength(candidate, font=font(size)) > WIDTH - 116:
            lines.append(word)
        else:
            lines[-1] = candidate
    if len(lines) > 2:
        raise ValueError(f'Caption exceeds its two-line space: {value}')
    for i, line in enumerate(lines):
        write(draw, (58, y + i * (size + 7)), line, size, INK)


def layer_index(entities, entity_id):
    return int(entities[entity_id]['layer'].split('-')[0])


def detail_card(deck, artwork, x, entity_id, layer):
    draw = ImageDraw.Draw(deck)
    name, box = DETAILS[entity_id]
    width, height = 607, 155
    crop = artwork.crop(tuple(round(v * artwork.width / 1920) for v in box))
    # Fill the strip edge to edge, retaining the center where the name is printed.
    snippet = ImageOps.fit(crop, (width, height), method=Image.Resampling.LANCZOS)
    y = 335
    deck.paste(snippet, (x, y))
    draw.rectangle((x, y, x + width - 1, y + height - 1), outline=LINE, width=2)
    draw.line((x, y, x + width - 1, y), fill=ACCENTS[layer], width=4)
    write(draw, (x, 519), name, 39, WHITE, True)
    write(draw, (x + width, 523), f'LAYER {layer}', 29, ACCENTS[layer], True, 'rt')


def label_pair(draw, x, y):
    draw.line((x - 29, y, x + 22, y), fill=MINT, width=5)
    draw.line((x + 7, y - 14, x + 22, y, x + 7, y + 14), fill=MINT, width=5)


def legend(draw):
    for i, name in enumerate(LAYERS):
        x, y = 58 + (i % 2) * 688, 338 + (i // 2) * 100
        color = ACCENTS[i + 1]
        draw.line((x, y + 1, x, y + 62), fill=color, width=6)
        write(draw, (x + 19, y), f'LAYER {i + 1}', 26, color, True)
        write(draw, (x + 19, y + 34), name, 38, WHITE, True)


def make_decks(artwork):
    with (ROOT / 'data/ecosystem.json').open() as stream:
        entities = {entity['id']: entity for entity in json.load(stream)['entities']}
    decks = []
    for scene in range(len(DURATIONS)):
        deck = Image.new('RGB', (WIDTH, WIDTH - POSTER_HEIGHT), BACKGROUND)
        draw = ImageDraw.Draw(deck)
        draw.line((0, 0, WIDTH, 0), fill=LINE, width=3)
        if scene in CHAPTERS:
            topic, caption, references, relation_type = CHAPTERS[scene]
            source, target = SCENE_PAIRS[scene]
            if not any(r['target_id'] == target and r['type'] == relation_type
                       for r in entities[source]['relations']):
                raise ValueError(f'Dataset no longer contains {source} → {target} ({relation_type})')
            write(draw, (58, 36), f'CONNECTION {scene} OF 4', 30, MINT, True)
            write(draw, (1382, 38), 'SOURCE ' + references if ',' not in references else 'SOURCES ' + references,
                  27, MUTED, anchor='rt')
            write(draw, (56, 97), topic, 78, WHITE, True)
            wrapped(draw, caption, 202)
            detail_card(deck, artwork, 58, source, layer_index(entities, source))
            detail_card(deck, artwork, 775, target, layer_index(entities, target))
            label_pair(draw, 720, 413)
        else:
            opening = scene == 0
            write(draw, (58, 36), 'THE GERMAN DIGITAL TWIN ECOSYSTEM', 30, MINT, True)
            write(draw, (1382, 38), 'DEC 2026', 27, MUTED, anchor='rt')
            headline = 'How the four layers connect' if opening else 'Explore the rest of the atlas'
            write(draw, (55, 96), headline, 78, WHITE, True)
            caption = ('Follow four connections across the poster, from shared standards to BMW Group.'
                       if opening else 'Select an organization or project in the interactive atlas to see its connections and sources.')
            wrapped(draw, caption, 202)
            legend(draw)
        draw.line((58, 580, 1382, 580), fill=LINE, width=2)
        write(draw, (58, 598), 'Hadi Jannatabadi', 24, MUTED)
        write(draw, (1382, 598), 'German Digital Twin Ecosystem  /  v2.0', 24, MUTED, anchor='rt')
        decks.append(deck)
    return decks


def scene_at(timestamp):
    for index, duration in enumerate(DURATIONS):
        if timestamp < duration:
            return index, timestamp / duration
        timestamp -= duration
    return len(DURATIONS) - 1, 1.0


def frame_at(timestamp, pose, decks):
    scene, progress = scene_at(timestamp)
    lifts = layer_lifts(scene, progress)
    poster = pose(tuple(lifts.values())).copy()
    draw_overlay(poster, scene, progress, lifts)
    frame = Image.new('RGB', (WIDTH, WIDTH))
    frame.paste(poster.resize((WIDTH, POSTER_HEIGHT), Image.Resampling.LANCZOS))
    frame.paste(decks[scene], (0, POSTER_HEIGHT))
    return frame


def render(output, pose, decks):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        encoded = Path(staging) / 'film.mp4'
        cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
               '-pixel_format', 'rgb24', '-video_size', f'{WIDTH}x{WIDTH}', '-framerate', str(FPS),
               '-i', 'pipe:0', '-an', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-colorspace', 'bt709',
               '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(encoded)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg:
            try:
                with ffmpeg.stdin as stream:
                    for index in range(FPS * sum(DURATIONS)):
                        frame = frame_at(index / FPS, pose, decks)
                        stream.write(frame.tobytes())
            finally:
                result = ffmpeg.wait()
            if result:
                raise RuntimeError(f'FFmpeg exited with status {result}')
        encoded.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--preview-at', type=float, metavar='SECONDS',
                        help='Export one PNG frame to --output instead of encoding the film.')
    args = parser.parse_args()
    if args.preview_at is not None:
        if not 0 <= args.preview_at <= sum(DURATIONS):
            parser.error('--preview-at must be within the duration of the film')
        if args.output.suffix.lower() != '.png':
            parser.error('--preview-at requires a .png output path')
    with Image.open(POSTER) as source:
        artwork = source.convert('RGB')
    decks = make_decks(artwork)
    with sync_playwright() as playwright, open_chromium(playwright) as browser:
        pose = open_poster(browser, VECTOR_POSTER)
        if args.preview_at is None:
            render(args.output, pose, decks)
        else:
            frame_at(args.preview_at, pose, decks).save(args.output)


if __name__ == '__main__':
    main()
