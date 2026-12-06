"""Build two deterministic admission sequences with the same connected street plan."""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE.parents[1]/'docs/village/assets/venues/manifest.json').read_text())
offsets = manifest['modelPlacement']['roadOffsetByQuarterTurn']
groups = {}
for venue in manifest['venues']:
    groups.setdefault(venue['category'], []).append(venue['id'])

# Six-cell neighborhoods share perimeter streets. Inside, a shorter lane bends
# towards a different boundary in each district. The stage occupies the center.
def transform(x,y,turn):
    for _ in range(turn):
        x,y=6-y,x
    return x,y

def distance(cell):
    x,y=cell
    return math.hypot((x-y)/.96,x+y)

districts=sorted(((x,y) for x in range(-5,6) for y in range(-5,6)),key=lambda p:(distance(p),p))
roads=set()
front=[]
rear=[]
for district_index,(gx,gy) in enumerate(districts):
    ox,oy=gx*6-3,gy*6-3
    local={(x,y) for x in range(7) for y in range(7) if x in (0,6) or y in (0,6)}
    if district_index==0:
        local.update((x,y) for x in range(1,6) for y in range(1,6))
    else:
        turn=(gx+2*gy)%4
        local.update(transform(x,y,turn) for x,y in [(1,3),(2,3),(3,3),(3,4),(3,5)])
    roads.update((ox+x,oy+y) for x,y in local)
    for x in range(1,6):
        for y in range(1,6):
            if (x,y) in local:continue
            options=[i for i,(dx,dy) in enumerate(offsets) if (x+dx,y+dy) in local]
            if not options:continue
            options.sort(key=lambda i:(i>1,(i+gx+gy)%2))
            q=options[0]
            item=(ox+x,oy+y,q)
            (front if q<2 else rear).append(item)
    if len(front)>=360 and len(rear)>=40:break

def sort_slots(items):
    return sorted(items,key=lambda s:(distance(s[:2])+.65*math.sin(s[0]*14+s[1]*8),s))
front=iter(sort_slots(front))
rear=iter(sort_slots(rear))
seats=[next(rear if i%10==9 else front) for i in range(400)]
assert len({s[:2] for s in seats})==400
assert all((x+offsets[q][0],y+offsets[q][1]) in roads and (x,y) not in roads for x,y,q in seats)
# Check that patrons could reach every frontage from the common square.
pending=[(0,0)]
seen=set(pending)
while pending:
    x,y=pending.pop()
    for dx,dy in offsets:
        p=x+dx,y+dy
        if p in roads and p not in seen:
            pending.append(p)
            seen.add(p)
assert seen==roads

plans={}
for scenario in ['mixed','market']:
    rng=random.Random(71)
    model_bags={category:[] for category in groups}
    admissions=[]
    for start in range(0,400,20):
        # Two rear-facing sites per batch are reserved for homes and gardens.
        batch=(['노점']*5+['동네 상점']*5+['겨울 가정집']*4+['겨울 정원']*4 if scenario=='mixed'
               else ['노점']*16+['동네 상점']*2)
        rng.shuffle(batch)
        near=['겨울 가정집','겨울 정원']
        rng.shuffle(near)
        for i,(x,y,q) in enumerate(seats[start:start+20]):
            kind=near.pop() if q>=2 else batch.pop()
            if not model_bags[kind]:
                model_bags[kind]=list(groups[kind])
                rng.shuffle(model_bags[kind])
            admissions.append(dict(col=x,row=y,quarterTurn=q,venue=model_bags[kind].pop(),category=kind))
    # Cycle within each shape so all 96 combinations appear in the mixed preview.
    # An independent RNG preserves the existing venue and road assignments.
    colors = [scheme['id'] for scheme in manifest['colorways']]
    paint_rng = random.Random(96)
    bags = {}
    for guest in admissions:
        bag = bags.setdefault(guest['venue'], [])
        if not bag:
            bag.extend(colors)
            paint_rng.shuffle(bag)
        guest['colorway'] = bag.pop()
    plans[scenario]=admissions
result=dict(districts=districts[:district_index+1],roads=sorted(roads),stage=[0,0],admissions=plans)
(HERE/'layout.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
print(len(roads),'road/plaza cells',len(seats),'placements')
