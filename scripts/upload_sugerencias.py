"""Sube el bloque "Te sugerimos" al tema "Almacén Recurrente".

Sube tema/snippets/ar-sugerencias.liquid y tema/assets/ar-sugerencias.js, y en
snippets/cart-drawer.liquid:
  - inserta {% render 'ar-sugerencias' %} entre los productos y el total;
  - carga assets/ar-sugerencias.js junto a cart-drawer.js (siempre, aunque el carrito esté vacío).
Idempotente. Si el tema está publicado, exige el argumento --publicado (confirmación explícita).
"""

import json
import sys
from pathlib import Path

from shopify_client import ShopifyClient, ShopifyError

THEME = "gid://shopify/OnlineStoreTheme/190433656907"
BASE = Path(__file__).resolve().parent.parent / "tema"
ANCLA = """                <div class="cart-drawer__summary">"""
INSERCION = "                {% render 'ar-sugerencias' %}\n\n"
ANCLA_SCRIPT = """    src="{{ 'cart-drawer.js' | asset_url }}"
    fetchpriority="low"
  ></script>
"""
SCRIPT = """  <script
    type="module"
    src="{{ 'ar-sugerencias.js' | asset_url }}"
    fetchpriority="low"
  ></script>
"""


def main(permitir_publicado):
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    t = c.graphql('query($id:ID!){ theme(id:$id){ name role } }', {"id": THEME})["theme"]
    if t["role"] != "UNPUBLISHED" and not permitir_publicado:
        raise ShopifyError(f"El tema {t['name']} tiene rol {t['role']}: usa --publicado para confirmar.")
    drawer = c.graphql('query($id:ID!){ theme(id:$id){ files(first:1, filenames:["snippets/cart-drawer.liquid"]){ nodes { body { ... on OnlineStoreThemeFileBodyText { content } } } } } }',
                       {"id": THEME})["theme"]["files"]["nodes"][0]["body"]["content"]
    if "render 'ar-sugerencias'" not in drawer:
        if drawer.count(ANCLA) != 1:
            raise ShopifyError("No encontré un único punto de inserción en snippets/cart-drawer.liquid")
        drawer = drawer.replace(ANCLA, INSERCION + ANCLA)
    if "'ar-sugerencias.js' | asset_url" not in drawer:
        if drawer.count(ANCLA_SCRIPT) != 1:
            raise ShopifyError("No encontré el <script> de cart-drawer.js en snippets/cart-drawer.liquid")
        drawer = drawer.replace(ANCLA_SCRIPT, ANCLA_SCRIPT + "\n" + SCRIPT)
    files = [
        {"filename": "snippets/ar-sugerencias.liquid", "body": {"type": "TEXT", "value": (BASE / "snippets/ar-sugerencias.liquid").read_text(encoding="utf-8")}},
        {"filename": "assets/ar-sugerencias.js", "body": {"type": "TEXT", "value": (BASE / "assets/ar-sugerencias.js").read_text(encoding="utf-8")}},
        {"filename": "snippets/cart-drawer.liquid", "body": {"type": "TEXT", "value": drawer}},
    ]
    r = c.graphql("""mutation($id:ID!,$files:[OnlineStoreThemeFilesUpsertFileInput!]!){ themeFilesUpsert(themeId:$id, files:$files){
        upsertedThemeFiles { filename } userErrors { filename field message code } } }""", {"id": THEME, "files": files})["themeFilesUpsert"]
    print(json.dumps(r, ensure_ascii=False, indent=1))
    if r["userErrors"]:
        raise ShopifyError("themeFilesUpsert devolvió userErrors (ver arriba)")


if __name__ == "__main__":
    try:
        main("--publicado" in sys.argv[1:])
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
