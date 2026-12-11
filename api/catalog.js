const fs = require('node:fs');
const path = require('node:path');
const pages = JSON.parse(fs.readFileSync(path.join(process.cwd(), 'public-pages.json'), 'utf8'));
const catalog = JSON.parse(pages['/experiencias/catalogo.json']);
const key = 'sb_publishable_hORGP2-rlU-3Ijq1fe-lfA_FCwrgusW';
const url = 'https://drolqthcbaeiyhxtpmla.supabase.co/rest/v1/benefits?select=id,restaurants!inner(id)&is_active=eq.true&restaurants.is_active=eq.true&restaurants.partner_status=eq.approved&restaurants.city_id=eq.493acd40-8573-4a0c-84c1-575d16f773ad';
const featured = [
  { id:'6e49ae8e-4f9e-4940-928a-10a535f31f05', match:/pizzaria.vit[oó]ria|vit[oó]ria.pizzaria/i },
  { id:'2d104280-5b77-4dd2-9b2e-48a8042f5397', match:/mp.ranch/i }
];
const types = {html:'text/html',json:'application/json',xml:'application/xml',txt:'text/plain',md:'text/markdown'};
module.exports = async function handler(req,res) {
  res.setHeader('Cache-Control','private, no-store');
  const route = '/' + String(req.query.page || '').replace(/^\/+|\/+$/g,'');
  const file = [route, route + '.html', (route === '/' ? '' : route) + '/index.html'].find(f => Object.hasOwn(pages,f));
  if (!file) return res.status(404).end('Página não encontrada.');
  let body = pages[file];
  const isCatalog = file.startsWith('/experiencias/');
  const requiresCheck = isCatalog || featured.some(f => f.match.test(body));
  res.setHeader('Content-Type',types[file.split('.').pop()]+'; charset=utf-8');
  if (!requiresCheck) return res.end(body);
  let allowed = new Set();
  try {
    const result = await fetch(url,{headers:{apikey:key},signal:AbortSignal.timeout(5000)});
    if (!result.ok) throw Error('consulta indisponível');
    allowed = new Set((await result.json()).map(row=>row.id));
  } catch {
    res.setHeader('Retry-After','30');
    if (isCatalog) return res.status(503).end(file.endsWith('.json') ? '{"items":[],"benefit_count":0,"partner_count":0}' : '<html lang="pt-BR"><meta charset="utf-8"><p>O catálogo está temporariamente indisponível. Tente novamente em instantes.</p></html>');
  }
  const items = catalog.items.filter(item=>allowed.has(item.id));
  if (file.endsWith('/catalogo.json')) return res.json({...catalog,items,benefit_count:items.length,partner_count:new Set(items.map(i=>i.partner)).size});
  if (isCatalog) {
    body = body.replace(/<article class="experience-card"[^>]* data-id="([^"]+)"[\s\S]*?<\/article>/g,(card,id)=>allowed.has(id)?card:'')
      .replace(/\d+(?= benefícios gastronômicos)/g,String(items.length))
      .replace(/(class="catalog-stats"[^>]*><strong>)\d+/g,(_,prefix)=>prefix+items.length);
  } else if (file==='/index.html' || file==='/oferta/index.html') {
    body = body.replace(/<a class="experience-card"[\s\S]*?<\/a>|<article class="exp-card"[\s\S]*?<\/article>/g,card=>featured.some(f=>f.match.test(card)&&!allowed.has(f.id))?'':card);
  } else if (featured.some(f=>f.match.test(body)&&!allowed.has(f.id))) {
    return res.redirect(307,'/experiencias');
  }
  return res.end(body);
};
