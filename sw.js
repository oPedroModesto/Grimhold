/* Service worker do Grimhold: deixa o jogo instalável e guarda as imagens no aparelho.
   - Páginas e código: sempre da rede. A cópia guardada só entra quando não há conexão.
   - Imagens e fontes: abre a cópia guardada na hora e busca a nova para a próxima visita.
   - Supabase, pagamentos e qualquer outro site: nunca passam por aqui. */
const CACHE = 'grimhold-v1';
const LIB = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2';

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'manifest.webmanifest'])).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k.startsWith('grimhold-') && k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function store(request, response) {
  // status 0: resposta de outro site (a biblioteca do Supabase), que o navegador não deixa inspecionar
  if (response.status === 200 || (response.type === 'opaque' && request.url === LIB)) {
    const copy = response.clone();
    try { await (await caches.open(CACHE)).put(request, copy); } catch (err) { /* sem espaço no aparelho: segue sem guardar */ }
  }
  return response;
}

async function networkFirst(request) {
  try {
    return await store(request, await fetch(request));
  } catch (err) {
    const saved = await caches.match(request, { ignoreSearch: request.mode === 'navigate' });
    if (saved) return saved;
    throw err;
  }
}

async function cacheFirst(event) {
  const saved = await caches.match(event.request);
  const fresh = fetch(event.request).then(res => store(event.request, res));
  if (!saved) return fresh;
  event.waitUntil(fresh.catch(() => {}));
  return saved;
}

self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (request.url !== LIB && url.origin !== self.location.origin) return;
  if (request.url !== LIB && /\.(png|jpe?g|webp|svg|ico|woff2)$/.test(url.pathname)) event.respondWith(cacheFirst(event));
  else event.respondWith(networkFirst(request));
});
