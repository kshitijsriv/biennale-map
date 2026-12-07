import json, re, html, sys
W='work/'
p=open(W+'payload.txt',encoding='utf-8').read()
pb=p.encode('utf-8')
refs={}
for m in re.finditer(rb'([0-9a-f]{1,4}):T([0-9a-f]+),', pb):
    n=int(m.group(2),16); refs[m.group(1).decode()]=pb[m.end():m.end()+n].decode('utf-8','replace')
D=json.load(open(W+'raw.json')); X={x['id']:x for x in json.load(open(W+'experiences.json'))}
def text(h):
    if not h: return ''
    h=re.sub(r'<(br|/p|/h\d|/li)[^>]*>','\n',h); h=re.sub(r'<li[^>]*>','• ',h)
    h=re.sub(r'<[^>]+>','',h); h=html.unescape(h)
    return re.sub(r'\n\s*\n+','\n\n',h).strip()
FIX={'National Museumm':('National Museum',28.6118,77.2195,'Janpath Road, Rajpath Area, Central Secretariat, New Delhi, Delhi 110011')}
venues={}; events=[]
for e in D['events']:
    r=e['raw']; v=r['venue']
    if v['id'] not in venues:
        name,lat,lng,addr=v['name'],v.get('latitude'),v.get('longitude'),v.get('address')
        approx=False
        if v['name'] in FIX: name,lat,lng,addr=FIX[v['name']]; approx=True
        venues[v['id']]=dict(id=v['id'],name=name,lat=lat,lng=lng,address=addr or '',about=text(v.get('description')),
            reach=[dict(mode=m.get('title'),text=text(m.get('text'))) for m in ((v.get('reach') or {}).get('modes') or [])],
            approx=approx)
    desc=r.get('description') or ''
    if isinstance(desc,str) and desc.startswith('$') and desc[1:] in refs: desc=refs[desc[1:]]
    sess=[dict(date=s['sessionDate'],start=s['startTime'][:5],end=s['endTime'][:5],place=(s.get('place') or {}).get('name')) for s in (r.get('sessions') or [])]
    slots=[dict(start=s['startTime'][:5],end=s['endTime'][:5],days=s.get('daysOfWeek'),frm=s.get('validFrom'),to=s.get('validTo')) for s in (r.get('timeSlots') or []) if s.get('status')=='ACTIVE']
    md=r.get('metadata') or {}
    x=X.get(e['id'])
    cat='Performance' if x else ('International' if e['typeLabel']=='International' else 'Exhibition')
    rng=e['scheduledRanges'] or [{}]
    rs,re_=rng[0].get('start'),rng[-1].get('end')
    occ=set((s['date'],s['date'],s['start'],s['end'],s['place']) for s in sess)
    for s in slots:
        f=s['frm'] or rs; t=s['to'] or (s['frm'] if s['frm'] else re_)
        if f: occ.add((f,t or f,s['start'],s['end'],None))
    occ=sorted(occ)
    events.append(dict(id=e['id'],name=e['name'].strip(),venue=v['id'],cat=cat,occ=[list(o) for o in occ],
        org=(r.get('organiserName') or md.get('organizationName') or (x or {}).get('org') or '').strip(),
        start=min((o[0] for o in occ),default=None),end=max((o[1] for o in occ),default=None),
        price=(e['fromPriceMinor'] or 0)/100 if e.get('fromPriceMinor') is not None else None,
        pass_=r.get('passEligible'),ticketed=r.get('ticketed'),
        artists=md.get('artists') or [],curators=md.get('curators') or [],
        about=text(desc)[:1800],link=r.get('externalLink')))
out=dict(scraped='2026-12-07',source='https://indiabiennale.culture.gov.in/',venues=list(venues.values()),events=events)
json.dump(out,open(W+'events.json','w'),ensure_ascii=False,separators=(',',':'))
import collections
print(len(venues),len(events),collections.Counter(e['cat'] for e in events))
print(sum(1 for e in events if len(e['about'])>300),'full desc')
print([v['name'] for v in venues.values() if v['lat'] is None])
print(sum(len(e['occ']) for e in events),'occ'); print(json.dumps(events[-1],ensure_ascii=False)[:1200])
