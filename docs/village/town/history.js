// A stop is a control change, not a frame. Keep its wall-clock time and exact
// counts. Only the film compresses the gaps between stops.
const storageKey = 'winter-village.timeline.v1';
const limits = {guests:400, sales:400, gifts:Number.MAX_SAFE_INTEGER};
const empty = {guests:0, sales:0, gifts:0};

export function villageHistory() {
  let stops = [];
  let records = [];
  let latest = {...empty};
  let duration = 0;
  function append(key, value, at) {
    const before = latest;
    latest = {...before, [key]:value};
    const gap = records.length ? Math.max(0, at-records.at(-1)[2]) : 0;
    const span = Math.sqrt(Math.abs(value-before[key])) + Math.min(3, Math.log1p(gap/1000));
    stops.push({key, before, after:latest, start:duration, span});
    duration += span;
    records.push([key, value, at]);
  }
  try {
    const saved = JSON.parse(sessionStorage.getItem(storageKey) || '[]');
    if (Array.isArray(saved)) for (const row of saved) {
      if (!Array.isArray(row)) continue;
      const [key,value,at] = row;
      if (Object.hasOwn(limits,key) && Number.isSafeInteger(value) && value >= 0 &&
          value <= limits[key] && Number.isFinite(at) && value !== latest[key]) append(key,value,at);
    }
  } catch { /* Storage may be unavailable in private or embedded browsers. */ }
  function persist() {
    try { sessionStorage.setItem(storageKey, JSON.stringify(records)); } catch { /* Keep recording in memory. */ }
  }
  return {
    get latest() { return latest; },
    get hasEvents() { return stops.length > 0; },
    record(key,value) {
      if (latest[key] === value) return;
      append(key,value,Date.now());
      persist();
    },
    clear() {
      records = []; stops = []; duration = 0; latest = {...empty}; persist();
    },
    sample(progress) {
      if (!stops.length || progress >= 1) return latest;
      const time = Math.max(0, progress)*duration;
      let lo = 0, hi = stops.length-1;
      while (lo < hi) {
        const mid = (lo+hi) >>> 1;
        if (stops[mid+1].start <= time) lo = mid+1;
        else hi = mid;
      }
      const {key,before,after,start,span} = stops[lo];
      const f = Math.min(1,(time-start)/span);
      return {...before, [key]:before[key] + (after[key]-before[key])*f,
              growing:after[key]>before[key] ? key : null, phase:f};
    }
  };
}
