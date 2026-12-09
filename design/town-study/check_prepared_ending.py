"""Exercise advance preparation and playback on the projection computer's browser."""
import argparse
import shutil

from playwright.sync_api import expect, sync_playwright


def check(url):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"),
            args=["--enable-unsafe-swiftshader"],
        )
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        for key, value in [("guests", 400), ("sales", 300), ("gifts", 150)]:
            page.locator("#" + key).fill(str(value))
        expect(page.locator(".greeting")).to_have_text("Thank you, everyone")
        brand = page.locator("#ending-brand")
        expect(brand).to_have_value("both")
        prepare = page.locator("#prepare-ending")
        play = page.locator("#play-prepared")
        video = page.locator("#prepared-video")

        prepare.click()
        expect(prepare).to_have_text("준비 취소")
        expect(play).to_be_disabled()
        prepare.click()
        expect(page.locator("#prepare-status")).to_have_text("준비를 취소했어요.")
        prepare.click()
        expect(play).to_be_enabled(timeout=20 * 60 * 1000)
        expect(video).to_be_hidden()
        assert video.evaluate("v => v.paused && Math.abs(v.duration-48)<.05")
        assert video.evaluate("v => [v.videoWidth, v.videoHeight]") == [1280, 720]

        page.reload()
        expect(play).to_be_enabled(timeout=30000)
        expect(brand).to_have_value("both")
        page.context.set_offline(True)
        play.click()
        expect(video).to_be_visible()
        page.wait_for_function("document.querySelector('#prepared-video').currentTime > .25")
        page.evaluate("""() => {
            window.townDraws = 0;
            const ctx = document.querySelector('#town').getContext('2d');
            const draw = ctx.drawImage.bind(ctx);
            ctx.drawImage = (...args) => { window.townDraws++; return draw(...args); };
        }""")
        # Let the actual show finish once at normal speed before testing seeking.
        page.wait_for_function("document.querySelector('#prepared-video').ended", timeout=70000)
        quality = video.evaluate("""v => {
            const quality = v.getVideoPlaybackQuality();
            return {frames: quality.totalVideoFrames, dropped: quality.droppedVideoFrames};
        }""")
        print("Offline projection playback", quality, flush=True)
        assert quality["frames"] > 1000
        # Sample the street, tree and credits in the local file while offline.
        for second in (7, 26, 41):
            video.evaluate("""(v, t) => new Promise(resolve => {
                v.addEventListener('seeked', resolve, {once:true});
                v.currentTime=t;
            })""", second)
            assert video.evaluate("""v => {
                const c=document.createElement('canvas'); c.width=96; c.height=54;
                const ctx=c.getContext('2d'); ctx.drawImage(v,0,0,96,54);
                const p=ctx.getImageData(0,0,96,54).data;
                return p.some((x,i)=>i%4===0 && x>65);
            }""")
        assert page.evaluate("window.townDraws") == 0
        play.click()
        expect(video).to_be_hidden()
        brand.select_option("give-and-groove")
        expect(play).to_be_disabled()
        expect(video).to_be_hidden()
        assert not errors, errors
        browser.close()
        print("Passed complete 48-second film, cache restore, offline playback and invalidation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    check(parser.parse_args().url)
