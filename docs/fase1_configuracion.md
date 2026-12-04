# Fase 1: Montaje de la tienda "Almacén Recurrente"

**Asignatura:** Lenguajes de Programación, UTEM · Taller 1
**Integrantes:** [COMPLETAR: nombres y RUT]
**Fecha:** [COMPLETAR]

---

## (a) Justificación de la elección de Shopify

Para la Fase 1 se eligió Shopify como plataforma de comercio electrónico. La elección se apoya en las siguientes características de la plataforma, verificadas durante la configuración:

1. **Tiendas de desarrollo.** Shopify permite crear tiendas de desarrollo desde su panel para desarrolladores (Dev Dashboard). Estas tiendas sirven para construir y probar sin publicar el sitio. La tienda del proyecto, `tiendalepra223.myshopify.com`, figura con el plan *Basic App Development* y como tienda de desarrollo de Partners.
2. **Funciones de comercio electrónico incluidas.** La plataforma trae de serie catálogo de productos, colecciones, inventario por ubicación, carrito, checkout, clientes, pedidos y tarifas de envío. No hubo que programar ninguna de estas funciones.
3. **Medio de pago de prueba.** Las tiendas de desarrollo cuentan con *Bogus Gateway*, una pasarela simulada para hacer compras de prueba sin dinero real.
4. **Temas configurables.** La tienda online usa temas. Se utilizó **Horizon**, el tema que trae la tienda, y se le aplicó una identidad visual propia.
5. **API para integrar programas.** Shopify ofrece la *Admin API* en GraphQL, con versiones por fecha (en este proyecto, la **2026-10**). Mediante una aplicación y el flujo de credenciales de cliente (*client credentials*), un programa puede leer y escribir productos, clientes, pedidos y **borradores de pedido**. La Fase 2 usará esta capacidad: el programa en Python entregará el carrito sugerido como borrador de pedido.
6. **Enlace de pago en los borradores.** Cada borrador de pedido incluye un enlace de pago (campo `invoiceUrl`), con el que el carrito sugerido puede completarse como compra.

**Ventajas frente a otras alternativas:** [COMPLETAR por el equipo]. Por ejemplo, comparación con WooCommerce o PrestaShop, facilidad de uso, costo o experiencia previa. Estas valoraciones son opiniones del equipo y no se incluyen como hechos.

---

## (b) Configuración del catálogo

### Productos

Se crearon **12 productos**, cada uno con **una variante**, un SKU único, precio entero en pesos chilenos (CLP), estado **activo** y publicación en la tienda online. Todos tienen **seguimiento de inventario** activado, con el stock asignado a la ubicación *Shop location*. Además, la tienda **no permite vender sin stock**.

| SKU | Producto | Tipo | Precio (CLP) | Stock | Etiquetas |
|---|---|---|---|---|---|
| CAF-001 | Café de grano 1 kg | despensa | 12.990 | 40 | recurrente |
| CAF-002 | Café molido 250 g | despensa | 4.990 | 12 | recurrente |
| TE-001 | Té negro 100 bolsas | despensa | 5.490 | 25 | recurrente |
| AZU-001 | Azúcar rubia 1 kg | despensa | 1.890 | 0 | — |
| TAZ-001 | Taza cerámica artesanal | menaje | 8.990 | 15 | regalo |
| TAZ-002 | Set 2 tazas vidrio | menaje | 13.990 | 6 | regalo |
| PRE-001 | Prensa francesa 600 ml | menaje | 24.990 | 4 | regalo |
| CHO-001 | Chocolate 70% 100 g | dulces | 2.790 | 60 | navidad, regalo |
| PAN-001 | Pan de pascua 500 g | dulces | 7.990 | 20 | navidad |
| MER-001 | Mermelada frambuesa 250 g | despensa | 3.490 | 30 | — |
| MOL-001 | Molinillo manual | menaje | 18.990 | 2 | regalo |
| FIL-001 | Filtros de papel x100 | despensa | 2.490 | 50 | recurrente |

Cada producto tiene una descripción breve de dos a tres líneas. Las imágenes son [COMPLETAR: indicar si se usaron imágenes ilustrativas generadas por el equipo o fotografías].

### Por qué estos datos

El catálogo se diseñó como el conjunto de prueba del programa de la Fase 2, que arma un carrito sugerido a partir del historial del cliente y de un evento:

- **`recurrente`** marca los productos de consumo periódico (café, té y filtros), que el programa puede sugerir reponer según el historial.
- **`navidad`** y **`regalo`** marcan los productos asociados a eventos y a regalos.
- **AZU-001** queda **sin stock** a propósito, para comprobar que el programa no sugiere productos agotados.
- **MOL-001** (stock 2) y **PRE-001** (stock 4) tienen **stock bajo**, para probar límites de cantidad.
- **MER-001** no lleva etiqueta y solo aparece en el historial más antiguo, para probar los casos en que un producto no se repone.

[COMPLETAR por el equipo: reglas exactas del programa de la Fase 2 que motivaron cada caso].

### Colecciones y navegación

Se crearon cuatro **colecciones automáticas**:

| Colección | Regla | Productos |
|---|---|---|
| Despensa | tipo = despensa | 6 |
| Menaje | tipo = menaje | 4 |
| Dulces | tipo = dulces | 2 |
| Navidad | etiqueta `navidad` | 2 (CHO-001, PAN-001) |

- **Menú principal:** Inicio · Catálogo · Despensa · Menaje · Dulces · Navidad · Contacto.
- **Pie de página:** Quiénes somos · Contacto · Envíos y devoluciones · Buscar.
- **Páginas creadas:** "Quiénes somos", "Contacto" (con formulario) y "Envíos y devoluciones".

### Cliente y pedidos de prueba

Se creó un cliente ficticio, **Cliente Demo** (`cliente.demo@example.com`), con tres pedidos históricos pagados que **no descontaron inventario**:

| Pedido | Fecha de compra (`processedAt`) | Productos | Total (CLP) |
|---|---|---|---|
| #1001 (A) | 2026-06-03 | MER-001 x1 | 3.490 |
| #1002 (B) | 2026-07-12 | CAF-001 x1, FIL-001 x2 | 17.970 |
| #1003 (C) | 2026-08-20 | CAF-001 x1 | 12.990 |

La fecha de compra que usa el programa es `processedAt` (véase la sección g).

---

## (c) Carrito y checkout

- El tema usa un **carrito lateral** (*drawer*): al agregar un producto, el carrito se abre al costado sin salir de la página.
- Desde el carrito se pasa al **checkout de Shopify**, que pide datos de contacto, dirección de envío, método de envío y pago.
- Como la tienda no permite vender sin stock, **AZU-001 no se puede comprar**.
- Se creó un **borrador de pedido de prueba** (#D1) para el Cliente Demo, que representa la salida del carrito sugerido de la Fase 2:
  - productos: FIL-001 x2, CAF-001 x1, CHO-001 x1 y PAN-001 x1, que suman 28.750 CLP;
  - un único descuento a nivel de pedido, de monto fijo de **5.966 CLP**, con el título "pack-reposicion, descuento-evento, envio-gratis";
  - total calculado por Shopify: **22.784 CLP**.
- El borrador quedó abierto: no se completó ni se envió. Shopify admite **un solo descuento personalizado a nivel de pedido** por borrador, además de un descuento por línea y de códigos de descuento.

Descripción de la prueba de compra realizada: [COMPLETAR por el equipo: productos comprados, número de pedido y fecha].

---

## (d) Medio de pago de prueba y tarifa de envío

- **Medio de pago:** *Bogus Gateway*, pasarela de prueba de Shopify. Para pagar se usan el nombre "Bogus Gateway", el número de tarjeta `1` (pago aprobado), cualquier fecha futura y cualquier código de seguridad. La activación la realiza el equipo en **Configuración → Pagos**. [COMPLETAR: confirmar que se activó].
- **Envío:** tarifa **"Envío estándar" de 3.990 CLP** para la zona Chile. Este valor es el que considera la promoción de "envío gratis" del programa de la Fase 2.
- **Moneda y región:** la tienda opera en **pesos chilenos (CLP)**, con mercado **Chile** y zona horaria **America/Santiago**.

---

## (e) Identidad visual

El tema se trabajó sobre una copia de Horizon llamada "Almacén Recurrente (borrador)", sin modificar el tema publicado. [COMPLETAR: indicar si se publicó y en qué fecha].

| Elemento | Valor |
|---|---|
| Fondo | crema `#F6EFE2` |
| Texto | café oscuro `#3B2A20` |
| Botones y banner | café `#4A3426` |
| Acento | verde apagado `#5E6B4E` |
| Bordes | beige `#D9CBB2` |
| Tipografía de títulos | Lora (con serifa) |
| Tipografía de texto | Nunito Sans, 16 px |

**Secciones de la portada:**
1. **Banner** de fondo café con el nombre de la tienda, una frase de presentación y el producto destacado (Café de grano 1 kg, 12.990 CLP). Tiene los botones "Ver el café destacado" y "Ver catálogo".
2. **Producto destacado:** Café de grano 1 kg.
3. **Compra por categoría:** las colecciones Despensa, Menaje, Dulces y Navidad.
4. **Productos destacados:** una grilla con el catálogo.
5. **Pie de página** café con el nombre de la tienda, un contacto ficticio y el menú "Información".

Además, la barra de anuncios superior indica: "Envío estándar a todo Chile por $3.990".

**Decisiones de diseño:** [COMPLETAR por el equipo: por qué se eligieron estos colores y tipografías].

---

## (f) Evidencias

- **URL de la tienda:** https://tiendalepra223.myshopify.com. La tienda está protegida con contraseña, que se entrega al profesor por un canal privado y no se incluye en este documento.
- **Capturas:** carpeta `capturas/`.

| N.º | Archivo | Descripción |
|---|---|---|
| 1 | [COMPLETAR] | Portada |
| 2 | [COMPLETAR] | Colección Navidad |
| 3 | [COMPLETAR] | Ficha del Café de grano 1 kg |
| 4 | [COMPLETAR] | Carrito con productos |
| 5 | [COMPLETAR] | Pedido de prueba confirmado (panel) |

---

## (g) Dificultades encontradas y su solución

1. **Moneda inicial en dólares.** La primera tienda de desarrollo (`tallerlepra`) estaba en **USD**, con mercados de Estados Unidos y Canadá. Al intentar cambiar la moneda, el panel mostró:

   > "Cuando los impuestos se gestionan para ti, la moneda de la tienda debe ser USD."

   Se probó crear un mercado Chile, dejar los mercados de Estados Unidos y Canadá en borrador y cambiar la región de respaldo a Chile. Aun así, la moneda siguió bloqueada. Al crear el mercado Chile con moneda CLP, la API respondió:

   > "The shop's payment gateway does not support enabling more than one currency."

2. **Tienda recreada.** Como la moneda no se pudo cambiar, se creó una nueva tienda de desarrollo, `tiendalepra223`, sin datos de ejemplo, y se configuró en **CLP** desde el inicio. La tienda anterior se eliminó.

3. **Cambios en la API de colecciones.** En la versión 2026-10 de la Admin API, las colecciones automáticas ya no se definen con `ruleSet`, sino con `sources`. Además, la condición por etiqueta usa la relación `TAGGED_WITH`. Se ajustó el script de creación.

4. **Fecha de los pedidos históricos.** Shopify permite fijar la fecha de proceso de un pedido (`processedAt`), pero **no** la fecha de creación (`createdAt`), que siempre corresponde al momento real en que se creó el registro. Por eso, el programa de la Fase 2 usa `processedAt` como fecha de compra.

5. **Contraseña de la tienda.** Las tiendas de desarrollo están protegidas con contraseña. Para ver la tienda y tomar capturas hay que ingresarla en el navegador. La contraseña no se registra en ningún documento ni script.

6. **Retraso del índice de búsqueda.** Un pedido recién creado tardó unos segundos en aparecer en las búsquedas por etiqueta, aunque al consultarlo por su identificador estaba correcto. El programa de la Fase 2 debe considerar este comportamiento.

7. **Manejo de credenciales.** Las credenciales de la aplicación se guardan en un archivo `.env`, excluido del control de versiones. Los scripts las leen en memoria, sin mostrarlas ni guardar el token de acceso.
