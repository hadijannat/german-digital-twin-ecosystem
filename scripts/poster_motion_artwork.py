"""Render poses of the original SVG, with the four architecture groups rigged."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import Error, sync_playwright


SVG_POSE = r"""
() => {
    const svg = document.querySelector('svg');
    const layers = ['layer-1-bedrock', 'layer-2-core',
                    'layer-3-dataspace', 'layer-4-ecosystem']
        .map(id => document.getElementById(id));
    const pillars = [];
    for (let node = layers[0].nextElementSibling; node !== layers[1];
         node = node.nextElementSibling) {
        pillars.push(node);
    }
    const spine = [...document.getElementById('digital-thread-spine').children];
    const red = document.getElementById('red-thread');
    const oss = document.getElementById('oss-spine');
    const metamodel = document.getElementById('aas-to-panel-b-connector');
    const districtHeaders = [...layers[3].querySelectorAll('g > text[y="164"], g > text[y="174.5"]')];
    const find = (parent, selector) => {
        const node = parent.querySelector(selector);
        if (!node) throw new Error('Missing poster geometry: ' + selector);
        return node;
    };
    const connectors = [
        [1, 860, 518, 522, 854, 530],
        [2, 676, 533, 538, 686, 536],
        [3, 478, 516, 520, 492, 520],
        [4, 363, 520, 525, 274, 524],
    ].map(([level, y, bend, tipX, ossY, ossX]) => {
        let path = find(red, level === 4 ? 'path[d^="M479,232"]'
                                         : 'line[y1="' + y + '"][x1="477"]');
        if (level !== 4) {
            const line = document.createElementNS(svg.namespaceURI, 'path');
            for (const attr of ['stroke', 'stroke-width'])
                line.setAttribute(attr, path.getAttribute(attr));
            line.setAttribute('fill', 'none');
            path.replaceWith(line);
            path = line;
        }
        return { level, y, bend, path,
                 tip: find(red, 'polygon[points^="' + tipX + ',' + y + ' "]'),
                 dock: find(oss, 'line[y1="' + ossY + '"][x1="506"]'),
                 node: find(oss, 'circle[cx="' + ossX + '"][cy="' + ossY + '"]'), ossY };
    });
    const collector = find(red, 'path[d^="M368,198 "]');
    const collectorTips = [682, 1026, 1370].flatMap(x => [
        find(red, 'line[x1="' + x + '"][y1="145"]'),
        find(red, 'polygon[points^="' + x + ',153 "]'),
    ]);
    if (pillars.length !== 8 || spine.length !== 13 || districtHeaders.length !== 6) {
        throw new Error('The original poster groups have changed. Check the motion rig.');
    }

    const slide = (node, lift) => node.setAttribute('transform', 'translate(0 ' + -lift + ')');
    // Keep an existing rotation on the vertical Digital Thread label.
    const spineLabel = spine[11].getAttribute('transform');
    function span(nodes, top, bottom, topLift, bottomLift) {
        const scale = 1 + (topLift - bottomLift) / (bottom - top);
        for (const node of nodes) {
            node.setAttribute('transform', 'matrix(1 0 0 ' + scale + ' 0 ' +
                (top - topLift - scale * top) + ')');
        }
    }

    window.posePoster = ([base, core, road, city]) => {
        const lifts = [base, core, road, city];
        for (const [i, layer] of layers.entries()) {
            slide(layer, lifts[i]);
            layer.style.filter = lifts[i] ? 'brightness(' + (1 + lifts[i] * 0.0105) + ')' : '';
        }

        // Let the beams and pylons telescope between the decks they join.
        span(pillars, 755, 804, core, base);
        span(spine.slice(0, 4), 594, 634, road, core);
        span(spine.slice(4, 8), 332, 566, city, road);
        for (const node of spine.slice(8, 11)) slide(node, road);
        spine[11].setAttribute('transform', 'translate(0 ' + -road + ') ' + spineLabel);
        slide(spine[12], city);

        // Nest the upper labels into the available headroom under the banner.
        const titleLift = Math.min(8, Math.round(city * 0.5));
        const collectorLift = Math.min(15, Math.round(city * 0.5));
        const districtLift = Math.min(21, Math.round(city * 0.6));
        slide(layers[3].firstElementChild, titleLift - city);
        for (const heading of districtHeaders) slide(heading, districtLift - city);
        collector.setAttribute('d', 'M368,198 V' + (145 - collectorLift) + ' H1370');
        span(collectorTips, 145, 153, collectorLift,
             collectorLift + Math.max(0, collectorLift - 10));

        // Keep the poster's static rail labels and moving attachment points.
        for (const { level, y, bend, path, tip, dock, node, ossY } of connectors) {
            const lift = lifts[level - 1];
            const to = y - lift;
            const start = level === 4 ? 'M479,232 H485 V' + y : 'M477,' + y;
            const edge = level === 4 ? 523 : Number(tip.getAttribute('points').split(',')[0]) - 2;
            path.setAttribute('d', start + ' H' + (lift ? 491 : edge) +
                              (lift ? ' L' + Math.min(bend, edge - 5) + ',' + to + ' H' + edge : ''));
            slide(tip, lift);
            dock.setAttribute('y2', ossY - lift);
            slide(node, lift);
        }
        const lead = 'M1052,' + (645 - core) + ' L1082,609 L1572,609';
        slide(metamodel.firstElementChild, core);
        for (const path of metamodel.querySelectorAll('path')) path.setAttribute('d', lead);
    };
}
"""


def open_poster(browser, path):
    """Make a bounded pose cache for the frame encoder."""
    page = browser.new_page(viewport={'width': 1920, 'height': 1080})
    svg = path.read_text(encoding='utf-8').split('<?xml', 1)[-1].split('?>', 1)[-1]
    page.set_content('<!doctype html><meta charset="utf-8"><style>'
                     'html,body{margin:0;overflow:hidden}svg{display:block}'
                     '</style>' + svg)
    page.evaluate('document.fonts.ready')
    page.evaluate(SVG_POSE)

    @lru_cache(maxsize=12)
    def pose(lifts):
        page.evaluate('window.posePoster', list(lifts))
        with Image.open(BytesIO(page.screenshot())) as image:
            return image.convert('RGB')

    return pose


def open_chromium(playwright):
    try:
        return playwright.chromium.launch()
    except Error:
        chrome = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        if chrome.is_file():
            return playwright.chromium.launch(executable_path=str(chrome))
        raise
