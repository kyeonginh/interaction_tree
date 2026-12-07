"""Check the star flight and credit roll on the 16:9 wall view."""
import argparse
import shutil

from playwright.sync_api import expect, sync_playwright


def check(url):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        for control, value in [('guests', 400), ('sales', 295), ('gifts', 123)]:
            page.locator('#'+control).fill(str(value))
        page.locator('#expand').click()
        expect(page.locator('#stage')).to_have_class('expanded')

        seek = page.get_by_role('slider', name='엔딩 재생 위치')
        play = page.get_by_role('button', name='엔딩 재생')
        pause = page.get_by_role('button', name='엔딩 일시정지')
        # Scrub the actual wall player, both while paused and while playing.
        page.mouse.move(400, 950)
        seek.fill('12')
        expect(play).to_be_enabled()
        expect(page.locator('#ending-time')).to_have_text('0:12')
        expect(page.locator('#street-camera')).to_be_visible(timeout=20000)
        seek.press('End')
        expect(page.locator('#ending-time')).to_have_text('0:42')
        seek.press('Home')
        expect(page.locator('#ending-time')).to_have_text('0:00')
        play.click()
        bounds = seek.bounding_box()
        y = bounds['y'] + bounds['height']/2
        page.mouse.move(bounds['x']+8,y)
        page.mouse.down()
        page.mouse.move(bounds['x']+bounds['width']*.65,y,steps=4)
        page.mouse.up()
        expect(pause).to_be_enabled()
        pause.click()
        seek.fill('29.4')
        expect(page.locator('#street-camera')).to_be_hidden()
        def star_frame(style):
            page.select_option('#star-style',style)
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
            return page.locator('#town').evaluate("c=>c.toDataURL()")
        assert star_frame('meteor') != star_frame('pixel')
        expect(page.locator('#ending-time')).to_have_text('0:29')
        page.locator('#stop-ending').click()

        page.clock.install()
        page.locator('#play-ending').evaluate('button=>button.click()')

        def lit_pixels():
            return page.locator('#town').evaluate("""canvas => {
              const ctx = canvas.getContext('2d');
              const {data} = ctx.getImageData(0,0,canvas.width,canvas.height);
              let lamps = 0;
              for(let i=0;i<data.length;i+=4) if(data[i]>150 && data[i+1]>110) lamps++;
              return lamps;
            }""")

        page.clock.fast_forward(25500)
        village = lit_pixels()
        assert village > 500, "The wide finale should show the lit town"
        page.clock.fast_forward(5700)
        assert lit_pixels() < village*.05, 'Town must leave the frame before credits'
        for label in ('총 입장 인원 400명', '총 구매 295건', '총 기부 123회'):
            expect(page.locator('#totals')).to_contain_text(label)
        positions = []
        for milliseconds in (100, 3200, 4000, 3500):
            page.clock.fast_forward(milliseconds)
            positions.append(page.locator('.roll').bounding_box())
        assert all(a['y'] > b['y'] for a,b in zip(positions, positions[1:]))
        assert positions[0]['y'] > 850 and positions[-1]['y']+positions[-1]['height'] <= 1
        assert not errors, errors
        browser.close()
        print('Passed 1920×1080 sky ascent, live totals and upward credit roll')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    check(parser.parse_args().url)
