"""Live Chromium smoke for the integrated field viewer (requires Playwright).

Run against a locally launched GUI and the known cached R-OSSE archive.
This may evaluate the plane on CPU if its disk cache is missing.
"""
import argparse
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",default="http://127.0.0.1:8770")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--timeout-ms",type=int,default=300000)
    a=p.parse_args()
    from playwright.sync_api import sync_playwright
    a.out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch(args=["--enable-webgl","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        try:
            page=b.new_page(viewport={"width":1600,"height":1000})
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(a.base+"/",wait_until="domcontentloaded")
            page.get_by_role("link",name="Acoustic fields",exact=True).click()
            page.locator("#search").fill("031aef8567aa")
            page.locator("#results button").first.click(timeout=a.timeout_ms)
            frame=page.frame_locator("#frame")
            status=frame.locator("#status")
            status.filter(has_text="Surface pressure").wait_for(timeout=a.timeout_ms)
            print("NAVIGATION AND SURFACE PASS",flush=True)
            page.locator("#toggle").click()
            assert page.locator("aside").is_hidden()
            frame.locator("#mode").select_option("spl")
            status.filter(has_text="valid field samples").wait_for(timeout=a.timeout_ms)
            print("INITIAL",status.inner_text(),flush=True)
            frame.locator("#angle").evaluate("(e)=>{e.value=180;e.dispatchEvent(new Event('input'));e.dispatchEvent(new Event('change'))}")
            status.filter(has_text="symmetry").wait_for(timeout=a.timeout_ms)
            print("ROTATION",status.inner_text(),flush=True)
            page.screenshot(path=str(a.out/"full_symmetric.png"))
            frame.locator("#mode").select_option("surface-instant")
            status.filter(has_text="Surface pressure").wait_for(timeout=a.timeout_ms)
            frame.locator("#play").click()
            page.wait_for_timeout(400)
            print("ANIMATION AND COLLAPSE PASS",errors,flush=True)
            assert not errors
        finally:
            b.close()


if __name__=="__main__":
    main()
