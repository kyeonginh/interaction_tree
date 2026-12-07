const storageKey = 'winter-village.timeline.v1';
const limits = {guests:400, sales:300, gifts:Number.MAX_SAFE_INTEGER};
const empty = {guests:0, sales:0, gifts:0};

export function villageHistory() {
  let records = [];
  let latest = {...empty};
  function append(key, value, at) {
    latest = {...latest, [key]:value};
    records.push([key, value, at]);
  }
  try {
    const saved = JSON.parse(sessionStorage.getItem(storageKey) || '[]');
    if (Array.isArray(saved)) for (const row of saved) {
      if (!Array.isArray(row)) continue;
      const [key,value,at] = row;
      if (Object.hasOwn(limits,key) && Number.isSafeInteger(value) && value >= 0 &&
          (value <= limits[key] || (key==='sales' && value<=400)) && Number.isFinite(at)) {
        const bounded=Math.min(value,limits[key]);
        if(bounded!==latest[key]) append(key,bounded,at);
      }
    }
  } catch { /* Storage may be unavailable in private or embedded browsers. */ }
  function persist() {
    try { sessionStorage.setItem(storageKey, JSON.stringify(records)); } catch { /* Keep recording in memory. */ }
  }
  return {
    get latest() { return latest; },
    record(key,value) {
      if (latest[key] === value) return;
      append(key,value,Date.now());
      persist();
    },
    clear() {
      records = []; latest = {...empty}; persist();
    },
  };
}
