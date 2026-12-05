"""Builds media/demo.mp4 from real EdgeLens output (terminal captures + headless-Chromium screenshots of the web UI).
Silent, caption-only. Usage: (server running on :8787) python3 tools/make_demo_video.py"""
import os, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W_ = os.path.join(ROOT, "media", "work"); os.chdir(W_)
W, H, CAP_H = 1280, 720, 130
BG, INK, MUT, GRN, PUR, AMB = (11, 15, 20), (230, 237, 243), (139, 152, 165), (20, 241, 149), (153, 69, 255), (255, 200, 87)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"; MONOB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F = lambda p, s: ImageFont.truetype(p, s)
def caption(img, text, sub=None):
    d = ImageDraw.Draw(img); y0 = H - CAP_H
    d.rectangle([0, y0, W, H], fill=(18, 25, 35)); d.line([0, y0, W, y0], fill=(34, 48, 65), width=2)
    lines = textwrap.wrap(text, 92)[:3]; y = y0 + 12
    for l in lines: d.text((36, y), l, font=F(SANSB, 21), fill=INK); y += 29
    if sub: d.text((36, H - 26), sub, font=F(SANS, 14), fill=MUT)
    return img
def card(title, body, accent=GRN, big=54):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=accent)
    y = 150
    for l in textwrap.wrap(title, 30 if big > 40 else 44): d.text((80, y), l, font=F(SANSB, big), fill=INK); y += big + 14
    y += 20
    for para in body:
        for l in textwrap.wrap(para, 70): d.text((80, y), l, font=F(SANS, 28), fill=(190, 200, 210)); y += 40
        y += 14
    d.text((80, H - 50), "EdgeLens · read-only · no wallet, no keys, no orders", font=F(SANS, 18), fill=MUT)
    return img
def term(cmd, lines, note, reveal=1.0, hl=None):
    img = Image.new("RGB", (W, H), (8, 11, 15)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 34], fill=(30, 38, 48))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse([14 + i * 24, 10, 26 + i * 24, 22], fill=c)
    d.text((100, 8), "edgelens - read-only demo (bash)", font=F(SANS, 15), fill=MUT)
    fnt = F(MONO, 16); y = 50
    d.text((20, y), "$ " + cmd, font=F(MONOB, 18), fill=GRN); y += 32
    n = int(len(lines) * reveal)
    for l in lines[:n]:
        col = INK
        if hl and any(h in l for h in hl): col = AMB
        d.text((20, y), l[:132], font=fnt, fill=col); y += 22
    return caption(img, note)
def shot(src, box, note, sub=None):
    im = Image.open(src).convert("RGB").crop(box); aw, ah = W - 40, H - CAP_H - 20
    r = min(aw / im.width, ah / im.height); im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    img = Image.new("RGB", (W, H), BG); img.paste(im, ((W - im.width) // 2, 10))
    return caption(img, note, sub)
def read(p): return open(p).read().splitlines()
scan = []
for l in read("scan.txt"):
    if "; PAPER" in l:
        a, b = l.split("; PAPER", 1); scan += [a, " " * 14 + "PAPER" + b]
    else: scan.append(l)
_unused = None; bt = read("bt_full.txt")
def section(start, stop):
    i = next(k for k, l in enumerate(bt) if l.startswith(start)); j = next((k for k, l in enumerate(bt) if k > i and l.startswith(stop)), len(bt))
    return [l for l in bt[i:j]]
scenes = []   # (image, seconds)
def add(img, sec): scenes.append((img, sec))
add(card("EdgeLens", ["A read-only prediction-market terminal for Solana traders.",
    "The same 15-minute crypto question trades on Kalshi, on Polymarket through Jupiter Predict (Solana), and on Solana-native Jupiter Forecast markets.",
    "Which price should you trust? Which 'free money' is fake?"], PUR, 72), 11)
add(card("What it does", ["Pulls live public data from Kalshi, Jupiter Predict, the Polymarket order book, Jupiter Forecast and Jupiter Perps.",
    "Adds a fair-value model, then backtests every signal against official results before showing it.",
    "No wallet, no signing, no orders. Every call is a public HTTP GET, and a unit test enforces that."]), 12)
add(shot("ui_full.png", (0, 105, 1280, 510), "Live view: Kalshi, Jupiter Predict, the Polymarket book and our model, side by side. The gap column is the cross-venue disagreement. Signals are paper only.", "web terminal, python3 -m edgelens serve"), 16)
for k in (0.4, 0.75, 1.0):
    add(term("python3 -m edgelens scan", scan, "The same scan from the command line. Here it flagged XRP: Kalshi looks cheap vs Polymarket/Jupiter. A paper signal, never a trade.", k, ["PAPER", "apparent_lock"]), 3.7 if k < 1 else 5)
bt_arb = section("## 1.", "Expected calibration") + [""] + section("## 3.", "## 4.")
bt_arb = [l.replace("**", "").replace("*", "") for l in bt_arb]
bt_arb = [l for l in sum(([x] if len(x) <= 120 else textwrap.wrap(x, 120) for x in bt_arb), []) if l.strip() != ""]
for k in (0.5, 1.0):
    add(term("python3 -m edgelens backtest   # calibration + cross-venue locks", bt_arb, "1,614 apparent cross-venue locks looked like +2.9 cents. Re-priced 3-6 seconds later, a real fill: only 17% survive and the average is -2.5 cents. The arb is mostly a mirage.", k, ["17%", "-2.51c", "mirage"]), 7.5)
add(shot("ui_full.png", (0, 105, 635, 255), "Also: 19 of 1,228 'identical' windows (1.55%) settled differently on Kalshi (CF BRTI) and Polymarket (Chainlink). Arbs carry basis risk too.", "all flat windows: a move of at most 1.1 bps"), 10)
add(shot("ui_full.png", (0, 535, 1280, 1125), "Calibration: Polymarket (the book Jupiter Predict routes to) is sharper 10 to 2 minutes out; Kalshi is sharper in the last minute. Our own model is worse than both.", "Brier score on the same 1,228 windows; lower is better"), 17)
add(shot("ui_full.png", (0, 1130, 1280, 1600), "Signals tuned on Nov 20-28, tested on Dec 2-4, fees in, filled 3-6s later. Only one is consistent: Polymarket leads Kalshi, +12.4% train, +12.8% test.", "pm_leads_kalshi, 180-600s before close, gap > 2 cents"), 17)
add(card("Honest caveats", ["The +12.8% is a hypothesis to paper-test, not a proven edge: t is about 2.1, many strategies and thresholds were tried, and the edge sits in the smallest gaps.",
    "Top-of-book only, about 5s snapshots, 15 days of data. Jupiter Predict fees are not modeled.",
    "Recordings and the fair-value formula come from the author's earlier paper bot (disclosed in the README)."], AMB, 56), 14)
add(card("Open source, MIT", ["Standard-library Python. One command to run: python3 -m edgelens serve",
    "Next: read Jupiter Forecast's on-chain AMM prices into the gap math, and add alerts for Solana traders.",
    "Thanks for watching."], GRN, 56), 10)
# render frames + concat
for i, (img, sec) in enumerate(scenes): img.save(f"scene_{i:02d}.png")
with open("concat.txt", "w") as f:
    for i, (_, sec) in enumerate(scenes): f.write(f"file 'scene_{i:02d}.png'\nduration {sec}\n")
    f.write(f"file 'scene_{len(scenes)-1:02d}.png'\n")
out = os.path.join(ROOT, "media", "demo.mp4")
subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-vf", "fps=15,format=yuv420p,fade=t=in:st=0:d=0.5",
    "-t", str(sum(s for _, s in scenes)), "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-movflags", "+faststart", out])
print("total seconds", sum(s for _, s in scenes), "->", out)
