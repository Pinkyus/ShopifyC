# Informe de configuración: Almacén Recurrente (Taller 1, Fase 1)

Tienda: `tiendalepra223.myshopify.com` (tienda de desarrollo, plan Basic App Development)
Moneda **CLP** · País **CL** · Zona horaria **America/Santiago** · Admin API **2026-10**
Fecha del informe: 2026-11-21. Sin credenciales.

## 1. Catálogo (paso 1)

Ubicación de inventario: **Shop location**, `gid://shopify/Location/93185474635`.
Todos los productos tienen estado ACTIVE, están publicados en Online Store, tienen 1 variante, seguimiento de inventario activo y la venta sin stock bloqueada (`DENY`).
En la tabla, los ids se muestran sin el prefijo: `gid://shopify/ProductVariant/…` para la variante y `gid://shopify/Product/…` para el producto.

| SKU | variantId | productId | Precio | Stock | Etiquetas |
|---|---|---|---|---|---|
| CAF-001 | 67549609623627 | 15305731637323 | 12990 | 40 | recurrente |
| CAF-002 | 67549609656395 | 15305731670091 | 4990 | 12 | recurrente |
| TE-001 | 67549609689163 | 15305731702859 | 5490 | 25 | recurrente |
| AZU-001 | 67549609721931 | 15305731735627 | 1890 | 0 | — |
| TAZ-001 | 67549609754699 | 15305731768395 | 8990 | 15 | regalo |
| TAZ-002 | 67549609787467 | 15305731801163 | 13990 | 6 | regalo |
| PRE-001 | 67549609820235 | 15305731866699 | 24990 | 4 | regalo |
| CHO-001 | 67549609984075 | 15305731899467 | 2790 | 60 | navidad, regalo |
| PAN-001 | 67549610082379 | 15305731965003 | 7990 | 20 | navidad |
| MER-001 | 67549610115147 | 15305731997771 | 3490 | 30 | — |
| MOL-001 | 67549610147915 | 15305732030539 | 18990 | 2 | regalo |
| FIL-001 | 67549610180683 | 15305732063307 | 2490 | 50 | recurrente |

**Verificación de estados** (`productsCount` con filtro por estado): total **12**, ACTIVE **12**, ARCHIVED **0**, DRAFT **0**.
Los 17 productos de ejemplo estaban en la tienda anterior, `tallerlepra`, que se borró. En `tiendalepra223` nunca existieron, así que no hubo nada que archivar. Su archivado: **no comprobado / no aplica**.

Imágenes de productos: **no subidas** (no había imágenes libres de derechos).

## 2. Colecciones y navegación (paso 2)

| Colección | id | Regla | Productos |
|---|---|---|---|
| Despensa | gid://shopify/Collection/514911731787 | tipo = despensa | 6 |
| Menaje | gid://shopify/Collection/514911764555 | tipo = menaje | 4 |
| Dulces | gid://shopify/Collection/514911797323 | tipo = dulces | 2 |
| Navidad | gid://shopify/Collection/514911830091 | etiqueta navidad | 2 (CHO-001, PAN-001) |

- **Menú principal:** Inicio · Catálogo · Despensa · Menaje · Dulces · Navidad · Contacto.
- **Pie de página:** Quiénes somos · Contacto · Envíos y devoluciones · Buscar.

## 3. Cliente e historial (paso 3)

Cliente Demo: `gid://shopify/Customer/31372235112523`, correo `cliente.demo@example.com`. Datos ficticios.

| Pedido | Número | id | processedAt | createdAt | Total |
|---|---|---|---|---|---|
| A | #1001 | gid://shopify/Order/19011784573003 | 2026-06-03T16:00:00Z | 2026-11-21T23:28:55Z | 3490 CLP |
| B | #1002 | gid://shopify/Order/19011798368331 | 2026-07-12T16:00:00Z | 2026-11-21T23:36:14Z | 17970 CLP |
| C | #1003 | gid://shopify/Order/19011798466635 | 2026-08-20T16:00:00Z | 2026-11-21T23:36:17Z | 12990 CLP |

- **Fecha de compra:** el programa debe usar `processedAt`. Shopify no permite fijar `createdAt`.
- **Inventario:** se omitió al crear los pedidos (`inventoryBehaviour: BYPASS`). Después se verificó el stock: MER-001 30, CAF-001 40, FIL-001 50, sin cambios.

## 4. Borrador de pedido (paso 7)

`gid://shopify/DraftOrder/1625393922123` (#D1), estado **OPEN**. No se completó ni se envió.

- **Líneas:** FIL-001 x2 (2490), CAF-001 x1 (12990), CHO-001 x1 (2790), PAN-001 x1 (7990). La suma es 28750.
- **Descuento a nivel de pedido:** FIXED_AMOUNT de 5966, con el título "pack-reposicion, descuento-evento, envio-gratis".
- **Montos según Shopify:** `totalDiscountsSet` = 5966 y `totalPriceSet` = **22784 CLP**, como se esperaba. `subtotalPriceSet` también da 22784, porque ya descuenta el descuento. El impuesto es 0.
- **¿Admite más de un descuento?** Solo **uno** a nivel de pedido (`appliedDiscount`). Además puede tener uno por cada línea (`lineItems[].appliedDiscount`) y códigos de descuento (`discountCodes`), pero ningún borrador tiene dos descuentos personalizados a nivel de pedido.
- **Enlace de pago:** viene en el campo `invoiceUrl`, con la forma `https://tiendalepra223.myshopify.com/<id>/invoices/<código>`. No se envió al cliente.

## 5. Tema (paso 4) y páginas (paso 5)

- **Tema publicado (sin tocar):** Horizon, `gid://shopify/OnlineStoreTheme/190428315723`, rol MAIN.
- **Tema de trabajo:** "Almacén Recurrente (borrador)", `gid://shopify/OnlineStoreTheme/190433656907`, rol **UNPUBLISHED**. Es una copia de Horizon con:
  - fondo crema `#F6EFE2`, texto café `#3B2A20` y verde apagado `#5E6B4E`;
  - tipografía Lora para títulos y Nunito Sans para el texto;
  - una portada con banner (marca y producto destacado), sección de producto destacado (Café de grano 1 kg), "Compra por categoría" (4 colecciones) y "Productos destacados";
  - un pie de página café con contacto ficticio y el menú "Información".
- **Páginas:**
  - Quiénes somos: `gid://shopify/Page/360508457035`
  - Contacto, con plantilla de formulario: `gid://shopify/Page/360508489803`
  - Envíos y devoluciones: `gid://shopify/Page/360508522571`
- **Capturas:** **no comprobado**. La vista previa muestra la página de contraseña de la tienda.

## 5b. Envío

- **Perfil y zona:** General profile, zona "Domestic" (Chile).
- **Tarifa:** "Envío estándar" de **3990 CLP**, activa. Es `gid://shopify/DeliveryMethodDefinition/931481354315`.
- **Cambio realizado:** antes se llamaba "Estándar" y costaba 4000 CLP. Se modificó con `deliveryProfileUpdate`, usando el permiso `write_shipping`.
- **Ese cambio no bastó.** En la compra de prueba #1004 (`gid://shopify/Order/19011901325387`, Bogus Gateway, `test = true`) se cobró "Estándar" a 4000. El checkout usa la **tarifa propia del mercado Chile**, `gid://shopify/DeliveryFlatRateOptionDefinition/931481387083`, que tiene prioridad sobre el perfil general.
- **Solución:** se actualizó esa tarifa con `marketUpdate` (`delivery.shipping.optionDefinitionsToUpdate`) a "Envío estándar", 3990 CLP. Después, `draftOrderCalculate` con una dirección ficticia en Santiago ofrece **"Envío estándar", 3990**.
- **Pedido #1004:** sigue con el envío de 4000 que se cobró en su momento. Es el registro histórico de la compra y no se modificó.

## 5c. Ajustes posteriores

- **Stock de CAF-001:** la compra de prueba lo dejó en 39. Se devolvió a **40** con `inventorySetQuantities` (motivo "correction", referencia al pedido #1004), sin tocar el pedido.
- **Idioma:** se activó y publicó el español (`shopLocaleEnable` y `shopLocaleUpdate`). Se fijó como idioma predeterminado de la tienda online (`webPresenceUpdate`, `defaultLocale = es`). El inglés sigue siendo el idioma "primario" del panel: **no comprobado** si la API permite cambiarlo.
- **Formato de precio:** la Admin API no tiene ninguna operación para cambiar el formato de moneda. Queda como tarea manual.

## 5d. Complementos para la modalidad interactiva (propuesta, 2026-11-23)

Productos activos según una consulta de solo lectura (`products(query:"status:active")`):

| SKU | Producto | Tipo | Precio | Stock | Etiquetas actuales | ¿Sirve para preparar café? |
|---|---|---|---|---|---|---|
| AZU-001 | Azúcar rubia 1 kg | despensa | 1890 | 0 | — | no |
| CAF-001 | Café de grano 1 kg | despensa | 12990 | 40 | recurrente | **es el café de 1 kg** |
| CAF-002 | Café molido 250 g | despensa | 4990 | 12 | recurrente | no (es café) |
| CHO-001 | Chocolate 70% 100 g | dulces | 2790 | 60 | navidad, regalo | no |
| FIL-001 | Filtros de papel x100 | despensa | 2490 | 50 | recurrente | **sí (filtros)** |
| MER-001 | Mermelada frambuesa 250 g | despensa | 3490 | 30 | — | no |
| MOL-001 | Molinillo manual | menaje | 18990 | 2 | regalo | **sí (molinillo)** |
| PAN-001 | Pan de pascua 500 g | dulces | 7990 | 20 | navidad | no |
| PRE-001 | Prensa francesa 600 ml | menaje | 24990 | 4 | regalo | **sí (prensa)** |
| TAZ-002 | Set 2 tazas vidrio | menaje | 13990 | 6 | regalo | no |
| TAZ-001 | Taza cerámica artesanal | menaje | 8990 | 15 | regalo | no |
| TE-001 | Té negro 100 bolsas | despensa | 5490 | 25 | recurrente | no |

Etiquetas propuestas. Solo se agregan; no cambian precio, stock, título ni estado.

| Producto | Etiqueta a agregar | SKU apuntado: existe y stock > 0 |
|---|---|---|
| PRE-001 Prensa francesa 600 ml | `complemento:CAF-001` | CAF-001, stock 40 ✅ |
| MOL-001 Molinillo manual | `complemento:CAF-001` | CAF-001, stock 40 ✅ |
| FIL-001 Filtros de papel x100 | `complemento:CAF-002` | CAF-002, stock 12 ✅ (café molido, el que se usa con filtro) |

**Lo que falta:** no hay ninguna **cafetera** (por ejemplo, de goteo) en el catálogo. No se creó. Si se agregara, sería algo como "Cafetera de goteo 1,2 L", SKU `CFT-001`, tipo menaje, con las etiquetas `regalo` y `complemento:FIL-001`.

**Estado:** aplicadas el 2026-11-23, con la aprobación del usuario, mediante `tagsAdd` (permiso `write_products`). Ninguna operación devolvió errores (`userErrors` vacío).

Etiquetas leídas de vuelta con `productVariants(query:"sku:…") { product { tags } }`:

| SKU | Etiquetas leídas | Precio, stock, título y estado |
|---|---|---|
| PRE-001 | `["complemento:CAF-001", "regalo"]` | sin cambios |
| MOL-001 | `["complemento:CAF-001", "regalo"]` | sin cambios |
| FIL-001 | `["complemento:CAF-002", "recurrente"]` | sin cambios |

Shopify guardó las etiquetas exactamente como se escribieron, con los dos puntos y las mayúsculas del SKU, y conservó las etiquetas anteriores.

## 5e. Bloque "Te sugerimos" en el cajón del carrito (2026-11-23)

**Qué es:** una **réplica visual de una sola regla** del componente Python, el complemento por etiqueta `complemento:SKU`. **No implementa promociones, descuentos ni topes:** la lógica completa del carrito sugerido vive en el componente Python de la Fase 2. Las sugerencias no suman al total; solo se agregan al pulsar ✔.

**Dónde:** solo en el tema **"Almacén Recurrente (borrador)"** (`gid://shopify/OnlineStoreTheme/190433656907`, sin publicar). Subido con `themeFilesUpsert` (permiso `write_themes`) mediante `scripts/upload_sugerencias.py`, que se niega a modificar un tema publicado. Las copias de los archivos están en `tema/`.

- `snippets/ar-sugerencias.liquid` (nuevo): entrega en JSON las líneas del carrito (variante, SKU, título y etiquetas del producto), el formato de moneda y la raíz de la tienda.
- `assets/ar-sugerencias.js` (nuevo): componente `<ar-sugerencias>` que calcula y muestra las sugerencias.
- `snippets/cart-drawer.liquid`: se agregó `{% render 'ar-sugerencias' %}` entre la lista de productos y el resumen con el total.

**Regla aplicada:** para cada línea y cada etiqueta `complemento:SKU`, se sugiere el SKU si:
- no está en el carrito,
- tiene stock (`available`),
- no fue descartado en la sesión (`sessionStorage`, clave `ar-sugerencias-descartadas`).

Hay una sola sugerencia por SKU: gana la primera línea que lo pide. Se muestran el nombre, el precio y "va bien con {producto}". Los botones ✔ y ✘ tienen `aria-label`. Si no hay sugerencias o el carrito está vacío, el bloque no se muestra.

- **✔:** llama a `/cart/add.js` con cantidad 1 y emite el mismo evento `CartLinesUpdateEvent` que usa el botón "Agregar al carrito" del tema, así que el cajón se refresca solo.
- **✘:** oculta la sugerencia y guarda el descarte.

**Cómo se resuelve un SKU a un producto:** con la **búsqueda predictiva** de la tienda (`/search/suggest.json`, campo `variants.sku`), y después se verifica con `/products/{handle}.js` que el SKU coincide exactamente y que la variante está disponible.

- **Por qué:** funciona en el navegador, sin servidor ni lista escrita a mano, y no depende del tamaño del catálogo.
- **Límites:**
  - Solo encuentra productos publicados en la tienda online.
  - Depende del índice de búsqueda, que puede tardar en incluir un producto nuevo.
  - Hace 2 solicitudes por SKU, guardadas en caché durante la carga de la página.
- **Alternativa descartada:** un mapa SKU → producto armado en Liquid desde la colección "Todos". Sin paginar solo recorre 50 productos y se cargaría en cada página.

**Pruebas en la vista previa:**

| Caso | Resultado |
|---|---|
| Búsqueda por SKU | `/search/suggest.json` encontró CAF-001, CAF-002 y PRE-001 → **comprobado** |
| (1) Solo CAF-001 en el carrito | Bloque oculto → **comprobado** |
| (2) PRE-001 | Sugiere "Café de grano 1 kg · va bien con Prensa francesa 600 ml" → **comprobado** |
| (3) FIL-001 | Sugiere "Café molido 250 g · va bien con Filtros de papel x100" → **comprobado** |
| ✔ | Agrega CAF-001 (el carrito queda con PRE-001 y CAF-001), el cajón se refresca y la sugerencia desaparece → **comprobado** |
| ✘ | Oculta la sugerencia, guarda `["CAF-002"]` en `sessionStorage` y no cambia el carrito → **comprobado** |
| ✘ tras recargar la página | La sugerencia descartada no vuelve a aparecer → **comprobado** |

**Error encontrado y corregido:** en la primera versión, ✘ quitaba la sugerencia del documento y eso **cerraba el cajón**. Probablemente el cajón interpretó el clic como hecho fuera de él (no se verificó en el código del tema). Ahora la sugerencia se oculta sin quitarla, y el cajón sigue abierto (comprobado).

**No comprobado:**
- La vista en móvil.
- Una sugerencia para un producto con stock 0: no hay ninguno etiquetado como complemento.
- El comportamiento con varias líneas que piden el mismo SKU.
- Que el aviso de error al fallar ✔ se muestre correctamente.

Las capturas están en `capturas/`, con su descripción en `capturas/LISTA.md`.

**Publicación (2026-11-23, a pedido del usuario):** el tema "Almacén Recurrente (borrador)" (`gid://shopify/OnlineStoreTheme/190433656907`) se publicó con `themePublish` y quedó con rol **MAIN**. Horizon (`gid://shopify/OnlineStoreTheme/190428315723`) pasó a **UNPUBLISHED** y no se borró. Al abrir la tienda en vivo sin el parámetro de vista previa, carga el tema publicado y el bloque "Te sugerimos" está presente. Después se renombró a **"Almacén Recurrente"** con `themeUpdate`; el id y el rol MAIN no cambiaron.

**Error detectado por el usuario en la tienda en vivo:** con la Prensa francesa en el carrito, el bloque no aparecía. Se reprodujo: abrir la página con el carrito vacío y agregar con "Agregar al carrito". Tenía dos causas:

1. **El código no se cargaba.** El `<script>` del bloque estaba dentro del snippet, que solo se dibuja si el carrito tiene productos. Si la página cargaba con el carrito vacío, el script llegaba después con el refresco del cajón, y los scripts insertados así no se ejecutan, de modo que `ar-sugerencias` quedaba sin definir.
2. **No se recalculaba.** Al refrescar el cajón, el tema actualiza el elemento existente en vez de crearlo de nuevo, así que `connectedCallback` no se repetía.

Las pruebas anteriores no lo detectaron porque siempre recargaban la página con productos ya en el carrito.

**Corrección**, subida al tema publicado con `scripts/upload_sugerencias.py --publicado`:
- El script se carga en `snippets/cart-drawer.liquid` junto a `cart-drawer.js`, en todas las páginas.
- El componente observa sus cambios con un `MutationObserver` y recalcula cuando cambian los datos del carrito o cuando el refresco borra la lista.
- Una marca de turno descarta los cálculos que ya quedaron obsoletos.

**Pruebas en la tienda en vivo** (con un carrito del navegador que después se vació):

| Caso | Resultado |
|---|---|
| Página con carrito vacío → "Agregar al carrito" de PRE-001 | Sugiere CAF-001 → **comprobado** |
| Cambiar la cantidad de la prensa a 2 | La sugerencia se mantiene → **comprobado** |
| ✔ | Agrega CAF-001, la sugerencia desaparece y el cajón sigue abierto → **comprobado** |

**No comprobado:** se repitió el caso de FIL-001 con este flujo.

## 6. Permisos (scopes) usados por operación

La app tiene permisos amplios. Por eso no se comprobó cuál es el mínimo necesario para cada operación: la tabla indica el permiso que corresponde a cada una.

| Operación | Permiso |
|---|---|
| productSet, inventario inicial | write_products, write_inventory |
| publishablePublish | write_publications |
| collectionCreate | write_products |
| menuUpdate | write_online_store_navigation |
| customerCreate | write_customers |
| orderCreate (con processedAt) | write_orders |
| pageCreate | write_online_store_pages |
| themeDuplicate, themeFilesUpsert | write_themes |
| draftOrderCreate | write_draft_orders |
| marketCreate, marketUpdate, backupRegionUpdate (tienda anterior) | write_markets |

## 7. Lo que falló o quedó pendiente (mensajes exactos)

1. **Tienda anterior `tallerlepra`:** no se pudo cambiar a CLP. El panel mostró: "Cuando los impuestos se gestionan para ti, la moneda de la tienda debe ser USD. Aún puedes cambiar las monedas en Mercados que no incluyan Estados Unidos." Por eso se creó `tiendalepra223`.
2. **`marketCreate` con CLP** (tienda anterior): "The shop's payment gateway does not support enabling more than one currency." (`MULTIPLE_CURRENCIES_NOT_SUPPORTED`).
3. **`backupRegionUpdate`** (tienda anterior, antes de crear el mercado Chile): "Region not found." (`REGION_NOT_FOUND`).
4. **`marketUpdate` de Canada** (tienda anterior): "Can’t delete, disable, or change the type of the last region market." (`MUST_HAVE_AT_LEAST_ONE_ACTIVE_REGION_MARKET`).
5. **`collectionCreate`** (corregido): primero "Type mismatch on variable $c and argument collection (CollectionInput! / CollectionCreateInput)". Luego "Field `ruleSet` is not defined by type `CollectionCreateInput`". Por último, para la condición por etiqueta, "Value does not exist in `CollectionSourceInclusionConditionProductTagRelation` enum". Se resolvió usando `sources` y `TAGGED_WITH`.
6. **Conector Shopify** (theme_bash, theme_screenshot, set-inventory): "This connector requires authentication. The user needs to connect it from connector settings before this tool can be used." Se usó la Admin API en su lugar.
7. **Pedido C:** recién creado, no apareció en la búsqueda `tag:historial` por el retraso del índice de búsqueda. Leído por id, estaba correcto.
8. **Capturas del tema:** pendientes por la página de contraseña.
9. **Imágenes de productos:** pendientes.
