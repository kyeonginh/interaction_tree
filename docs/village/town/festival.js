// Fixed-camera lights are attached to their original 3D fixture and eave positions.
const stamps = ['#fff0bd', '#ffcb83', '#fff9dd', '#ffe5ab'].map(color => {
  const stamp = document.createElement('canvas');
  stamp.width = stamp.height = 48;
  const ctx = stamp.getContext('2d');
  const halo = ctx.createRadialGradient(24, 24, 0, 24, 24, 24);
  halo.addColorStop(0, color);
  halo.addColorStop(.17, color + 'e8');
  halo.addColorStop(.36, '#ffbc6449');
  halo.addColorStop(.72, '#ffb76113');
  halo.addColorStop(1, '#ffac4800');
  ctx.fillStyle = halo;
  ctx.fillRect(0, 0, 48, 48);
  return stamp;
});

function bulb(ctx, x, y, radius, color) {
  ctx.drawImage(stamps[color], x-radius, y-radius, radius*2, radius*2);
}

function brightness(sales, step) {
  return Math.min(1, Math.max(0, sales-step+1));
}

export function streetLights(town, festival) {
  const layer = document.createElement('canvas');
  layer.width = town.width;
  layer.height = town.height;
  const brush = layer.getContext('2d');
  let lastLevel;
  return function draw(ctx, sales) {
    if (sales <= 0) return;
    if (sales !== lastLevel) {
      brush.clearRect(0, 0, layer.width, layer.height);
      for (const section of festival.decorations) {
        const amount = brightness(sales, section.step);
        if (!amount) continue;
        brush.globalAlpha = amount;
        if (section.wire) {
          brush.strokeStyle = '#bd914fa0';
          brush.lineWidth = .95;
          brush.beginPath();
          const [first, ...rest] = section.wire;
          brush.moveTo(...first);
          for (const point of rest) brush.lineTo(...point);
          brush.stroke();
        } else {
          for (const [x, y, size, type] of section.pts) {
            bulb(brush, x, y, 3.6+size*3.3, type === 6 ? 1 : type === 7 ? 2 : 0);
          }
        }
      }
      town.lamps.forEach(({bulb: [x, y]}, i) => {
        const amount = brightness(sales, festival.lampSteps[i]);
        if (!amount) return;
        brush.globalAlpha = amount;
        bulb(brush, x, y, 9, 0);
        brush.fillStyle = '#fff0c2';
        brush.fillRect(x-1.3, y-1.45, 2.6, 2.9);
      });
      brush.globalAlpha = 1;
      lastLevel = sales;
    }
    ctx.drawImage(layer, 0, 0);
  };
}

export function buildingLights(ctx, glow, building, params, sales, drop) {
  const amount = brightness(sales, building.step);
  if (!amount) return;
  ctx.save();
  ctx.globalAlpha = amount;
  ctx.globalCompositeOperation = 'lighter';
  ctx.drawImage(glow, ...params);
  ctx.restore();
  if (!building.eave) return;
  const trim = brightness(sales, building.eave.step);
  if (!trim) return;
  ctx.globalAlpha = trim;
  building.eave.pts.forEach(([x, y], i) => bulb(ctx, x, y-drop, 4, (i+building.index)%3));
  ctx.globalAlpha = 1;
}
