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
        for control, value in [('guests', 400), ('sales', 345), ('gifts', 123)]:
            page.locator('#'+control).fill(str(value))
        page.locator('#expand').click()
        expect(page.locator('#stage')).to_have_class('expanded')

        def seek(percent):
            page.locator('#ending').evaluate("""(slider, value) => {
              slider.value = value;
              slider.dispatchEvent(new Event('input'));
            }""", percent)
            page.evaluate('() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))')

        def horizon():
            return page.locator('#town').evaluate("""canvas => {
              const ctx = canvas.getContext('2d');
              const {data} = ctx.getImageData(0,canvas.height-80,canvas.width,80);
              let lamps = 0;
              for(let i=0;i<data.length;i+=4) if(data[i]>150 && data[i+1]>110) lamps++;
              return lamps;
            }""")

        seek(53)
        village = horizon()
        seek(71)
        assert horizon() < village*.05, 'Town must leave the frame before credits'
        for label in ('총 입장 인원 400명', '총 구매 345건', '총 기부 123회'):
            expect(page.locator('#totals')).to_contain_text(label)
        positions = []
        for percent in (72, 84, 96, 100):
            seek(percent)
            positions.append(page.locator('.roll').bounding_box())
        assert all(a['y'] > b['y'] for a,b in zip(positions, positions[1:]))
        assert positions[0]['y'] > 900 and positions[-1]['y']+positions[-1]['height'] <= 1
        assert not errors, errors
        browser.close()
        print('Passed 1920×1080 sky ascent, live totals and upward credit roll')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url')
    check(parser.parse_args().url)
