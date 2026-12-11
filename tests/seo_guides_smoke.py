"""Browser QA of changed guide layouts and unchanged offer journey."""
import functools
import http.server
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa-artifacts" / "seo"
OUT.mkdir(parents=True, exist_ok=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 8144), functools.partial(Handler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
routes = {
    "/guias/": ("Guia 2 por 1", "/guias/vitoria-da-conquista/onde-comer"),
    "/guias/vitoria-da-conquista/onde-comer/": ("Onde comer", "/experiencias"),
    "/parceiros/vitoria-da-conquista/": ("Parceiros +UM", "/guias/vitoria-da-conquista/onde-comer"),
}
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for width in (320, 390, 768, 1440):
            page = browser.new_page(viewport={"width": width, "height": 850}, reduced_motion="reduce")
            for route, (heading, link) in routes.items():
                res = page.goto("http://127.0.0.1:8144" + route, wait_until="load")
                assert res.status == 200, route
                assert page.locator("h1").count() == 1 and heading in page.locator("h1").inner_text(), route
                assert page.locator(f'a[href="{link}"]').count() >= 1, route
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, route, "overflow")
                if width in (390, 1440):
                    page.screenshot(path=str(OUT / (route.strip("/").replace("/", "-") + f"-{width}.png")), full_page=True)
            page.close()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        checkout = "https://app.appmaisum.com.br/checkout/passaporte"
        page.route(checkout, lambda route: route.fulfill(status=200, body="Checkout destination verified without payment"))
        res = page.goto("http://127.0.0.1:8144/oferta/", wait_until="domcontentloaded")
        assert res.status == 200
        assert page.locator('meta[name="robots"]').get_attribute("content") == "noindex,follow"
        button = page.locator('a[data-checkout]')
        assert button.count() == 1 and button.get_attribute("href") == checkout
        button.click()
        page.wait_for_url(checkout)
        assert "without payment" in page.locator("body").inner_text()
        browser.close()
finally:
    server.shutdown()
print("SEO guide layouts and offer checkout destination passed.")
