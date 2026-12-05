"""Pruebas offline de los scripts setup_*: el cliente de Shopify se reemplaza por uno falso."""

import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import setup_catalog  # noqa: E402


class CatalogoFalso:
    """Simula una tienda donde los 12 SKU ya existen."""

    def __init__(self, errores_publicar=()):
        self.errores_publicar = list(errores_publicar)
        self.publicados = []

    def authenticate(self):
        return self

    def use_latest_version(self):
        pass

    def graphql(self, query, variables=None):
        if "currencyCode" in query:
            return {"shop": {"currencyCode": "CLP"},
                    "locations": {"nodes": [{"id": "loc-1", "name": "Shop location"}]},
                    "publications": {"nodes": [{"id": "pub-1", "name": "Online Store"}]}}
        if "productVariants" in query:
            sku = variables["q"].removeprefix("sku:")
            return {"productVariants": {"nodes": [{"id": f"var-{sku}", "sku": sku, "product": {"id": f"prod-{sku}"}}]}}
        if "publishablePublish" in query:
            self.publicados.append(variables["id"])
            return {"publishablePublish": {"userErrors": self.errores_publicar}}
        raise AssertionError("consulta inesperada: " + query[:60])


def correr_catalogo(falso):
    with patch("setup_catalog.ShopifyClient", return_value=falso), contextlib.redirect_stdout(io.StringIO()):
        return setup_catalog.main()


class CatalogoTest(unittest.TestCase):
    def test_productos_existentes_se_publican_igual(self):
        falso = CatalogoFalso()
        results = correr_catalogo(falso)
        self.assertEqual(len(falso.publicados), len(setup_catalog.CATALOG))
        self.assertTrue(all(r["skipped"] and "error" not in r for r in results))

    def test_error_al_publicar_queda_como_error(self):
        results = correr_catalogo(CatalogoFalso(errores_publicar=[{"field": None, "message": "no"}]))
        self.assertTrue(all("error" in r for r in results))


if __name__ == "__main__":
    unittest.main()
