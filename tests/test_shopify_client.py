"""Pruebas offline de shopify_client: nunca tocan la red ni el .env real.

Correr desde la raíz del repo:  python -m unittest discover -s tests
"""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import shopify_client  # noqa: E402
from shopify_client import ShopifyClient, ShopifyError  # noqa: E402

ENV_FALSO = {
    "SHOPIFY_STORE": "tienda-falsa",
    "SHOPIFY_CLIENT_ID": "id-falso",
    "SHOPIFY_CLIENT_SECRET": "secreto-falso-123",
}
TOKEN_FALSO = "token-falso-456"


def cliente():
    c = ShopifyClient(env=dict(ENV_FALSO))
    c._token = TOKEN_FALSO  # evita authenticate()
    return c


def throttled(requested=100, available=40, rate=50):
    return {
        "errors": [{"message": "Throttled", "extensions": {"code": "THROTTLED"}}],
        "extensions": {"cost": {"requestedQueryCost": requested,
                                "throttleStatus": {"maximumAvailable": 1000,
                                                   "currentlyAvailable": available,
                                                   "restoreRate": rate}}},
    }


@patch("shopify_client.time.sleep")
class ReintentosTest(unittest.TestCase):
    def test_throttled_reintenta_y_devuelve_data(self, sleep):
        with patch("shopify_client._post", side_effect=[throttled(), {"data": {"ok": 1}}]) as post:
            self.assertEqual(cliente().graphql("{ shop { name } }"), {"ok": 1})
        self.assertEqual(post.call_count, 2)
        sleep.assert_called_once_with(1.2)  # (100 - 40) / 50

    def test_throttled_sin_costo_usa_espera_corta(self, sleep):
        sin_costo = {"errors": [{"extensions": {"code": "THROTTLED"}}]}
        with patch("shopify_client._post", side_effect=[sin_costo, {"data": {}}]):
            cliente().graphql("{ x }")
        sleep.assert_called_once_with(shopify_client.ESPERA_CORTA)

    def test_429_reintenta_respetando_retry_after(self, sleep):
        e429 = ShopifyError("HTTP 429", status=429, retry_after="3")
        with patch("shopify_client._post", side_effect=[e429, {"data": {"ok": 1}}]):
            self.assertEqual(cliente().graphql("{ x }"), {"ok": 1})
        sleep.assert_called_once_with(3.0)

    def test_429_sin_retry_after_usa_espera_corta(self, sleep):
        e429 = ShopifyError("HTTP 429", status=429)
        with patch("shopify_client._post", side_effect=[e429, {"data": {}}]):
            cliente().graphql("{ x }")
        sleep.assert_called_once_with(shopify_client.ESPERA_CORTA)

    def test_agota_intentos_throttled(self, sleep):
        n = shopify_client.MAX_INTENTOS
        with patch("shopify_client._post", side_effect=[throttled()] * n) as post:
            with self.assertRaises(ShopifyError):
                cliente().graphql("{ x }")
        self.assertEqual(post.call_count, n)
        self.assertEqual(sleep.call_count, n - 1)

    def test_agota_intentos_429(self, sleep):
        n = shopify_client.MAX_INTENTOS
        e429 = ShopifyError("HTTP 429", status=429)
        with patch("shopify_client._post", side_effect=[e429] * n) as post:
            with self.assertRaises(ShopifyError) as ctx:
                cliente().graphql("{ x }")
        self.assertEqual(ctx.exception.status, 429)
        self.assertEqual(post.call_count, n)

    def test_500_no_reintenta(self, sleep):
        with patch("shopify_client._post", side_effect=ShopifyError("HTTP 500", status=500)) as post:
            with self.assertRaises(ShopifyError):
                cliente().graphql("mutation { x }")
        self.assertEqual(post.call_count, 1)
        sleep.assert_not_called()

    def test_otro_error_graphql_no_reintenta(self, sleep):
        with patch("shopify_client._post", return_value={"errors": [{"message": "campo inválido"}]}) as post:
            with self.assertRaises(ShopifyError):
                cliente().graphql("{ x }")
        self.assertEqual(post.call_count, 1)
        sleep.assert_not_called()


def respuesta_http(cuerpo):
    resp = MagicMock()
    resp.__enter__.return_value.read.return_value = cuerpo
    return resp


class ErroresDeRespuestaTest(unittest.TestCase):
    def assert_sin_secretos(self, error):
        texto = str(error)
        self.assertNotIn(TOKEN_FALSO, texto)
        self.assertNotIn(ENV_FALSO["SHOPIFY_CLIENT_SECRET"], texto)

    def test_cuerpo_no_json(self):
        with patch("urllib.request.urlopen", return_value=respuesta_http(b"<html>Mantenimiento</html>")):
            with self.assertRaises(ShopifyError) as ctx:
                cliente().graphql("{ x }")
        self.assertIn("no es JSON", str(ctx.exception))
        self.assert_sin_secretos(ctx.exception)

    def test_timeout_al_leer(self):
        with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")):
            with self.assertRaises(ShopifyError) as ctx:
                cliente().graphql("{ x }")
        self.assertIn("TimeoutError", str(ctx.exception))
        self.assert_sin_secretos(ctx.exception)

    def test_respuesta_sin_data(self):
        with patch("shopify_client._post", return_value={"extensions": {}}):
            with self.assertRaises(ShopifyError) as ctx:
                cliente().graphql("{ x }")
        self.assertIn("no trajo data", str(ctx.exception))
        self.assert_sin_secretos(ctx.exception)

    def test_authenticate_no_json_no_filtra_secreto(self):
        with patch("urllib.request.urlopen", return_value=respuesta_http(b"no-json")):
            with self.assertRaises(ShopifyError) as ctx:
                ShopifyClient(env=dict(ENV_FALSO)).authenticate()
        self.assert_sin_secretos(ctx.exception)


class RequireFirstTest(unittest.TestCase):
    def test_devuelve_el_primero(self):
        self.assertEqual(shopify_client.require_first((x for x in [1, 2] if x > 1), "nada"), 2)
        self.assertEqual(shopify_client.require_first(["a"], "nada"), "a")

    def test_vacio_lanza_shopify_error_con_mensaje(self):
        with self.assertRaisesRegex(ShopifyError, "No encontré el menú"):
            shopify_client.require_first((x for x in [] if x), "No encontré el menú")


class VariantBySkuTest(unittest.TestCase):
    def respuesta(self, *skus):
        return {"data": {"productVariants": {"nodes": [
            {"id": f"var-{i}", "sku": s, "product": {"id": f"prod-{i}"}} for i, s in enumerate(skus)]}}}

    def test_filtra_por_sku_exacto(self):
        # La búsqueda de Shopify puede traer primero un SKU parecido.
        with patch("shopify_client._post", return_value=self.respuesta("CAF-0010", "caf-001", "CAF-001")):
            v = shopify_client.variant_by_sku(cliente(), "CAF-001")
        self.assertEqual(v["id"], "var-2")

    def test_sin_coincidencia_exacta_devuelve_none(self):
        with patch("shopify_client._post", return_value=self.respuesta("CAF-0010")):
            self.assertIsNone(shopify_client.variant_by_sku(cliente(), "CAF-001"))


class ShopDomainTest(unittest.TestCase):
    def test_acepta(self):
        for store in ("mi-tienda", "https://mi-tienda.myshopify.com/admin", " Mi-Tienda.myshopify.com "):
            self.assertEqual(shopify_client.shop_domain(store), "mi-tienda.myshopify.com", store)

    def test_rechaza(self):
        # Protege a dónde se envían las credenciales.
        for store in ("evil.com/x", "a b", "x.myshopify.com.evil.com", "", "https://"):
            with self.assertRaises(ShopifyError, msg=store):
                shopify_client.shop_domain(store)


class LoadEnvTest(unittest.TestCase):
    def escribir(self, texto):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        ruta = Path(carpeta.name) / "prueba.env"  # nunca el .env real
        ruta.write_text(texto, encoding="utf-8-sig")
        return ruta

    def test_lee_valores_comentarios_y_comillas(self):
        ruta = self.escribir('# comentario\n\nSHOPIFY_STORE = "mi-tienda"\n'
                             "SHOPIFY_CLIENT_ID='id-falso'\nSHOPIFY_CLIENT_SECRET=a=b\nlinea sin igual\n")
        env = shopify_client.load_env(ruta)
        self.assertEqual(env["SHOPIFY_STORE"], "mi-tienda")
        self.assertEqual(env["SHOPIFY_CLIENT_ID"], "id-falso")
        self.assertEqual(env["SHOPIFY_CLIENT_SECRET"], "a=b")

    def test_falta_un_valor(self):
        ruta = self.escribir("SHOPIFY_STORE=mi-tienda\nSHOPIFY_CLIENT_ID=x\nSHOPIFY_CLIENT_SECRET=\n")
        with self.assertRaisesRegex(ShopifyError, "SHOPIFY_CLIENT_SECRET"):
            shopify_client.load_env(ruta)

    def test_no_existe(self):
        with self.assertRaises(ShopifyError):
            shopify_client.load_env(Path(tempfile.gettempdir()) / "no-existe-prueba.env")


if __name__ == "__main__":
    unittest.main()
