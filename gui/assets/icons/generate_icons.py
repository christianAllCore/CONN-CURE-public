"""Genera iconos PNG estilo Material (tile redondeado + glifo blanco) con
supersampling 4x + LANCZOS para bordes suaves. Re-ejecutable:
    python gui/assets/icons/generate_icons.py
Salida: 28x28 RGBA en esta carpeta. Reemplazables manteniendo los nombres.
"""
from __future__ import annotations
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont  # type: ignore

HERE = Path(__file__).resolve().parent
SIZE = 28
SS = 4
B = SIZE * SS
W = (255, 255, 255, 255)

COLORS = {
    "map": (20, 184, 166), "discovery": (34, 197, 94), "analysis": (59, 130, 246),
    "outreach": (245, 158, 11), "ip": (139, 92, 246), "help": (71, 85, 105),
    "run": (34, 197, 94), "download": (59, 130, 246), "lab": (13, 148, 136),
    "report": (217, 119, 6), "refresh": (14, 165, 233),
}


def _tile(color):
    img = Image.new("RGBA", (B, B), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([1, 1, B - 2, B - 2], radius=int(B * 0.26),
                        fill=(*color, 255))
    return img, d


def _font(frac=0.6):
    sz = int(B * frac)
    for name in ("arialbd.ttf", "seguisb.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, sz)
        except Exception:
            continue
    return ImageFont.load_default()


def _center_text(d, txt, frac=0.6, dy=0.0):
    font = _font(frac)
    try:
        l, t, r, b = d.textbbox((0, 0), txt, font=font)
        w, h = r - l, b - t
        d.text(((B - w) / 2 - l, (B - h) / 2 - t + B * dy), txt, font=font, fill=W)
    except Exception:
        d.text((B * 0.3, B * 0.2), txt, fill=W)


def P(*pts):
    return [(x * B, y * B) for x, y in pts]


def save(img, name):
    img.resize((SIZE, SIZE), Image.LANCZOS).save(HERE / f"{name}.png")


def build():
    # mapa: pin
    img, d = _tile(COLORS["map"])
    d.ellipse(P((.3, .17), (.7, .57)), fill=W)
    d.polygon(P((.34, .47), (.66, .47), (.5, .82)), fill=W)
    d.ellipse(P((.42, .26), (.58, .42)), fill=(*COLORS["map"], 255))
    save(img, "map")

    # descubrimiento: lupa
    img, d = _tile(COLORS["discovery"])
    d.ellipse(P((.22, .2), (.58, .56)), outline=W, width=int(B * .07))
    d.line(P((.54, .52), (.8, .78)), fill=W, width=int(B * .09))
    save(img, "discovery")

    # analisis: barras
    img, d = _tile(COLORS["analysis"])
    for x, top in ((.24, .58), (.43, .4), (.62, .26)):
        d.rounded_rectangle(P((x, top), (x + .13, .78)), radius=int(B * .02), fill=W)
    save(img, "analysis")

    # outreach: sobre
    img, d = _tile(COLORS["outreach"])
    d.rounded_rectangle(P((.2, .3), (.8, .7)), radius=int(B * .04), fill=W)
    d.line(P((.2, .33), (.5, .54)), fill=(*COLORS["outreach"], 255), width=int(B * .06))
    d.line(P((.8, .33), (.5, .54)), fill=(*COLORS["outreach"], 255), width=int(B * .06))
    save(img, "outreach")

    # ip: candado
    img, d = _tile(COLORS["ip"])
    d.arc(P((.32, .2), (.68, .56)), start=180, end=360, fill=W, width=int(B * .07))
    d.rounded_rectangle(P((.28, .45), (.72, .8)), radius=int(B * .06), fill=W)
    d.ellipse(P((.46, .56), (.54, .64)), fill=(*COLORS["ip"], 255))
    save(img, "ip")

    # help: ?
    img, d = _tile(COLORS["help"])
    _center_text(d, "?", frac=0.62)
    save(img, "help")

    # run: play
    img, d = _tile(COLORS["run"])
    d.polygon(P((.36, .26), (.36, .74), (.76, .5)), fill=W)
    save(img, "run")

    # download: flecha abajo + base
    img, d = _tile(COLORS["download"])
    d.line(P((.5, .22), (.5, .58)), fill=W, width=int(B * .09))
    d.polygon(P((.34, .5), (.66, .5), (.5, .72)), fill=W)
    d.rounded_rectangle(P((.28, .76), (.72, .82)), radius=int(B * .02), fill=W)
    save(img, "download")

    # lab: matraz
    img, d = _tile(COLORS["lab"])
    d.line(P((.42, .2), (.42, .42)), fill=W, width=int(B * .05))
    d.line(P((.58, .2), (.58, .42)), fill=W, width=int(B * .05))
    d.line(P((.36, .2), (.64, .2)), fill=W, width=int(B * .055))
    d.polygon(P((.42, .42), (.58, .42), (.74, .78), (.26, .78)), fill=W)
    save(img, "lab")

    # report: documento
    img, d = _tile(COLORS["report"])
    d.rounded_rectangle(P((.28, .18), (.72, .82)), radius=int(B * .04), fill=W)
    for y in (.32, .44, .56, .68):
        d.line(P((.36, y), (.64, y)), fill=(*COLORS["report"], 255), width=int(B * .035))
    save(img, "report")

    # refresh: flecha circular
    img, d = _tile(COLORS["refresh"])
    d.arc(P((.24, .24), (.76, .76)), start=70, end=350, fill=W, width=int(B * .08))
    d.polygon(P((.7, .12), (.9, .32), (.62, .36)), fill=W)
    save(img, "refresh")

    print("[icons] generados (Material/supersampled) en", HERE)


if __name__ == "__main__":
    build()
