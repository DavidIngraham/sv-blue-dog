"""Exercise the controller page against mocked HTTP responses in headless Chrome."""

from pathlib import Path
from urllib.parse import parse_qs

from playwright.sync_api import sync_playwright


def main():
    """Test mobile fit, commanded angle, interlock flow, and CSV affordance."""
    src = Path(__file__).resolve().with_name("panel.html")
    root = src.parents[2]
    dest = root / "build/analysis/flowstand"
    dest.mkdir(parents=True, exist_ok=True)
    state = dict(
        mode="Idle",
        why="Boot",
        live=0,
        ready=1,
        enabled=1,
        cap=240,
        tick=50,
        elapsed=0,
        slot=0,
        out=0,
        stage=0,
        good=0,
        runs=0,
        rows=0,
        cal="No calibration this boot",
        manual=0,
    )
    ops = []

    def route(req):
        if req.request.url.endswith("/status"):
            req.fulfill(json=state)
        elif req.request.url.endswith("/action"):
            assert req.request.headers["x-stand"] == "local"
            fields = parse_qs(req.request.post_data)
            op = fields["op"][0]
            ops.append(op)
            if op == "arm":
                state.update(mode="Armed", elapsed=2200)
            elif op == "start":
                assert fields["angle"] == ["240"] and fields["manual"] == ["1"]
                state.update(
                    mode="Record",
                    slot=3,
                    out=60,
                    runs=1,
                    manual=1,
                    lastAngle=240,
                    rows=3,
                )
            elif op == "stop":
                state.update(mode="Idle", why="Stopped", out=0)
            elif op == "reference":
                assert fields["speed"] == ["350"] and fields["direction"] == ["125"]
                state.update(saved=1)
            req.fulfill(body="OK")
        else:
            req.fulfill(path=src, content_type="text/html")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", route)
        page.goto("http://stand.test/")
        page.get_by_text("ESC pin disabled").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert page.locator("#arm").is_disabled()
        page.click("#next")
        page.check("#safe")
        page.click("#arm")
        page.click("#start")
        page.get_by_text("Record", exact=True).wait_for()
        page.click("#stop")
        page.get_by_text("Stopped", exact=True).wait_for()
        page.fill("#speed", "3.50")
        page.fill("#direction", "12.5")
        page.click("#save")
        page.get_by_text("saved", exact=False).wait_for()
        assert page.locator("#csv").is_visible() and "beat" in ops
        page.set_viewport_size({"width": 990, "height": 910})
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=dest / "panel.png", full_page=True)
        assert not errors, errors
        browser.close()
    print(ops)


if __name__ == "__main__":
    main()
