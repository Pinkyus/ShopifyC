"""Paso 5: páginas básicas y enlaces en el pie de página. Idempotente por handle."""

import json
import sys

from shopify_client import ShopifyClient, ShopifyError

CONTACT_EMAIL = "hola@almacenrecurrente.example"  # ficticio

PAGES = [
    ("Quiénes somos", "quienes-somos", None, """
<p>Almacén Recurrente nació en Santiago con una idea simple: que nunca te falte lo que usas todos los días.
Seleccionamos café, té y productos de despensa de pequeños productores, junto con menaje pensado para
disfrutarlos en casa.</p>
<p>Trabajamos con compras recurrentes: te recordamos cuándo reponer tus básicos y te sugerimos packs para
fechas especiales como Navidad. Este sitio es un proyecto académico; los datos de la tienda son ficticios.</p>
"""),
    ("Contacto", "contacto", "contact", f"""
<p>¿Tienes dudas sobre un pedido o un producto? Escríbenos y te respondemos en menos de 24 horas hábiles.</p>
<p><strong>Correo:</strong> {CONTACT_EMAIL}<br>
<strong>Horario de atención:</strong> lunes a viernes, de 9:00 a 18:00<br>
<strong>Dirección:</strong> Santiago, Chile (dirección ficticia)</p>
"""),
    ("Envíos y devoluciones", "envios-y-devoluciones", None, """
<h3>Envíos</h3>
<p>Despachamos a todo Chile. En la Región Metropolitana el plazo es de 1 a 3 días hábiles y en regiones de
3 a 7 días hábiles. La tarifa estándar es de $3.990; en algunas promociones el envío es gratis.</p>
<h3>Devoluciones</h3>
<p>Puedes devolver productos sin abrir dentro de 10 días desde la entrega. Los alimentos abiertos no tienen
devolución, salvo defecto de fabricación. Escríbenos a la página de Contacto para coordinar el retiro.</p>
"""),
]


def main():
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    ids = {}
    errores = 0
    for title, handle, suffix, body in PAGES:
        found = c.graphql('query($q:String!){ pages(first:1, query:$q){ nodes { id handle } } }',
                          {"q": f"handle:{handle}"})["pages"]["nodes"]
        found = [p for p in found if p["handle"] == handle]
        if found:
            ids[handle] = found[0]["id"]
            print(f"{title}: ya existe {ids[handle]}")
            continue
        page = {"title": title, "handle": handle, "body": body.strip(), "isPublished": True}
        if suffix:
            page["templateSuffix"] = suffix  # usa la plantilla con formulario de contacto
        r = c.graphql("""mutation($p: PageCreateInput!){ pageCreate(page:$p){
            page { id title handle } userErrors { field message code } } }""", {"p": page})["pageCreate"]
        if r["userErrors"]:
            print(f"{title}: ERROR {json.dumps(r['userErrors'], ensure_ascii=False)}")
            errores += 1
            continue
        ids[handle] = r["page"]["id"]
        print(f"{title}: creada {ids[handle]}")

    menus = c.graphql('{ menus(first:10){ nodes { id title handle items { title type url resourceId } } } }')["menus"]["nodes"]
    by = {m["handle"]: m for m in menus}

    def item(i):
        out = {"title": i["title"], "type": i["type"]}
        if i.get("resourceId"):
            out["resourceId"] = i["resourceId"]
        else:
            out["url"] = i["url"]
        return out

    def update(menu, items):
        r = c.graphql("""mutation($id:ID!,$t:String!,$h:String!,$items:[MenuItemUpdateInput!]!){
            menuUpdate(id:$id, title:$t, handle:$h, items:$items){ menu { handle items { title url } } userErrors { field message code } } }""",
                      {"id": menu["id"], "t": menu["title"], "h": menu["handle"], "items": items})["menuUpdate"]
        print(f"Menú {menu['handle']}:", json.dumps(r, ensure_ascii=False))
        return 1 if r["userErrors"] else 0

    # Menú principal: "Contacto" pasa a la página nueva.
    main_items = [item(i) for i in by["main-menu"]["items"]]
    for i in main_items:
        if i["title"] == "Contacto" and "contacto" in ids:
            i.pop("url", None)
            i["type"], i["resourceId"] = "PAGE", ids["contacto"]
    errores += update(by["main-menu"], main_items)

    # Pie de página: las tres páginas + lo que ya había (Buscar).
    footer = [{"title": t, "type": "PAGE", "resourceId": ids[h]} for t, h, *_ in PAGES if h in ids]
    footer += [item(i) for i in by["footer"]["items"] if i["type"] != "PAGE" or i.get("resourceId") not in ids.values()]
    for i in footer:
        if i["title"] == "Search":
            i["title"] = "Buscar"
    errores += update(by["footer"], footer)
    return errores


if __name__ == "__main__":
    try:
        sys.exit(1 if main() else 0)  # 1 si hubo userErrors
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
