# Objetivo

Montar una tienda Shopify de demostración ("Almacén Recurrente") completa desde
código, con la Admin GraphQL API, más el bloque "Te sugerimos" en el carrito. Es la
Fase 1 de un taller universitario; sus datos alimentan la Fase 2
(carrito-3paradigmas).

## Lo que no se negocia
- Las credenciales viven solo en `.env` (fuera del repo) y en memoria. Nunca se
  imprimen, guardan ni suben.
- Todo script es idempotente: correrlo dos veces no duplica productos, pedidos,
  colecciones, páginas ni borradores.
- Ningún cambio en el tema publicado sin confirmación explícita (`--publicado`).
- Si algo falla, el script lo dice y sale con código distinto de 0.

## Patas (difíciles de deshacer)
- Manejo de credenciales y a qué dominio se envían (`shop_domain`).
- Idempotencia de lo que se crea en la tienda, sobre todo pedidos con pagos.
- Límites de tasa de la API (THROTTLED / HTTP 429).
- Manejo de errores HTTP y `userErrors` de GraphQL.
