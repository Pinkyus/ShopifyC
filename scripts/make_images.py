"""Genera imágenes ilustrativas sencillas (tarjeta de color con el nombre del producto).

Uso: python make_images.py [SKU ...]   (sin argumentos: las 12)
Salida: imagenes/<SKU>.png (1200x1200). No sube nada a la tienda.
"""

import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "imagenes"
FONT_DIR = Path("C:/Windows/Fonts")
TITLE_FONT = FONT_DIR / "georgiab.ttf"
TEXT_FONT = FONT_DIR / "segoeui.ttf" if (FONT_DIR / "segoeui.ttf").exists() else FONT_DIR / "arial.ttf"

CREAM, COFFEE, GREEN, BEIGE = "#F6EFE2", "#3B2A20", "#5E6B4E", "#D9CBB2"
# Color de fondo según el tipo de producto.
BG = {"despensa": "#8A5A3C", "menaje": GREEN, "dulces": "#7A3B2E"}

PRODUCTS = {
    "CAF-001": ("Café de grano 1 kg", "despensa"),
    "CAF-002": ("Café molido 250 g", "despensa"),
    "TE-001": ("Té negro 100 bolsas", "despensa"),
    "AZU-001": ("Azúcar rubia 1 kg", "despensa"),
    "TAZ-001": ("Taza cerámica artesanal", "menaje"),
    "TAZ-002": ("Set 2 tazas vidrio", "menaje"),
    "PRE-001": ("Prensa francesa 600 ml", "menaje"),
    "CHO-001": ("Chocolate 70% 100 g", "dulces"),
    "PAN-001": ("Pan de pascua 500 g", "dulces"),
    "MER-001": ("Mermelada frambuesa 250 g", "despensa"),
    "MOL-001": ("Molinillo manual", "menaje"),
    "FIL-001": ("Filtros de papel x100", "despensa"),
}


def wrap(draw, text, font, width):
    # Mantiene juntos número y unidad ("1 kg", "600 ml", "x100").
    text = re.sub(r"(\d+%?) (kg|g|ml|bolsas)\b", "\\1\u00a0\\2", text)
    lines, line = [], ""
    for word in text.split(" "):
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) <= width:
            line = test
        else:
            lines.append(line)
            line = word
    return lines + [line]


def make(sku):
    title, ptype = PRODUCTS[sku]
    size = 1200
    img = Image.new("RGB", (size, size), BG[ptype])
    d = ImageDraw.Draw(img)
    # Tarjeta crema centrada
    m = 110
    d.rounded_rectangle([m, m, size - m, size - m], radius=48, fill=CREAM)
    d.rounded_rectangle([m + 28, m + 28, size - m - 28, size - m - 28], radius=36, outline=BEIGE, width=4)

    small = ImageFont.truetype(str(TEXT_FONT), 40)
    big = ImageFont.truetype(str(TITLE_FONT), 96)
    label = ImageFont.truetype(str(TEXT_FONT), 34)

    d.text((size / 2, 260), "ALMACÉN RECURRENTE", font=small, fill=GREEN, anchor="mm")
    d.line([(size / 2 - 120, 310), (size / 2 + 120, 310)], fill=BEIGE, width=4)

    lines = wrap(d, title, big, size - 2 * m - 140)
    y = size / 2 - (len(lines) - 1) * 60
    for ln in lines:
        d.text((size / 2, y), ln, font=big, fill=COFFEE, anchor="mm")
        y += 120

    d.text((size / 2, size - 300), ptype.capitalize() + "  ·  " + sku, font=small, fill=GREEN, anchor="mm")
    d.text((size / 2, size - 210), "Imagen ilustrativa", font=label, fill="#8C7B66", anchor="mm")

    OUT.mkdir(exist_ok=True)
    path = OUT / f"{sku}.png"
    img.save(path, optimize=True)
    return path


if __name__ == "__main__":
    for s in (sys.argv[1:] or PRODUCTS):
        print(make(s))
