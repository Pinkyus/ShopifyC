# Almacén Recurrente: tienda Shopify por código

Scripts en Python que montan una tienda Shopify completa desde cero usando la
**Admin GraphQL API**, más un bloque **"Te sugerimos"** en el carrito que recomienda
productos complementarios. Es la Fase 1 de un taller de Lenguajes de Programación
(UTEM). La Fase 2, el carrito inteligente en tres paradigmas, está en
[carrito-3paradigmas](https://github.com/Pinkyus/carrito-3paradigmas).

![Sugerencia en el carrito](capturas/02_sugerencias_caso2_PRE-001_sugiere_CAF-001.jpg)

## Qué arma

La tienda es un almacén ficticio de café, té y menaje. Todo se crea con los scripts,
sin tocar el panel a mano:

| Paso | Script | Qué hace |
|---|---|---|
| 1 | `setup_catalog.py` | 12 productos con SKU, precio en CLP, stock y etiquetas |
| 2 | `setup_collections.py` | 4 colecciones automáticas (por tipo y por etiqueta) y el menú principal |
| 3 | `setup_history.py` | Un cliente demo con pedidos históricos fechados, sin descontar stock |
| 4 | `setup_theme.py` | Identidad visual sobre una copia del tema Horizon, sin publicarla |
| 5 | `setup_pages.py` | Páginas "Quiénes somos", "Contacto" y "Envíos", más el pie de página |
| 7 | `setup_draft_order.py` | Un borrador de pedido de prueba |
| — | `upload_sugerencias.py` | Sube el bloque "Te sugerimos" al cajón del carrito |
| — | `make_images.py` | Genera imágenes ilustrativas de los productos |

Todos los scripts son **idempotentes**: si se corren dos veces no duplican nada.

El catálogo se diseñó como datos de prueba para la Fase 2: hay productos de
consumo recurrente, productos de temporada, uno sin stock a propósito y otros con
stock bajo para probar los límites.

## El bloque "Te sugerimos"

Cuando el carrito tiene un producto con la etiqueta `complemento:SKU`, el cajón del
carrito sugiere ese otro producto ("Café de grano 1 kg · va bien con Prensa
francesa"). Con ✔ se agrega y con ✘ se oculta. La sugerencia no suma al total
hasta que se acepta.

- [`tema/snippets/ar-sugerencias.liquid`](tema/snippets/ar-sugerencias.liquid):
  pasa las líneas del carrito y sus etiquetas.
- [`tema/assets/ar-sugerencias.js`](tema/assets/ar-sugerencias.js): resuelve cada
  SKU con la búsqueda de la tienda y decide qué mostrar.

Las capturas de cada caso están en [capturas/](capturas/LISTA.md).

## Documentación

- [docs/fase1_configuracion.md](docs/fase1_configuracion.md): configuración de la tienda y por qué se eligieron esos datos.
- [docs/evaluacion_plataforma.md](docs/evaluacion_plataforma.md): evaluación de Shopify (API, versiones, límites de tasa, webhooks), separando lo documentado de lo medido.

## Uso

Requiere Python 3 y una tienda de desarrollo de Shopify con una app que tenga acceso
a la Admin API. Las credenciales van en un archivo `.env` en la raíz, que **no** se
sube al repositorio:

```
SHOPIFY_STORE=tu-tienda.myshopify.com
SHOPIFY_CLIENT_ID=...
SHOPIFY_CLIENT_SECRET=...
```

Después se corren los scripts en orden, por ejemplo:

```powershell
python scripts/setup_catalog.py
python scripts/setup_collections.py
```

`shopify_client.py` obtiene el token con el flujo *client credentials* y nunca lo
imprime ni lo guarda.

---

Hecho por [Davis](https://github.com/Pinkyus), con Claude Code como compañero de desarrollo.
