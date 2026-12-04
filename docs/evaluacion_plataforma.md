# Evaluación de la plataforma Shopify: integración y escalabilidad (Fase 1)

**Alcance.** En este apartado se evalúan las interfaces de programación (API), el ecosistema de extensiones, los webhooks y las restricciones técnicas de Shopify. Todo se analiza en función del componente de la Fase 2: un carrito que se arma por evento o por estado del cliente y se entrega a la tienda como borrador de pedido mediante la Admin GraphQL API 2026-10.

**Método.**
- La documentación se leyó en shopify.dev el 22 de noviembre de 2026. Las páginas se obtuvieron con una herramienta de lectura web durante esta sesión.
- Las mediciones se hicieron sobre la tienda `tiendalepra223.myshopify.com`, solo con *queries* GraphQL (sin *mutations*).
- Etiquetas usadas:
  - **[DOCUMENTADO]:** leído en la fuente que se cita (R#).
  - **[MEDIDO]:** comprobado con la consulta que se indica.
  - **[NO VERIFICADO]:** inferido o recordado; no se leyó ni se midió.

**Datos de la tienda medidos** (`shop { plan { displayName partnerDevelopment shopifyPlus } }`): plan "Basic App Development", tienda de desarrollo de Partners (`partnerDevelopment: true`), no Plus (`shopifyPlus: false`) [MEDIDO].

---

## 1. API

### 1.1 Interfaces disponibles

| Interfaz | Situación | Etiqueta |
|---|---|---|
| **Admin GraphQL API** | API principal de administración. La usa el componente para leer productos, clientes y pedidos y para crear borradores. | [DOCUMENTADO] R1, R3 |
| **REST Admin API** | Declarada **API heredada (*legacy*) desde el 1 de octubre de 2024**. Desde el 1 de abril de 2025, toda app pública nueva debe construirse solo con la GraphQL Admin API. Algunas funciones nuevas existen solo en GraphQL. | [DOCUMENTADO] R3 |
| **Storefront API** | API GraphQL para tiendas a medida (*headless*): productos, colecciones, carrito y checkout. Admite acceso sin token para lecturas públicas y carrito. Usa tokens públicos para navegador o móvil y tokens privados para servidor. Máximo 100 tokens activos por tienda. | [DOCUMENTADO] R7 |

### 1.2 Versionado y ciclo de vida

- **Calendario:** Shopify publica una versión estable **cada tres meses**, el primer día del trimestre, con nombre en formato `AAAA-MM`. [DOCUMENTADO] R2
- **Soporte:** cada versión estable tiene soporte por **al menos 12 meses**, con al menos nueve meses de superposición con la siguiente. [DOCUMENTADO] R2
- **Versión sin soporte:** al pedir una versión que ya no tiene soporte, Shopify responde con la versión estable accesible más antigua (*fall forward*). [DOCUMENTADO] R2
- **Versiones vigentes al consultar:** 2026-10 es la *latest stable*, accesible hasta el 16 de octubre de 2027. 2027-01 está como *release candidate*. También existe una versión *unstable* solo para pruebas. [DOCUMENTADO] R2
- **En la tienda:** la consulta `publicApiVersions` usada por `shopify_client.py` selecciona 2026-10 como la estable más reciente. [MEDIDO]

### 1.3 Límites de tasa y costo de consulta

- **Modelo:** la Admin GraphQL usa un **costo calculado por consulta** y un "balde con fugas" (*leaky bucket*) por combinación de app y tienda. El tamaño del balde depende del plan de la tienda. [DOCUMENTADO] R1, R4
- **Cómo se calcula el costo:** un escalar o un enum cuesta 0. Un objeto cuesta 1. Una conexión cuesta según `first`/`last`. Una *mutation* cuesta 10. [DOCUMENTADO] R4
- **Costo pedido frente a costo real:** antes de ejecutar se valida el costo pedido (`requestedQueryCost`). Después se devuelve al balde la diferencia con el costo real (`actualQueryCost`). [DOCUMENTADO] R4
- **Costo máximo por consulta: 1000 puntos**, sea cual sea el plan. [DOCUMENTADO] R4
- **Arreglos de entrada:** máximo 250 elementos, en todas las API. [DOCUMENTADO] R1, R4
- **Cómo se informa el costo:** en `extensions.cost`, con `requestedQueryCost`, `actualQueryCost` y `throttleStatus { maximumAvailable, currentlyAvailable, restoreRate }`. [DOCUMENTADO] R4
- **Tasa de recarga por plan** (puntos por segundo) [DOCUMENTADO] R4:

| Plan | Recarga |
|---|---|
| Standard | 100 |
| Advanced | 200 |
| Shopify Plus | 1000 |
| Enterprise (Commerce Components) | 2000 |

- **Lo medido en la tienda:** con la consulta `{ shop { name plan { … } } }`, la respuesta trajo `maximumAvailable: 2000.0`, `restoreRate: 100.0` y `actualQueryCost: 2`. La consulta de webhooks del ítem 3 costó 19 puntos. [MEDIDO]

**Comparación con la documentación:**

| Valor | Medido | Documentación | ¿Coincide? |
|---|---|---|---|
| Recarga | 100 por segundo | 100 por segundo para el plan Standard [DOCUMENTADO] R4 | ✅ Sí |
| Capacidad máxima | 2000 puntos | La tabla por plan no informa el tamaño del balde. El único valor que aparece es un ejemplo con `maximumAvailable: 1000` y `restoreRate: 50`. [DOCUMENTADO] R4 | No se puede contrastar. Que 2000 sea el balde estándar de una tienda de desarrollo es [NO VERIFICADO]. |

- **REST Admin API, como referencia:** 40 solicitudes por app y tienda por minuto, con recarga de 2 por segundo y ×10 en Plus. Al superarlo responde 429 con `Retry-After`. [DOCUMENTADO] R3

### 1.4 Paginación y operaciones masivas

- **Paginación:** por cursor, con `first`/`after` y `last`/`before`, y los campos `pageInfo` (`hasNextPage`, `endCursor`, etc.). Hasta **250 recursos por página**. Las listas paginadas tienen un tope de **25 000 objetos**; los conteos por sobre ese número devuelven 25 001. [DOCUMENTADO] R1, R5
- **Operaciones masivas (*bulk operations*):**
  - Consultas asíncronas cuyo resultado es un archivo JSONL descargable desde `url`. El enlace firmado expira en una semana. [DOCUMENTADO] R6
  - Desde 2026-01 se permiten **hasta cinco** operaciones masivas de consulta simultáneas por app y tienda. Deben terminar en **10 días**. Admiten máximo cinco conexiones y dos niveles de anidación. [DOCUMENTADO] R6
  - Existen también *mutations* masivas (`bulkOperationRunMutation`). [DOCUMENTADO] R6
  - No están sujetas al costo máximo ni a los límites de tasa. [DOCUMENTADO] R4
  - Las apps del Dev Dashboard deben habilitarlas, y el acceso se concede sin revisión. [DOCUMENTADO] R6

### 1.5 Autenticación, ámbitos y *client credentials*

- **El flujo que usamos:** el componente usa el **client credentials grant**. Pensado para una app de servidor que actúa sobre tiendas **de su misma organización** en el Dev Dashboard. Si la tienda es de otra organización, responde `shop_not_permitted`. [DOCUMENTADO] R8
  - Se hace con un POST a `https://{tienda}.myshopify.com/admin/oauth/access_token`, con `grant_type=client_credentials`, `client_id` y `client_secret`. Si se envía el parámetro `scope`, se ignora. [DOCUMENTADO] R8
  - Los tokens **expiran a las 24 horas**: `expires_in` vale siempre 86399. La página no menciona *refresh tokens*; lo que muestra es pedir un token nuevo. [DOCUMENTADO] R8
  - El componente pide un token nuevo en cada ejecución y no lo guarda. [MEDIDO] (código de `shopify_client.py`; el token no se imprimió)
- **Ámbitos (*scopes*):** se otorgan solo a apps públicas o personalizadas. Algunos exigen aprobación de Shopify, por ejemplo `read_all_orders` (véase el ítem 4). [DOCUMENTADO] R9
- **Ámbitos de nuestra app:** los informó el token: incluyen `write_orders`, `write_draft_orders`, `write_customers` y `write_products`, y **no incluyen `read_all_orders`**. [MEDIDO] (respuesta del endpoint de token, campo `scope`)

---

## 2. Ecosistema de extensiones

| Extensión | Qué permitiría al carrito por evento o estado | Qué requiere | Restricciones | Etiqueta |
|---|---|---|---|---|
| **App personalizada** (*custom*) | Es nuestra forma actual: un servicio externo con acceso a la Admin API de una tienda. | No requiere revisión de Shopify. Se instala en una tienda, en varias tiendas de una misma organización Plus o en tiendas de desarrollo. | No puede usar el sistema de cobro de apps de Shopify. El método de distribución no se puede cambiar después. Ya no se pueden crear apps personalizadas desde el panel de la tienda. | [DOCUMENTADO] R10 |
| **App pública** | Distribuir el carrito sugerido a muchas tiendas. | Revisión y aprobación de Shopify. El registro en la App Store tiene un pago único. | Exige los webhooks de privacidad (ítem 3) y la revisión de datos protegidos de clientes (ítem 4). | [DOCUMENTADO] R10, R21, R25 |
| **Shopify Functions** (en general) | Ejecutar lógica dentro del checkout de Shopify, sin servidor propio. | Cualquier lenguaje que compile a WebAssembly; se prefiere Rust y también se admite JavaScript. | Binario de 256 KiB. Memoria de 10 MiB. 11 millones de instrucciones (carritos de hasta 200 líneas). Entrada de 128 kB y salida de 40 kB. Consulta de entrada de máximo 3000 bytes y costo 30. Sin aleatoriedad ni reloj. Red (`fetch`) solo para apps personalizadas en tiendas Enterprise, y no en tiendas de desarrollo. **"Only stores on a Shopify Plus plan can use custom apps that contain Shopify Function APIs."** Una app **pública** con Functions funciona en cualquier plan. | [DOCUMENTADO] R11 |
| **Función de descuento** | Aplicar los descuentos del programa (reposición, evento, envío gratis) como descuentos nativos. Las clases son Order, Product y Shipping. | Ámbito `write_discounts`. | La página no indica plan. La vista previa del *Discounts Allocator* terminó el 10 de septiembre de 2026 y no se publicará. | [DOCUMENTADO] R12 |
| **Transformación de carrito** (*Cart Transform*) | Expandir, fusionar o actualizar líneas del carrito, por ejemplo convertir un "pack" en sus productos. | Una función por app y tienda. | `lineUpdate` solo en tiendas de desarrollo o Plus. No funciona en Order Edit, Subscriptions ni en la API de creación de pedidos. | [DOCUMENTADO] R13 (lectura parcial) |
| **Personalización de envío y pago** | Ocultar, mover o renombrar opciones de envío o de pago, por ejemplo destacar el envío gratis. | Máximo 25 funciones de cada tipo por tienda. | Solo en el checkout, no en el carrito. Algunas operaciones de pago son solo para Plus. | [DOCUMENTADO] R14, R15 (lectura parcial) |
| **Extensiones de checkout** (*Checkout UI extensions*) | Mostrar en el checkout la explicación del carrito sugerido o del descuento. | Una app con extensión; se prueban en una tienda de desarrollo con `shopify app dev`. | En los pasos de información, envío y pago están **"available only to stores on a Shopify Plus plan"**. La página de agradecimiento no tiene restricción de plan indicada. `checkout.liquid` ya no se admite en esos pasos. | [DOCUMENTADO] R16, R17, R18 |
| **Extensiones de tema** (*theme app extensions*) | Agregar bloques en la tienda online, por ejemplo un botón "ver mi carrito sugerido" que llame al servicio externo. | Temas Online Store 2.0. Bloques de app y *app embeds* colocados por el comerciante. | Límite de 100 KB de Liquid; las apps personalizadas pueden pedir una excepción. | [DOCUMENTADO] R10, R19 |
| **Shopify Flow** | Automatizar por evento, por ejemplo "cuando se crea un pedido, avisar al servicio". | Cualquier plan pagado. | Las extensiones de Flow de una app **personalizada** solo están disponibles en tiendas Plus. | [DOCUMENTADO] R20 |

**Dependencia del plan de nuestra tienda.** Nuestra tienda es de desarrollo, sin plan Plus [MEDIDO]. La documentación permite a las tiendas de desarrollo usar `lineUpdate` [DOCUMENTADO] R13 y prohíbe la red en Functions [DOCUMENTADO] R11. En cambio, no se leyó si una tienda de desarrollo puede ejecutar Functions de una **app personalizada**: [NO VERIFICADO]. En una tienda real que no sea Plus, la opción de Functions con app personalizada **no está disponible** [DOCUMENTADO] R11.

---

## 3. Webhooks

- **Temas relevantes para un carrito por evento.**
  - Confirmados en el texto de la referencia: `orders/create`, `orders/edited`, `orders/fulfilled`, `orders/delete`, `carts/create`, `carts/update`, `checkouts/create`, `checkouts/update` y `checkouts/delete`. [DOCUMENTADO] R24
  - Vistos solo en un resumen de la parte no leída textualmente: `orders/updated`, `orders/paid`, `customers/create`, `customers/update`, `inventory_levels/update` y `draft_orders/create`/`update`. Por eso quedan como [NO VERIFICADO].
- **Formas de entrega:** HTTPS, Google Cloud Pub/Sub (`pubsub://proyecto:tópico`) y Amazon EventBridge (ARN de fuente de eventos de socio). Shopify **recomienda Pub/Sub**. [DOCUMENTADO] R21, R22
- **Suscripción:**
  - Se declara en `shopify.app.toml`, y vale para todas las tiendas de la app. [DOCUMENTADO] R21, R24
  - También se puede crear por tienda con `webhookSubscriptionCreate`. [DOCUMENTADO] R24
  - Los ámbitos con datos protegidos, como `read_orders`, se configuran en el Dev Dashboard en *Access requests*. [DOCUMENTADO] R22
- **Firma HMAC:**
  - Viene en el encabezado `X-Shopify-Hmac-SHA256`: un HMAC-SHA256 en base64 del **cuerpo crudo**, con el *client secret* de la app como clave. [DOCUMENTADO] R23
  - Hay que verificarla antes de interpretar el JSON. Solo aplica a HTTPS. [DOCUMENTADO] R23
  - Después de rotar el secreto, el cambio puede tardar hasta una hora en reflejarse. [DOCUMENTADO] R23
  - Otros encabezados: `X-Shopify-Topic`, `X-Shopify-Shop-Domain`, `X-Shopify-Webhook-Id`, `X-Shopify-Event-Id` y `X-Shopify-Triggered-At`. [DOCUMENTADO] R23, R24
- **Tiempo de espera y reintentos:**
  - Shopify espera 1 s para conectar y **5 s para toda la solicitud**. Cualquier respuesta fuera del rango 2xx, incluido 3xx, cuenta como fallo. [DOCUMENTADO] R23
  - Reintenta **8 veces en 4 horas**. Tras 8 fallos consecutivos, **la suscripción se elimina automáticamente si se creó por la Admin API**, y se envían correos de aviso al contacto de emergencia de la app. [DOCUMENTADO] R23, R25
  - Una tasa de fallos sobre 0,5 % se considera alta. El registro de entregas guarda 7 días. [DOCUMENTADO] R25
- **Garantías:**
  - La entrega **no está garantizada** y puede haber **duplicados**: hay que procesar de forma idempotente y descartar repetidos por `X-Shopify-Webhook-Id`. [DOCUMENTADO] R21, R23
  - **No se garantiza el orden**, ni dentro de un tema ni entre temas. Se recomienda ordenar por `X-Shopify-Triggered-At` o por `updated_at` y hacer tareas periódicas de conciliación. [DOCUMENTADO] R21
- **Webhooks obligatorios de privacidad:** `customers/data_request`, `customers/redact` y `shop/redact`. Son obligatorios para las apps distribuidas en la App Store. [DOCUMENTADO] R26
  - `customers/redact` llega 5 días después de la solicitud, y `shop/redact`, 48 h después de desinstalar la app.
  - Hay que cumplir la acción en un plazo de 30 días. Una firma HMAC inválida debe responderse con 401. [DOCUMENTADO] R26
  - Para una app personalizada como la nuestra, si son obligatorios es [NO VERIFICADO]: la página habla de apps públicas.
- **Suscripciones actuales de la tienda:** con `{ webhookSubscriptions(first: 50) { nodes { id topic format createdAt endpoint { __typename } } } webhookSubscriptionsCount { count } }` se obtuvo **0 suscripciones**. [MEDIDO] Esta consulta solo ve las suscripciones de la app que la ejecuta; si otras apps tienen suscripciones es [NO VERIFICADO].

---

## 4. Restricciones técnicas

| Restricción | Verificación | ¿Encontrada en la práctica? |
|---|---|---|
| **Un borrador de pedido admite un solo descuento a nivel de pedido.** Además, cada línea admite un descuento y hay una lista de `discountCodes`. | [DOCUMENTADO] R27, R33 | **Sí.** El borrador #D1 se creó con un descuento fijo de 5966 y dio un total de 22784 CLP (sesión del 21 de noviembre de 2026). |
| **`createdAt` no se puede fijar; `processedAt` sí.** `OrderCreateOrderInput` no tiene campo `createdAt`. `processedAt` admite fechas pasadas para importar pedidos; desde 2026-07, las fechas futuras se ajustan a la hora actual. `createdAt` se fija cuando se completa el checkout y no cambia. | [DOCUMENTADO] R29, R30. [MEDIDO] por introspección: `__type(name:"OrderCreateOrderInput")` no tiene `createdAt`. | **Sí.** En los pedidos A, B y C, `processedAt` quedó en 2026-06-03, 2026-07-12 y 2026-08-20, y `createdAt` quedó en la fecha real de creación. |
| **Sin `read_all_orders` solo se ven los pedidos de los últimos 60 días.** El ámbito no da acceso por sí solo: debe ir junto a `read_orders` o `write_orders`. Requiere aprobación de Shopify, salvo en apps del Dev Dashboard de una organización de comerciante. | [DOCUMENTADO] R9, R30 | **Todavía no.** Nuestra app no tiene `read_all_orders` [MEDIDO], y los pedidos se crearon el 21 de noviembre de 2026. La documentación habla de pedidos "creados" en los últimos 60 días; si la ventana se mide con `createdAt` (y no con `processedAt`) es [NO VERIFICADO]. |
| **Datos protegidos de clientes.** El nivel 1 es todo dato del cliente salvo nombre, dirección, teléfono y correo. El nivel 2 incluye esos cuatro, y cada campo se solicita por separado. Para apps públicas exige revisión; para apps personalizadas está "always available". Si no hay permiso, el campo vuelve `null` con un error en la respuesta. En tiendas que no son de desarrollo, la API no devuelve datos hasta la aprobación. | [DOCUMENTADO] R9, R28 | **Sin bloqueo.** La consulta `customers(first:1){ nodes { displayName defaultEmailAddress { emailAddress } } }` devolvió nombre y correo del cliente ficticio. [MEDIDO] |
| **Límites de la tienda de desarrollo:** solo pruebas, sin transacciones reales. Pagos solo con la pasarela de prueba o con un proveedor en modo de prueba. **Siempre protegida con contraseña.** No se convierte en tienda real ni se transfiere. Máximo 250 tiendas de desarrollo por organización. `orderCreate` permite **5 pedidos por minuto** en tiendas de prueba o de desarrollo. La documentación leída no indica límites de productos o variantes por tienda de desarrollo. | [DOCUMENTADO] R29, R31 | **Sí:** la contraseña de la tienda y el pago con Bogus Gateway (pedido #1004, `test: true`). El tope de 5 pedidos por minuto no se alcanzó. |
| **El presupuesto del cliente no existe en Shopify.** Hoy es un parámetro del programa. | No se encontró ningún campo de presupuesto en las páginas leídas. Que Shopify no tenga un campo nativo es [NO VERIFICADO]. Guardarlo en un metacampo del cliente sería una alternativa [NO VERIFICADO]. | Sí: hoy es un parámetro. |
| **Mercados y moneda.** | La tienda está en CLP con un único mercado, Chile. [MEDIDO] | **Sí.** La primera tienda quedó bloqueada en USD porque Shopify gestionaba los impuestos. Además, el mercado tenía una tarifa de envío propia que tenía prioridad sobre el perfil general. |
| **Otras que afectan la Fase 2:** (1) Arreglos de entrada de máximo 250 elementos [DOCUMENTADO] R1, aunque `DraftOrderInput.lineItems` indica 499 [DOCUMENTADO] R27; conviene usar 250. (2) Los borradores creados desde el 1 de abril de 2025 **se eliminan tras un año de inactividad** [DOCUMENTADO] R33. (3) Los borradores no reservan inventario por defecto [DOCUMENTADO] R32. (4) `invoiceUrl` es "the link to the checkout" que se envía al cliente [DOCUMENTADO] R33, [MEDIDO] por introspección. (5) Una tienda con 500 000 variantes no puede crear más de 10 000 variantes nuevas por día, salvo en Plus [DOCUMENTADO] R1. (6) El índice de búsqueda tarda en reflejar un pedido recién creado. | (6) Se observó: el pedido C no aparecía en `orders(query:"tag:…")` justo después de crearse. Que esto esté documentado es [NO VERIFICADO]. |

---

## 5. Viabilidad para la Fase 2

| | **(a) Servicio externo a pedido** (lo actual) | **(b) Servicio externo con webhooks y tarea programada** | **(c) Lógica dentro de Shopify con Functions** |
|---|---|---|---|
| **Disparo por evento** | Lo invoca una persona o un script. No reacciona solo. | Por un webhook, por ejemplo `orders/create` o `carts/update` [DOCUMENTADO] R24, recibido por HTTPS con HMAC o por Pub/Sub. | Se ejecuta en cada cálculo del carrito o del checkout [DOCUMENTADO] R11. No puede crear borradores. |
| **Disparo por estado** | Consulta en cada ejecución el historial y la fecha. | Una tarea programada propia, por ejemplo diaria, recorre los clientes. Para muchos, con operaciones masivas [DOCUMENTADO] R6. | Solo ve la entrada de la función, de hasta 128 kB, sin reloj [DOCUMENTADO] R11. No puede razonar sobre "fecha actual" ni sobre el historial completo. |
| **Permisos y plan** | `read_orders`, `read_customers`, `read_products`, `write_draft_orders`. Cualquier plan. Con *client credentials*, solo tiendas de la misma organización [DOCUMENTADO] R8. | Lo mismo que (a), más una URL pública o una cuenta de GCP o AWS. Si fuera app pública, los webhooks de privacidad [DOCUMENTADO] R26. | App **personalizada**: tienda Plus [DOCUMENTADO] R11. App pública: cualquier plan, pero con revisión [DOCUMENTADO] R10. Sin red salvo en Enterprise [DOCUMENTADO] R11. |
| **Límites que lo condicionan** | Costo y recarga de la API [MEDIDO] 2000/100. Ventana de 60 días sin `read_all_orders` [DOCUMENTADO] R9. 250 resultados por página [DOCUMENTADO] R5. | Los de (a), más: respuesta en 5 s, 8 reintentos en 4 h, eliminación de la suscripción creada por la API, sin orden garantizado y con duplicados [DOCUMENTADO] R21, R23. | 11 M de instrucciones, 128 kB de entrada, 256 KiB de binario y consulta de costo 30 [DOCUMENTADO] R11. |
| **Escalabilidad con muchos clientes** | Limitada por el costo por consulta y la recarga de 100 puntos por segundo en el plan Standard [DOCUMENTADO] R4. | Mejor: distribuye la carga en el tiempo, recibe solo los cambios y usa operaciones masivas para los recorridos. Pub/Sub absorbe picos [DOCUMENTADO] R22. Que efectivamente escale mejor en nuestro caso es [NO VERIFICADO]. | Escala con Shopify, pero solo para ajustar un carrito ya existente. No genera el carrito sugerido desde el historial [NO VERIFICADO]. |
| **Qué cambiaría en nuestro código** | Nada de fondo. Agregar paginación con `pageInfo` y reintentos según `throttleStatus`. | Un endpoint HTTPS con verificación HMAC sobre el cuerpo crudo, deduplicación por `X-Shopify-Webhook-Id`, una cola para responder en menos de 5 s y una tarea programada de conciliación. | Reescribir la lógica en Rust o JavaScript compilado a Wasm. La entrega como borrador desaparecería: la función solo modifica el carrito o checkout del comprador. |

**Veredicto (máximo 10 líneas).**
- *Respaldado por fuentes:*
  - (a) es viable en esta tienda hoy: es lo que ya funciona [MEDIDO].
  - (b) es técnicamente viable en cualquier plan, siempre que se manejen reintentos, duplicados y falta de orden [DOCUMENTADO] R21, R23.
  - (c) con una app personalizada exige Plus en una tienda real [DOCUMENTADO] R11, y no puede crear borradores de pedido.
- *Opinión:*
  - Para la Fase 2, (a) basta como prueba de concepto.
  - La opción que escalaría mejor es (b): webhooks por Pub/Sub para el disparo por evento, más una tarea programada con operaciones masivas para el disparo por estado.
  - (c) solo complementaría, por ejemplo con una función de descuento, y no sería el núcleo del carrito sugerido.

---

## 6. Lo que no se pudo comprobar y preguntas abiertas

1. Si **2000 puntos** es el tamaño estándar del balde para una tienda de desarrollo o para el plan Basic. La documentación no informa el tamaño del balde por plan. [NO VERIFICADO]
2. Si la ventana de 60 días sin `read_all_orders` se mide por `createdAt` o por `processedAt`. Probarlo requiere esperar a que los pedidos pasen los 60 días (desde el 20 de enero de 2027) o pedir el ámbito. **No comprobado.**
3. Si una tienda de desarrollo puede ejecutar Functions de una app **personalizada** sin plan Plus. **No comprobado.**
4. Si los webhooks de privacidad son obligatorios para apps personalizadas. **No comprobado.**
5. Los ámbitos exactos que exige cada tema de webhook y cuáles requieren datos protegidos. La parte final de la referencia de webhooks (unos 36 600 caracteres) no se leyó. **No comprobado.**
6. La existencia textual de `orders/updated`, `orders/paid`, `customers/*`, `inventory_levels/update` y `draft_orders/*`. Solo aparecieron en resúmenes de la parte no leída. **No comprobado.**
7. Límites de productos o variantes por tienda de desarrollo. No figuran en las páginas leídas. **No comprobado.**
8. Si `lineItems` de un borrador admite 499 en la práctica o si rige el tope general de 250. **No comprobado**: no se hizo ninguna *mutation*.
9. Que no exista un campo nativo de presupuesto del cliente. No se revisó toda la referencia del objeto `Customer`. **No comprobado.**
10. La lectura de varias páginas fue **parcial**: orderCreate, el objeto Order, draftOrderCreate, Cart Transform, Delivery Customization, Payment Customization y la referencia de webhooks. Lo que esas páginas dicen fuera del fragmento leído queda **no comprobado**.

---

## Referencias

Todas consultadas el 22 de noviembre de 2026. Ninguna página muestra fecha de publicación, por lo que se usa "s. f.". La versión de API indicada en las páginas de referencia es 2026-10.

- **R1.** Shopify. (s. f.). *Shopify API limits*. Shopify.dev. https://shopify.dev/docs/api/usage/limits
- **R2.** Shopify. (s. f.). *About Shopify API versioning*. Shopify.dev. https://shopify.dev/docs/api/usage/versioning
- **R3.** Shopify. (s. f.). *REST Admin API reference*. Shopify.dev. https://shopify.dev/docs/api/admin-rest
- **R4.** Shopify. (s. f.). *GraphQL Admin API rate limits*. Shopify.dev. https://shopify.dev/docs/apps/build/apis/graphql-admin/rate-limits
- **R5.** Shopify. (s. f.). *Paginating results with GraphQL*. Shopify.dev. https://shopify.dev/docs/api/usage/pagination-graphql
- **R6.** Shopify. (s. f.). *Perform bulk operations with the GraphQL Admin API*. Shopify.dev. https://shopify.dev/docs/api/usage/bulk-operations/queries
- **R7.** Shopify. (s. f.). *Storefront API reference*. Shopify.dev. https://shopify.dev/docs/api/storefront
- **R8.** Shopify. (s. f.). *Authenticate an app for stores in your organization*. Shopify.dev. https://shopify.dev/docs/apps/build/authentication-authorization/access-tokens/client-credentials-grant
- **R9.** Shopify. (s. f.). *Shopify API access scopes*. Shopify.dev. https://shopify.dev/docs/api/usage/access-scopes
- **R10.** Shopify. (s. f.). *About app distribution*. Shopify.dev. https://shopify.dev/docs/apps/launch/distribution
- **R11.** Shopify. (s. f.). *Function APIs*. Shopify.dev. https://shopify.dev/docs/api/functions
- **R12.** Shopify. (s. f.). *About discounts*. Shopify.dev. https://shopify.dev/docs/apps/build/discounts
- **R13.** Shopify. (s. f.). *Cart Transform Function API*. Shopify.dev. https://shopify.dev/docs/api/functions/latest/cart-transform
- **R14.** Shopify. (s. f.). *Delivery Customization Function API*. Shopify.dev. https://shopify.dev/docs/api/functions/latest/delivery-customization
- **R15.** Shopify. (s. f.). *Payment Customization Function API*. Shopify.dev. https://shopify.dev/docs/api/functions/latest/payment-customization
- **R16.** Shopify. (s. f.). *Apps in checkout*. Shopify.dev. https://shopify.dev/docs/apps/build/checkout
- **R17.** Shopify. (s. f.). *Checkout UI extensions*. Shopify.dev. https://shopify.dev/docs/api/checkout-ui-extensions
- **R18.** Shopify. (s. f.). *Targets* [Checkout UI extensions]. Shopify.dev. https://shopify.dev/docs/api/checkout-ui-extensions/latest/targets
- **R19.** Shopify. (s. f.). *About theme app extensions*. Shopify.dev. https://shopify.dev/docs/apps/build/online-store/theme-app-extensions
- **R20.** Shopify. (s. f.). *About Flow*. Shopify.dev. https://shopify.dev/docs/apps/build/flow
- **R21.** Shopify. (s. f.). *About webhooks*. Shopify.dev. https://shopify.dev/docs/apps/build/webhooks
- **R22.** Shopify. (s. f.). *Create a webhook subscription*. Shopify.dev. https://shopify.dev/docs/apps/build/webhooks/subscribe/get-started
- **R23.** Shopify. (s. f.). *Verify webhook deliveries*. Shopify.dev. https://shopify.dev/docs/apps/build/webhooks/subscribe/https
- **R24.** Shopify. (s. f.). *Webhooks* [Referencia de temas, 2026-10]. Shopify.dev. https://shopify.dev/docs/api/webhooks
- **R25.** Shopify. (s. f.). *Troubleshoot webhooks*. Shopify.dev. https://shopify.dev/docs/apps/build/webhooks/troubleshooting-webhooks
- **R26.** Shopify. (s. f.). *Privacy law compliance*. Shopify.dev. https://shopify.dev/docs/apps/build/compliance/privacy-law-compliance
- **R27.** Shopify. (s. f.). *DraftOrderInput*. Shopify.dev. https://shopify.dev/docs/api/admin-graphql/latest/input-objects/DraftOrderInput
- **R28.** Shopify. (s. f.). *Work with protected customer data*. Shopify.dev. https://shopify.dev/docs/apps/launch/protected-customer-data
- **R29.** Shopify. (s. f.). *orderCreate* y *OrderCreateOrderInput*. Shopify.dev. https://shopify.dev/docs/api/admin-graphql/latest/mutations/orderCreate ; https://shopify.dev/docs/api/admin-graphql/latest/input-objects/OrderCreateOrderInput
- **R30.** Shopify. (s. f.). *Order*. Shopify.dev. https://shopify.dev/docs/api/admin-graphql/latest/objects/Order
- **R31.** Shopify. (s. f.). *Dev stores*. Shopify.dev. https://shopify.dev/docs/apps/build/dev-dashboard/development-stores
- **R32.** Shopify. (s. f.). *draftOrderCreate*. Shopify.dev. https://shopify.dev/docs/api/admin-graphql/latest/mutations/draftOrderCreate
- **R33.** Shopify. (s. f.). *DraftOrder*. Shopify.dev. https://shopify.dev/docs/api/admin-graphql/latest/objects/DraftOrder

También se leyeron, sin citarse por separado, *OrderCreateOptionsInput* y *OrderCreateInputsInventoryBehavior*, que confirman que `inventoryBehaviour` es `BYPASS` por defecto (no reclama inventario) [DOCUMENTADO]. También se leyó la página `…/webhooks/ignore-duplicates`, que devolvió el mismo contenido que R23.

## Páginas que no se pudieron leer o se leyeron de forma parcial

- **No se pudo leer:** https://shopify.dev/docs/apps/build/checkout/technical-concepts/extension-targets (HTTP 404). Se reemplazó por R18.
- **Lectura parcial:**
  - R13, R14 y R15: se truncó el final de la página.
  - R29 (orderCreate): se leyó textualmente hasta unos 80 000 de 119 000 caracteres.
  - R30 (Order): unos 80 000 de 113 000.
  - R32 (draftOrderCreate): unos 40 000 de 78 000.
  - R24 (referencia de webhooks): unos 180 000 de 317 000.
