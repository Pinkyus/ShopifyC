"""Paso 7: un borrador de pedido de prueba para el Cliente Demo (no se completa ni se envía).

Idempotente: si ya existe un borrador con la etiqueta "prueba-paso-7", lo muestra y no crea otro.
"""

import json
import sys

from shopify_client import ShopifyClient, ShopifyError, require_first

EMAIL = "cliente.demo@example.com"
LINES = [("FIL-001", 2), ("CAF-001", 1), ("CHO-001", 1), ("PAN-001", 1)]
DISCOUNT = {"title": "pack-reposicion, descuento-evento, envio-gratis", "value": 5966.0, "valueType": "FIXED_AMOUNT"}
TAG = "prueba-paso-7"

FIELDS = """id name status invoiceUrl createdAt
  subtotalPriceSet { shopMoney { amount currencyCode } }
  totalDiscountsSet { shopMoney { amount } }
  totalPriceSet { shopMoney { amount currencyCode } }
  totalTaxSet { shopMoney { amount } }
  appliedDiscount { title value valueType amountSet { shopMoney { amount } } }
  customer { id displayName }
  lineItems(first: 10) { nodes { sku quantity originalUnitPriceSet { shopMoney { amount } } } }"""


def main():
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    existing = c.graphql(f'query($q:String!){{ draftOrders(first:1, query:$q){{ nodes {{ {FIELDS} }} }} }}',
                         {"q": f"tag:{TAG}"})["draftOrders"]["nodes"]
    if existing:
        print("Ya existe; no se crea otro.")
        print(json.dumps(existing[0], ensure_ascii=False, indent=1))
        return
    cust = require_first(c.graphql('query($q:String!){ customers(first:1, query:$q){ nodes { id } } }',
                                   {"q": f"email:{EMAIL}"})["customers"]["nodes"],
                         f"No existe el cliente {EMAIL}: corre setup_history.py primero")["id"]
    vids = {}
    for sku, _ in LINES:
        n = c.graphql('query($q:String!){ productVariants(first:1, query:$q){ nodes { id sku } } }',
                      {"q": f"sku:{sku}"})["productVariants"]["nodes"]
        if not n or n[0]["sku"] != sku:
            raise ShopifyError(f"No encontré la variante {sku}: corre setup_catalog.py primero")
        vids[sku] = n[0]["id"]
    r = c.graphql(f"""mutation($i: DraftOrderInput!){{ draftOrderCreate(input:$i){{
        draftOrder {{ {FIELDS} }} userErrors {{ field message }} }} }}""", {"i": {
        "purchasingEntity": {"customerId": cust},
        "email": EMAIL,
        "lineItems": [{"variantId": vids[s], "quantity": q} for s, q in LINES],
        "appliedDiscount": DISCOUNT,
        "tags": [TAG],
        "note": "Borrador de prueba del paso 7 (carrito sugerido). No completar ni enviar.",
    }})["draftOrderCreate"]
    if r["userErrors"]:
        raise ShopifyError("draftOrderCreate: " + json.dumps(r["userErrors"], ensure_ascii=False))
    print(json.dumps(r["draftOrder"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    try:
        main()
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
