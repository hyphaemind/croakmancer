"""Exercise the exact Pages artifact on GitHub's Chrome runner, never a live RGS."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path("artifacts/croakmancer/demo").resolve()
SHOTS = ROOT.parent / "browser-review"


class Static(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check(browser, url, width, height, reduced=False):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        reduced_motion="reduce" if reduced else "no-preference",
        has_touch=width < 500,
    )
    page.set_default_timeout(25000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    def shot(scene):
        page.screenshot(path=SHOTS / f"{width}-{scene}.png", timeout=12000)

    try:
        page.goto(url)
        page.locator(".intro[open]").wait_for()
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.querySelectorAll('.intro img')).every(img => img.complete && img.naturalWidth)")
        enter = page.locator(".intro .enter")
        assert page.locator(".intro").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        if width < 500:
            for tab in page.locator(".exhibits button").all():
                tab.click()
                assert page.locator(".cabinets section:visible").count() == 1
                assert page.locator(".intro").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        shot("library")
        enter.click()
        dock = page.locator(".dock")
        dock.wait_for()
        assert page.locator(".canvas canvas").count() == 1
        bounds = dock.bounding_box()
        assert bounds and bounds["y"] + bounds["height"] <= height + 1
        assert dock.evaluate("""bar => [...bar.querySelectorAll('button')].every(button => {
            const r = button.getBoundingClientRect(), b = bar.getBoundingClientRect();
            return !r.width || (r.left >= b.left - 1 && r.right <= b.right + 1 &&
                r.top >= b.top - 1 && r.bottom <= b.bottom + 1);
        })"""), "A control overflows the dock"
        shot("board")
        dock.locator(".info").click()
        menu = page.locator("dialog[open] .settings")
        menu.wait_for()
        assert menu.locator('input[type="range"]').count() == 2
        mute = menu.locator(".switch").first
        before = mute.get_attribute("aria-pressed")
        mute.click()
        assert mute.get_attribute("aria-pressed") != before
        mute.click()
        assert mute.get_attribute("aria-pressed") == before
        page.keyboard.press("Escape")
        dock.locator(".feature").click()
        cards = page.locator("dialog[open] .bonus-card")
        cards.first.wait_for()
        assert cards.count() == 4
        if width > 1000:
            assert page.locator("dialog[open] .body").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        shot("bonuses")
        page.keyboard.press("Escape")
        page.wait_for_function("() => !document.querySelector('dialog[open]')")
        page.wait_for_function("""() => ['page_turn','cast_rune','match_glass'].every(
            cue => window.__studio.sound.loaded.has(cue))""")
        # Read the public demo's test controller only. Play through the real buttons.
        dock.locator(".cast").click()
        page.wait_for_function("""() => window.__studio.session.status === 'ready' &&
            document.querySelector('.round-announcement').textContent.trim().length > 0""")
        shot("settled")
        # This static demo plays a recorded bonus. Never run this against a wallet.
        dock.locator(".feature").click()
        page.locator('.bonus-card[data-mode="toadpocalypse"] .primary').click()
        # Advance the visible entry prompt ourselves. The animation clock runs much
        # slower than wall time on software rendering and some tours wait for input.
        takeover = page.locator('.takeover[open][data-hexbook="toadpocalypse"]')
        takeover.locator(".proceed").click(timeout=60000)
        takeover.wait_for(state="hidden", timeout=30000)
        panel = page.locator(".bonus-rail .counters")
        panel.wait_for(timeout=60000)
        page.wait_for_function("""() => {
            const icons = [...document.querySelectorAll('.rotor .wheel-icon')];
            return icons.length === 4 && icons.every(i => i.complete && i.naturalWidth > 0);
        }""")
        assert panel.locator("strong").evaluate_all("""nodes => nodes.length === 3 &&
            nodes.every(el => el.scrollWidth <= el.clientWidth + 1 &&
                el.clientHeight <= parseFloat(getComputedStyle(el).lineHeight) + 1)
        """), "A bonus value is clipped or split across lines"
        shot("hex-hour")
        assert not errors, errors
        print(f"Smoke {width}x{height} reduced={reduced}: intro, dock, mixer, audio decode, 4 cards, recorded cast settled, bonus values and 4 seals")
    except Exception:
        print("Browser errors", errors)
        shot("failure")
        raise
    finally:
        page.close()


if __name__ == "__main__":
    SHOTS.mkdir(exist_ok=True, parents=True)
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Static, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        site = f"http://127.0.0.1:{server.server_port}/croakmancer/"
        with sync_playwright() as api:
            for flags, viewport in [
                (["--enable-unsafe-swiftshader"], (1440, 900, False)),
                (["--disable-webgl", "--disable-webgpu"], (390, 844, True)),
            ]:
                browser = api.chromium.launch(channel="chrome", args=flags)
                try:
                    check(browser, site, *viewport)
                finally:
                    browser.close()
        server.shutdown()
