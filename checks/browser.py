"""Optional acceptance tests. Run with Playwright and a local Chromium."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        page = browser.new_page(locale="fr-FR")
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(Path("docs/index.html").resolve().as_uri())
        assert not errors, errors
        for width in (1440, 980, 810, 768, 390, 320):
            page.set_viewport_size({"width": width, "height": 900})
            page.wait_for_function("document.querySelector('#plot svg') !== null")
            if os.getenv("CAPTURE"):
                page.screenshot(path=f"out/demo-{width}.png", full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
        for name in ("day.csv", "bundle.json", "sunslot.h"):
            link = page.locator(f'.artifacts a[download="{name}"]')
            expect(link).to_have_attribute("href", name)
            assert link.inner_text().strip()
        assert "Capteur solaire" in page.title()
        meta = page.locator('meta[name="description"]')
        assert "capteur solaire" in meta.get_attribute("content")
        assert "Q-learning" in page.locator(".eyebrow").text_content()
        assert page.locator("#score").inner_text() == "26"
        page.locator("button[data-case=overcast]").click()
        assert page.locator("#score").inner_text() == "10"
        page.locator("#next").click()
        assert page.locator("#score").inner_text() == "9"
        page.locator("#battery").press("End")
        assert page.locator("#charge").inner_text() == "12 / 12"
        page.locator("#lang").click()
        assert page.locator("html").get_attribute("lang") == "en"
        assert "solar sensor" in page.title()
        assert "solar sensor" in meta.get_attribute("content")
        page.locator("#policy").select_option("oracle")
        assert page.locator("#active").inner_text().startswith("Oracle")
        page.locator("#slots button").last.click()
        page.locator("#play").click()
        assert page.locator("#hour").inner_text() == "06:00"
        page.locator("#play").click()
        page.locator("#upload").set_input_files("examples/day.csv")
        expect(page.locator("#day")).to_have_text("CSV")
        page.locator("#upload").set_input_files(
            {"name": "bad.csv", "mimeType": "text/csv", "buffer": b"invalid"})
        expect(page.locator("#notice")).to_contain_text("Invalid CSV")
        page.locator("#reset").click()
        with page.expect_download() as download:
            page.locator("#download").click()
        assert len(download.value.path().read_text().splitlines()) == 121
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
