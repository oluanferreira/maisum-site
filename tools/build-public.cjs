const fs = require('node:fs');
const path = require('node:path');
const pages = {};
const output = 'dist';
fs.mkdirSync(output, {recursive:true});
function collect(file) {
  if (fs.statSync(file).isDirectory()) {
    for (const name of fs.readdirSync(file)) collect(path.join(file, name));
    return;
  }
  const url = '/' + file.split(path.sep).join('/');
  if (/\.(html|md|json|xml|txt)$/.test(url) && !url.includes('/fonts/') && !url.endsWith('/README.md')) {
    if (url.endsWith('/template.html')) return;
    pages[url] = fs.readFileSync(file, 'utf8');
    return;
  }
  if (url.endsWith('.md')) return;
  const target = path.join(output,file);
  fs.mkdirSync(path.dirname(target), {recursive:true});
  fs.copyFileSync(file,target);
}
for (const entry of ['assets','experiencias','guias','links','oferta','oficial','parceiros','seo/cities/vitoria-da-conquista.json','index.html','favicon.svg','index.md','llms.txt','robots.txt','sitemap.xml','styles.css','script.js','marquee.css','guides.css','cc8d75076fb0c44395d8f7fc0e242af6.txt']) collect(entry);
fs.writeFileSync('public-pages.json',JSON.stringify(pages));
