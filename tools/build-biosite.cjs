// Build only public bio and catalog files; never publish repository source or internal documentation.
const fs = require('node:fs');
const path = require('node:path');
const out = path.join(__dirname, '..', 'biosite-public');
const files = [
  'index.html', 'links/index.html', 'experiencias/index.html', 'favicon.svg',
  'links/central.css', 'links/central.js',
  'links/assets/brand-3d.png', 'links/assets/discover-3d.png', 'links/assets/flag-natal-canva-20261211.webp',
  'links/fonts/dm-sans.woff2', 'links/fonts/cormorant-italic.woff2',
  'links/fonts/dmsans-OFL.txt', 'links/fonts/cormorantgaramond-OFL.txt',
  'oficial/assets/leo-gastronomia-v2.webp', 'oficial/assets/food-table.webp',
  'experiencias/catalogo.css', 'experiencias/catalogo.js',
];
fs.mkdirSync(out, {recursive:true});
for (const name of files) {
  const dest = path.join(out, name);
  fs.mkdirSync(path.dirname(dest), {recursive:true});
  fs.copyFileSync(path.join(__dirname, '..', name), dest);
}
fs.writeFileSync(path.join(out,'robots.txt'), 'User-agent: *\nDisallow: /\n');
console.log('Built isolated Christmas bio and catalog with ' + files.length + ' public files.');
