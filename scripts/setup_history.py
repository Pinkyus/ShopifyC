"""Paso 3: cliente demo y pedidos históricos.

Uso:  python setup_history.py A        -> crea solo el pedido A
      python setup_history.py B C      -> crea los pedidos B y C
Cada pedido se crea pagado, con processedAt fijado, sin descontar inventario
(inventoryBehaviour BYPASS) y sin enviar correos. Idempotente por etiqueta.
"""

import json
import sys

from shopify_client import ShopifyClient, ShopifyError, variant_by_sku

EMAIL = "cliente.demo@example.com"
PRICES = {"MER-001": 3490, "CAF-001": 12990, "FIL-001": 2490}
# Mediodía hora de Santiago (invierno: UTC-4) para que la fecha no cambie por zona horaria.
ORDERS = {
    "A": ("2026-06-03T12:00:00-04:00", [("MER-001", 1)]),
    "B": ("2026-07-12T12:00:00-04:00", [("CAF-001", 1), ("FIL-001", 2)]),
    "C": ("2026-08-20T12:00:00-04:00", [("CAF-001", 1)]),
}


def get_customer(c):
    found = c.graphql('query($q:String!){ customers(first:1, query:$q){ nodes { id } } }',
                      {"q": f"email:{EMAIL}"})["customers"]["nodes"]
    if found:
        return found[0]["id"], False
    r = c.graphql("""mutation($i: CustomerInput!){ customerCreate(input:$i){
        customer { id } userErrors { field message } } }""",
                  {"i": {"firstName": "Cliente", "lastName": "Demo", "email": EMAIL,
                         "tags": ["demo"], "note": "Cliente ficticio para el Taller 1 (UTEM)."}})["customerCreate"]
    if r["userErrors"]:
        raise ShopifyError("customerCreate: " + json.dumps(r["userErrors"], ensure_ascii=False))
    return r["customer"]["id"], True


def variant_ids(c, skus):
    out = {}
    for sku in skus:
        v = variant_by_sku(c, sku)
        if not v:
            raise ShopifyError(f"No encontré la variante {sku}")
        out[sku] = v["id"]
    return out


def main(letters):
    c = ShopifyClient().authenticate()
    c.use_latest_version()
    cust, created = get_customer(c)
    print(f"Cliente Demo: {cust} ({'creado' if created else 'ya existía'})")
    vids = variant_ids(c, PRICES)
    errores = 0
    for letter in letters:
        tag = f"historial-{letter}"
        dup = c.graphql('query($q:String!){ orders(first:1, query:$q){ nodes { name } } }',
                        {"q": f"tag:{tag}"})["orders"]["nodes"]
        if dup:
            print(f"Pedido {letter}: ya existe ({dup[0]['name']}), no se crea")
            continue
        processed, lines = ORDERS[letter]
        total = sum(PRICES[s] * q for s, q in lines)
        money = lambda a: {"shopMoney": {"amount": str(a), "currencyCode": "CLP"}}
        r = c.graphql("""mutation($o: OrderCreateOrderInput!, $opt: OrderCreateOptionsInput){
            orderCreate(order:$o, options:$opt){
              order { id name createdAt processedAt displayFinancialStatus
                      totalPriceSet { shopMoney { amount currencyCode } } }
              userErrors { field message code } } }""", {
            "o": {
                "customer": {"toAssociate": {"id": cust}},
                "email": EMAIL,
                "currency": "CLP",
                "processedAt": processed,
                "financialStatus": "PAID",
                "tags": ["historial", tag],
                "note": f"Pedido histórico {letter} (datos ficticios).",
                "lineItems": [{"variantId": vids[s], "quantity": q, "priceSet": money(PRICES[s])} for s, q in lines],
                "transactions": [{"kind": "SALE", "status": "SUCCESS", "gateway": "manual",
                                  "processedAt": processed, "amountSet": money(total)}],
            },
            "opt": {"inventoryBehaviour": "BYPASS", "sendReceipt": False, "sendFulfillmentReceipt": False},
        })["orderCreate"]
        if r["userErrors"]:
            print(f"Pedido {letter}: ERROR {json.dumps(r['userErrors'], ensure_ascii=False)}")
            errores += 1
            continue
        o = r["order"]
        print(f"Pedido {letter}: {o['name']} {o['id']} total={o['totalPriceSet']['shopMoney']} "
              f"estado={o['displayFinancialStatus']} createdAt={o['createdAt']} processedAt={o['processedAt']}")
    return errores


if __name__ == "__main__":
    letters = [x.upper() for x in sys.argv[1:]] or ["A"]
    unknown = [x for x in letters if x not in ORDERS]
    if unknown:  # se valida antes de autenticar
        print(f"Error: pedido desconocido {', '.join(unknown)}; usa {', '.join(ORDERS)}.", file=sys.stderr)
        sys.exit(1)
    try:
        sys.exit(1 if main(letters) else 0)  # 1 si hubo userErrors
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
