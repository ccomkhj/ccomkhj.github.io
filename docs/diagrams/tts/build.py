#!/usr/bin/env python3
"""Draw the three diagrams of the text-to-speech post: writes the HTML here and the PNG into assets/images/tts.

    python3 docs/diagrams/tts/build.py        (needs Google Chrome; set CHROME to use another one)

Colours and headings follow the post's measured figures (anatomy.png and the others).
"""
import math, os, random, subprocess, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "assets/images/tts"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
INK, MUTED, RULE, FILL, BLUE, TINT = "#1a1a1a", "#5f6368", "#c9ccd1", "#eceef1", "#267ee1", "#eaf3fd"
SANS, MONO = "Geist, system-ui, sans-serif", "'Geist Mono', ui-monospace, monospace"


def text(x, y, s, size=12, fill=MUTED, weight=400, anchor="start", font=SANS):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" font-family="{font}">{s}</text>')


def rect(x, y, w, h, fill="#ffffff", stroke="none", r=0, extra=""):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" stroke="{stroke}" {extra}/>'


def arrow(d, slug, blue=False):
    return (f'<path d="{d}" fill="none" stroke="{BLUE if blue else MUTED}" stroke-width="1.5" '
            f'marker-end="url(#{slug}-{"accent" if blue else "arrow"})"/>')


def wave(x, y, w, h, fill=INK, seed=3):
    rnd, out, n = random.Random(seed), [], int(w / 3)
    for i in range(n):
        a = abs(math.sin(i / n * math.pi * 3)) * (0.45 + 0.55 * rnd.random()) * h / 2 + 1
        out.append(rect(x + i * 3, y - a, 1.8, 2 * a, fill))
    return "".join(out)


def chips(x, y, labels, size=14):
    out = []
    for s in labels:
        w = 12 + 8 * len(s)
        out += [rect(x, y, w, 28, "#ffffff", RULE, 4), text(x + w / 2, y + 19, s, size, INK, 500, "middle")]
        x += w + 4
    return "".join(out)


def spectrogram(x, y, cols, rows, cw, ch):
    rnd, out = random.Random(8), []
    for c in range(cols):
        for r in range(rows):
            band = math.exp(-((r - rows * .72 + math.sin(c / 2) * .8) ** 2) / 2.2) + .55 * math.exp(-((r - rows * .3) ** 2) / 1.5)
            out.append(rect(x + c * cw, y + r * ch, cw - 1, ch - 1, INK, extra=f'fill-opacity="{min(.95, .07 + band * (.6 + .4 * rnd.random())):.2f}"'))
    return "".join(out)


def vector(x, y, w, h, n, seed):
    """A list of exact numbers: one bar per number, left or right of zero."""
    rnd, out, step = random.Random(seed), [f'<line x1="{x + w / 2}" x2="{x + w / 2}" y1="{y}" y2="{y + h}" stroke="{RULE}"/>'], h / n
    for i in range(n):
        v = rnd.uniform(-1, 1) * w / 2
        out.append(rect(x + w / 2 + min(v, 0), y + i * step + .5, abs(v) + .5, step - 1, INK))
    return "".join(out)


def routes(s):
    o = [text(24, 40, "Four routes from text to sound", 24, INK, 600),
         text(24, 66, "The six open models of the table, and how each one makes its three choices", 14)]
    for x, n, q in ((176, "Reads", "what goes in"), (392, "Timing", "who decides how long"), (648, "Predicts", "what comes out"), (848, "Sound", "")):
        o += [text(x, 108, n, 16, INK, 600), text(x, 126, q, 12)]
    Y = [144, 264, 384, 504]
    names = (("Kokoro",), ("F5-TTS",), ("Qwen3-TTS", "Drama 3"), ("VoxCPM2", "Phonon"))
    for y, ns in zip(Y, names):
        o += [text(24, y + 52 + 20 * i - 10 * (len(ns) - 1), n, 16, INK, 600) for i, n in enumerate(ns)]
    # arrows
    for y in Y[:2]:
        o += [arrow(f"M360 {y + 48}H386", s), arrow(f"M616 {y + 48}H642", s)]
    for y in Y[2:]:
        o.append(arrow(f"M616 {y + 48}H642", s, True))
    for y in Y[1:]:
        o.append(arrow(f"M816 {y + 48}H842", s))
    # boxes
    for y in Y[:2]:
        o += [rect(176, y, 184, 96, "#ffffff", RULE, 6), rect(392, y, 224, 96, "#ffffff", RULE, 6)]
    o.append(rect(176, Y[2], 440, 216, TINT, BLUE, 6, 'stroke-width="1.5"'))
    for y in Y[1:]:
        o += [rect(648, y, 168, 96, "#ffffff", RULE, 6), wave(848, y + 48, 88, 48, BLUE, 5)]
    o.append(rect(648, Y[0], 288, 96, "#ffffff", RULE, 6))  # Kokoro's prediction is the sound
    # reads
    o += [chips(188, Y[0] + 16, ["t", "ə"]), chips(236, Y[0] + 16, ["s", "p", "iː", "tʃ"]), text(188, Y[0] + 72, "phonemes, from a", 12), text(188, Y[0] + 87, "separate program", 12)]
    o += [text(188, Y[1] + 72, "letters", 12)]
    x = 188
    for c in "to speech":
        if c != " ":
            o += [rect(x, Y[1] + 16, 16, 28, "#ffffff", RULE, 3), text(x + 8, Y[1] + 35, c, 14, INK, 500, "middle")]
        x += 18 if c != " " else 8
    o += [chips(188, Y[2] + 76, ["to", "speech"]), text(188, Y[2] + 132, "text, as written", 12)]
    # timing
    x = 404
    for w in (14, 23, 34, 28, 62, 30):
        o.append(rect(x, Y[0] + 20, w - 2, 20, INK)); x += w
    o.append(text(404, Y[0] + 72, "predicted: one length", 12)); o.append(text(404, Y[0] + 87, "for every sound", 12))
    o += [rect(404, Y[1] + 20, 191, 20, FILL, MUTED, 0, 'stroke-dasharray="4 3"'),
          text(404, Y[1] + 72, "only the total: the network", 12), text(404, Y[1] + 87, "places the sounds inside it", 12)]
    for i in range(9):
        last = i == 8
        o.append(rect(404 + i * 20, Y[2] + 80, 17, 20, "none" if last else INK, MUTED if last else "none", 0, 'stroke-dasharray="3 2"' if last else ""))
    o.append(text(404 + 8 * 20 + 8.5, Y[2] + 95, "?", 14, INK, 600, "middle"))
    o += [text(404, Y[2] + 132, "slice after slice, until", 12), text(404, Y[2] + 147, "the model says stop", 12),
          text(188, Y[2] + 32, "One language model does both", 16, BLUE, 600), text(188, Y[2] + 196, "Both depend on random picks.", 12)]
    o.append(f'<path d="M282 {Y[2] + 90}H394" stroke="{BLUE}" stroke-width="1.5" fill="none" marker-end="url(#{s}-accent)"/>')
    # predicts
    o += [wave(660, Y[0] + 32, 264, 40, BLUE, 5), text(660, Y[0] + 80, "the audio itself, in one step", 12)]
    o += [spectrogram(660, Y[1] + 12, 24, 8, 6, 6), text(660, Y[1] + 80, "a spectrogram, at once", 12)]
    for c in range(8):
        for r in range(8):
            o.append(rect(660 + c * 18, Y[2] + 12 + r * 6, 15, 5, INK, extra=f'fill-opacity="{1 - r * .11:.2f}"'))
    o.append(text(660, Y[2] + 80, "10 or 16 codes a slice", 12))
    o += [vector(660 + c * 18, Y[3] + 12, 15, 48, 10, c) for c in range(8)]
    o.append(text(660, Y[3] + 80, "one vector a slice", 12))
    o.append(text(24, 632, "Example text: “to speech”. Shapes are schematic.", 12))
    return 652, "Four routes from text to sound", ("Kokoro reads phonemes, predicts a length for every sound and outputs audio. F5-TTS reads letters, fixes only the total length and "
            "predicts a spectrogram. Qwen3-TTS and Drama 3 read text slice by slice with one language model and predict codes. VoxCPM2 and Phonon do the same with vectors."), "".join(o)


WORDS = [("Text", .034, .272), ("to", .308, .372), ("speech", .433, .746), ("looks", .809, .970), ("like", 1.008, 1.145), ("one", 1.209, 1.372),
         ("problem.", 1.433, 1.897), ("It", 2.256, 2.320), ("is", 2.382, 2.495), ("three.", 2.582, 2.917)]  # as in anatomy.png


def timing(s):
    X, K = 232, 172  # pixels at 0 s, pixels per second
    at = lambda t: X + t * K
    o = [text(24, 40, "Three ways to decide how long", 24, INK, 600),
         text(24, 66, "“Text to speech looks like one problem. It is three.”", 14)]
    Y = [112, 224, 336]
    for y, n, a, b in zip(Y, ("Predict it", "Fix only the total", "Don’t decide"), ("Kokoro", "F5-TTS", "Qwen3-TTS"), ("", "", "")):
        o += [text(24, y + 20, n, 16, INK, 600), text(24, y + 40, a, 12)]
    for w, a, b in WORDS:
        o += [rect(at(a), Y[0], (b - a) * K, 32, INK), text(at((a + b) / 2), Y[0] - 8, w, 12, INK, 500, "middle")]
    o.append(text(X, Y[0] + 56, "Every sound has its slot before any audio exists. 20 runs, 20 identical clips.", 12))
    o += [rect(X, Y[1], 3.05 * K, 32, FILL, MUTED, 0, 'stroke-dasharray="4 3"'),
          text(at(1.525), Y[1] + 21, "51 characters, so about this long", 14, INK, 500, "middle"),
          text(X, Y[1] + 56, "Only the two ends are fixed. The network works out which sound goes where.", 12)]
    o.append(rect(at(3.12), Y[2] - 8, .64 * K, 48, TINT, BLUE, 0))
    for i in range(39):
        o.append(rect(at(i * .08), Y[2], .08 * K - 2.5, 32, INK if i < 24 else "#ffffff", "none" if i < 24 else RULE))
    o += [text(at(3.44), Y[2] + 21, "stop?", 14, BLUE, 600, "middle"), text(X, Y[2] + 56, "One slice of 80 ms after another. 20 runs end between", 12),
          text(at(3.12), Y[2] + 56, "3.12 and 3.76 s", 12, BLUE, 600)]
    o.append(f'<line x1="{X}" x2="{at(4)}" y1="424" y2="424" stroke="{RULE}"/>')
    for t in range(5):
        o += [f'<line x1="{at(t)}" x2="{at(t)}" y1="424" y2="430" stroke="{MUTED}"/>', text(at(t), 448, f"{t} s", 12, MUTED, 400, "middle")]
    return 468, "Three ways to decide how long", ("One sentence on a time axis. Kokoro gives every word a fixed slot. F5-TTS fixes only the total length. "
            "Qwen3-TTS writes 80 ms slices until it stops, between 3.12 and 3.76 seconds in 20 takes."), "".join(o)


def sound(s):
    o = [text(24, 40, "80 milliseconds of speech, written down three ways", 24, INK, 600),
         text(24, 66, "What the network predicts, before a decoder turns it into 1,920 samples", 14)]
    Y = [96, 232, 368]
    info = [("Spectrogram", ["A picture: which frequencies", "are loud, 6 to 8 columns"], "Tacotron 2, F5-TTS"),
            ("Codec tokens", ["16 row numbers, each from", "a table of 2,048 sounds"], "Qwen3-TTS"),
            ("Vector", ["A list of exact numbers.", "No table, no rounding"], "Phonon")]
    for y, (n, d, m) in zip(Y, info):
        o += [arrow(f"M640 {y + 56}H" + "688", s), rect(24, y, 616, 112, "#ffffff", RULE, 6),
              text(44, y + 32, n, 16, INK, 600), text(44, y + 54, d[0], 12), text(44, y + 70, d[1], 12), text(44, y + 94, m, 12, INK, 500)]
    o.append(spectrogram(264, Y[0] + 16, 7, 10, 24, 8))
    o.append(text(448, Y[0] + 44, "high frequencies", 12)); o.append(text(448, Y[0] + 92, "low frequencies", 12))
    for i in range(16):
        o.append(rect(264 + i * 22, Y[1] + 32, 19, 28, BLUE if i == 0 else INK, extra="" if i == 0 else f'fill-opacity="{.95 - i * .052:.2f}"'))
    o += [text(264, Y[1] + 80, "1st: roughly", 12, BLUE, 600), text(264, Y[1] + 95, "what is said", 12, BLUE, 600),
          text(364, Y[1] + 80, "the other 15: how it sounds,", 12), text(364, Y[1] + 95, "from coarse to fine", 12)]
    rnd = random.Random(4)
    mid = Y[2] + 56
    o.append(f'<line x1="264" x2="616" y1="{mid}" y2="{mid}" stroke="{RULE}"/>')
    for i in range(44):
        v = rnd.uniform(-34, 34)
        o.append(rect(264 + i * 8, mid + min(v, 0), 6, abs(v) + .5, INK))
    o += [rect(696, Y[0], 88, Y[2] + 112 - Y[0], FILL, "none", 6), text(740, 292, "decoder", 16, INK, 600, "middle"),
          arrow("M784 288H816", s), wave(824, 288, 112, 96, BLUE, 9), text(880, 360, "1,920 samples", 12, MUTED, 400, "middle")]
    o.append(text(24, 508, "Shapes are schematic. VoxCPM2 also predicts vectors, with one for every 160 ms.", 12))
    return 528, "80 milliseconds of speech, written three ways", ("A spectrogram has 6 to 8 columns, codec tokens are 16 integers of which the first carries roughly what is said, "
            "and a vector is a list of exact numbers. A decoder turns each of them into 1,920 audio samples."), "".join(o)


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{title}</title>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>body {{ margin: 0; background: #ffffff; }} .diagram-container {{ width: 100%; overflow-x: auto; }} svg {{ width: 100%; min-width: 960px; display: block; }}
@media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}</style></head>
<body><div class="diagram-container"><svg viewBox="0 0 960 {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{slug}-title {slug}-desc"><title id="{slug}-title">{title}</title><desc id="{slug}-desc">{desc}</desc>
<defs><marker id="{slug}-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{muted}"/></marker>
<marker id="{slug}-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{blue}"/></marker></defs>
<rect width="960" height="{h}" fill="#ffffff"/>{body}</svg></div></body></html>
"""

for slug, draw in (("model-routes", routes), ("timing-ways", timing), ("sound-ways", sound)):
    h, title, desc, body = draw(slug)
    page = HERE / f"{slug}.html"
    page.write_text(PAGE.format(slug=slug, h=h, title=title, desc=desc, body=body, muted=MUTED, blue=BLUE))
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", f"--user-data-dir={profile}",
                        "--virtual-time-budget=6000", f"--window-size=960,{h}", f"--screenshot={OUT / (slug + '.png')}", page.as_uri()],
                       check=True, capture_output=True, timeout=90)
    print(slug, h)
