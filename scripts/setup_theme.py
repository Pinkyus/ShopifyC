"""Paso 4: identidad visual "Almacén Recurrente" sobre una COPIA no publicada de Horizon.

Uso: python setup_theme.py <themeId>
Nunca publica el tema. Modifica: config/settings_data.json (colores y tipografía),
templates/index.json (banner, producto destacado, colecciones, productos destacados)
y sections/footer-group.json (contacto + menú del pie).
"""

import copy
import json
import re
import sys

from shopify_client import ShopifyClient, ShopifyError, require_first

PALETTE = {
    "background": "#F6EFE2",  # crema
    "foreground": "#3B2A20",  # café oscuro
    "color1": "#5E6B4E",      # verde apagado
    "color2": "#D9CBB2",      # beige para bordes
}
COFFEE = "#4A3426"
CREAM = PALETTE["background"]
GREEN = PALETTE["color1"]
FONTS = {"type_body_font": "nunito_sans_n4", "type_subheading_font": "nunito_sans_n6",
         "type_heading_font": "lora_n7", "type_accent_font": "lora_n7"}
FEATURED_HANDLE = "cafe-de-grano-1-kg"
CONTACT = ("<p>hola@almacenrecurrente.example · Lunes a viernes, 9:00 a 18:00 · Santiago, Chile</p>"
           "<p>Proyecto académico: datos ficticios.</p>")


def strip_comment(text):
    return json.loads(re.sub(r"^\s*/\*.*?\*/", "", text, count=1, flags=re.S))


def schema_of(liquid):
    return json.loads(re.search(r"\{% schema %\}(.*?)\{% endschema %\}", liquid, re.S).group(1))


def localize(obj, texts):
    """Reemplaza valores por defecto traducibles ("t:html_defaults…") por texto en español."""
    if isinstance(obj, dict):
        return {k: (texts.get(v, "<p></p>") if isinstance(v, str) and v.startswith(("t:html_defaults", "t:text_defaults"))
                    else localize(v, texts)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [localize(x, texts) for x in obj]
    return obj


def from_preset(section_type, schema, overrides, texts):
    p = copy.deepcopy(schema["presets"][0])
    sec = {"type": section_type, "blocks": p.get("blocks", {}), "settings": {**p.get("settings", {}), **overrides}}
    if "block_order" in p:
        sec["block_order"] = p["block_order"]
    return localize(sec, texts)


def main(theme_id):
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    t = c.graphql('query($id:ID!){ theme(id:$id){ name role } }', {"id": theme_id})["theme"]
    if t["role"] != "UNPUBLISHED":
        raise ShopifyError(f"El tema {t['name']} tiene rol {t['role']}: solo trabajo sobre temas no publicados.")
    names = ["config/settings_data.json", "templates/index.json", "sections/footer-group.json",
             "sections/collection-list.liquid", "sections/featured-product.liquid"]
    files = {n["filename"]: n["body"]["content"] for n in c.graphql(
        'query($id:ID!,$f:[String!]){ theme(id:$id){ files(first:20, filenames:$f){ nodes { filename body { ... on OnlineStoreThemeFileBodyText { content } } } } } }',
        {"id": theme_id, "f": names})["theme"]["files"]["nodes"]}

    # 1) Colores y tipografía
    settings = strip_comment(files["config/settings_data.json"])
    cur = settings["current"]
    cur["color_palette"] = PALETTE
    cur.update(FONTS)
    cur.update({"badge_sold_out_background_color": "#E8DCC6", "type_size_paragraph": "16",
                "palette_primary_button_background": COFFEE, "palette_primary_button_border": COFFEE,
                "palette_primary_button_text": CREAM, "button_border_radius_primary": 8,
                "button_border_radius_secondary": 8})

    # 2) Portada
    index = strip_comment(files["templates/index.json"])
    hero_id = require_first((k for k, v in index["sections"].items() if v["type"] == "hero"),
                            "templates/index.json no tiene una sección 'hero'")
    hero = index["sections"][hero_id]
    hero["settings"].update({"background_color": COFFEE, "toggle_overlay": False, "section_height": "medium",
                             "horizontal_alignment_flex_direction_column": "flex-start"})
    text_id = require_first((k for k, b in hero["blocks"].items() if b["type"] == "text"),
                            "La sección hero no tiene un bloque 'text'")
    btn_id = require_first((k for k, b in hero["blocks"].items() if b["type"] == "button"),
                           "La sección hero no tiene un bloque 'button'")
    hero["blocks"][text_id]["settings"].update({"text": "<h1>Almacén Recurrente</h1>", "type_preset": "h1",
                                                 "text_color": CREAM})
    sub = copy.deepcopy(hero["blocks"][text_id])
    sub["settings"].update({"text": "<p>Tu café, tu despensa y tus regalos de Navidad, siempre a tiempo. "
                                    "<strong>Destacado: Café de grano 1 kg, $12.990.</strong></p>",
                            "type_preset": "rte", "max_width": "narrow"})
    hero["blocks"]["text_subtitulo"] = sub
    hero["blocks"][btn_id]["settings"].update({"label": "Ver el café destacado",
                                                "link": f"shopify://products/{FEATURED_HANDLE}",
                                                "style_class": "button-custom", "custom_button_background": GREEN,
                                                "custom_button_text": CREAM, "custom_button_border": GREEN})
    btn2 = copy.deepcopy(hero["blocks"][btn_id])
    btn2["settings"].update({"label": "Ver catálogo", "link": "shopify://collections/all",
                             "custom_button_background": "rgba(0,0,0,0)", "custom_button_border": CREAM})
    hero["blocks"]["button_catalogo"] = btn2
    hero["block_order"] = [text_id, "text_subtitulo", btn_id, "button_catalogo"]

    featured = from_preset("featured-product", schema_of(files["sections/featured-product.liquid"]),
                           {"product": FEATURED_HANDLE, "background_color": CREAM}, {})
    collections = from_preset("collection-list", schema_of(files["sections/collection-list.liquid"]),
                              {"collection_list": ["despensa", "menaje", "dulces", "navidad"],
                               "layout_type": "grid", "columns": 4, "max_collections": 4},
                              {"t:html_defaults.shop_by_collection": "<h3>Compra por categoría</h3>"})

    plist_id = require_first((k for k, v in index["sections"].items() if v["type"] == "product-list"),
                             "templates/index.json no tiene una sección 'product-list'")
    plist = index["sections"][plist_id]
    plist["settings"].update({"collection": "frontpage" if False else "all", "max_products": 8})
    hdr = plist["blocks"]["static-header"]["blocks"]
    for b in hdr.values():
        if b["type"] == "_product-list-text":
            b["settings"]["text"] = "<h3>Productos destacados</h3>"
        if b["type"] == "_product-list-button":
            b["settings"]["label"] = "Ver todo"

    index["sections"]["destacado_cafe"] = featured
    index["sections"]["colecciones"] = collections
    index["order"] = [hero_id, "destacado_cafe", "colecciones", plist_id]

    # 3) Pie de página
    footer_group = strip_comment(files["sections/footer-group.json"])
    footer_id = require_first((k for k, v in footer_group["sections"].items() if v["type"] == "footer"),
                              "sections/footer-group.json no tiene una sección 'footer'")
    footer = footer_group["sections"][footer_id]
    footer["settings"]["background_color"] = COFFEE

    def walk(blocks):
        for b in blocks.values():
            s = b.get("settings", {})
            if b["type"] == "text" and "Join our email list" in s.get("text", ""):
                s["text"] = "<h2>Almacén Recurrente</h2>"
            elif b["type"] == "text" and "exclusive deals" in s.get("text", ""):
                s["text"] = CONTACT
            if b["type"] == "text":
                s["text_color"] = CREAM
            walk(b.get("blocks", {}))
    walk(footer["blocks"])
    footer["blocks"]["menu_info"] = {"type": "menu", "settings": {"menu": "footer", "heading": "Información",
                                                                   "text_color": CREAM}}
    footer.setdefault("block_order", [])
    if "menu_info" not in footer["block_order"]:  # idempotente: no duplicar al volver a correr
        footer["block_order"].append("menu_info")

    upload = [
        {"filename": "config/settings_data.json", "body": {"type": "TEXT", "value": json.dumps(settings, ensure_ascii=False, indent=2)}},
        {"filename": "templates/index.json", "body": {"type": "TEXT", "value": json.dumps(index, ensure_ascii=False, indent=2)}},
        {"filename": "sections/footer-group.json", "body": {"type": "TEXT", "value": json.dumps(footer_group, ensure_ascii=False, indent=2)}},
    ]
    r = c.graphql("""mutation($id:ID!,$files:[OnlineStoreThemeFilesUpsertFileInput!]!){
        themeFilesUpsert(themeId:$id, files:$files){ upsertedThemeFiles { filename } userErrors { filename field message code } } }""",
                  {"id": theme_id, "files": upload})["themeFilesUpsert"]
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if r["userErrors"]:
        raise ShopifyError("themeFilesUpsert devolvió userErrors (ver arriba)")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
