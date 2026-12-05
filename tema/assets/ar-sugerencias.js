// Bloque "Te sugerimos" del cajón del carrito (Almacén Recurrente).
// Réplica VISUAL de la regla "complemento:SKU" del componente Python; no aplica promociones ni topes.
//
// Para cada línea del carrito y cada etiqueta "complemento:SKU" de su producto, sugiere ese SKU si:
//   - no está ya en el carrito, - tiene stock, - no fue descartado en esta sesión (sessionStorage).
// Una sola sugerencia por SKU: gana la primera línea que lo pide.
// SKU -> producto: búsqueda predictiva de la tienda filtrada por variants.sku y verificación exacta
// del SKU y del stock con /products/{handle}.js.

import { CartLinesUpdateEvent } from '@shopify/events';

const PREFIJO = 'complemento:';
const CLAVE_DESCARTES = 'ar-sugerencias-descartadas';
const cacheSku = new Map(); // SKU -> Promise<{variantId, titulo, precio, disponible} | null (no existe)>

function leerDescartes() {
  try {
    return new Set(JSON.parse(sessionStorage.getItem(CLAVE_DESCARTES) || '[]'));
  } catch {
    return new Set();
  }
}

function guardarDescarte(sku) {
  const descartes = leerDescartes();
  descartes.add(sku);
  try {
    sessionStorage.setItem(CLAVE_DESCARTES, JSON.stringify([...descartes]));
  } catch {
    /* sin sessionStorage: el descarte dura solo hasta que el cajón se vuelva a dibujar */
  }
}

function formatearDinero(centavos, formato) {
  const valor = Number(centavos) / 100;
  const conSeparadores = (decimales, miles, decimal) => {
    const [entero, fraccion] = valor.toFixed(decimales).split('.');
    const conMiles = entero.replace(/\B(?=(\d{3})+(?!\d))/g, miles);
    return fraccion ? `${conMiles}${decimal}${fraccion}` : conMiles;
  };
  const reemplazos = {
    amount: () => conSeparadores(2, ',', '.'),
    amount_no_decimals: () => conSeparadores(0, ',', '.'),
    amount_with_comma_separator: () => conSeparadores(2, '.', ','),
    amount_no_decimals_with_comma_separator: () => conSeparadores(0, '.', ','),
    amount_with_apostrophe_separator: () => conSeparadores(2, "'", '.'),
  };
  return String(formato || '${{amount}}').replace(/\{\{\s*(\w+)\s*\}\}/, (_, clave) =>
    (reemplazos[clave] || reemplazos.amount)()
  );
}

function resolverSku(sku, raiz) {
  const clave = sku.toUpperCase();
  if (cacheSku.has(clave)) return cacheSku.get(clave);
  const promesa = (async () => {
    const params = new URLSearchParams({
      q: sku,
      'resources[type]': 'product',
      'resources[limit]': '5',
      'resources[options][fields]': 'variants.sku',
      'resources[options][unavailable_products]': 'last',
    });
    const respuesta = await fetch(`${raiz}search/suggest.json?${params}`, { headers: { Accept: 'application/json' } });
    if (!respuesta.ok) throw new Error(`búsqueda: HTTP ${respuesta.status}`);
    const datos = await respuesta.json();
    const productos = datos?.resources?.results?.products || [];
    let fallo = false;
    for (const encontrado of productos) {
      const r = await fetch(`${raiz}products/${encodeURIComponent(encontrado.handle)}.js`, {
        headers: { Accept: 'application/json' },
      });
      if (!r.ok) {
        fallo = true;
        continue;
      }
      const producto = await r.json();
      const variante = (producto.variants || []).find((v) => (v.sku || '').toUpperCase() === clave);
      if (variante) {
        return { variantId: variante.id, titulo: producto.title, precio: variante.price, disponible: variante.available };
      }
    }
    if (fallo) throw new Error('no se pudo verificar el SKU');
    return null; // no encontrado confirmado: este null sí queda en caché
  })().catch(() => {
    cacheSku.delete(clave); // error de red o respuesta !ok: se reintenta en el próximo cálculo
    return null;
  });
  cacheSku.set(clave, promesa);
  return promesa;
}

class ArSugerencias extends HTMLElement {
  #observador = null;
  #ultimoTexto = null;
  #pintados = 0;
  #turno = 0;

  connectedCallback() {
    // Al refrescar el cajón, el tema actualiza este elemento en su lugar (no lo vuelve a crear),
    // así que connectedCallback no se repite: se observan los cambios para recalcular.
    this.#observador = new MutationObserver(() => {
      const lista = this.querySelector('.ar-sugerencias__lista');
      const datosCambiaron = this.#textoDatos() !== this.#ultimoTexto;
      const listaBorrada = lista && lista.children.length !== this.#pintados;
      if (datosCambiaron || listaBorrada) {
        this.#calcular();
        return;
      }
      // Si el refresco del tema restauró el atributo "hidden", se vuelve a ajustar a lo que hay.
      const hayVisibles = this.querySelectorAll('.ar-sugerencias__item:not([hidden])').length > 0;
      if (this.hidden === hayVisibles) this.hidden = !hayVisibles;
    });
    this.#observador.observe(this, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ['hidden'],
    });
    this.#calcular();
  }

  disconnectedCallback() {
    this.#observador?.disconnect();
  }

  #textoDatos() {
    return this.querySelector('[data-ar-carrito]')?.textContent || '';
  }

  get #datos() {
    try {
      return JSON.parse(this.#textoDatos() || '{}');
    } catch {
      return {};
    }
  }

  async #calcular() {
    const turno = ++this.#turno;
    this.#ultimoTexto = this.#textoDatos();
    const { lineas = [], formatoMoneda, raiz = '/' } = this.#datos;
    const skusEnCarrito = new Set(lineas.map((l) => (l.sku || '').toUpperCase()).filter(Boolean));
    const variantesEnCarrito = new Set(lineas.map((l) => Number(l.variantId)));
    const descartes = leerDescartes();

    // Una sugerencia por SKU; gana la primera línea que lo pide.
    const pedidos = new Map();
    for (const linea of lineas) {
      for (const etiqueta of linea.etiquetas || []) {
        if (!etiqueta.toLowerCase().startsWith(PREFIJO)) continue;
        const sku = etiqueta.slice(PREFIJO.length).trim();
        const clave = sku.toUpperCase();
        if (!sku || pedidos.has(clave) || skusEnCarrito.has(clave) || descartes.has(clave)) continue;
        pedidos.set(clave, { sku, motivo: linea.titulo });
      }
    }

    const resueltos = await Promise.all(
      [...pedidos.values()].map(async (p) => ({ ...p, info: await resolverSku(p.sku, raiz) }))
    );
    const sugerencias = resueltos.filter(
      (s) => s.info && s.info.disponible && !variantesEnCarrito.has(Number(s.info.variantId))
    );
    if (turno !== this.#turno) return; // llegó un cálculo más nuevo mientras se resolvían los SKU
    this.#pintar(sugerencias, formatoMoneda, raiz);
  }

  #pintar(sugerencias, formatoMoneda, raiz) {
    const lista = this.querySelector('.ar-sugerencias__lista');
    if (!lista) return;
    lista.replaceChildren();
    for (const s of sugerencias) {
      const item = document.createElement('li');
      item.className = 'ar-sugerencias__item';
      item.dataset.sku = s.sku;
      item.innerHTML = `
        <div class="ar-sugerencias__info">
          <div class="ar-sugerencias__nombre"></div>
          <div class="ar-sugerencias__motivo"></div>
          <div class="ar-sugerencias__error" hidden></div>
        </div>
        <span class="ar-sugerencias__precio"></span>
        <button type="button" class="ar-sugerencias__boton ar-sugerencias__boton--si">✔</button>
        <button type="button" class="ar-sugerencias__boton ar-sugerencias__boton--no">✘</button>`;
      item.querySelector('.ar-sugerencias__nombre').textContent = s.info.titulo;
      item.querySelector('.ar-sugerencias__motivo').textContent = `va bien con ${s.motivo}`;
      item.querySelector('.ar-sugerencias__precio').textContent = formatearDinero(s.info.precio, formatoMoneda);
      const si = item.querySelector('.ar-sugerencias__boton--si');
      const no = item.querySelector('.ar-sugerencias__boton--no');
      si.setAttribute('aria-label', `Agregar ${s.info.titulo} al carrito`);
      no.setAttribute('aria-label', `Descartar la sugerencia ${s.info.titulo}`);
      si.addEventListener('click', () => this.#agregar(s, item, si, raiz));
      no.addEventListener('click', () => this.#descartar(s, item));
      lista.append(item);
    }
    this.#pintados = lista.children.length;
    this.hidden = this.querySelectorAll('.ar-sugerencias__item:not([hidden])').length === 0;
  }

  #descartar(s, item) {
    guardarDescarte(s.sku.toUpperCase());
    // Se oculta en vez de quitarlo del documento: si el botón desaparece del DOM durante el clic,
    // el cajón interpreta el clic como "fuera del cajón" y se cierra.
    item.hidden = true;
    const visibles = this.querySelectorAll('.ar-sugerencias__item:not([hidden])').length;
    this.hidden = visibles === 0;
  }

  async #agregar(s, item, boton, raiz) {
    boton.disabled = true;
    const seccionIds = [...document.querySelectorAll('cart-items-component')]
      .map((e) => e.dataset.sectionId)
      .filter(Boolean);
    const diferido = CartLinesUpdateEvent.createPromise();
    // Se emite desde document, igual que un "Agregar al carrito" externo, para que el cajón se refresque.
    document.dispatchEvent(
      new CartLinesUpdateEvent({
        action: 'add',
        context: 'product',
        lines: [{ merchandiseId: String(s.info.variantId), quantity: 1 }],
        promise: diferido.promise,
      })
    );
    try {
      const rutaAgregar = window.Theme?.routes?.cart_add_url || `${raiz}cart/add.js`;
      const respuesta = await fetch(rutaAgregar, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ items: [{ id: Number(s.info.variantId), quantity: 1 }], sections: seccionIds.join(',') }),
      });
      const datos = await respuesta.json();
      if (datos.status) throw new Error(datos.description || datos.message || 'No se pudo agregar');
      const carrito = await (await fetch(`${raiz}cart.js`, { headers: { Accept: 'application/json' } })).json();
      diferido.resolve({
        cart: CartLinesUpdateEvent.createCartFromAjaxResponse(carrito),
        detail: {
          items: carrito.items,
          source: 'ar-sugerencias',
          sourceId: 'ar-sugerencias',
          itemCount: 1,
          sections: datos.sections,
          didError: false,
        },
      });
    } catch (error) {
      diferido.reject(error);
      boton.disabled = false;
      const aviso = item.querySelector('.ar-sugerencias__error');
      if (aviso) {
        aviso.textContent = 'No se pudo agregar. Intenta de nuevo.';
        aviso.hidden = false;
      }
    }
  }
}

if (!customElements.get('ar-sugerencias')) customElements.define('ar-sugerencias', ArSugerencias);
