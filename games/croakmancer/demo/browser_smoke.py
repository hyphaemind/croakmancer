"""Exercise the exact Pages artifact on GitHub's Chrome runner, never a live RGS."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path("artifacts/croakmancer/demo").resolve()
SHOTS = ROOT.parent / "browser-review"


class Static(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def observe_cast(page):
    page.evaluate("""() => {
        const court = window.__studio;
        const sound = court.sound;
        const play = sound.play.bind(sound);
        window.cues = [];
        sound.play = (name, ...args) => {
            window.cues.push([name, court.session.status]);
            return play(name, ...args);
        };
        window.survivors = [];
        const reels = court.ctx.reels;
        const tumble = reels.tumble.bind(reels);
        reels.tumble = async (gone, ...args) => {
            const cells = reels.visibleSymbols().flatMap((column, reel) => column.map((_, i) => {
                const row = i + 1;
                const holes = gone.filter(p => p.reel === reel);
                if (holes.some(p => p.row === row)) return null;
                const next = row + holes.filter(p => p.row > row).length;
                return { view: reels.view({ reel, row }), reel, next };
            })).filter(Boolean);
            await tumble(gone, ...args);
            window.survivors.push(cells.every(c => reels.view({ reel: c.reel, row: c.next }) === c.view));
        };
    }""")


def check_win(dock, payout):
    if payout is None:
        expect(dock.locator('.payout')).to_have_count(0)
        return
    expect(dock.locator('.payout .label:visible')).to_have_text('Win')
    expect(dock.locator('.payout .amount:visible')).to_have_text(payout)


def check_stacked_receipt(page, dock):
    # Use a paid cascade so both Credits and Win readouts are visible across mobile viewports.
    page.evaluate("""async () => {
        const {base} = await (await fetch('./demo-rounds/index.json')).json();
        const cursor = base.ids.indexOf(98707);
        if (cursor < 0) throw new Error('Missing four-cascade fixture');
        window.__studio.options.transport.queue('base', cursor);
    }""")
    dock.locator('.cast').click()
    page.wait_for_function("window.__studio.canBet && window.__studio.session.balance.amount === 1002400000")
    check_win(dock, '$3.40')
    for width, height in [(320, 568), (436, 915), (456, 921), (844, 390), (390, 844)]:
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_function("""() => window.__studio.ui.layout?.width === innerWidth &&
            window.__studio.ui.layout?.height === innerHeight""")
        clearance = dock.locator('.ledger').evaluate("""async ledger => {
            await document.fonts.ready;
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const box = ledger.getBoundingClientRect();
            const style = getComputedStyle(ledger);
            const top = box.top + parseFloat(style.borderTopWidth);
            const bottom = box.bottom - parseFloat(style.borderBottomWidth);
            return ['credits', 'payout'].flatMap(field => ['label', 'amount'].map(part => {
                const text = document.createRange();
                text.selectNodeContents(ledger.querySelector('.' + field + ' .' + part));
                const ink = text.getBoundingClientRect();
                return {field, part, gap: Math.min(ink.top - top, bottom - ink.bottom)};
            }));
        }""")
        assert all(line['gap'] >= 1 for line in clearance), (width, height, clearance)
        assert dock.locator('button:visible').evaluate_all("""buttons => buttons.every(button => {
            const {width, height} = button.getBoundingClientRect();
            return Math.min(width, height) >= 34;
        })"""), f'A stacked dock target is smaller than 34px at {width}x{height}'
        assert dock.locator('.ledger .label').evaluate_all("""labels => labels.length === 2 &&
            labels.every(label => parseFloat(getComputedStyle(label).fontSize) >= 12)"""), (width, height)
        if width >= 375 and height >= max(740, width * 1.7):
            assert dock.locator('.tool:visible').evaluate_all("""buttons => buttons.length >= 6 && buttons.every(el => {
                const r = el.getBoundingClientRect();
                return Math.min(r.width, r.height) >= 44 && el.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
            })"""), (width, height)
        if width == 320:
            dock.locator('.feature').click()
            offer = page.locator('dialog[open] .bonus-card[data-mode="bribe"]')
            expect(offer.locator('.primary')).to_be_in_viewport(ratio=0.99)
            expect(offer.locator('.price')).to_be_in_viewport(ratio=0.99)
            page.keyboard.press('Escape')
            expect(page.locator('dialog[open]')).to_have_count(0)
            assert dock.locator('.audio').is_hidden()
            dock.locator('.info').click()
            mute = page.locator('dialog[open] .settings .switch').first
            pressed = mute.get_attribute('aria-pressed')
            mute.press('Enter')
            expect(mute).not_to_have_attribute('aria-pressed', pressed)
            mute.press('Space')
            expect(mute).to_have_attribute('aria-pressed', pressed)
            page.keyboard.press('Escape')
        if width == 436:
            page.screenshot(path=SHOTS / '436-cascade-receipt.png')


def check_refill(page, dock):
    assert page.evaluate('window.survivors.every(Boolean)'), "Surviving symbols were replaced during the refill"
    assert page.evaluate("window.cues.some(([cue, status]) => cue === 'cast_rune' && status === 'playing')")
    assert page.evaluate("window.cues.filter(([cue]) => cue === 'match_glass').length === 1")
    page.evaluate("window.cues.length = 0")
    dock.locator('.cast').click()
    page.wait_for_function("window.__studio.canBet && window.__studio.session.balance.amount === 999000000")
    check_win(dock, None)
    cues = page.evaluate("window.cues.map(([cue]) => cue)")
    assert cues.count('seal_wood') in (1, 2) and 'match_glass' not in cues, cues
    assert 'win_small' not in cues and 'win_nice' not in cues
    assert page.evaluate("window.survivors.length === 1")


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
        page.add_init_script("""
            window.openingMotion = [];
            document.addEventListener('animationstart', event => {
                if (event.target.closest('.startup, .intro')) window.openingMotion.push(event.animationName);
            }, true);
        """)
        page.goto(url)
        page.locator(".intro[open]").wait_for()
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.querySelectorAll('.intro img')).every(img => img.complete && img.naturalWidth)")
        enter = page.locator(".intro .enter")
        assert page.locator(".intro").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        if width < 500:
            entry_top = enter.bounding_box()["y"]
            for tab in page.locator(".exhibits button").all():
                tab.click()
                assert page.locator(".cabinets section:visible").count() == 1
                assert abs(enter.bounding_box()["y"] - entry_top) <= 1, "Entry button moved between tabs"
                assert page.locator(".intro").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        motion = page.evaluate("window.openingMotion")
        assert not motion, f"Unexpected animation before entering the library: {motion}"
        shot("library")
        assert not page.evaluate("window.openingMotion"), "Opening moved before Enter"
        enter.click()
        dock = page.locator(".dock")
        dock.wait_for()
        assert page.locator(".canvas canvas").count() == 1
        king = page.locator('.croakus')
        plate = king.locator('img')
        plate.evaluate('img => img.decode()')
        assert plate.evaluate('img => img.naturalWidth === 500')
        if reduced:
            assert king.locator('canvas:visible').count() == 0
        else:
            rig = king.locator('canvas')
            rig.wait_for()
            pixels = """canvas => {
                const data = canvas.getContext('2d').getImageData(104, 115, 176, 99).data;
                return data.reduce((h, n) => Math.imul(h ^ n, 16777619), 1);
            }"""
            before = rig.evaluate(pixels)
            page.wait_for_timeout(440)
            assert rig.evaluate(pixels) != before, 'The face must animate independently of the chair'
            page.emulate_media(reduced_motion='reduce')
            rig.wait_for(state='hidden')
            page.emulate_media(reduced_motion='no-preference')
            rig.wait_for()
        king.evaluate("""el => {
            window.beats = [];
            new MutationObserver(() => window.beats.push(el.dataset.pose))
                .observe(el, {attributes: true, attributeFilter: ['data-pose']});
        }""")
        bounds = dock.bounding_box()
        assert bounds and bounds["y"] + bounds["height"] <= height + 1
        assert dock.evaluate("""bar => [...bar.querySelectorAll('button')].every(button => {
            const r = button.getBoundingClientRect(), b = bar.getBoundingClientRect();
            return !r.width || (r.left >= b.left - 1 && r.right <= b.right + 1 &&
                r.top >= b.top - 1 && r.bottom <= b.bottom + 1);
        })"""), "A control overflows the dock"

        def check_values():
            assert dock.locator('.label, .amount').evaluate_all("""(nodes, singleLine) => nodes.length >= 4 && nodes.every(el => {
                const text = document.createRange();
                text.selectNodeContents(el);
                const box = el.getBoundingClientRect();
                const ink = text.getBoundingClientRect();
                const line = parseFloat(getComputedStyle(el).lineHeight) || box.height;
                const oneLine = !singleLine || el.clientHeight <= line * 1.35;
                return oneLine && el.scrollWidth <= el.clientWidth + 1 && ink.left >= box.left - 1 && ink.right <= box.right + 1;
            })""", page.viewport_size["width"] >= 390), 'A dock label wrapped, overlapped a control, or truncated an amount'
            petition = dock.locator('.petition-toggle:visible')
            if petition.count():
                assert petition.evaluate("""btn => {
                    const b = btn.getBoundingClientRect();
                    const img = btn.querySelector('img').getBoundingClientRect();
                    return img.width >= 31 && img.top >= b.top - 0.5 && img.bottom <= b.bottom + 0.5;
                }"""), 'Petition scroll icon overflowed or shrank below target size'

        check_win(dock, None)
        check_values()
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
            if not reduced:
                assert page.locator('dialog[open] .bonus-card[data-mode="natural"] .orbit').evaluate("""orbit => {
                    const svg = orbit.querySelector('svg').getBoundingClientRect();
                    const cx = svg.x + svg.width / 2, cy = svg.y + svg.height / 2;
                    return ['.dial', '.counter'].every(sel => {
                        const g = orbit.querySelector(sel);
                        const anims = g ? g.getAnimations() : [];
                        if (!g || !anims.length) return false;
                        const prev = anims[0].currentTime;
                        anims[0].currentTime = 9000;
                        const r = g.getBoundingClientRect();
                        anims[0].currentTime = prev;
                        return Math.hypot((r.x + r.width / 2) - cx, (r.y + r.height / 2) - cy) <= 2;
                    });
                }"""), "Astrolabe rings drifted off center during rotation"
        shot("bonuses")
        page.keyboard.press("Escape")
        page.wait_for_function("() => !document.querySelector('dialog[open]')")
        page.wait_for_function("""() => ['page_turn','cast_rune','match_glass'].every(
            cue => window.__studio.sound.loaded.has(cue))""")
        # Read the public demo's test controller only. Play through the real buttons.
        if height < 500:
            dock.locator('.turbo').click()
            assert dock.locator('.turbo').get_attribute('aria-pressed') == 'true'
        if width == 1440:
            observe_cast(page)
        dock.locator(".cast").click()
        page.wait_for_function("""() => window.__studio.session.status === 'ready' &&
            document.querySelector('.round-announcement').textContent.trim().length > 0""")
        check_win(dock, '$1.00')
        check_values()
        shot("settled")
        beats = page.evaluate('window.beats')
        assert 'cast' in beats and 'match' in beats and 'cheer' not in beats, beats
        if width == 1440:
            audio = dock.locator('.audio')
            for w, h in [(1024, 768), (1536, 730), (1260, 768), (1300, 768), (width, height)]:
                page.set_viewport_size({'width': w, 'height': h})
                page.wait_for_function('([w, h]) => window.__studio.ui.layout?.width === w && '
                                       'window.__studio.ui.layout?.height === h', arg=[w, h])
                assert dock.locator('button:visible').evaluate_all("""buttons => buttons.every(button => {
                    const {width, height} = button.getBoundingClientRect();
                    return Math.min(width, height) >= 34;
                })"""), f'A dock target is smaller than 34px at {w}x{h}'
                if w >= 1260:
                    assert audio.is_visible(), f'Dock sound control is hidden at {w}x{h}'
                    pressed = audio.get_attribute('aria-pressed')
                    assert pressed in ('true', 'false')
                    audio.press('Enter')
                    expect(audio).not_to_have_attribute('aria-pressed', pressed)
                    audio.press('Space')
                    expect(audio).to_have_attribute('aria-pressed', pressed)
                check_values()
                if w == 1536:
                    page.screenshot(path=SHOTS / '1536-settled.png', timeout=12000)
            check_refill(page, dock)
        if width == 390:
            check_stacked_receipt(page, dock)
        if height < 500:
            assert not errors, errors
            print(f'Smoke {width}x{height}: landscape Turbo, cast and neutral match')
            return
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
        page.wait_for_function("window.beats.includes('point')", timeout=35000)
        assert page.evaluate("window.beats.includes('hex')")
        check_values()
        shot('spell')
        if width == 390:
            page.set_viewport_size({'width': 844, 'height': 390})
            page.wait_for_function("document.querySelector('.dock').getBoundingClientRect().bottom <= innerHeight")
            check_values()
            shot('rotated-bonus')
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
                (["--disable-webgl", "--disable-webgpu"], (844, 390, False)),
            ]:
                browser = api.chromium.launch(channel="chrome", args=flags)
                try:
                    check(browser, site, *viewport)
                finally:
                    browser.close()
        server.shutdown()
