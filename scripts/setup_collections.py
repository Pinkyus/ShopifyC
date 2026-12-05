"""Paso 2: colecciones automáticas y menú principal. Idempotente por handle."""

import json
import sys

from shopify_client import ShopifyClient, ShopifyError, require_first

COLLECTIONS = [
    ("Despensa", "despensa", "TYPE", "despensa",
     "Café, té y básicos para la despensa de todos los días."),
    ("Menaje", "menaje", "TYPE", "menaje",
     "Tazas, prensas y molinillos para preparar y disfrutar el café en casa."),
    ("Dulces", "dulces", "TYPE", "dulces",
     "Chocolates y dulces para acompañar la once."),
    ("Navidad", "navidad", "TAG", "navidad",
     "Selección de productos para regalar y compartir en Navidad."),
]


def main():
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    base = c.graphql("""{ publications(first: 10) { nodes { id name } }
      pages(first: 20) { nodes { id handle } }
      menus(first: 10) { nodes { id title handle } } }""")
    online = require_first((p["id"] for p in base["publications"]["nodes"] if p["name"] == "Online Store"),
                           "No encontré la publicación 'Online Store'")
    contact = require_first((p["id"] for p in base["pages"]["nodes"] if p["handle"] == "contact"),
                            "No encontré la página con handle 'contact'")
    main_menu = require_first((m for m in base["menus"]["nodes"] if m["handle"] == "main-menu"),
                              "No encontré el menú 'main-menu'")

    ids = {}
    errores = 0
    for title, handle, column, cond, desc in COLLECTIONS:
        found = c.graphql('query($h:String!){ collectionByHandle(handle:$h){ id } }', {"h": handle})["collectionByHandle"]
        if found:
            ids[handle] = found["id"]
            print(f"{title}: ya existe {found['id']}")
        else:
            r = c.graphql("""mutation($c: CollectionCreateInput!){ collectionCreate(collection:$c){
                collection { id title handle } userErrors { field message } } }""", {"c": {
                "title": title, "handle": handle, "descriptionHtml": f"<p>{desc}</p>",
                # API 2026-10: las colecciones automáticas se definen con "sources".
                "sources": [{"source": {
                    "title": f"{column.lower()} = {cond}",
                    "inclusion": {"matchType": "ALL", "conditions": [
                        {"productType": {"relation": "EQUALS", "values": [cond], "matchType": "ANY"}}
                        if column == "TYPE" else
                        {"productTag": {"relation": "TAGGED_WITH", "values": [cond], "matchType": "ANY"}},
                    ]},
                }}],
            }})["collectionCreate"]
            if r["userErrors"]:
                print(f"{title}: ERROR {json.dumps(r['userErrors'], ensure_ascii=False)}")
                errores += 1
                continue
            ids[handle] = r["collection"]["id"]
            print(f"{title}: creada {ids[handle]}")
        pub = c.graphql("""mutation($id:ID!,$p:ID!){ publishablePublish(id:$id, input:[{publicationId:$p}]){
            userErrors { field message } } }""", {"id": ids[handle], "p": online})["publishablePublish"]["userErrors"]
        if pub:
            print(f"  publicar {title}: ERROR {pub}")
            errores += 1

    items = [
        {"title": "Inicio", "type": "FRONTPAGE", "url": "/"},
        {"title": "Catálogo", "type": "CATALOG", "url": "/collections/all"},
        *[{"title": t, "type": "COLLECTION", "resourceId": ids[h]} for t, h, *_ in COLLECTIONS if h in ids],
        {"title": "Contacto", "type": "PAGE", "resourceId": contact},
    ]
    r = c.graphql("""mutation($id:ID!,$t:String!,$h:String!,$items:[MenuItemUpdateInput!]!){
        menuUpdate(id:$id, title:$t, handle:$h, items:$items){ menu { items { title url } } userErrors { field message code } } }""",
        {"id": main_menu["id"], "t": main_menu["title"], "h": main_menu["handle"], "items": items})["menuUpdate"]
    print("Menú:", json.dumps(r, ensure_ascii=False))
    return errores + (1 if r["userErrors"] else 0)


if __name__ == "__main__":
    try:
        sys.exit(1 if main() else 0)  # 1 si hubo userErrors
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
