#!/usr/bin/env python3
"""Build the double-sided DL flyer (99 x 210 mm) from data/services.json.

Run after any price or gift-offer change:  python3 scripts/build_flyer.py
Writes print/rose-flyer-dl.pdf (trim size, for viewing) and
print/rose-flyer-dl-bleed.pdf (3 mm bleed each side, for the print shop).
Needs Google Chrome (headless) for HTML -> PDF and print/rose-qr.png
and print/rose-qr-instagram.png. Make them with:
  swift print/make_qr.swift https://rose-lash-shop.vercel.app/ print/rose-qr.png rose assets/rose-official-logo.avif
  swift print/make_qr.swift https://www.instagram.com/<handle> print/rose-qr-instagram.png instagram
Gift photos are print/gift-cart.jpg and print/gift-clips.jpg.
"""
import base64
import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out_dir = root / "print"
services = json.loads((root / "data" / "services.json").read_text(encoding="utf-8"))

# ---- Gift offer: edit here, then rebuild. ------------------------------------
GIFT = {
    "eyebrow": "With every appointment",
    "text": "Enjoy complimentary snacks and drinks while you relax, "
            "and pick a hair accessory to take home.",
    "terms": "Gifts are complimentary with your appointment, subject to availability; selection may vary.",
}
# Lash extension sets shown in the Full set / Infill table on the front.
SETS = [
    "Classic Lashes", "Volume Lashes", "Hybrid Lashes", "Wet Look Lashes",
    "Wispy Lashes", "Mega Volume Lashes", "Natural Design Lashes", "Luxury Design Lashes",
]
SITE = "rose-lash-shop.vercel.app"
PHONE = "0426 036 426"
INSTAGRAM = "lashbyrose_sydney"  # QR: swift print/make_qr.swift https://www.instagram.com/<handle> print/rose-qr-instagram.png instagram
# ------------------------------------------------------------------------------

CHROME = next(
    (p for p in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
    ) if p and Path(p).exists()),
    None,
)
if not CHROME:
    sys.exit("Google Chrome or Chromium is required to render the PDF.")

qr_path = out_dir / "rose-qr.png"
if not qr_path.exists():
    sys.exit("Missing print/rose-qr.png — run: swift print/make_qr.swift https://%s/ print/rose-qr.png" % SITE)


def data_uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


LOGO = data_uri(root / "assets" / "rose-official-logo.avif", "image/avif")
PHOTO = data_uri(root / "assets" / "rose-before-after.webp", "image/webp")
QR = data_uri(qr_path, "image/png")
QR_IG = data_uri(out_dir / "rose-qr-instagram.png", "image/png")
GIFT_PHOTOS = [data_uri(out_dir / f"gift-{n}.jpg", "image/jpeg") for n in ("cart", "clips")]

esc = html.escape
by_name = {s["name"]: s for s in services}
missing = [n for n in SETS if n not in by_name]
if missing:
    sys.exit(f"SETS names not in services.json: {missing}")


def set_rows():
    rows = []
    for name in SETS:
        s = by_name[name]
        infill = f'${s["infill"]}' if s["infill"] is not None else '<i>New set only</i>'
        rows.append(
            f'<tr><td class="name"><strong>{esc(name.removesuffix(" Lashes"))}</strong>'
            f'<small>{esc(s["duration"])}</small></td>'
            f'<td class="price">${s["price"]}</td><td class="infill">{infill}</td></tr>'
        )
    return "".join(rows)


def plain_rows(category, skip=()):
    return "".join(
        f'<tr><td class="name"><strong>{esc(s["name"])}</strong><small>{esc(s["note"])}</small></td>'
        f'<td class="time">{esc(s["duration"])}</td><td class="price">${s["price"]}</td></tr>'
        for s in services if s["category"] == category and s["name"] not in skip
    )


def build(bleed):
    return f"""<!doctype html><html lang="en-AU"><head><meta charset="utf-8"><title>Rose Lash · Brow · Wax — flyer</title>
<style>
@page {{ size: {99 + 2 * bleed}mm {210 + 2 * bleed}mm; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; }}
body {{ color: #4d3438; font: 7.6pt/1.3 Arial, Helvetica, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: {99 + 2 * bleed}mm; height: {210 + 2 * bleed}mm; padding: {bleed}mm; overflow: hidden; break-after: page;
  position: relative; background: linear-gradient(180deg, #fff 0%, #fff8f4 55%, #f6dcd7 100%); }}
.page:last-child {{ break-after: auto; }}
.sheet {{ height: 210mm; padding: 6mm 7mm 0; display: flex; flex-direction: column; position: relative; }}

/* gift header */
.gift {{ text-align: center; }}
.gift > img {{ height: 13mm; display: block; margin: 0 auto 2mm; }}
.gift .eyebrow {{ margin: 0; font: 900 6.6pt/1 Arial, sans-serif; letter-spacing: .22em; text-transform: uppercase; color: #a5737a; }}
.gift h1 {{ margin: 1mm 0 1.4mm; font: italic 25pt/1 Georgia, 'Times New Roman', serif; letter-spacing: -.01em; color: #b36f78; }}
.gift h1 span {{ font-style: normal; color: #4b2c34; }}
.gift p.text {{ margin: 0 auto 2.6mm; max-width: 74mm; font-size: 7.8pt; line-height: 1.35; color: #5f474c; }}
.tiles {{ display: flex; gap: 1.8mm; height: 30mm; }}
.tiles div {{ border-radius: 2mm; background: #f6dcd7 no-repeat 50% 50% / cover; box-shadow: 0 0 0 0.25mm #efd0cb; }}

/* sections */
th {{ font: 900 6.4pt/1 Arial, sans-serif; letter-spacing: .1em; text-transform: uppercase; color: #a5737a;
  text-align: right; padding: 0 0 1mm; vertical-align: bottom; }}
th.h2 {{ text-align: left; font-size: 8.6pt; letter-spacing: .14em; color: #b36f78; }}
table {{ width: 100%; border-collapse: collapse; }}
td {{ padding: 0; vertical-align: baseline; }}
td.name strong {{ font-weight: 400; font-size: 8.6pt; color: #4b2c34; }}
td.name small {{ color: #8d767a; font-size: 6.6pt; }}
td.time {{ width: 19mm; text-align: right; color: #765f64; white-space: nowrap; }}
td.price {{ width: 12mm; text-align: right; font-size: 8.8pt; color: #4b2c34; white-space: nowrap; }}

/* full set / infill table */
.sets {{ margin-top: 3.6mm; }}
.sets td {{ padding: 0.8mm 0; border-bottom: 0.2mm dotted #dcb9b4; }}
.sets td.name small {{ margin-left: 1.8mm; }}
.sets td.price {{ width: 15mm; }}
.sets td.infill {{ width: 26mm; text-align: right; font-size: 8.8pt; color: #4b2c34; white-space: nowrap; }}
.sets td.infill i {{ font-style: normal; font-size: 6.6pt; color: #8d767a; }}
.fine {{ margin: 1.6mm 0 0; font-size: 6.3pt; line-height: 1.3; color: #765f64; }}

.list td {{ padding: 0.75mm 0; border-bottom: 0.2mm dotted #dcb9b4; }}
.list {{ margin-top: 3.4mm; }}
.list td.name small {{ display: block; margin-top: 0.1mm; }}
.list.compact td {{ padding: 0.55mm 0; }}
.list.compact td.name small {{ display: inline; margin-left: 1.5mm; }}

/* photo strip */
.strip {{ margin: auto -{7 + bleed}mm -{bleed}mm; flex: 1 1 0; min-height: 22mm; max-height: 38mm; position: relative; overflow: hidden; }}
.strip::before {{ content: ''; position: absolute; inset: 0; background: url({PHOTO}) no-repeat 100% 94.5% / 150% auto; }}
.strip::after {{ content: ''; position: absolute; inset: 0; background: linear-gradient(180deg, #fff8f4 0%, rgba(255,248,244,0) 24%); }}
.strip span {{ position: absolute; left: {7 + bleed}mm; bottom: {4 + bleed}mm; z-index: 1; padding: 1mm 2.6mm; border-radius: 99mm;
  background: rgba(75,44,52,.86); color: #fff8f4; font-size: 6.2pt; letter-spacing: .08em; text-transform: uppercase; font-weight: 700; }}
.gap {{ height: 2.5mm; flex: none; }}

/* back */
.back .list:first-child {{ margin-top: 1mm; }}
.know {{ margin: 3.2mm 0 0; padding: 2.4mm 3mm; border-radius: 2mm; background: #fff; border: 0.2mm solid #efd0cb; }}
.know h3 {{ margin: 0 0 1mm; font: 900 7pt/1 Arial, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #b36f78; }}
.know ul {{ margin: 0; padding-left: 3.2mm; font-size: 6.5pt; line-height: 1.32; color: #5f474c; }}
.book {{ display: flex; gap: 3.4mm; align-items: center; margin-top: 3.6mm; }}
.code {{ flex: none; width: 24.5mm; text-align: center; }}
.code img {{ width: 100%; height: 24.5mm; display: block; padding: 1.3mm; background: #fff; border: 0.35mm solid #b36f78;
  border-radius: 1.6mm; }}
.code b {{ display: block; margin-top: 1.1mm; font: 900 5.8pt/1 Arial, sans-serif; letter-spacing: .12em; text-transform: uppercase; color: #b36f78; }}
.code + .code {{ margin-left: -1.2mm; }}
.code.ig img {{ border-color: #e4573f; }}
.code.ig b {{ color: #d62976; letter-spacing: 0; text-transform: none; font-size: 5.7pt; }}
.book .info {{ flex: 1; min-width: 0; }}
.book h3 {{ margin: 0 0 1.6mm; font: normal 12pt/1.05 Georgia, 'Times New Roman', serif; color: #4b2c34; }}
.book h3 em {{ color: #ae7079; }}
.book p {{ margin: 0; font-size: 6.2pt; line-height: 1.45; color: #5f474c; white-space: nowrap; }}
.book p.phone {{ margin-bottom: 1.2mm; font-weight: 800; font-size: 10.5pt; line-height: 1.1; color: #74404a; }}
.book p.phone small {{ display: block; font: 900 5.6pt/1.5 Arial, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #a5737a; }}
.terms {{ margin: 3mm 0 0; font-size: 5.9pt; line-height: 1.3; color: #765f64; }}
.band {{ margin: auto -{7 + bleed}mm -{bleed}mm; padding: 3mm {7 + bleed}mm {3 + bleed}mm; background: #4b2c34; color: #f6dcd7;
  display: flex; align-items: center; justify-content: space-between; }}
.band .chip {{ background: #fff8f4; border-radius: 1.6mm; padding: 1mm 2.4mm; }}
.band .chip img {{ height: 9.5mm; display: block; }}
.band div.txt {{ text-align: right; font-size: 7pt; line-height: 1.4; }}
.band b {{ display: block; font: normal 11pt/1.1 Georgia, serif; color: #fff8f4; }}
</style></head><body>

<div class="page"><div class="sheet front">
  <div class="gift">
    <img alt="Rose Lash Brow Wax" src="{LOGO}">
    <p class="eyebrow">{esc(GIFT["eyebrow"])}</p>
    <h1><span>The</span> gift <span>for you</span></h1>
    <p class="text">{esc(GIFT["text"])}</p>
    <div class="tiles">
      <div style="flex:30;background-image:url({GIFT_PHOTOS[0]});background-position:50% 32%"></div>
      <div style="flex:53;background-image:url({GIFT_PHOTOS[1]});background-position:50% 60%"></div>
    </div>
  </div>

  <table class="sets">
    <thead><tr><th class="h2">Lash extensions</th><th>Full set</th><th>2-week infill†</th></tr></thead>
    <tbody>{set_rows()}</tbody>
  </table>
  <p class="fine">†2-week infills apply to eligible sets. After 3–4 weeks a new full set is needed.
  Complimentary fixes within 3 days if there is an issue with your lashes.</p>

  <table class="list"><thead><tr><th class="h2">Lash lift, tint &amp; extras</th><th>Time</th><th>Price</th></tr></thead><tbody>{plain_rows("Lashes", skip=SETS)}</tbody></table>

  <div class="gap"></div>
  <div class="strip"><span>Real result at Rose</span></div>
</div></div>

<div class="page"><div class="sheet back">
  <table class="list"><thead><tr><th class="h2">Brows</th><th>Time</th><th>Price</th></tr></thead><tbody>{plain_rows("Brows")}</tbody></table>

  <table class="list compact"><thead><tr><th class="h2">Waxing</th><th>Time</th><th>Price</th></tr></thead><tbody>{plain_rows("Waxing")}</tbody></table>

  <div class="know">
    <h3>Good to know</h3>
    <ul>
      <li>Lash Lift + Tint + Keratin lasts around 4–6 weeks; allow at least 3 weeks between treatments.</li>
      <li>Brow Lamination (wax, shape, lamination and tint) lasts around 3–4 weeks.</li>
      <li>Full Body Wax is a package saving $25 — please confirm included areas when you enquire.</li>
    </ul>
  </div>

  <div class="book">
    <div class="code"><img alt="QR code to {SITE}" src="{QR}"><b>Book online</b></div>
    <div class="code ig"><img alt="QR code to Instagram @{INSTAGRAM}" src="{QR_IG}"><b>@{INSTAGRAM}</b></div>
    <div class="info">
      <h3>Scan &amp; book your <em>appointment</em></h3>
      <p class="phone"><small>Phone</small>{PHONE}</p>
      <p>{SITE}</p>
    </div>
  </div>

  <p class="terms">{esc(GIFT["terms"])} Prices in AUD and subject to change.
  Durations are approximate and may vary with individual needs.</p>

  <div class="band">
    <div class="chip"><img alt="Rose Lash Brow Wax" src="{LOGO}"></div>
    <div class="txt"><b>Come in. Glow out.</b>{PHONE} · Sydney, NSW</div>
  </div>
</div></div>
</body></html>"""


def render(bleed, name):
    out = out_dir / name
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "flyer.html"
        src.write_text(build(bleed), encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={out}", src.as_uri()],
            check=True, capture_output=True, timeout=90,
        )
    print(f"Wrote {out.relative_to(root)} ({out.stat().st_size // 1024} KB)")


out_dir.mkdir(exist_ok=True)
(out_dir / "rose-flyer-dl.html").write_text(build(0), encoding="utf-8")
render(0, "rose-flyer-dl.pdf")
render(3, "rose-flyer-dl-bleed.pdf")
