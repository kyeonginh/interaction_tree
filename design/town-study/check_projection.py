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
        title = 'Give & Groove - interaction wall'
        expect(page).to_have_title(title)
        expect(page.get_by_role('heading', level=1)).to_have_text(title)
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        for control, value in [('guests', 400), ('sales', 295), ('gifts', 123)]:
            page.locator('#'+control).fill(str(value))
        page.locator('#expand').click()
        expect(page.locator('#stage')).to_contain_class('expanded')

        seek = page.get_by_role('slider', name='엔딩 재생 위치')
        play = page.get_by_role('button', name='엔딩 재생')
        pause = page.get_by_role('button', name='엔딩 일시정지')
        # Scrub the actual wall player, both while paused and while playing.
        page.mouse.move(400, 950)
        seek.hover()
        page.wait_for_timeout(2800)
        expect(page.locator('.ending-player')).to_have_css('opacity','1')
        box=seek.bounding_box()
        def hover_sweep():
            for fraction in (.85,.2,.67):
                page.mouse.move(box['x']+box['width']*fraction,box['y']+box['height']/2,steps=5)
        hover_sweep()
        assert seek.input_value()=='0'
        page.mouse.click(box['x'],150)
        hover_sweep()
        expect(page.locator('.ending-player')).to_have_css('opacity','0')
        page.mouse.click(box['x'],150)
        expect(page.locator('.ending-player')).to_have_css('opacity','1')
        seek.fill('10')
        expect(play).to_be_enabled()
        expect(page.locator('#ending-time')).to_have_text('0:10')
        expect(page.locator('#street-camera')).to_be_visible(timeout=20000)
        # Keep the light and camera route inside the actual street footprint.
        geometry = page.evaluate("""async () => {
          const town = await (await fetch('layers/scene.json')).json();
          const {endingRoute} = await import('./ending-route.js');
          const route = endingRoute(town);
          const {drawEndingPaths}=await import('./ending-roads.js');
          const {endingShot}=await import('./ending.js');
          for(const ms of [13500,15600,23600,24600,25599]){
            const shot=endingShot(ms,town,false,route);
            if(shot.burst || shot.flight)throw Error('Top star lit before the arrivals finished');
          }
          const flash=endingShot(26100,town,false,route);
          if(!flash.burst || flash.flight)throw Error('Missing flash at the treetop');
          const stages=[15600,17600,19600,21600,23600].map(t=>endingShot(t,town,false,route));
          if(stages[0].strand!==0 || stages.at(-1).strand!==1 ||
             stages.some((v,i)=>v.laneFade!==0 || (i && v.strand<=stages[i-1].strand)))
            throw Error('Expected one opaque camera and a progressively energised strand');
          for(const [ms,headroom] of [[11800,0],[15600,0],[23600,0],[24600,11.5],[25600,23],[28200,23]]){
            const shot=endingShot(ms,town,false,route);
            const opticalY=(town.tree[1]+.07*(town.tree[1]-town.star[1])+town.star[1]-4-headroom)/2;
            if(Math.abs(shot.focusX-town.tree[0])>.01 || Math.abs(shot.focusY-opticalY)>.01)
              throw Error('The orbit has lost the visual centre of the tree');
          }
          if(stages[0].shade<.75 || stages[0].strand || stages[0].plazaLight || flash.plazaLight<.9)throw Error('Dim the surroundings before the chase');
          const sample=(ms,reduced=false)=>endingShot(ms,town,reduced,route);
          if(!(sample(23600).zoom<sample(15600).zoom && sample(25800).zoom>sample(26800).zoom &&
               sample(25800,true).zoom===sample(23600,true).zoom))
            throw Error('The star release should recoil optically only in the motion-enabled view');
          if(!(sample(23600).shade<sample(24600).shade && sample(24600).shade<sample(25600).shade &&
               [27000,28200,29400,32000].every(t=>sample(t).shade===sample(25600).shade)))
            throw Error('Street exposure must stay dim after the two-second anticipation');
          const {bulbs,bulbBoost,donationBulbs}=await import('./tree-trimmings.js');
          for(const gifts of [0,1,50,150]){
            const count=donationBulbs(gifts);
            for(let i=0;i<bulbs.length;i++){
              if(bulbBoost(i,count,0)!==0 || bulbBoost(i,count,1)!==Number(i<count))
                throw Error('The finale must boost only the existing donation bulbs');
              if(i && bulbBoost(i,count,.5)>bulbBoost(i-1,count,.5))
                throw Error('The upper strand must wait for the lower bulbs');
            }
          }
          const launch=endingShot(30000,town,false,route);
          if(!launch.flight || launch.credits)throw Error('Meteor should precede the credits');
          const canvas=document.createElement('canvas');
          canvas.width=town.width; canvas.height=town.height;
          const ctx=canvas.getContext('2d');
          drawEndingPaths(ctx,route,{seconds:.4,lines:1,burst:0,flight:0});
          const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data;
          const origins=route.paths.map(path=>route.map(path.at(0)));
          const visible=origins.map(()=>0);
          for(let i=3;i<pixels.length;i+=4){
            if(!pixels[i])continue;
            const pixel=(i-3)/4,x=pixel%canvas.width,y=Math.floor(pixel/canvas.width);
            const source=origins.findIndex(p=>Math.hypot(x-p[0],y-p[1])<32);
            if(source<0)throw Error('Early light outside the four starting points');
            visible[source]++;
          }
          if(visible.length!==4 || visible.some(n=>!n))throw Error('Missing starting point');
          const arrivals=[13500,14000,14600,15200,15600].map(ms=>
            route.paths.filter(p=>p.progress(ms)===1).length);
          if(String(arrivals)!=='0,1,2,3,4')throw Error('Lights should arrive separately');
          const streets = town.endingRoads.map(pair => pair.map(route.world));
          function deviation([x,z], [[a,b],[c,d]]) {
            const t = Math.max(0,Math.min(1,((x-a)*(c-a)+(z-b)*(d-b))/((c-a)**2+(d-b)**2)));
            return Math.hypot(x-a-t*(c-a),z-b-t*(d-b));
          }
          const {streetPlan}=await import('./town-plan.js');
          const {residentWalks}=await import('./residents.js');
          const plan=streetPlan(town), walkers=residentWalks(town,route,plan);
          for(const [sales,n] of [[49,0],[50,10],[51,10],[52,11],[100,35],[299,134],[300,135],[50,10],[0,0],[52,11]]){
            walkers.setSales(sales,0);
            for(let time=0;time<180000;time+=1250){
              const crowd=walkers.poses(sales,time,false);
              if(crowd.length!==n)throw Error('Resident threshold '+sales);
              for(const r of crowd){
                if(plan.stepAt(...r.p)>sales ||
                   !streets.some(edge=>deviation([r.x,r.z],edge)<.002))
                  throw Error('Resident left a lit street');
              }
            }
          }
          let worst = 0;
          for (let i=0;i<=500;i++) {
            const p = route.at(route.total*i/500);
            worst = Math.max(worst,Math.min(...streets.map(edge=>deviation(p,edge))));
          }
          const end = route.map(route.at(route.total));
          const turns=route.legs.slice(1).filter((l,i)=>Math.abs(l.dx*route.legs[i].dx+l.dz*route.legs[i].dz)<.005);
          return [worst, Math.hypot(end[0]-town.tree[0],end[1]-town.tree[1]),turns.length];
        }""")
        assert geometry[0] <= .005 and geometry[1] < .01 and geometry[2] >= 4, geometry
        figures = page.evaluate("""performance.getEntriesByType('resource')
            .filter(e=>e.name.endsWith('/duffle.glb') || e.name.endsWith('/longpuffer.glb'))
            .map(e=>e.name.split('/').pop())""")
        assert sorted(figures) == ['duffle.glb', 'longpuffer.glb'], figures
        seek.press('End')
        expect(page.locator('#ending-time')).to_have_text('0:48')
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
        held=seek.input_value()
        hover_sweep()
        assert seek.input_value()==held
        seek.fill('39.4')
        expect(page.locator('#street-camera')).to_be_hidden()
        assert not page.locator('#star-style').count()
        expect(page.locator('#ending-time')).to_have_text('0:39')
        page.locator('#stop-ending').click()

        def seek_frame(seconds):
            seek.fill(f"{seconds:g}")
            page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")

        # Exercise real playback and read the exact presented frame via the same
        # seek bar the operator uses. A clock swap can strand an already queued RAF.
        seek_frame(21)
        page.locator('#play-ending').evaluate('button=>button.click()')
        page.wait_for_function("Number(document.querySelector('#ending-seek').value)>=22")
        pause.evaluate('button=>button.click()')

        def lit_pixels():
            return page.locator('#town').evaluate("""canvas => {
              const ctx = canvas.getContext('2d');
              const {data} = ctx.getImageData(0,0,canvas.width,canvas.height);
              let lamps = 0;
              for(let i=0;i<data.length;i+=4) if(data[i]>150 && data[i+1]>110) lamps++;
              return lamps;
            }""")

        seek_frame(8)
        street = page.locator('#street-camera')
        expect(street).to_be_visible()
        for second in (11.9,13,15.7,19.5,22.5,24.7,28.5,32):
            seek_frame(second)
            expect(street).to_be_hidden()
        seek_frame(13)
        village = lit_pixels()
        assert village > 500, 'The zoomed aerial town should fill the plaza shot'
        for seconds in (2,13,15.8,19,23,28.5,32,35):
            seek_frame(seconds)
            assert page.locator('#weather').evaluate('''c => {
                const pixels=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
                for(let a=3;a<pixels.length;a+=4)if(pixels[a])return false;
                return true;
            }'''), 'The ending should have no falling snow'
        seek_frame(37.4)
        assert lit_pixels() < village*.05, 'Town must leave the frame before credits'
        for label in ('400 guests joined us tonight.', '295 purchases lit up the streets.', '123 donations brought snow to the village.'):
            expect(page.locator('#totals')).to_contain_text(label)
        expect(page.locator(".greeting")).to_have_text("Thank you, everyone")
        seek_frame(43)
        for brand in ("kiss-and-ride", "give-and-groove", "both"):
            page.locator("#ending-brand").select_option(brand)
            logos = page.locator(".credit-logos img:visible")
            names = ["give-and-groove","kiss-and-ride"] if brand == "both" else [brand]
            assert logos.count() == len(names)
            for logo,name in zip(logos.all(),names):
                logo.evaluate("img => img.decode()")
                assert logo.get_attribute("src") == "credits/" + name + ".webp"
                assert logo.bounding_box()["width"] > 200
        positions = []
        for seconds in (34.3, 40.7, 44.7, 48):
            seek_frame(seconds)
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
