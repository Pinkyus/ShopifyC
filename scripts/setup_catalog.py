"""Paso 1: crea el catálogo de 12 productos (una variante cada uno).

Idempotente: si un SKU ya existe, no lo vuelve a crear (pero sí lo publica). Activa el seguimiento de
inventario, fija el stock en la ubicación "Shop location" y publica cada producto
en la tienda online. No imprime credenciales.
"""

import json
import sys

from shopify_client import ShopifyClient, ShopifyError, require_first

VENDOR = "Almacén Recurrente"

CATALOG = [
    # sku, título, tipo, precio, stock, etiquetas, descripción
    ("CAF-001", "Café de grano 1 kg", "despensa", 12990, 40, ["recurrente"],
     "Café de grano tostado medio, de origen colombiano, con notas a chocolate y caramelo. "
     "Ideal para moler en casa justo antes de preparar. Bolsa de 1 kg con válvula de frescura."),
    ("CAF-002", "Café molido 250 g", "despensa", 4990, 12, ["recurrente"],
     "Café molido de tueste medio, listo para prensa francesa o cafetera de filtro. "
     "Formato de 250 g, pensado para probar o para el consumo semanal."),
    ("TE-001", "Té negro 100 bolsas", "despensa", 5490, 25, ["recurrente"],
     "Té negro de hoja seleccionada, de sabor intenso y color profundo. "
     "Caja de 100 bolsas individuales, perfecta para la once de todos los días."),
    ("AZU-001", "Azúcar rubia 1 kg", "despensa", 1890, 0, [],
     "Azúcar rubia de caña, de grano fino y sabor suave acaramelado. "
     "Bolsa de 1 kg para endulzar café, té y repostería casera."),
    ("TAZ-001", "Taza cerámica artesanal", "menaje", 8990, 15, ["regalo"],
     "Taza de cerámica esmaltada a mano por artesanos locales, con capacidad de 300 ml. "
     "Cada pieza tiene pequeñas variaciones que la hacen única. Apta para lavavajillas."),
    ("TAZ-002", "Set 2 tazas vidrio", "menaje", 13990, 6, ["regalo"],
     "Set de dos tazas de vidrio borosilicato de doble pared, de 250 ml cada una. "
     "Mantienen la temperatura y no queman las manos. Un regalo elegante para amantes del café."),
    ("PRE-001", "Prensa francesa 600 ml", "menaje", 24990, 4, ["regalo"],
     "Prensa francesa de vidrio resistente al calor con estructura de acero inoxidable. "
     "Capacidad de 600 ml, unas 4 tazas. Filtro de malla fina para un café con cuerpo."),
    ("CHO-001", "Chocolate 70% 100 g", "dulces", 2790, 60, ["navidad", "regalo"],
     "Barra de chocolate amargo 70% cacao, elaborada con cacao de origen único. "
     "Intensa y poco dulce, perfecta para acompañar el café o para regalar en Navidad."),
    ("PAN-001", "Pan de pascua 500 g", "dulces", 7990, 20, ["navidad"],
     "Pan de pascua tradicional chileno con frutas confitadas, nueces y un toque de jengibre. "
     "Horneado en pequeños lotes. Formato de 500 g para compartir en las fiestas."),
    ("MER-001", "Mermelada frambuesa 250 g", "despensa", 3490, 30, [],
     "Mermelada de frambuesa con trozos de fruta, hecha con frambuesas del sur de Chile. "
     "Frasco de vidrio de 250 g, sin colorantes artificiales."),
    ("MOL-001", "Molinillo manual", "menaje", 18990, 2, ["regalo"],
     "Molinillo de café manual con muela cónica de cerámica y molienda regulable. "
     "Compacto y silencioso, ideal para la casa o para llevar de viaje."),
    ("FIL-001", "Filtros de papel x100", "despensa", 2490, 50, ["recurrente"],
     "Filtros de papel para cafetera de goteo, tamaño estándar número 4. "
     "Paquete de 100 unidades, sin blanquear y compostables."),
]

PRODUCT_SET = """
mutation($input: ProductSetInput!) {
  productSet(input: $input, synchronous: true) {
    product { id title status variants(first: 1) { nodes { id sku price inventoryItem { id tracked } inventoryQuantity } } }
    userErrors { field message code }
  }
}
"""

PUBLISH = """
mutation($id: ID!, $pub: ID!) {
  publishablePublish(id: $id, input: [{ publicationId: $pub }]) { userErrors { field message } }
}
"""


def main():
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    info = c.graphql("""{ shop { currencyCode }
      locations(first: 10) { nodes { id name } }
      publications(first: 10) { nodes { id name } } }""")
    if info["shop"]["currencyCode"] != "CLP":
        raise ShopifyError(f"La moneda es {info['shop']['currencyCode']}, no CLP: me detengo.")
    location = require_first((l for l in info["locations"]["nodes"] if l["name"] == "Shop location"),
                             "No encontré la ubicación 'Shop location'")
    online = require_first((p for p in info["publications"]["nodes"] if p["name"] == "Online Store"),
                           "No encontré la publicación 'Online Store'")
    print(f"Ubicación: {location['id']}  Publicación: {online['id']}")

    results = []
    for sku, title, ptype, price, stock, tags, desc in CATALOG:
        existing = c.graphql('query($q:String!){ productVariants(first: 5, query: $q) { nodes { id sku product { id } } } }',
                             {"q": f"sku:{sku}"})["productVariants"]["nodes"]
        existing = [v for v in existing if v["sku"] == sku]
        if existing:
            pid = existing[0]["product"]["id"]
            # Publicar es idempotente: arregla un producto que una corrida interrumpida dejó sin publicar.
            pub = c.graphql(PUBLISH, {"id": pid, "pub": online["id"]})["publishablePublish"]["userErrors"]
            print(f"{sku}: ya existe ({pid}), no se crea de nuevo; publicado={'sí' if not pub else pub}")
            results.append({"sku": sku, "productId": pid, "variantId": existing[0]["id"], "skipped": True,
                            **({"error": pub} if pub else {})})
            continue
        data = c.graphql(PRODUCT_SET, {"input": {
            "title": title,
            "descriptionHtml": f"<p>{desc}</p>",
            "productType": ptype,
            "vendor": VENDOR,
            "tags": tags,
            "status": "ACTIVE",
            "productOptions": [{"name": "Title", "values": [{"name": "Default Title"}]}],
            "variants": [{
                "optionValues": [{"optionName": "Title", "name": "Default Title"}],
                "price": str(price),
                "sku": sku,
                "inventoryPolicy": "DENY",
                "inventoryItem": {"tracked": True, "requiresShipping": True},
                "inventoryQuantities": [{"locationId": location["id"], "name": "available", "quantity": stock}],
            }],
        }})["productSet"]
        if data["userErrors"]:
            print(f"{sku}: ERROR {json.dumps(data['userErrors'], ensure_ascii=False)}")
            results.append({"sku": sku, "error": data["userErrors"]})
            continue
        p = data["product"]
        v = p["variants"]["nodes"][0]
        pub = c.graphql(PUBLISH, {"id": p["id"], "pub": online["id"]})["publishablePublish"]["userErrors"]
        print(f"{sku}: {p['id']} {v['id']} precio={v['price']} stock={v['inventoryQuantity']} "
              f"tracked={v['inventoryItem']['tracked']} publicado={'sí' if not pub else pub}")
        results.append({"sku": sku, "productId": p["id"], "variantId": v["id"], **({"error": pub} if pub else {})})
    return results


if __name__ == "__main__":
    try:
        # Sale con 1 si algún producto tuvo userErrors (al crear o al publicar).
        sys.exit(1 if any("error" in r for r in main()) else 0)
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
