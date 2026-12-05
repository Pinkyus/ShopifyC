"""Conexión a la Admin API de Shopify con el flujo client credentials.

Lee SHOPIFY_STORE, SHOPIFY_CLIENT_ID y SHOPIFY_CLIENT_SECRET desde .env
(en la raíz del proyecto). Nunca imprime ni guarda credenciales ni el token:
el token solo vive en memoria durante la ejecución.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
# Versión desde la que se pregunta a Shopify cuál es la más reciente.
BOOTSTRAP_VERSION = "2025-10"
# Límites de tasa (HTTP 429 o GraphQL THROTTLED): intentos totales y esperas en segundos.
MAX_INTENTOS = 4
ESPERA_CORTA = 2.0
ESPERA_MAXIMA = 60.0


class ShopifyError(Exception):
    def __init__(self, message, status=None, retry_after=None):
        super().__init__(message)
        self.status = status  # código HTTP, si el error vino de una respuesta HTTP
        self.retry_after = retry_after  # cabecera Retry-After, si vino


def load_env(path=ENV_PATH):
    if not path.exists():
        raise ShopifyError(f"No existe {path.name}")
    env = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        env[key.strip()] = value
    missing = [k for k in ("SHOPIFY_STORE", "SHOPIFY_CLIENT_ID", "SHOPIFY_CLIENT_SECRET") if not env.get(k)]
    if missing:
        raise ShopifyError("Faltan valores en .env para: " + ", ".join(missing))
    return env


def shop_domain(store):
    store = store.strip().lower()
    for prefix in ("https://", "http://"):
        if store.startswith(prefix):
            store = store[len(prefix):]
    store = store.split("/")[0]
    if not store.endswith(".myshopify.com"):
        store = f"{store}.myshopify.com"
    handle = store[: -len(".myshopify.com")]
    if not handle or not all(c.isalnum() or c == "-" for c in handle):
        raise ShopifyError(
            "SHOPIFY_STORE no es un subdominio válido de myshopify.com: debe ser el "
            "identificador de la tienda (solo letras, números y guiones, sin espacios), "
            "no su nombre visible."
        )
    return store


def require_first(items, message):
    """Primer elemento de items (lista o generador); si no hay, ShopifyError con message."""
    found = next(iter(items), None)
    if found is None:
        raise ShopifyError(message)
    return found


def _post(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # El cuerpo de error de Shopify no contiene nuestras credenciales,
        # pero se recorta por si acaso.
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise ShopifyError(f"HTTP {e.code} en {urllib.parse.urlsplit(url).path}: {body}",
                           status=e.code, retry_after=e.headers.get("Retry-After") if e.headers else None) from None
    except urllib.error.URLError as e:
        raise ShopifyError(f"No se pudo conectar: {e.reason}") from None
    except OSError as e:  # incluye TimeoutError al leer la respuesta
        raise ShopifyError(f"Error de red en {urllib.parse.urlsplit(url).path}: {type(e).__name__}") from None
    except ValueError:  # JSONDecodeError o UnicodeDecodeError: p. ej. una página HTML de mantenimiento
        raise ShopifyError(f"La respuesta de {urllib.parse.urlsplit(url).path} no es JSON válido") from None


def _espera_429(retry_after):
    try:
        return min(max(float(retry_after), 0.0), ESPERA_MAXIMA)
    except (TypeError, ValueError):
        return ESPERA_CORTA


def _espera_throttled(resp):
    """Lo que tarda en reponerse el costo pedido, según extensions.cost.throttleStatus."""
    try:
        cost = resp["extensions"]["cost"]
        status = cost["throttleStatus"]
        falta = cost["requestedQueryCost"] - status["currentlyAvailable"]
        return min(max(falta / status["restoreRate"], 1.0), ESPERA_MAXIMA)
    except (KeyError, TypeError, ZeroDivisionError):
        return ESPERA_CORTA


def _es_throttled(errors):
    return isinstance(errors, list) and any(
        isinstance(e, dict) and (e.get("extensions") or {}).get("code") == "THROTTLED" for e in errors
    )


class ShopifyClient:
    def __init__(self, env=None):
        env = env or load_env()
        self.domain = shop_domain(env["SHOPIFY_STORE"])
        self._client_id = env["SHOPIFY_CLIENT_ID"]
        self._client_secret = env["SHOPIFY_CLIENT_SECRET"]
        self._token = None
        self.scopes = None
        self.api_version = BOOTSTRAP_VERSION

    def __repr__(self):
        return f"<ShopifyClient {self.domain} api={self.api_version}>"

    def authenticate(self):
        data = urllib.parse.urlencode({
            "grant_type": "client_credentials",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
        }).encode()
        resp = _post(
            f"https://{self.domain}/admin/oauth/access_token",
            data,
            {"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
        )
        if "access_token" not in resp:
            raise ShopifyError("La respuesta no trajo access_token (campos: " + ", ".join(resp) + ")")
        self._token = resp["access_token"]
        self.scopes = resp.get("scope")
        return self

    def graphql(self, query, variables=None, version=None):
        if not self._token:
            self.authenticate()
        # Solo se reintenta ante límites de tasa: Shopify rechazó la petición sin aplicarla.
        # Otros errores (timeouts, 5xx) no, porque una mutación podría haberse aplicado.
        for intento in range(1, MAX_INTENTOS + 1):
            try:
                resp = _post(
                    f"https://{self.domain}/admin/api/{version or self.api_version}/graphql.json",
                    json.dumps({"query": query, "variables": variables or {}}).encode(),
                    {
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                        "X-Shopify-Access-Token": self._token,
                    },
                )
            except ShopifyError as e:
                if e.status != 429 or intento == MAX_INTENTOS:
                    raise
                time.sleep(_espera_429(e.retry_after))
                continue
            if _es_throttled(resp.get("errors")) and intento < MAX_INTENTOS:
                time.sleep(_espera_throttled(resp))
                continue
            break
        if resp.get("errors"):
            raise ShopifyError("GraphQL: " + json.dumps(resp["errors"], ensure_ascii=False)[:800])
        if resp.get("data") is None:
            raise ShopifyError("La respuesta GraphQL no trajo data (campos: " + ", ".join(resp) + ")")
        return resp["data"]

    def use_latest_version(self):
        data = self.graphql("{ publicApiVersions { handle supported } }")
        stable = sorted(
            v["handle"] for v in data["publicApiVersions"]
            if v["supported"] and v["handle"][:4].isdigit()
        )
        self.api_version = stable[-1]
        return self.api_version


def variant_by_sku(client, sku):
    """Variante con ese SKU exacto, o None. La búsqueda de Shopify no es exacta: se filtra aquí."""
    nodes = client.graphql(
        'query($q:String!){ productVariants(first: 5, query: $q) { nodes { id sku product { id } } } }',
        {"q": f"sku:{sku}"})["productVariants"]["nodes"]
    return next((v for v in nodes if v["sku"] == sku), None)


def main():
    try:
        client = ShopifyClient().authenticate()
        client.use_latest_version()
        data = client.graphql("""
        {
          shop { name myshopifyDomain }
          productsCount(limit: null) { count precision }
          ordersCount(limit: null) { count precision }
        }
        """)
    except ShopifyError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # sin traceback, para no volcar valores internos
        print(f"Error inesperado: {type(e).__name__}", file=sys.stderr)
        return 1

    print(f"Tienda:     {data['shop']['name']} ({data['shop']['myshopifyDomain']})")
    print(f"API:        {client.api_version}")
    print(f"Scopes:     {client.scopes}")
    print(f"Productos:  {data['productsCount']['count']} ({data['productsCount']['precision']})")
    print(f"Pedidos:    {data['ordersCount']['count']} ({data['ordersCount']['precision']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
