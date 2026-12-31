"""Optional browser regression: pip install playwright; playwright install chromium."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main(executable=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=executable)
        errors = []
        for w,h in [(1360,940), (390,844), (320,720)]:
            p = browser.new_page(viewport={"width":w,"height":h})
            p.on("pageerror",lambda e: errors.append(str(e)))
            p.goto((ROOT/"docs/index.html").as_uri())
            p.get_by_role("link",name="Explore missing-calorie shifts").click()
            assert p.locator("#hr").inner_text()=="0.989"
            p.get_by_role("button",name="+20%").click()
            assert p.locator("#ci").inner_text()=="95% CI: 0.889 to 1.097 (includes 1)."
            p.locator("#shift").press("End")
            assert '64 of 1,880' in p.locator("#caps").inner_text()
            p.locator("#shift").press("Home")
            assert p.locator("#hr").inner_text()=="1.001"
            p.locator("#shift").press("ArrowRight")
            assert p.locator("#shift").input_value()=="-50"
            assert p.locator("#hr").inner_text()=="0.999"
            p.locator("summary").click()
            assert p.locator("tbody tr").count()==13
            assert p.locator("tbody tr.active th").inner_text()=="-50%"
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
            p.get_by_role("navigation").get_by_role("link",name="Launch Studio").click()
            assert p.locator("#estimate").inner_text()=="40.9%"
            p.locator("#method").select_option("Complete cases")
            assert "180 records" in p.locator("#methodnote").inner_text()
            p.get_by_role("link",name="Explore the 13 missing-calorie scenarios").click()
            assert p.locator("#hr").inner_text()=="0.989"
            p.close()
        p = browser.new_page(java_script_enabled=False,viewport={"width":390,"height":844})
        p.goto((ROOT/"docs/sensitivity.html").as_uri());p.locator("summary").click()
        assert p.locator("tbody tr").count()==13 and p.locator("svg circle").count()==13
        assert not errors,errors
        browser.close()
        print("Passed: desktop, 390px, 320px, keyboard, anchors, readouts, table, return navigation, no JS errors, and no-script fallback.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--executable")
    main(p.parse_args().executable)
