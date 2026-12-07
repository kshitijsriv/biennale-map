"""Build buses.json from the Delhi bus static GTFS (DTC + DIMTS).

For every venue: the bus stops within WALK metres and the routes that call there
(from stop_times), with each route's full shape (shapes.txt), its terminals and
how many trips a day it runs.

usage: python3 buses_gtfs.py events.json <gtfs_dir> out.json
"""
import csv, json, math, re, sys
from collections import Counter, defaultdict

WALK = 1000  # metres; big venues (gardens, forts) have pins at their centre
ev_path, G, out_path = sys.argv[1:4]
D = json.load(open(ev_path))


def rows(name):
    with open(f'{G}/{name}', newline='', encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)


def hav(a, b, c, d):
    p = math.pi / 180
    x = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742000 * math.asin(math.sqrt(x))


def dp(pts, eps):
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1e-12
    i, dmax = 0, 0
    for k in range(1, len(pts) - 1):
        d = abs(dy * pts[k][0] - dx * pts[k][1] + bx * ay - by * ax) / L
        if d > dmax:
            i, dmax = k, d
    return dp(pts[:i + 1], eps)[:-1] + dp(pts[i:], eps) if dmax > eps else [pts[0], pts[-1]]


public = lambda s: re.sub(r'(UP|DOWN|DN)$', '', s.strip(), flags=re.I) or s.strip()

# stops near each venue
stops = {r['stop_id']: r for r in rows('stops.txt')}
near = {}  # stop_id -> [(venue_id, metres)]
for v in D['venues']:
    for sid, s in stops.items():
        m = hav(v['lat'], v['lng'], float(s['stop_lat']), float(s['stop_lon']))
        if m <= WALK:
            near.setdefault(sid, []).append((v['id'], round(m)))

routes = {r['route_id']: r for r in rows('routes.txt')}
trips = {r['trip_id']: r for r in rows('trips.txt')}
trips_per_route = Counter(t['route_id'] for t in trips.values())

# which trips call at venue stops; and terminals of every trip we care about
stop_trips = defaultdict(set)
for r in rows('stop_times.txt'):
    if r['stop_id'] in near:
        stop_trips[r['stop_id']].add(r['trip_id'])
stop_routes = {sid: {trips[t]['route_id'] for t in ts if t in trips} for sid, ts in stop_trips.items()}
used_rids = set().union(*stop_routes.values()) if stop_routes else set()

# representative shape per GTFS route (direction): its most common shape_id
shape_of = {}
for rid in used_rids:
    c = Counter(t['shape_id'] for t in trips.values() if t['route_id'] == rid and t['shape_id'])
    if c:
        shape_of[rid] = c.most_common(1)[0][0]
want = set(shape_of.values())
pts = defaultdict(list)
for r in rows('shapes.txt'):
    if r['shape_id'] in want:
        pts[r['shape_id']].append((int(r['shape_pt_sequence']), float(r['shape_pt_lon']), float(r['shape_pt_lat'])))

inbox = lambda x, y: 76.95 < x < 77.45 and 28.40 < y < 28.80
out_routes = {}
for rid in used_rids:
    R = routes[rid]
    ref = public(R['route_short_name'] or R['route_long_name'])
    o = out_routes.setdefault(ref, dict(desc=[], trips=0, lines=[]))
    if R.get('route_desc') and R['route_desc'] not in o['desc']:
        o['desc'].append(R['route_desc'].strip())
    o['trips'] += trips_per_route[rid]
    sh = sorted(pts.get(shape_of.get(rid), []))
    seg, cur = [], []
    for _, x, y in sh:
        if inbox(x, y):
            cur.append((x, y))
        elif cur:
            seg.append(cur); cur = []
    if cur:
        seg.append(cur)
    for s in seg:
        if len(s) > 1:
            o['lines'].append([[round(x, 5), round(y, 5)] for x, y in dp(s, 0.00005)])

venues = {}
for v in D['venues']:
    lst = {}
    for sid, vs in near.items():
        for vid, m in vs:
            if vid != v['id'] or not stop_routes.get(sid):
                continue
            s = stops[sid]
            name = s['stop_name'].strip()
            refs = {public(routes[r]['route_short_name'] or routes[r]['route_long_name']) for r in stop_routes[sid]}
            e = lst.setdefault(name, dict(name=name, lat=round(float(s['stop_lat']), 5), lng=round(float(s['stop_lon']), 5), m=m, routes=set()))
            e['routes'] |= refs
            if m < e['m']:
                e.update(lat=round(float(s['stop_lat']), 5), lng=round(float(s['stop_lon']), 5), m=m)
    # nearest first; a further stop is kept only if it adds routes the nearer ones lack
    st, have = [], set()
    for e in sorted(lst.values(), key=lambda e: e['m']):
        if (e['m'] <= 550 or e['routes'] - have) and len(st) < 8:
            st.append(e); have |= e['routes']
    for e in st:
        e['routes'] = sorted(e['routes'], key=lambda x: (len(x), x))
    venues[v['id']] = st

keep = {r for st in venues.values() for e in st for r in e['routes']}
json.dump(dict(source='Delhi bus static GTFS (DTC + DIMTS), feed v32',
               routes={k: v for k, v in out_routes.items() if k in keep}, venues=venues),
          open(out_path, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(keep), 'routes;', {v['name']: (len(venues[v['id']]), len({r for e in venues[v['id']] for r in e['routes']})) for v in D['venues']})
