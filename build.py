#!/usr/bin/env python3
"""news-image-20261203 v2 — front-page renderer.

Draws a 1024x1024 newspaper front page summing up Thursday 3 December
2026: 35 verified stories, 8 regions, 23 drawn scenes (3 leads + 20
briefs), plus a 12-item one-liner strip. All scenes are drawn in code
(no AI images, no network). Deterministic: same input -> same bytes.

Run:  python3 build.py   (writes entry.png next to this file)
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MARGIN = 12
CW = W - 2 * MARGIN  # 1000

PAPER = (247, 241, 222)
NAVY = (14, 42, 92)
NAVY2 = (18, 54, 120)
RED = (164, 31, 34)
GOLD = (217, 164, 65)
INK = (26, 26, 26)
MUTED = (90, 90, 90)
CARD = (255, 255, 255)
BORDER = (150, 140, 120)
GREEN = (21, 128, 61)
OCEAN = (213, 232, 240)
LAND = (232, 205, 150)
LAND_EDGE = (190, 160, 110)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    path = os.path.join(FONT_DIR, name)
    return ImageFont.truetype(path, size)


F_SERIF_B = lambda s: font("DejaVuSerif-Bold.ttf", s)
F_SANS_B = lambda s: font("DejaVuSans-Bold.ttf", s)
F_SANS = lambda s: font("DejaVuSans.ttf", s)
F_SANS_I = lambda s: font("DejaVuSans.ttf", s)  # no oblique face shipped; red marks the line
F_SERIF = lambda s: font("DejaVuSerif.ttf", s)


def text_w(f, s):
    return f.getlength(s)


def wrap(f, text, max_w):
    """Greedy word wrap; returns list of lines, each <= max_w wide."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(f, trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(f, text, max_w, max_lines, what):
    lines = wrap(f, text, max_w)
    assert len(lines) <= max_lines, (
        "%s wraps to %d lines (max %d): %r -> %r"
        % (what, len(lines), max_lines, text, lines))
    for ln in lines:
        assert text_w(f, ln) <= max_w, "%s line too wide: %r" % (what, ln)
    return lines


def draw_lines(d, lines, x, y, f, fill, leading):
    for ln in lines:
        d.text((x, y), ln, font=f, fill=fill)
        y += leading
    return y


# ---------------------------------------------------------------- data
# headline/deck text is the display copy; stories.md is the fact record.
LEADS = [
    dict(n=1, place="BEIJING", tag="SUMMIT", badge="CONFIRMED",
         headline="Kim rolls into Beijing by armoured train",
         deck="First state visit to China in 15 years. Kim meets Xi "
              "Jinping, who pledges stronger ties.",
         why="Pyongyang's closest ally, in person.",
         source="KCNA · Reuters", scene="train"),
    dict(n=2, place="OMAHA", tag="OBITUARY", badge="CONFIRMED",
         headline="Warren Buffett dies aged 96",
         deck="The legendary investor led Berkshire Hathaway for six "
              "decades. Tributes pour in worldwide.",
         why="The greatest investor of his age.",
         source="Berkshire Hathaway · Reuters", scene="ledger"),
    dict(n=3, place="ALEUTIAN ISLANDS", tag="QUAKE", badge="CONFIRMED",
         headline="M7.5 quake shakes Alaska's Aleutians",
         deck="A magnitude 7.5 earthquake strikes near the Aleutian "
              "Islands. A tsunami warning is issued.",
         why="A Pacific warning, watched closely.",
         source="USGS · Reuters", scene="quake"),
]

BRIEFS = [
    dict(n=4, place="LEBANON", tag="WAR CRIMES", badge="REPORTED",
         headline="UN finds war-crimes grounds",
         deck="UN cites reasonable grounds of war crimes in Lebanon.",
         source="UN · Reuters", scene="un"),
    dict(n=5, place="MAURITANIA", tag="DISASTER", badge="CONFIRMED",
         headline="224 migrants dead in boat capsize",
         deck="At least 224 dead after a boat capsizes off Mauritania.",
         source="Reuters · AP", scene="boat"),
    dict(n=6, place="KYIV", tag="WAR", badge="REPORTED",
         headline="Strikes damage envoy's residence",
         deck="Russian strikes hit Kyiv and damage the envoy's residence.",
         source="Reuters · BBC", scene="kyiv"),
    dict(n=7, place="LONDON", tag="OBITUARY", badge="CONFIRMED",
         headline="Michael Caine, 93, dies",
         deck="The British screen legend dies aged 93.",
         source="BBC · Reuters", scene="reel"),
    dict(n=8, place="WASHINGTON", tag="POLITICS", badge="CONFIRMED",
         headline="House forces out Epstein files",
         deck="The House votes 419–4 to force release of more files.",
         source="AP · Reuters", scene="capitol"),
    dict(n=9, place="TEHRAN", tag="WAR", badge="REPORTED",
         headline="Iran used Starlink in attacks",
         deck="Post reports Iran used Starlink in attacks on US forces.",
         source="Washington Post", scene="satellite"),
    dict(n=10, place="NEW DELHI", tag="POLITICS", badge="CONFIRMED",
         headline="Lok Sabha passes Delimitation Bill",
         deck="Passed by 363 votes: 850 seats, a 33% quota for women.",
         source="Reuters · The Hindu", scene="parliament"),
    dict(n=11, place="HORMUZ", tag="ENERGY", badge="REPORTED",
         headline="Brent tops $96 as Hormuz fears grow",
         deck="Brent climbs above $96 as Hormuz shipping fears grow.",
         source="Reuters", scene="derrick"),
    dict(n=12, place="CALIFORNIA", tag="WEATHER", badge="REPORTED",
         headline="Storm threatens Southern California",
         deck="A powerful storm brings flash-flood fears to SoCal.",
         source="NWS · AP", scene="storm"),
    dict(n=13, place="INDIA", tag="CRICKET", badge="CONFIRMED",
         headline="India–NZ Test drawn; series 0–0",
         deck="The Test ends in a draw; the series stands at 0–0.",
         source="Reuters · ESPNcricinfo", scene="cricket"),
    dict(n=14, place="GAZA", tag="WAR", badge="REPORTED",
         headline="Two MSF staff killed in Gaza strike",
         deck="A strike hits a Gaza clinic, killing two MSF workers.",
         source="MSF · Reuters", scene="clinic"),
    dict(n=15, place="WEST BANK", tag="WAR", badge="REPORTED",
         headline="Settlers torch West Bank churches",
         deck="Israeli settlers set fire to churches in the West Bank.",
         source="Reuters · AP", scene="church"),
    dict(n=16, place="BOTSWANA", tag="WILDLIFE", badge="CONFIRMED",
         headline="41 elephants die in Kalahari",
         deck="At least 41 die in the Kalahari; water shortage suspected.",
         source="BBC", scene="elephant"),
    dict(n=17, place="LA PAZ", tag="PROTEST", badge="REPORTED",
         headline="Tear gas fired at La Paz drivers",
         deck="Police fire tear gas on day three of a transport strike.",
         source="AP", scene="protest"),
    dict(n=18, place="PARIS", tag="ECONOMY", badge="CONFIRMED",
         headline="French poverty highest since 1996",
         deck="Poverty in metropolitan France hits its highest since 1996.",
         source="Reuters · INSEE", scene="paris"),
    dict(n=19, place="TOKYO", tag="ECONOMY", badge="CONFIRMED",
         headline="Japan services hit six-month low",
         deck="Japan's services PMI eases to 50.9, a six-month low.",
         source="Reuters · S&P Global", scene="tokyo"),
    dict(n=20, place="BRUSSELS", tag="ECONOMY", badge="CONFIRMED",
         headline="Eurozone jobless rate rises to 6.6%",
         deck="The eurozone jobless rate rises to 6.6% in October.",
         source="Eurostat · Reuters", scene="eustars"),
    dict(n=21, place="NEW YORK", tag="AID", badge="REPORTED",
         headline="US threatens UN food agency funds",
         deck="The US threatens to withhold funds from a UN food agency.",
         source="Reuters", scene="food"),
    dict(n=22, place="NICOSIA", tag="EUROPE", badge="CONFIRMED",
         headline="Cyprus approved for Schengen",
         deck="The EU approves Greek Cyprus joining the Schengen area.",
         source="Reuters", scene="passport"),
    dict(n=23, place="BANGLADESH", tag="CRICKET", badge="CONFIRMED",
         headline="S. Africa win ODI by six wickets",
         deck="South Africa beat Bangladesh by six wickets in the 1st ODI.",
         source="ESPNcricinfo · Reuters", scene="odi"),
]

ONE_LINERS = [
    ("BARCELONA", "Blaze kills 4", "AP"),
    ("FALKLANDS", "Tribunal rejects Argentina's bid to halt UK-led oil drilling", "Reuters"),
    ("BERLIN", "Germany vows continued Ukraine support", "Reuters"),
    ("CLIMATE", "November first month over 2°C above pre-industrial levels", "Copernicus · BBC"),
    ("LONDON", "BBC launches independent review of Israel-Palestine coverage", "BBC"),
    ("VILNIUS", "Lithuania stations troops at Kaliningrad border", "Reuters"),
    ("KYIV", "Ukraine appeals for air defences; 60 Patriot interceptors await US approval", "Reuters"),
    ("CALIFORNIA", "California sues Kalshi over illegal sports betting", "Reuters"),
    ("WASHINGTON", "Trump urges Congress to approve $1.5tn military budget", "Reuters"),
    ("BEIRUT", "Rebuilding Lebanon to cost over $11bn, minister says", "Reuters"),
    ("FRANCE", "Assad aide Bassam Hassan extradited from Lebanon over chemical-attack case", "AFP"),
    ("JERUSALEM", "Jerusalem bread wins UNESCO heritage status for Palestine", "UNESCO · AFP"),
]

REGIONS = [
    ("EAST ASIA", 2, (31, 78, 121)),
    ("N. AMERICA", 7, (15, 118, 110)),
    ("S. AMERICA", 1, (109, 40, 217)),
    ("MIDDLE EAST", 7, (164, 31, 34)),
    ("EUROPE", 12, (37, 99, 235)),
    ("S. & C. ASIA", 2, (146, 64, 14)),
    ("AFRICA", 2, (21, 128, 61)),
    ("OCEANIA", 1, (79, 70, 229)),
    ("GLOBAL", 1, (87, 83, 78)),
]

STATS = [
    ("96", "WARREN BUFFETT'S AGE"),
    ("7.5", "MAGNITUDE, ALEUTIAN QUAKE"),
    ("224", "MIGRANTS DEAD OFF MAURITANIA"),
    ("363", "VOTES FOR DELIMITATION BILL"),
    ("$96+", "BRENT CRUDE, ABOVE"),
    ("419", "VOTES TO FORCE EPSTEIN FILES"),
]

DATE_CHECK = [
    ("Not today's news: ", "Estonia closed its Russia border (1 Dec); "
     "the M6.8 Mexico quake (30 Nov); the Myanmar school-bus crash "
     "(29 Nov); the Wallis Annenberg wildlife crossing opening (2 Dec); "
     "the US House energy bill (1 Dec); Britain's smart-glasses ban "
     "(2 Dec); the French bank cyberattack (1 Dec); the Mexico "
     "electoral-authority protest (2 Dec)."),
    ("Correction: ", "the Iran–Starlink report is the Washington Post's, "
     "citing US officials — not a US government statement. The Epstein "
     "bill forces release; the files themselves are not yet public. The "
     "UN finding is “reasonable grounds”, not a court verdict."),
    ("Still to come: ", "the tsunami warning's all-clear; the Epstein "
     "files' release timetable; the full Beijing schedule."),
    ("Badges: ", "CONFIRMED = official count or several outlets · "
     "REPORTED = a named outlet · CLAIM = one side's word."),
]

# ---------------------------------------------------------------- scenes
# Every painter draws inside the box (x, y, w, h) and stays inside it.

def _sky(d, x, y, w, h, top, bot):
    for i in range(h):
        t = i / max(1, h - 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        d.line([(x, y + i), (x + w, y + i)], fill=c)


def scene_train(d, x, y, w, h):
    _sky(d, x, y, w, h, (20, 40, 80), (60, 90, 140))
    d.polygon([(x, y + h), (x + w * 0.18, y + h * 0.42),
               (x + w * 0.38, y + h * 0.42), (x + w * 0.30, y + h)],
              fill=(40, 60, 90))
    # armoured train: three green cars, lit windows, red flag
    cy, ch = y + h * 0.34, h * 0.42
    for i in range(3):
        cx = x + w * 0.06 + i * w * 0.30
        cw = w * 0.27
        d.rectangle([cx, cy, cx + cw, cy + ch], fill=(28, 94, 42),
                    outline=(12, 50, 22))
        for j in range(3):
            wx = cx + cw * 0.14 + j * cw * 0.28
            d.rectangle([wx, cy + ch * 0.22, wx + cw * 0.16, cy + ch * 0.52],
                        fill=(255, 214, 90))
        d.rectangle([cx, cy + ch * 0.78, cx + cw, cy + ch], fill=(12, 50, 22))
    fx = x + w * 0.90
    d.line([(fx, y + h * 0.10), (fx, y + h * 0.36)], fill=(220, 220, 220), width=2)
    d.polygon([(fx, y + h * 0.10), (fx + w * 0.09, y + h * 0.17),
               (fx, y + h * 0.24)], fill=(200, 30, 30))
    d.rectangle([x, y + h - 4, x + w, y + h], fill=(30, 30, 30))


def scene_ledger(d, x, y, w, h):
    _sky(d, x, y, w, h, (250, 244, 220), (240, 225, 190))
    base = y + h - 8
    bars = [0.30, 0.55, 0.42, 0.72, 0.60, 0.95]
    bw = w / (len(bars) * 1.6)
    for i, v in enumerate(bars):
        bx = x + 6 + i * (w - 12) / len(bars)
        bh = v * (h - 18)
        col = (28, 94, 42) if i % 2 == 0 else (217, 164, 65)
        d.rectangle([bx, base - bh, bx + bw, base], fill=col)
    pts = [(x + 6 + i * (w - 12) / len(bars) + bw / 2,
            base - v * (h - 18) - 4) for i, v in enumerate(bars)]
    d.line(pts, fill=(164, 31, 34), width=2)
    cx, cy, r = x + w - 16, y + 14, 11
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(217, 164, 65),
              outline=(120, 85, 20))
    d.text((cx - 4, cy - 8), "$", font=F_SANS_B(13), fill=(90, 60, 10))


def scene_quake(d, x, y, w, h):
    _sky(d, x, y, w, h, (30, 50, 90), (120, 150, 190))
    d.polygon([(x, y + h * 0.75), (x + w * 0.30, y + h * 0.25),
               (x + w * 0.55, y + h * 0.75)], fill=(70, 75, 85))
    d.polygon([(x + w * 0.45, y + h * 0.75), (x + w * 0.70, y + h * 0.35),
               (x + w * 0.95, y + h * 0.75)], fill=(90, 95, 105))
    d.polygon([(x + w * 0.26, y + h * 0.33), (x + w * 0.30, y + h * 0.25),
               (x + w * 0.34, y + h * 0.33), (x + w * 0.30, y + h * 0.42)],
              fill=(245, 245, 245))
    # crack + shaking lines
    d.line([(x + w * 0.52, y + h * 0.55), (x + w * 0.55, y + h * 0.65),
            (x + w * 0.51, y + h * 0.75)], fill=(255, 220, 60), width=2)
    d.line([(x + w * 0.68, y + h * 0.30), (x + w * 0.72, y + h * 0.38),
            (x + w * 0.70, y + h * 0.46)], fill=(255, 220, 60), width=2)
    for i in range(3):
        yy = y + h * (0.78 + i * 0.07)
        d.arc([x + 4, yy - 3, x + w - 4, yy + 5], 0, 180, fill=(255, 255, 255))


def scene_un(d, x, y, w, h):
    _sky(d, x, y, w, h, (200, 220, 235), (235, 240, 245))
    bw, bh = w * 0.44, h * 0.62
    bx, by = x + w * 0.08, y + h - bh - 4
    d.rectangle([bx, by, bx + bw, by + bh], fill=(40, 90, 160))
    for i in range(5):
        for j in range(6):
            d.rectangle([bx + 5 + j * (bw - 10) / 6, by + 5 + i * (bh - 10) / 5,
                         bx + 5 + (j + 0.6) * (bw - 10) / 6,
                         by + 5 + (i + 0.6) * (bh - 10) / 5],
                        fill=(190, 215, 240))
    # flag + gavel block
    fx = x + w * 0.66
    d.line([(fx, y + 6), (fx, y + h - 6)], fill=(60, 60, 60), width=2)
    d.rectangle([fx, y + 6, fx + w * 0.24, y + 18], fill=(30, 90, 180))
    d.ellipse([fx + 4, y + 9, fx + 12, y + 17], outline=(255, 255, 255))
    d.rectangle([x + w * 0.62, y + h - 12, x + w * 0.96, y + h - 6],
                fill=(120, 80, 40))


def scene_boat(d, x, y, w, h):
    _sky(d, x, y, w, h, (15, 35, 70), (50, 80, 130))
    d.ellipse([x + w - 22, y + 6, x + w - 8, y + 20], fill=(240, 230, 190))
    # capsized hull, keel up
    d.polygon([(x + w * 0.20, y + h * 0.55), (x + w * 0.80, y + h * 0.55),
               (x + w * 0.72, y + h * 0.38), (x + w * 0.30, y + h * 0.38)],
              fill=(150, 60, 40))
    d.polygon([(x + w * 0.30, y + h * 0.38), (x + w * 0.72, y + h * 0.38),
               (x + w * 0.66, y + h * 0.30), (x + w * 0.36, y + h * 0.30)],
              fill=(110, 40, 30))
    for i in range(4):
        yy = y + h * (0.62 + i * 0.09)
        d.arc([x + 2, yy - 4, x + w - 2, yy + 6], 0, 180, fill=(255, 255, 255))
    d.ellipse([x + w * 0.12, y + h * 0.60, x + w * 0.17, y + h * 0.66],
              fill=(255, 200, 120))


def scene_kyiv(d, x, y, w, h):
    _sky(d, x, y, w, h, (10, 16, 44), (30, 40, 80))
    for sx, sy in [(0.15, 0.15), (0.45, 0.10), (0.75, 0.20), (0.90, 0.08)]:
        d.ellipse([x + w * sx - 1, y + h * sy - 1, x + w * sx + 1, y + h * sy + 1],
                  fill=(255, 255, 220))
    d.ellipse([x + w - 24, y + 5, x + w - 10, y + 19], fill=(240, 235, 200))
    base = y + h - 4
    for i, (bw, bh) in enumerate([(0.10, 0.45), (0.08, 0.60), (0.12, 0.38),
                                  (0.09, 0.55), (0.11, 0.42)]):
        bx = x + w * (0.04 + i * 0.19)
        d.rectangle([bx, base - h * bh, bx + w * bw, base], fill=(12, 14, 30))
        for wy in range(2):
            wy0 = base - h * bh + 3 + wy * 8
            if wy0 + 4 <= base - 1:
                d.rectangle([bx + 3, wy0, bx + w * bw - 3, wy0 + 4],
                            fill=(255, 210, 90))
    d.line([(x + w * 0.55, y + h * 0.10), (x + w * 0.75, y + h * 0.42)],
           fill=(255, 120, 60), width=2)
    d.ellipse([x + w * 0.73, y + h * 0.40, x + w * 0.77, y + h * 0.44],
              fill=(255, 180, 80))


def scene_reel(d, x, y, w, h):
    _sky(d, x, y, w, h, (245, 240, 225), (225, 215, 195))
    cx, cy, r = x + w * 0.30, y + h * 0.52, min(w, h) * 0.34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, 40, 44),
              outline=(200, 180, 120), width=2)
    for ang in range(0, 360, 60):
        import math
        px = cx + r * 0.62 * math.cos(math.radians(ang))
        py = cy + r * 0.62 * math.sin(math.radians(ang))
        d.ellipse([px - r * 0.22, py - r * 0.22, px + r * 0.22, py + r * 0.22],
                  fill=(245, 240, 225))
    d.ellipse([cx - r * 0.16, cy - r * 0.16, cx + r * 0.16, cy + r * 0.16],
              fill=(200, 180, 120))
    # film strip
    fx = x + w * 0.62
    d.rectangle([fx, y + 4, x + w - 4, y + h - 4], fill=(30, 30, 34))
    seg = (h - 8) / 3
    for i in range(3):
        yy = y + 4 + i * seg
        d.rectangle([fx + 4, yy + 1, x + w - 8, yy + seg - 1],
                    fill=(220, 200, 140))


def scene_capitol(d, x, y, w, h):
    _sky(d, x, y, w, h, (190, 210, 230), (240, 242, 245))
    cx = x + w / 2
    base = y + h - 4
    d.rectangle([x + w * 0.14, base - h * 0.30, x + w * 0.86, base],
                fill=(235, 232, 225), outline=(150, 140, 120))
    for i in range(6):
        px = x + w * (0.18 + i * 0.13)
        d.rectangle([px, base - h * 0.30, px + 4, base - h * 0.08],
                    fill=(200, 195, 185))
    d.pieslice([cx - w * 0.20, base - h * 0.78, cx + w * 0.20, base - h * 0.22],
               180, 360, fill=(245, 242, 235), outline=(150, 140, 120))
    d.rectangle([cx - 2, base - h * 0.92, cx + 2, base - h * 0.76],
                fill=(120, 110, 95))
    d.ellipse([cx - 3, base - h * 0.98, cx + 3, base - h * 0.90],
              fill=(164, 31, 34))


def scene_satellite(d, x, y, w, h):
    _sky(d, x, y, w, h, (8, 12, 34), (24, 34, 70))
    for sx, sy in [(0.10, 0.20), (0.30, 0.10), (0.60, 0.18), (0.85, 0.10),
                   (0.95, 0.35), (0.20, 0.45)]:
        d.ellipse([x + w * sx - 1, y + h * sy - 1, x + w * sx + 1, y + h * sy + 1],
                  fill=(255, 255, 255))
    # dish lower left
    d.pieslice([x + 2, y + h * 0.55, x + w * 0.42, y + h * 0.95], 270, 360,
               fill=(180, 190, 200))
    d.line([(x + w * 0.22, y + h * 0.75), (x + w * 0.38, y + h * 0.95)],
           fill=(180, 190, 200), width=2)
    # satellite upper right
    sx, sy = x + w * 0.68, y + h * 0.30
    d.rectangle([sx - 8, sy - 6, sx + 8, sy + 6], fill=(200, 205, 215),
                outline=(120, 125, 140))
    d.rectangle([sx - 22, sy - 3, sx - 9, sy + 3], fill=(40, 80, 180))
    d.rectangle([sx + 9, sy - 3, sx + 22, sy + 3], fill=(40, 80, 180))
    d.line([(sx, sy), (sx + 6, sy + 12)], fill=(220, 220, 220), width=2)
    d.line([(x + w * 0.22, y + h * 0.55), (sx, sy)], fill=(255, 220, 90),
           width=1)


def scene_parliament(d, x, y, w, h):
    _sky(d, x, y, w, h, (250, 235, 200), (240, 220, 180))
    base = y + h - 4
    d.rectangle([x + w * 0.10, base - h * 0.42, x + w * 0.90, base],
                fill=(190, 60, 40))
    d.rectangle([x + w * 0.10, base - h * 0.42, x + w * 0.90, base - h * 0.34],
                fill=(150, 45, 30))
    cx = x + w / 2
    d.pieslice([cx - w * 0.13, base - h * 0.80, cx + w * 0.13, base - h * 0.30],
               180, 360, fill=(215, 180, 130), outline=(120, 90, 60))
    for i in range(5):
        px = x + w * (0.16 + i * 0.15)
        d.rectangle([px, base - h * 0.34, px + 5, base - h * 0.06],
                    fill=(240, 225, 200))
    d.line([(cx, base - h * 0.80), (cx, base - h * 0.95)], fill=(60, 60, 60),
           width=2)
    d.polygon([(cx, base - h * 0.95), (cx + 10, base - h * 0.90),
               (cx, base - h * 0.85)], fill=(255, 150, 50))


def scene_derrick(d, x, y, w, h):
    _sky(d, x, y, w, h, (250, 220, 150), (240, 190, 110))
    d.ellipse([x + w - 22, y + 4, x + w - 6, y + 20], fill=(255, 200, 80))
    base = y + h - 4
    # derrick triangle
    d.polygon([(x + w * 0.30, base), (x + w * 0.48, y + 6),
               (x + w * 0.62, base)], outline=(60, 40, 20), width=2)
    d.line([(x + w * 0.30, base), (x + w * 0.62, base)], fill=(60, 40, 20),
           width=2)
    d.line([(x + w * 0.38, y + h * 0.55), (x + w * 0.56, y + h * 0.55)],
           fill=(60, 40, 20), width=2)
    d.line([(x + w * 0.43, y + h * 0.30), (x + w * 0.52, y + h * 0.30)],
           fill=(60, 40, 20), width=2)
    d.line([(x + w * 0.48, y + 6), (x + w * 0.48, base)], fill=(60, 40, 20),
           width=2)
    # barrel
    d.rectangle([x + w * 0.70, base - 14, x + w * 0.86, base], fill=(30, 60, 30))
    d.rectangle([x + w * 0.70, base - 14, x + w * 0.86, base - 10],
                fill=(50, 90, 45))


def scene_storm(d, x, y, w, h):
    _sky(d, x, y, w, h, (90, 100, 120), (150, 160, 180))
    cx, cy = x + w * 0.45, y + h * 0.32
    sc = min(1.0, h / 48.0)
    for ox, oy, r in [(-18, 4, 12), (0, -4, 16), (18, 4, 12), (8, 6, 13),
                      (-8, 6, 13)]:
        rr = r * sc
        d.ellipse([cx + ox * sc - rr, cy + oy * sc - rr,
                   cx + ox * sc + rr, cy + oy * sc + rr],
                  fill=(70, 75, 90))
    ly = y + h * 0.48
    d.polygon([(cx + 6, ly), (cx - 2, ly + h * 0.14), (cx + 4, ly + h * 0.14),
               (cx - 2, ly + h * 0.28)], fill=(255, 220, 60))
    for i in range(4):
        rx = x + w * (0.15 + i * 0.22)
        d.line([(rx, y + h * 0.72), (rx - 2, y + h * 0.86)],
               fill=(120, 170, 220), width=2)
    d.rectangle([x, y + h - 5, x + w, y + h], fill=(60, 90, 120))


def scene_cricket(d, x, y, w, h):
    _sky(d, x, y, w, h, (200, 225, 190), (150, 190, 120))
    d.rectangle([x, y + h * 0.55, x + w, y + h], fill=(90, 150, 70))
    d.rectangle([x + w * 0.42, y + h * 0.55, x + w * 0.58, y + h],
                fill=(220, 200, 150))
    # stumps
    for i in range(3):
        sx = x + w * (0.46 + i * 0.04)
        d.rectangle([sx, y + h * 0.62, sx + 2, y + h * 0.80],
                    fill=(240, 220, 140))
    d.rectangle([x + w * 0.46, y + h * 0.60, x + w * 0.56, y + h * 0.62],
                fill=(240, 220, 140))
    # bat + red ball
    d.line([(x + w * 0.72, y + h * 0.30), (x + w * 0.62, y + h * 0.62)],
           fill=(180, 140, 90), width=5)
    d.ellipse([x + w * 0.24, y + h * 0.30, x + w * 0.32, y + h * 0.38],
              fill=(180, 40, 40))


def scene_clinic(d, x, y, w, h):
    _sky(d, x, y, w, h, (40, 50, 80), (90, 100, 130))
    base = y + h - 4
    d.rectangle([x + w * 0.18, base - h * 0.55, x + w * 0.82, base],
                fill=(240, 240, 235))
    d.rectangle([x + w * 0.18, base - h * 0.55, x + w * 0.82, base - h * 0.47],
                fill=(200, 60, 50))
    cx = x + w / 2
    d.rectangle([cx - 8, base - h * 0.45, cx + 8, base - h * 0.25],
                fill=(200, 40, 40))
    d.rectangle([cx - 16, base - h * 0.39, cx + 16, base - h * 0.31],
                fill=(200, 40, 40))
    d.rectangle([cx - 5, base - h * 0.20, cx + 5, base], fill=(80, 60, 40))
    d.line([(x + w * 0.12, base - h * 0.30), (x + w * 0.30, base - h * 0.30)],
           fill=(255, 200, 80), width=1)
    d.line([(x + w * 0.70, base - h * 0.34), (x + w * 0.88, base - h * 0.34)],
           fill=(255, 200, 80), width=1)


def scene_church(d, x, y, w, h):
    _sky(d, x, y, w, h, (235, 215, 180), (250, 235, 205))
    base = y + h - 4
    d.rectangle([x + w * 0.30, base - h * 0.55, x + w * 0.70, base],
                fill=(235, 225, 200), outline=(120, 100, 70))
    d.polygon([(x + w * 0.26, base - h * 0.55), (x + w * 0.50, base - h * 0.85),
               (x + w * 0.74, base - h * 0.55)], fill=(150, 60, 40))
    d.rectangle([x + w * 0.46, base - h * 0.38, x + w * 0.54, base - h * 0.16],
                fill=(90, 60, 40))
    d.pieslice([x + w * 0.40, base - h * 0.52, x + w * 0.60, base - h * 0.32],
               180, 360, fill=(90, 120, 160))
    # flames at the base
    for fx, fh in [(0.24, 0.20), (0.34, 0.28), (0.76, 0.22), (0.66, 0.16)]:
        px = x + w * fx
        d.polygon([(px - 5, base), (px, base - h * fh),
                   (px + 5, base)], fill=(255, 140, 30))
        d.polygon([(px - 2, base), (px, base - h * fh * 0.6),
                   (px + 2, base)], fill=(255, 220, 80))


def scene_elephant(d, x, y, w, h):
    _sky(d, x, y, w, h, (250, 210, 130), (240, 180, 100))
    d.ellipse([x + w - 20, y + 5, x + w - 6, y + 19], fill=(255, 220, 120))
    d.rectangle([x, y + h * 0.72, x + w, y + h], fill=(190, 160, 90))
    # acacia
    d.line([(x + w * 0.88, y + h * 0.72), (x + w * 0.88, y + h * 0.45)],
           fill=(90, 60, 30), width=2)
    d.line([(x + w * 0.88, y + h * 0.50), (x + w * 0.78, y + h * 0.44)],
           fill=(90, 60, 30), width=2)
    d.line([(x + w * 0.88, y + h * 0.50), (x + w * 0.97, y + h * 0.43)],
           fill=(90, 60, 30), width=2)
    d.ellipse([x + w * 0.76, y + h * 0.40, x + w * 0.99, y + h * 0.48],
              fill=(90, 120, 50))
    # elephant silhouette
    ex, ey = x + w * 0.16, y + h * 0.52
    d.ellipse([ex, ey, ex + w * 0.42, ey + h * 0.30], fill=(110, 105, 100))
    d.ellipse([ex + w * 0.36, ey - h * 0.06, ex + w * 0.52, ey + h * 0.12],
              fill=(110, 105, 100))
    d.ellipse([ex + w * 0.40, ey - h * 0.10, ex + w * 0.47, ey + h * 0.02],
              fill=(90, 85, 80))
    d.rectangle([ex + w * 0.50, ey + h * 0.02, ex + w * 0.53, ey + h * 0.22],
                fill=(110, 105, 100))
    for lx in (0.06, 0.16, 0.32, 0.40):
        d.rectangle([ex + w * lx, ey + h * 0.24, ex + w * (lx + 0.05),
                     y + h * 0.78], fill=(110, 105, 100))
    d.polygon([(ex + w * 0.50, ey + h * 0.06), (ex + w * 0.56, ey + h * 0.10),
               (ex + w * 0.50, ey + h * 0.12)], fill=(240, 235, 220))


def scene_protest(d, x, y, w, h):
    _sky(d, x, y, w, h, (220, 220, 215), (200, 195, 185))
    base = y + h - 4
    d.rectangle([x, base - h * 0.18, x + w, base], fill=(120, 115, 110))
    # crowd heads
    for i in range(7):
        px = x + w * (0.08 + i * 0.13)
        py = base - h * (0.30 + (i % 3) * 0.06)
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(60, 50, 40))
        bot = base - h * 0.18
        top = min(py + 5, bot - 1)
        d.rectangle([px - 6, top, px + 6, bot],
                    fill=(90, 80, 70) if i % 2 else (140, 60, 50))
    # placard
    d.line([(x + w * 0.60, base - h * 0.55), (x + w * 0.60, base - h * 0.18)],
           fill=(70, 60, 50), width=2)
    d.rectangle([x + w * 0.44, base - h * 0.80, x + w * 0.76, base - h * 0.55],
                fill=(255, 255, 245), outline=(60, 60, 60))
    # tear-gas puffs
    for gx, gy, r in [(0.18, 0.22, 9), (0.32, 0.16, 11), (0.85, 0.25, 10)]:
        d.ellipse([x + w * gx - r, y + h * gy - r, x + w * gx + r,
                   y + h * gy + r], fill=(225, 225, 220))


def scene_paris(d, x, y, w, h):
    _sky(d, x, y, w, h, (235, 225, 210), (250, 240, 225))
    base = y + h - 4
    # Eiffel silhouette
    cx = x + w * 0.22
    d.polygon([(cx - w * 0.10, base), (cx, y + 4), (cx + w * 0.10, base)],
              fill=(60, 60, 70))
    d.rectangle([cx - w * 0.06, base - h * 0.30, cx + w * 0.06,
                 base - h * 0.24], fill=(245, 240, 225))
    # falling bars
    bars = [0.75, 0.60, 0.45, 0.30]
    for i, v in enumerate(bars):
        bx = x + w * (0.44 + i * 0.13)
        bh = v * (h - 14)
        d.rectangle([bx, base - bh, bx + w * 0.09, base], fill=(164, 31, 34))
    d.line([(x + w * 0.44, base - (h - 14) * 0.75),
            (x + w * 0.95, base - (h - 14) * 0.30)], fill=(40, 40, 40), width=2)


def scene_tokyo(d, x, y, w, h):
    _sky(d, x, y, w, h, (210, 225, 240), (240, 240, 240))
    base = y + h - 4
    # tower
    cx = x + w * 0.24
    d.polygon([(cx - w * 0.09, base), (cx, y + 4), (cx + w * 0.09, base)],
              fill=(200, 60, 50))
    d.rectangle([cx - w * 0.05, base - h * 0.42, cx + w * 0.05,
                 base - h * 0.36], fill=(255, 255, 255))
    # gauge dial
    gx, gy, r = x + w * 0.68, y + h * 0.55, min(w, h) * 0.30
    d.pieslice([gx - r, gy - r, gx + r, gy + r], 180, 360,
               fill=(255, 255, 255), outline=(60, 60, 60))
    d.line([(gx, gy), (gx + r * 0.55, gy - r * 0.55)], fill=(164, 31, 34),
           width=2)
    d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(40, 40, 40))
    if h >= 30:
        d.text((gx - 8, gy + 3), "50.9", font=F_SANS_B(9), fill=(40, 40, 40))


def scene_eustars(d, x, y, w, h):
    _sky(d, x, y, w, h, (30, 70, 160), (50, 95, 190))
    cx, cy, r = x + w * 0.30, y + h * 0.52, min(w, h) * 0.32
    import math
    for i in range(12):
        ang = math.radians(i * 30 - 90)
        px = cx + r * math.cos(ang)
        py = cy + r * math.sin(ang)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 220, 80))
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 220, 80))
    # rising bars
    base = y + h - 4
    for i, v in enumerate([0.35, 0.45, 0.55, 0.70]):
        bx = x + w * (0.58 + i * 0.11)
        bh = v * (h - 14)
        d.rectangle([bx, base - bh, bx + w * 0.08, base], fill=(255, 255, 255))


def scene_food(d, x, y, w, h):
    _sky(d, x, y, w, h, (200, 220, 235), (235, 240, 245))
    bw, bh = w * 0.40, h * 0.60
    bx, by = x + w * 0.06, y + h - bh - 4
    d.rectangle([bx, by, bx + bw, by + bh], fill=(40, 90, 160))
    for i in range(4):
        for j in range(5):
            d.rectangle([bx + 4 + j * (bw - 8) / 5, by + 4 + i * (bh - 8) / 4,
                         bx + 4 + (j + 0.6) * (bw - 8) / 5,
                         by + 4 + (i + 0.6) * (bh - 8) / 4],
                        fill=(190, 215, 240))
    # wheat stalk + bowl
    wx = x + w * 0.72
    d.line([(wx, y + h - 6), (wx, y + h * 0.30)], fill=(150, 120, 40), width=2)
    for i in range(4):
        yy = y + h * (0.32 + i * 0.10)
        d.ellipse([wx - 7, yy - 3, wx - 1, yy + 3], fill=(217, 164, 65))
        d.ellipse([wx + 1, yy - 3, wx + 7, yy + 3], fill=(217, 164, 65))
    d.pieslice([wx - 14, y + h - 16, wx + 14, y + h - 2], 0, 180,
               fill=(200, 60, 50))


def scene_passport(d, x, y, w, h):
    _sky(d, x, y, w, h, (240, 235, 220), (225, 215, 195))
    # arch / gate
    d.rectangle([x + w * 0.08, y + h * 0.30, x + w * 0.92, y + h - 4],
                fill=(40, 70, 120))
    d.pieslice([x + w * 0.22, y + h * 0.02, x + w * 0.78, y + h * 0.55],
               180, 360, fill=(40, 70, 120))
    d.rectangle([x + w * 0.30, y + h * 0.30, x + w * 0.70, y + h - 4],
                fill=(250, 245, 230))
    # passport booklet
    px, py = x + w * 0.38, y + h * 0.38
    d.rectangle([px, py, px + w * 0.24, py + h * 0.50], fill=(120, 20, 30),
                outline=(220, 180, 90))
    d.ellipse([px + w * 0.07, py + h * 0.08, px + w * 0.17, py + h * 0.22],
              outline=(220, 180, 90))
    import math
    for i in range(5):
        ang = math.radians(i * 72 - 90)
        sx = px + w * 0.12 + 5 * math.cos(ang)
        sy = py + h * 0.15 + 5 * math.sin(ang)
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(220, 180, 90))


def scene_odi(d, x, y, w, h):
    _sky(d, x, y, w, h, (215, 230, 200), (170, 200, 140))
    d.rectangle([x, y + h * 0.60, x + w, y + h], fill=(95, 155, 75))
    d.rectangle([x + w * 0.10, y + h * 0.60, x + w * 0.90, y + h],
                fill=(225, 205, 155))
    # stumps, wide angle
    for i in range(3):
        sx = x + w * (0.16 + i * 0.035)
        d.rectangle([sx, y + h * 0.66, sx + 2, y + h * 0.84],
                    fill=(245, 225, 145))
    # white ball + bat
    d.ellipse([x + w * 0.68, y + h * 0.28, x + w * 0.78, y + h * 0.38],
              fill=(255, 255, 255), outline=(180, 180, 180))
    d.line([(x + w * 0.55, y + h * 0.20), (x + w * 0.40, y + h * 0.60)],
           fill=(190, 150, 95), width=6)
    d.line([(x + w * 0.55, y + h * 0.20), (x + w * 0.60, y + h * 0.10)],
           fill=(150, 110, 70), width=3)
    d.text((x + w * 0.80, y + h * 0.48), "6",
           font=F_SANS_B(max(8, int(h * 0.45))), fill=(164, 31, 34))


SCENES = {
    "train": scene_train, "ledger": scene_ledger, "quake": scene_quake,
    "un": scene_un, "boat": scene_boat, "kyiv": scene_kyiv,
    "reel": scene_reel, "capitol": scene_capitol,
    "satellite": scene_satellite, "parliament": scene_parliament,
    "derrick": scene_derrick, "storm": scene_storm,
    "cricket": scene_cricket, "clinic": scene_clinic,
    "church": scene_church, "elephant": scene_elephant,
    "protest": scene_protest, "paris": scene_paris, "tokyo": scene_tokyo,
    "eustars": scene_eustars, "food": scene_food,
    "passport": scene_passport, "odi": scene_odi,
}

# ---------------------------------------------------------------- map
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 73),
     (-75, 72), (-65, 60), (-55, 52), (-60, 46), (-70, 42), (-75, 35),
     (-80, 32), (-85, 30), (-90, 29), (-97, 26), (-105, 22), (-110, 24),
     (-115, 29), (-120, 34), (-125, 40), (-125, 48), (-135, 58),
     (-150, 60), (-165, 60)],
    # Greenland
    [(-55, 60), (-45, 60), (-40, 64), (-30, 68), (-25, 70), (-35, 76),
     (-55, 76), (-60, 70)],
    # South America
    [(-80, 10), (-75, 11), (-70, 12), (-62, 10), (-55, 6), (-50, 0),
     (-45, -5), (-35, -8), (-40, -20), (-48, -28), (-55, -35), (-65, -40),
     (-70, -50), (-73, -53), (-70, -40), (-72, -30), (-75, -20),
     (-80, -12), (-81, -5), (-80, 0)],
    # Africa
    [(-17, 15), (-10, 30), (-5, 35), (10, 37), (20, 32), (30, 31),
     (35, 28), (40, 20), (43, 12), (48, 11), (51, 10), (45, 0),
     (40, -10), (35, -20), (32, -28), (25, -34), (18, -32), (15, -20),
     (12, -10), (9, 0), (9, 5), (-5, 5), (-13, 8), (-17, 12)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 59), (28, 60), (30, 62), (35, 65),
     (45, 68), (55, 69), (65, 72), (75, 73), (85, 75), (95, 76),
     (110, 76), (130, 72), (150, 70), (170, 66), (178, 65), (170, 60),
     (160, 58), (158, 52), (150, 45), (140, 40), (135, 35), (130, 33),
     (127, 35), (122, 38), (120, 32), (110, 25), (105, 20), (100, 15),
     (98, 8), (95, 15), (92, 20), (88, 22), (85, 19), (80, 15), (77, 8),
     (75, 10), (72, 20), (68, 23), (62, 25), (58, 25), (55, 26), (52, 28),
     (50, 30), (48, 29), (44, 29), (40, 30), (36, 36), (30, 36), (26, 38),
     (23, 40), (19, 42), (15, 44), (12, 44), (8, 44), (3, 42), (0, 39),
     (-2, 37), (-6, 36)],
    # Australia
    [(114, -22), (114, -30), (115, -35), (120, -34), (125, -32),
     (130, -32), (135, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -15),
     (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
    # SE Asia islands (stylised)
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -9), (130, -5), (128, 0), (125, 3), (120, 5), (115, 5),
     (110, 2), (105, 5)],
    # UK
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 38), (142, 42), (144, 44),
     (141, 45), (139, 40), (136, 37), (132, 33)],
]

# display lon/lat per pinned story (slightly nudged where geography crowds)
MAIN_PINS = {
    1: (116, 40), 2: (-96, 41), 3: (-172, 52), 5: (-17, 20),
    8: (-79, 37), 9: (51, 36), 10: (77, 29), 11: (59, 24),
    12: (-119, 34), 13: (77, 12), 16: (24, -22), 17: (-68, -16),
    19: (140, 36), 21: (-70, 44), 23: (90, 24),
}
# hand-placed inset positions (inset-local px, box 120x77; pin area
# starts 12px below the title, pins must end by local y=71)
INSET_PINS = {
    7: (21, 19), 18: (32, 28), 20: (42, 19), 6: (83, 21),
    22: (99, 41), 4: (114, 45), 15: (102, 56), 14: (116, 59),
}


def draw_pin(d, cx, cy, n, r=6):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(164, 31, 34),
              outline=(255, 255, 255))
    f = F_SANS_B(7 if n < 10 else 6)
    t = str(n)
    d.text((cx - text_w(f, t) / 2, cy - 5), t, font=f, fill=(255, 255, 255))


def draw_map(d, x, y, w, h, report):
    d.rectangle([x, y, x + w, y + h], fill=OCEAN, outline=BORDER)
    title = "WHERE IT HAPPENED — PINS ARE STORIES 1–23"
    tf = F_SANS_B(10)
    assert text_w(tf, title) <= w - 8, "map title too wide"
    d.text((x + 4, y + 3), title, font=tf, fill=NAVY)
    mx, my, mw, mh = x + 3, y + 17, w - 6, h - 20

    def ll_to_xy(lon, lat):
        px = mx + (lon + 180) / 370.0 * mw
        py = my + (82 - lat) / 140.0 * mh
        return px, py

    for poly in CONTINENTS:
        pts = [ll_to_xy(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_EDGE)
    # pins on the main map
    pts = {}
    for n, (lon, lat) in MAIN_PINS.items():
        px, py = ll_to_xy(lon, lat)
        pts[n] = (px, py)
    keys = sorted(pts)
    mind = 1e9
    minpair = None
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = pts[keys[i]], pts[keys[j]]
            dist = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if dist < mind:
                mind, minpair = dist, (keys[i], keys[j])
    assert mind >= 12, "main-map pins too close: %s at %.1f px" % (minpair, mind)
    report["map_min_pin_distance"] = round(mind, 1)
    report["map_min_pin_pair"] = minpair
    for n, (px, py) in pts.items():
        draw_pin(d, px, py, n)
    # Europe & Med inset, bottom-left over open Pacific (hides no pin:
    # California sits above it, La Paz sits right of it, Aleutians above)
    ix, iy, iw, ih = mx, my + mh - 77, 120, 77
    d.rectangle([ix, iy, ix + iw, iy + ih], fill=(255, 255, 255),
                outline=BORDER)
    d.text((ix + 4, iy + 2), "EUROPE & THE MED", font=F_SANS_B(8),
           fill=NAVY)
    ipt = {}
    for n, (px, py) in INSET_PINS.items():
        ipt[n] = (ix + px, iy + 12 + py)
    ikeys = sorted(ipt)
    mind2 = 1e9
    minpair2 = None
    for i in range(len(ikeys)):
        for j in range(i + 1, len(ikeys)):
            a, b = ipt[ikeys[i]], ipt[ikeys[j]]
            dist = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if dist < mind2:
                mind2, minpair2 = dist, (ikeys[i], ikeys[j])
    assert mind2 >= 11, "inset pins too close: %s at %.1f px" % (minpair2, mind2)
    report["inset_min_pin_distance"] = round(mind2, 1)
    report["inset_min_pin_pair"] = minpair2
    for n, (px, py) in ipt.items():
        draw_pin(d, px, py, n, r=5)


# ---------------------------------------------------------------- sections
def badge(d, x, y, text, h=12):
    f = F_SANS_B(8)
    w = text_w(f, text) + 10
    col = GREEN if text == "CONFIRMED" else (30, 90, 180)
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=col)
    d.text((x + 5, y + 1), text, font=f, fill=(255, 255, 255))
    return w


def draw_lead(d, x, y, w, h, item):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER)
    sx, sy, sw, sh = x + 2, y + 2, w - 4, 36
    SCENES[item["scene"]](d, sx, sy, sw, sh)
    d.rectangle([sx, sy, sx + sw, sy + sh], outline=BORDER)
    cy = y + 42
    kf = F_SANS_B(11)
    kick = "%d · %s · %s" % (item["n"], item["tag"], item["place"])
    assert text_w(kf, kick) <= w - 10, "lead kicker too wide: %r" % kick
    d.text((x + 5, cy), kick, font=kf, fill=RED)
    cy += 15
    hf = F_SANS_B(17)
    lines = fit_lines(hf, item["headline"], w - 10, 2,
                      "lead %d headline" % item["n"])
    cy = draw_lines(d, lines, x + 5, cy, hf, INK, 19)
    cy += 1
    df = F_SANS(11)
    dlines = fit_lines(df, item["deck"], w - 10, 2, "lead %d deck" % item["n"])
    cy = draw_lines(d, dlines, x + 5, cy, df, (50, 50, 50), 12)
    cy += 1
    wf = F_SANS_I(10)
    why = "WHY IT MATTERS  " + item["why"]
    wlines = fit_lines(wf, why, w - 10, 1, "lead %d why" % item["n"])
    cy = draw_lines(d, wlines, x + 5, cy, wf, RED, 12)
    cy += 2
    sf = F_SANS(9)
    src = "Source: " + item["source"]
    bw = badge(d, x + w - 5 - (text_w(F_SANS_B(8), item["badge"]) + 10),
               cy, item["badge"])
    assert text_w(sf, src) <= w - 10 - bw - 6, "lead %d source collides" % item["n"]
    d.text((x + 5, cy + 1), src, font=sf, fill=MUTED)
    cy += 12
    assert cy <= y + h, "lead %d overflows card by %d px" % (item["n"], cy - y - h)
    return cy


def draw_brief(d, x, y, w, h, item):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER)
    sx, sy, sw, sh = x + 1, y + 1, w - 2, 24
    SCENES[item["scene"]](d, sx, sy, sw, sh)
    d.rectangle([sx, sy, sx + sw, sy + sh], outline=BORDER)
    cy = y + 27
    kf = F_SANS_B(9)
    kick = "%d · %s · %s" % (item["n"], item["tag"], item["place"])
    assert text_w(kf, kick) <= w - 8, "brief %d kicker too wide: %r" % (
        item["n"], kick)
    d.text((x + 4, cy), kick, font=kf, fill=RED)
    cy += 12
    hf = F_SANS_B(15)
    lines = fit_lines(hf, item["headline"], w - 8, 2,
                      "brief %d headline" % item["n"])
    cy = draw_lines(d, lines, x + 4, cy, hf, INK, 16)
    cy += 1
    df = F_SANS(10)
    dlines = fit_lines(df, item["deck"], w - 8, 2, "brief %d deck" % item["n"])
    cy = draw_lines(d, dlines, x + 4, cy, df, (50, 50, 50), 12)
    cy += 2
    sf = F_SANS(8)
    src = item["source"]
    bw = badge(d, x + w - 4 - (text_w(F_SANS_B(8), item["badge"]) + 10),
               cy, item["badge"], h=11)
    assert text_w(sf, src) <= w - 8 - bw - 4, "brief %d source collides" % item["n"]
    d.text((x + 4, cy + 1), src, font=sf, fill=MUTED)
    cy += 12
    assert cy <= y + h, "brief %d overflows card by %d px" % (
        item["n"], cy - y - h)
    return cy


def render():
    report = {"stories": 3 + len(BRIEFS) + len(ONE_LINERS),
              "regions": len(REGIONS),
              "pictured": 3 + len(BRIEFS)}
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    y = 0
    # top strip
    d.rectangle([0, y, W, y + 20], fill=NAVY)
    d.text((MARGIN + 6, y + 3), "THE WORLD IN ONE DAY", font=F_SANS_B(12),
           fill=GOLD)
    strip = "35 STORIES · 8 REGIONS · 23 DRAWN SCENES"
    sf = F_SANS_B(12)
    d.text((W - MARGIN - 6 - text_w(sf, strip), y + 3), strip, font=sf,
           fill=GOLD)
    y += 20
    # masthead
    title = "THURSDAY 3 DECEMBER 2026"
    tsize = 52
    while tsize > 40 and text_w(F_SERIF_B(tsize), title) > CW - 10:
        tsize -= 1
    tf = F_SERIF_B(tsize)
    d.text(((W - text_w(tf, title)) / 2, y + 3), title, font=tf, fill=INK)
    report["masthead_pt"] = tsize
    y += 52
    sub = "Kim in Beijing  ·  Buffett dies at 96  ·  Alaska quake M7.5"
    suf = F_SANS_B(14)
    assert text_w(suf, sub) <= CW
    d.text(((W - text_w(suf, sub)) / 2, y + 2), sub, font=suf, fill=RED)
    y += 18
    # region chips
    chip_f = F_SANS_B(11)
    widths = [text_w(chip_f, "%s %d" % (name, n)) + 16 for name, n, _ in REGIONS]
    total = sum(widths) + 6 * (len(REGIONS) - 1)
    assert total <= CW, "region chips too wide: %d" % total
    cx = MARGIN + (CW - total) / 2
    for (name, n, col), wdt in zip(REGIONS, widths):
        d.rounded_rectangle([cx, y, cx + wdt, y + 16], radius=8, fill=col)
        d.text((cx + 8, y + 1), "%s %d" % (name, n), font=chip_f,
               fill=(255, 255, 255))
        cx += wdt + 6
    y += 20
    d.line([(MARGIN, y), (W - MARGIN, y)], fill=NAVY, width=2)
    y += 5
    # leads
    lead_h = 148
    lw = (CW - 2 * 11) // 3
    for i, item in enumerate(LEADS):
        draw_lead(d, MARGIN + i * (lw + 11), y, lw, lead_h, item)
    y += lead_h + 2
    # stats strip
    d.rectangle([MARGIN, y, W - MARGIN, y + 36], fill=NAVY)
    cell = CW / len(STATS)
    for i, (num, label) in enumerate(STATS):
        x0 = MARGIN + i * cell
        nf = F_SANS_B(18)
        d.text((x0 + (cell - text_w(nf, num)) / 2, y + 2), num, font=nf,
               fill=GOLD)
        lf = F_SANS_B(8)
        assert text_w(lf, label) <= cell - 6, "stat label too wide: %r" % label
        d.text((x0 + (cell - text_w(lf, label)) / 2, y + 21), label,
               font=lf, fill=(255, 255, 255))
        if i:
            d.line([(x0, y + 4), (x0, y + 32)], fill=(90, 110, 160))
    y += 36 + 2
    # brief grid header
    d.text((MARGIN, y), "THE DAY IN TWENTY", font=F_SANS_B(14), fill=INK)
    rh = "STORIES 4–23"
    d.text((W - MARGIN - text_w(F_SANS_B(11), rh), y + 2), rh,
           font=F_SANS_B(11), fill=RED)
    y += 17
    # brief grid 5 x 4
    bw = (CW - 4 * 10) // 5
    bh = 110
    for r in range(4):
        for c in range(5):
            item = BRIEFS[r * 5 + c]
            draw_brief(d, MARGIN + c * (bw + 10), y + r * bh, bw, bh, item)
    y += 4 * bh + 1
    # also-today strip
    d.text((MARGIN, y), "ALSO TODAY", font=F_SANS_B(12), fill=INK)
    d.text((W - MARGIN - text_w(F_SANS_B(10), "STORIES 24–35"), y + 1),
           "STORIES 24–35", font=F_SANS_B(10), fill=RED)
    y += 14
    ol_b = F_SANS_B(10)
    ol_r = F_SANS(10)
    col_w = (CW - 20) // 2
    for i, (place, head, _src) in enumerate(ONE_LINERS):
        row, col = divmod(i, 2)
        ox = MARGIN + col * (col_w + 20)
        oy = y + row * 12
        pre = "%d %s — " % (24 + i, place)
        assert text_w(ol_b, pre) + text_w(ol_r, head) <= col_w, (
            "one-liner %d too wide: %r" % (24 + i, head))
        d.text((ox, oy), pre, font=ol_b, fill=RED)
        d.text((ox + text_w(ol_b, pre), oy), head, font=ol_r, fill=INK)
    y += 6 * 12 + 3
    # map + date check row (takes the remaining height above the footer)
    footer_y = H - 18
    row_h = footer_y - y - 4
    assert row_h >= 110, "map row squeezed to %d px" % row_h
    report["map_row_height"] = row_h
    map_w = 478
    draw_map(d, MARGIN, y, map_w, row_h, report)
    dx = MARGIN + map_w + 12
    dw = W - MARGIN - dx
    d.rectangle([dx, y, dx + dw, y + row_h], fill=CARD, outline=BORDER)
    d.text((dx + 6, y + 3), "DATE CHECK", font=F_SANS_B(12), fill=RED)
    cy = y + 20
    bf = F_SANS_B(10)
    tf2 = F_SANS(10)
    for lead, body in DATE_CHECK:
        # wrap with the lead measured in its bold font, so the drawn
        # first line (bold lead + regular rest) never overflows
        words = body.split(" ")
        lines = []  # (lead_or_None, text_after_lead)
        cur = lead
        cur_w = text_w(bf, lead)
        for wd in words:
            add = wd if cur == lead else " " + wd
            wdt = text_w(tf2, add)
            if cur_w + wdt <= dw - 12 or cur == lead:
                cur += add
                cur_w += wdt
            else:
                lines.append((lead if not lines else None, cur))
                cur, cur_w = wd, text_w(tf2, wd)
        lines.append((lead if not lines else None, cur))
        for lead_part, ln in lines:
            if lead_part:
                d.text((dx + 6, cy), lead_part, font=bf, fill=RED)
                rest = ln[len(lead_part):]
                d.text((dx + 6 + text_w(bf, lead_part), cy), rest,
                       font=tf2, fill=INK)
            else:
                d.text((dx + 6, cy), ln, font=tf2, fill=INK)
            cy += 11
        cy += 1
    assert cy <= y + row_h - 2, "DATE CHECK overflows by %d px" % (
        cy - y - row_h)
    report["date_check_end_y"] = cy
    y = footer_y
    # footer sources line
    foot = ("Sources: Reuters, KCNA, AP, BBC, AFP, UN, USGS, NWS, "
            "Washington Post, The Hindu, ESPNcricinfo, Berkshire Hathaway. "
            "Drawn scenes — no AI images.")
    ff = F_SANS(9)
    assert text_w(ff, foot) <= CW
    d.text((MARGIN, y + 3), foot, font=ff, fill=MUTED)
    report["content_end_y"] = y + 16
    return img, report


def main():
    img, report = render()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out, "PNG")
    report["entry_bytes"] = os.path.getsize(out)
    report["entry_size"] = img.size
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "build-report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
