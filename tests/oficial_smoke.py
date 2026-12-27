import functools,http.server,json,threading,os,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('OFICIAL_QA_DIR',str(ROOT/'qa-artifacts'/'oficial')));OUT.mkdir(parents=True,exist_ok=True)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',8132),functools.partial(Handler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
assert hashlib.sha256((ROOT/'oficial/assets/leo-gastronomia-v2.png').read_bytes()).hexdigest()=='36e44a4a48a498cb1e4bf6da52aafd8fb2dd107c63639e7ffa07a5b014f71d08','approved Léo asset changed'
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True)
 for width,height in [(320,740),(360,800),(390,844),(430,932),(540,900),(768,1024),(1024,768),(1201,900),(1440,1000)]:
  page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('http://127.0.0.1:8132/',wait_until='networkidle');page.evaluate('document.fonts.ready')
  # Save the actual layout and screenshot before assertions, including failures.
  layout=page.evaluate("""() => ({viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,bodyWidth:document.body.scrollWidth,overflowing:[...document.querySelectorAll('body *')].map(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);let parent=e.parentElement,clippedBy=null;while(parent){const p=getComputedStyle(parent);if(['hidden','clip','scroll','auto'].includes(p.overflowX)){clippedBy=parent.tagName.toLowerCase()+'.'+parent.className;break}parent=parent.parentElement}return {tag:e.tagName.toLowerCase(),class:e.className,id:e.id,left:r.left,right:r.right,width:r.width,cssWidth:s.width,maxWidth:s.maxWidth,minWidth:s.minWidth,overflowX:s.overflowX,clippedBy,visible:r.width>0&&r.height>0}}).filter(e=>e.visible&&(e.right>innerWidth+.5||e.left<-.5)).slice(0,100)})""")
  (OUT/f'layout-{width}x{height}.json').write_text(json.dumps(layout,indent=2))
  page.screenshot(path=str(OUT/f'initial-{width}x{height}.png'),full_page=True)
  assert layout['documentWidth']<=width,(width,'overflow',layout)

  assert page.evaluate("document.fonts.check('650 30px DM')"),'font'
  assert not errors,errors
  assert page.locator('h1').count()==1
  account=page.locator('.site-header .header-account')
  assert account.is_visible(),'account access hidden'
  assert account.inner_text().strip()=='Acessar minha conta'
  assert account.get_attribute('href')=='https://app.appmaisum.com.br/login'
  assert page.locator('.partner-utility').count()==0,'rejected partner strip returned'
  assert page.locator('.header-partner').count()==0,'floating partner link returned'
  assert page.locator('.site-header').evaluate('(el)=>el.getBoundingClientRect().top===0'),'extra row above consumer header'
  assert page.locator('.site-header nav,.menu-toggle,#mobile-nav').count()==0,'old navigation returned'
  assert page.locator('.site-header>a:not(.wordmark)').count()==3,'header must keep exactly three access links'
  for selector in ['.nav-partner','.footer-partner']:
   assert page.locator(selector).get_attribute('href')=='https://restaurante.appmaisum.com.br/login'
   assert 'Portal do parceiro' in page.locator(selector).inner_text()
   assert page.locator(selector).is_visible(),'partner access hidden'
   assert page.locator(selector).evaluate('(a)=>a.getBoundingClientRect().height>=44'),'partner touch size'
  for selector in ['.header-account','.nav-partner','.header-buy']:
   assert page.locator('.site-header '+selector).is_visible(),('header access hidden',selector)
   assert page.locator('.site-header '+selector).evaluate('(a)=>{const r=a.getBoundingClientRect();return r.height>=44 && r.left>=0 && r.right<=innerWidth && r.bottom<innerHeight}'),('header access size/position',selector)
  assert page.locator('.site-header').evaluate('(h)=>{const links=[...h.querySelectorAll("a")].map(a=>a.getBoundingClientRect());return links.every((a,i)=>links.slice(i+1).every(b=>a.right<=b.left || a.left>=b.right || a.bottom<=b.top || a.top>=b.bottom))}'),'header access collision'
  if width<=850:
   assert page.locator('.site-header').evaluate('(h)=>{const a=h.querySelector(".header-account").getBoundingClientRect(),p=h.querySelector(".nav-partner").getBoundingClientRect(),b=h.querySelector(".header-buy").getBoundingClientRect();return a.bottom<=p.top && Math.abs(p.top-b.top)<2 && h.getBoundingClientRect().height<=130}'),'compact header not aligned'
  assert account.evaluate('(a)=>{const r=a.getBoundingClientRect();return r.height>=44 && r.top>=0 && r.right<=innerWidth && r.left>=0}'),'account target size or position'
  assert page.locator('.faq-list a[href="https://app.appmaisum.com.br/login"]').count()==1
  assert 1<=page.locator('.hero-art img').count()<=3
  assert page.locator('.hero-food-extras').count()==1
  assert page.locator('.hero-food-extras img').count()==1
  assert page.locator('.hero-food-extras img').get_attribute('alt')==''
  assert page.locator('.hero-food-table img').get_attribute('src')=='/oficial/assets/food-table.webp'
  assert page.locator('.hero-art img[src*="acai-sorvete"]').count()==0
  assert page.locator('.hero-food-table img').evaluate('(img)=>getComputedStyle(img).objectFit==="contain"')
  assert page.locator('.hero-promo').count()==1
  assert 'Um ano inteiro' in page.locator('.hero-promo-top').inner_text() and page.locator('.hero-promo-top img').count()==0
  assert page.locator('.hero-promo').evaluate('(el)=>getComputedStyle(el).backgroundColor==="rgb(25, 26, 24)"')
  assert page.locator('.hero-promo').evaluate('(el)=>getComputedStyle(el).backgroundImage==="none"'), 'Seasonal art remains'
  assert 'Papai Noel' not in page.locator('.hero-promo').inner_text()
  assert page.locator('.step-card').count()==3
  assert page.locator('.step-visual img').count()==3
  assert page.locator('.step-company img').get_attribute('src')=='/oficial/assets/steps-companhia.webp'
  assert 'ilustrativo' in page.locator('.step-phone-scene').inner_text().lower()
  assert page.locator('.hero-composition').count()==1
  assert page.locator('.hero-art figcaption').count()==0
  assert page.locator('.hero-art .food-float, .hero-art .portrait-frame').count()==0
  assert page.locator('.hero-composition').evaluate('(img)=>getComputedStyle(img).objectFit==="contain"')
  assert page.locator('.hero-composition').get_attribute('src')=='/oficial/assets/leo-gastronomia-v2.webp'
  assert page.locator('.hero-composition').evaluate('(img)=>(getComputedStyle(img).maskImage||getComputedStyle(img).webkitMaskImage)!=="none"'),'base fade missing'
  if width<=850:
   editorial=page.evaluate("""()=>{const title=document.querySelector('.hero h1'),art=document.querySelector('.hero-art'),desc=document.querySelector('.hero-description');const t=title.getBoundingClientRect(),a=art.getBoundingClientRect(),d=desc.getBoundingClientRect();return {titleLeft:t.left,titleRight:t.right,titleTop:t.top,titleBottom:t.bottom,titleWidth:title.clientWidth,titleScroll:title.scrollWidth,artLeft:a.left,artRight:a.right,artTop:a.top,artBottom:a.bottom,descriptionTop:d.top}}""")
   assert editorial['titleRight']<=editorial['artLeft']+1,('hero title/art collision',width,editorial)
   assert editorial['titleScroll']<=editorial['titleWidth']+1,('title text overflows its own column',width,editorial)
   assert max(editorial['titleTop'],editorial['artTop'])<min(editorial['titleBottom'],editorial['artBottom']),('not side by side',width,editorial)
   assert editorial['artBottom']<=editorial['descriptionTop'],('art collides with description',width,editorial)
  assert 'Parceiros locais' in page.locator('.hero-facts').inner_text()
  assert 'Vitória da Conquista' in page.locator('.hero-description').inner_text()
  assert page.locator('.seasonal-offer').count()==1
  offer=page.locator('.seasonal-offer').inner_text()
  assert 'EXPERIÊNCIAS EM DOBRO' in offer and 'por 12 meses' in offer and 'taxa incluída' in offer
  assert 'Renovação anual' in offer and 'Condições no checkout' in offer
  assert '47,99' not in page.locator('.hero-promo').inner_text()
  assert page.locator('.hero-price').inner_text().find('R$ 97,99')>=0
  assert page.locator('[data-checkout]').evaluate_all("els=>els.every(a=>a.href==='https://app.appmaisum.com.br/checkout/passaporte')")
  assert page.locator('img:not([loading="lazy"])').evaluate_all('(images)=>images.every(i=>i.complete && i.naturalWidth>0)'), 'missing hero image'
  assert page.locator('[data-checkout]').evaluate_all('(links)=>links.filter(a=>a.getBoundingClientRect().height>0).every(a=>a.getBoundingClientRect().height>=44)'), 'checkout touch size'
  assert page.locator('.hero-actions>a,.text-link').evaluate_all('(links)=>links.every(a=>a.getBoundingClientRect().height>=44)'), 'secondary action touch size'
  for image in page.locator('img[loading=\"lazy\"]').all():
   image.scroll_into_view_if_needed(); image.evaluate('(img) => img.decode()')
  page.evaluate('window.scrollTo(0,0)')
  page.screenshot(path=str(OUT/f'home-{width}x{height}.png'),full_page=True)
  if width in (320,360,390,430):page.screenshot(path=str(OUT/f'home-mobile-{width}-first-screen.png'))
  if width==390:page.screenshot(path=str(OUT/'home-mobile-first-screen.png'))
  if width==1440:page.screenshot(path=str(OUT/'home-desktop-first-screen.png'))
  if width in (390,1440):
   page.locator('.how-section').screenshot(path=str(OUT/f'how-{width}.png'))
   page.locator('.hero-promo').screenshot(path=str(OUT/f'hero-promo-{width}.png'))
   page.evaluate('window.scrollTo(0,0)')
  page.locator('.faq-list details').first.locator('summary').click();assert page.locator('.faq-list details').first.get_attribute('open') is not None
  results.append({'width':width,'height':height,'no_overflow':True,'js_errors':errors,'font_loaded':True,'hero_images_loaded':True,'hero_title_left_art_right':True,'base_fade':True});page.close()
 page=browser.new_page(viewport={'width':390,'height':844})
 for query,expected in [('?affiliate=creator_test','creator_test'),('?affiliate=one&affiliate=two',None),('?affiliate=bad%20name',None),('',None)]:
  page.goto('http://127.0.0.1:8132/'+query,wait_until='networkidle')
  for link in page.locator('[data-checkout], [data-catalog]').all():
   href=link.get_attribute('href')
   assert (f'affiliate={expected}' in href) if expected else ('affiliate=' not in href),href
   if link.get_attribute('data-checkout') is not None:
    from urllib.parse import urlparse,parse_qs
    u=urlparse(href);assert u.netloc=='app.appmaisum.com.br' and u.path=='/checkout/passaporte'
    assert parse_qs(u.query)==({'affiliate':[expected]} if expected else {}),href
 # Verify member navigation without requesting the real login service.
 login_requests=[]
 def login_intercept(route):
  login_requests.append(route.request.url)
  route.fulfill(status=200,content_type='text/html',body='<title>QA login interception</title>')
 page.route('https://app.appmaisum.com.br/**',login_intercept)
 page.goto('http://127.0.0.1:8132/?affiliate=creator_test',wait_until='networkidle')
 page.locator('.header-account').click();page.wait_for_url('https://app.appmaisum.com.br/login')
 assert login_requests==['https://app.appmaisum.com.br/login'],login_requests
 partner_requests=[]
 def partner_intercept(route):
  partner_requests.append(route.request.url)
  route.fulfill(status=200,content_type='text/html',body='<title>QA partner login interception</title>')
 page.route('https://restaurante.appmaisum.com.br/**',partner_intercept)
 page.goto('http://127.0.0.1:8132/?affiliate=creator_test',wait_until='networkidle')
 page.locator('.site-header .nav-partner').click();page.wait_for_url('https://restaurante.appmaisum.com.br/login')
 assert partner_requests==['https://restaurante.appmaisum.com.br/login'],partner_requests
 # Intercept the purchase destination before any checkout request is sent.
 checkout_requests=[]
 def checkout_intercept(route):
  checkout_requests.append(route.request.url)
  route.fulfill(status=200,content_type='text/html',body='<title>QA checkout interception</title>')
 page.route('https://app.appmaisum.com.br/checkout/passaporte**',checkout_intercept)
 page.goto('http://127.0.0.1:8132/?affiliate=creator_test',wait_until='networkidle')
 page.locator('.hero-actions [data-checkout]').click();page.wait_for_url('https://app.appmaisum.com.br/checkout/passaporte**')
 assert checkout_requests==['https://app.appmaisum.com.br/checkout/passaporte?affiliate=creator_test'],checkout_requests
 page.goto('http://127.0.0.1:8132/',wait_until='networkidle');page.keyboard.press('Tab');assert page.locator('.skip-link').evaluate('(e)=>e===document.activeElement')
 nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});np=nojs.new_page();np.goto('http://127.0.0.1:8132/',wait_until='networkidle');assert np.locator('.hero-actions [data-checkout]').is_visible();assert np.locator('.header-account').is_visible();assert np.locator('.footer-partner').is_visible();assert np.locator('.site-header .nav-partner').is_visible();assert np.locator('.site-header .header-buy').is_visible();assert np.locator('.experience-card').count()==2;np.screenshot(path=str(OUT/'home-nojs.png'),full_page=True)
 browser.close()
server.shutdown();(OUT/'results.json').write_text(json.dumps({'responsive':results,'affiliate_organic_valid_duplicate_invalid':True,'no_js_content':True,'keyboard':True,'faq':True,'three_header_accesses_visible':True,'checkout_intercepted_without_payment':True,'account_visible_and_login_intercepted':True,'partner_header_and_footer_access':True,'partner_login_intercepted':True,'no_partner_strip':True},indent=2));print('PASS: nine sizes, fonts, images, no overflow/JS errors, affiliate cases, no-JS, keyboard, FAQ, three visible header links.')
