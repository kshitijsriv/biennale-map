"""Build buses.json: bus stops within 500 m of each venue and the routes serving them.
usage: buses.py events.json q4.json(stops+route relations) q5.json(route way geometry) out.json"""
import json, math, sys
sys.path.insert(0, '')
ev, rel, geo, out = sys.argv[1:5]
D = json.load(open(ev)); E = json.load(open(rel))['elements']; G = {w['id']: w for w in json.load(open(geo))['elements']}
def dp(pts, eps):
    if len(pts) < 3: return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]; dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy) or 1e-12
    i, dmax = 0, 0
    for k in range(1, len(pts)-1):
        d = abs(dy*pts[k][0]-dx*pts[k][1]+bx*ay-by*ax)/L
        if d > dmax: i, dmax = k, d
    return dp(pts[:i+1], eps)[:-1]+dp(pts[i:], eps) if dmax > eps else [pts[0], pts[-1]]
def hav(a, b, c, d):
    p = math.pi/180; x = math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 12742000*math.asin(math.sqrt(x))
inbox = lambda x, y: 76.95 < x < 77.45 and 28.40 < y < 28.80
stops = {e['id']: e for e in E if e['type'] == 'node'}
rels = [e for e in E if e['type'] == 'relation']
routes, stop_routes = {}, {}
for r in rels:
    t = r['tags']; ref = t.get('ref') or t.get('name')
    for m in r['members']:
        if m['type'] == 'node' and m['ref'] in stops: stop_routes.setdefault(m['ref'], set()).add(ref)
    if ref in routes: continue
    lines, cur = [], []
    for m in r['members']:
        w = G.get(m['ref']) if m['type'] == 'way' else None
        if not w: continue
        pts = [(p['lon'], p['lat']) for p in w['geometry']]
        if cur and pts[-1] == cur[-1]: pts.reverse()
        if cur and pts[0] == cur[-1]: cur += pts[1:]
        elif cur and pts[-1] == cur[0]: cur = pts[:-1]+cur
        else:
            if cur: lines.append(cur)
            cur = pts
    if cur: lines.append(cur)
    clean = []
    for l in lines:
        l = [p for p in l if inbox(*p)]
        if len(l) > 1: clean.append([[round(x, 5), round(y, 5)] for x, y in dp(l, 0.00012)])
    routes[ref] = dict(name=(t.get('name') or '').strip(), frm=t.get('from', ''), to=t.get('to', ''), lines=clean)
venues = {}
for v in D['venues']:
    near = []
    for sid, s in stops.items():
        d = hav(v['lat'], v['lng'], s['lat'], s['lon'])
        if d <= 550 and stop_routes.get(sid):
            near.append(dict(name=s.get('tags', {}).get('name', 'Bus stop'), lat=round(s['lat'], 5), lng=round(s['lon'], 5), m=round(d), routes=sorted(stop_routes[sid], key=lambda x: (len(x), x))))
    near.sort(key=lambda s: s['m'])
    # merge same-named stops (two sides of the road)
    merged = {}
    for s in near:
        k = s['name']
        if k in merged: merged[k]['routes'] = sorted(set(merged[k]['routes']) | set(s['routes']), key=lambda x: (len(x), x))
        else: merged[k] = s
    venues[v['id']] = list(merged.values())[:6]
used = {r for vs in venues.values() for s in vs for r in s['routes']}
json.dump(dict(routes={k: v for k, v in routes.items() if k in used}, venues=venues), open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(used), 'routes;', {D['venues'][i]['name']: len(venues[D['venues'][i]['id']]) for i in range(len(D['venues']))})
