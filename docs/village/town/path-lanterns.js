// One strip follows each real road segment. Their feathered ends meet at junctions.
const spill = document.createElement('canvas');
spill.width = 96;
spill.height = 64;
const pigment = spill.getContext('2d');
pigment.scale(48, 32);
const falloff = pigment.createRadialGradient(1, 1, 0, 1, 1, 1);
falloff.addColorStop(0, '#ffbd7470');
falloff.addColorStop(.36, '#f9b77160');
falloff.addColorStop(.72, '#d99c5840');
falloff.addColorStop(1, '#ce945500');
pigment.fillStyle = falloff;
pigment.fillRect(0, 0, 2, 2);

export function pathLanterns(town, pavement) {
  const roads = new Map(town.roads.map(road => [String(road.cell), road]));
  const [ox, oy] = roads.get('0,0').p;
  const [xx, xy] = roads.get('1,0').p;
  const [yx, yy] = roads.get('0,1').p;
  const directions = [[1, 0, xx-ox, xy-oy, yx-ox, yy-oy],
                      [0, 1, yx-ox, yy-oy, xx-ox, xy-oy]];
  const floor = document.createElement('canvas');
  floor.width = town.width;
  floor.height = town.height;
  const light = floor.getContext('2d');
  light.drawImage(pavement, 0, 0);
  const visible = light.getImageData(0, 0, floor.width, floor.height).data;
  light.clearRect(0, 0, floor.width, floor.height);

  const segments = [];
  const fixtures = [];
  for (const {cell: [x,y], p: [px,py], level} of town.roads) {
    if (maxRadius(x,y) < 3 || level === undefined) continue;
    for (const [dx,dy,tx,ty,nx,ny] of directions) {
      const next = roads.get(String([x+dx,y+dy]));
      if (!next || maxRadius(x+dx,y+dy) < 3) continue;
      const lane = dx ? y : x;
      const along = dx ? x : y;
      // The lamps share one verge on each short block, leaving the opposite side open.
      const side = (lane + Math.floor(along/6)) % 2 ? 1 : -1;
      const sx = px+.5*tx, sy = py+.5*ty;
      const start = Math.max(1, (Math.min(level, next.level)-3)*8 + 1);
      const transform = [tx, ty, nx*side, ny*side, sx, sy];
      segments.push({start, transform});
      if ((along+lane)%3 === 0) {
        const x = sx+.39*side*nx, y = sy+.39*side*ny;
        const pixel = Math.round(y)*floor.width + Math.round(x);
        if (visible[4*pixel+3] > 210) fixtures.push({start, x, y});
      }
    }
  }

  let previous;
  return {
    ground(ctx, sales) {
      if (!sales) return;
      if (sales !== previous) {
        light.clearRect(0, 0, floor.width, floor.height);
        for (const {start, transform} of segments) {
          const amount = fade(sales, start);
          if (!amount) continue;
          light.setTransform(...transform);
          light.globalAlpha = .36 * amount;
          light.drawImage(spill, -1.10, -.62, 2.20, 1.47);
        }
        for (const f of fixtures) {
          const amount = fade(sales, f.start);
          if (!amount) continue;
          light.setTransform(1,0,0,1,f.x,f.y);
          light.globalAlpha = .66 * amount;
          light.drawImage(spill,-15,-6,30,13);
        }
        light.resetTransform();
        light.globalAlpha = 1;
        light.globalCompositeOperation = 'destination-in';
        light.drawImage(pavement,0,0);
        light.globalCompositeOperation = 'source-over';
        previous = sales;
      }
      ctx.save();
      ctx.globalCompositeOperation = 'screen';
      ctx.drawImage(floor,0,0);
      ctx.restore();
    },
    lanterns(ctx, sales) {
      ctx.save();
      for (const {x,y,start} of fixtures) {
        const amount = fade(sales, start);
        if (!amount) continue;
        ctx.globalAlpha = amount;
        ctx.fillStyle = '#42362e';
        ctx.fillRect(x-1.8,y-4.6,3.6,4.6);
        ctx.fillStyle = '#ffd796';
        ctx.fillRect(x-1.45,y-4.0,2.9,2.6);
        ctx.fillStyle = '#fff0c6';
        ctx.fillRect(x-.9,y-3.8,1.5,1.5);
      }
      ctx.restore();
    }
  };
}

function maxRadius(x,y) { return Math.max(Math.abs(x),Math.abs(y)); }
function fade(sales,start) { return Math.max(0, Math.min(1,(sales-start+1)/8)); }
