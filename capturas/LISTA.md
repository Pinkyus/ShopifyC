# Capturas de evidencia

Tomadas el 2026-11-23 en el navegador integrado, con la vista previa del tema **"Almacén Recurrente (borrador)"** (no publicado) de https://tiendalepra223.myshopify.com. La tienda tiene contraseña, que no se incluye aquí.

| N.º | Archivo | Descripción |
|---|---|---|
| 01 | `01_sugerencias_caso1_solo_CAF-001_sin_bloque.jpg` | Carrito con solo Café de grano 1 kg (CAF-001): el bloque "Te sugerimos" no aparece, porque CAF-001 no tiene etiqueta `complemento:`. |
| 02 | `02_sugerencias_caso2_PRE-001_sugiere_CAF-001.jpg` | Carrito con Prensa francesa 600 ml (PRE-001): sugiere "Café de grano 1 kg · va bien con Prensa francesa 600 ml". El total ($24,990) no incluye la sugerencia. |
| 03 | `03_sugerencias_boton_si_agrega_CAF-001.jpg` | Después de pulsar ✔: el café se agregó (total $37,980) y la sugerencia desapareció porque el producto ya está en el carrito. |
| 04 | `04_sugerencias_caso3_FIL-001_sugiere_CAF-002.jpg` | Carrito con Filtros de papel x100 (FIL-001): sugiere "Café molido 250 g · va bien con Filtros de papel x100". |
| 05 | `05_sugerencias_boton_no_oculta_CAF-002.jpg` | Después de pulsar ✘: la sugerencia se ocultó, el cajón sigue abierto y el carrito no cambió. |

| 06 | `06_sugerencias_tienda_en_vivo_boton_agregar.jpg` | Tienda en vivo (tema publicado): la página cargó con el carrito vacío, se agregó la Prensa francesa con "Agregar al carrito" y el cajón muestra "Te sugerimos: Café de grano 1 kg". Se tomó después de corregir el error que hacía que no apareciera. |

Los precios se ven como "$12,990", con coma, porque el formato de moneda de la tienda todavía es `${{amount_no_decimals}}`. Cambiarlo a punto es una tarea manual pendiente.
