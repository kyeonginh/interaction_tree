"""Exercise the published simulator in a touch-enabled phone viewport."""
import argparse
import shutil

from playwright.sync_api import expect, sync_playwright


def snapshot(canvas, area):
    return canvas.evaluate("""(canvas, [x, y, width, height]) => {
      const image = document.createElement('canvas');
      image.width = width;
      image.height = height;
      image.getContext('2d').drawImage(canvas, x, y, width, height, 0, 0, width, height);
      return image.toDataURL();
    }""", area)


def mean_luminance(canvas):
    return canvas.evaluate("""canvas => {
      const {width, height} = canvas;
      const pixels = canvas.getContext('2d').getImageData(0, 0, width, height).data;
      const linear = Array.from({length: 256}, (_, i) => {
        const v = i / 255;
        return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
      });
      let total = 0, samples = 0;
      for (let y = 0; y < height; y += 4) for (let x = 0; x < width; x += 4) {
        const i = 4 * (y * width + x);
        total += .2126*linear[pixels[i]] + .7152*linear[pixels[i+1]] + .0722*linear[pixels[i+2]];
        samples++;
      }
      return total / samples;
    }""")


def check(url):
    with sync_playwright() as runner:
        browser = runner.chromium.launch(
            executable_path=shutil.which('google-chrome') or shutil.which('chromium'))
        page = browser.new_page(viewport={'width': 390, 'height': 844}, has_touch=True,
                                is_mobile=True, device_scale_factor=2, reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        response = page.goto(url)
        assert response and response.ok
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        canvas = page.locator('#town')
        page.locator('#guests').fill('400')
        sales = page.locator('#sales')
        add = page.get_by_role('button', name='구매 +1건')
        expect(sales).to_have_attribute('max', '400')
        block = [640, 470, 340, 200]
        crown = [795, 260, 36, 40]
        # This walking patch faces a first-purchase storefront in the fixed camera.
        paving = [702, 584, 5, 5]
        page.wait_for_function("document.querySelector('#guests-value').textContent === '400명'")
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        unlit_paving = snapshot(canvas, paving)
        before = snapshot(canvas, block)
        add.tap()
        expect(page.locator('#sales-value')).to_have_text('1건')
        expect(sales).to_have_value('1')
        page.wait_for_timeout(100)
        assert snapshot(canvas, block) != before, 'First purchase should light the plaza block'
        assert snapshot(canvas, paving) != unlit_paving, 'Storefront light must reach the walking surface'
        sales.fill('399')
        add.tap()
        expect(sales).to_have_value('400')
        expect(add).to_be_disabled()
        sales.fill('200')
        expect(add).to_be_enabled()
        # Tap the physical right end of the range using phone coordinates.
        bounds = sales.bounding_box()
        page.touchscreen.tap(bounds['x'] + bounds['width'] - 1, bounds['y'] + bounds['height']/2)
        expect(sales).to_have_value('400')
        page.wait_for_timeout(100)
        # The first recorded change was the guest slider. Early replay should
        # show the unlit village, then restore the exact live view on exit.
        settled = snapshot(canvas, block)
        page.reload()
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        expect(sales).to_have_value('400')
        ending = page.locator('#ending')
        ending.fill('3')
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        assert snapshot(canvas, block) != settled
        expect(sales).to_have_value('400')
        ending.fill('0')
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        assert snapshot(canvas, block) == settled
        before_ending = snapshot(canvas, crown)
        ending.fill('54')
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        lit_crown = snapshot(canvas, crown)
        assert lit_crown != before_ending, 'The star should light up at the treetop'
        overhead = [810, 134, 26, 26]
        before_lift = snapshot(canvas, overhead)
        ending.fill('59')
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        assert snapshot(canvas, overhead) != before_lift, 'The star should travel above the tree'
        expect(page.locator('#credits')).to_be_hidden()
        page.get_by_role('button', name='트리 엔딩 보기').tap()
        expect(page.locator('#credits')).to_be_visible()
        expect(page.locator('#totals')).to_contain_text('구매 400건')
        assert snapshot(canvas, crown) != lit_crown, 'The star should have left the treetop'
        page.get_by_role('button', name='구매 장면으로').tap()
        expect(page.locator('#credits')).to_be_hidden()
        expect(sales).to_have_value('400')
        # This crop contains only the northwest woodland. A flash on the
        # central tree must not be enough to pass the settled snow check.
        woods = [0, 30, 420, 168]
        gifts = page.locator('#gifts')
        bare = snapshot(canvas, woods)
        opening_light = mean_luminance(canvas)
        page.get_by_role('button', name='기부 +1회').tap()
        expect(page.locator('#gifts-value')).to_have_text('1회')
        for count in (75, 150, 0):
            gifts.fill(str(count))
            page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            forest = snapshot(canvas, woods)
            assert .85 < mean_luminance(canvas)/opening_light < 1.15, "Snow exposure drifted"
            if count == 75:
                halfway = forest
                assert halfway != bare
            elif count == 150:
                assert forest not in (bare, halfway)
            else:
                assert forest == bare, 'Moving back to zero should clear the forest'
        page.locator('#reset').tap()
        expect(sales).to_have_value('0')
        expect(sales).to_have_attribute('max', '400')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors, errors
        page.reload()
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        expect(sales).to_have_value('0')
        expect(gifts).to_have_value('0')
        print(f'Passed mobile controls, timeline restore, replay, credits and reset at {page.url}')
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('url')
    check(parser.parse_args().url)
