import json, math, sys, collections
o=json.load(open(sys.argv[1]))['elements']
def dp(pts,eps):
    if len(pts)<3: return pts
    a,b=pts[0],pts[-1]; dmax=0; idx=0
    ax,ay=a; bx,by=b; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy) or 1e-12
    for i in range(1,len(pts)-1):
        px,py=pts[i]; d=abs(dy*px-dx*py+bx*ay-by*ax)/L
        if d>dmax: dmax=d; idx=i
    if dmax>eps: return dp(pts[:idx+1],eps)[:-1]+dp(pts[idx:],eps)
    return [a,b]
def area(p):
    return abs(sum(p[i][0]*p[i-1][1]-p[i-1][0]*p[i][1] for i in range(len(p))))/2
out=collections.defaultdict(list); stations={}
for e in o:
    t=e.get('tags',{})
    if e['type']=='node':
        if t.get('name'): stations[t['name']]=[round(e['lon'],5),round(e['lat'],5)]
        continue
    geoms=[]
    if e['type']=='way' and 'geometry' in e: geoms=[e['geometry']]
    elif e['type']=='relation': geoms=[m['geometry'] for m in e.get('members',[]) if m.get('role')=='outer' and 'geometry' in m]
    for g in geoms:
        pts=[(p['lon'],p['lat']) for p in g]
        hw=t.get('highway'); k=None; eps=0.00008
        if hw in('motorway','trunk'): k='major'
        elif hw=='primary': k='primary'
        elif hw=='secondary': k='secondary'
        elif t.get('waterway')=='river': k='river'; eps=0.0002
        elif t.get('natural')=='water':
            if area(pts)<4e-6: continue
            k='water'; eps=0.0001
        elif t.get('leisure') in('park','garden') or t.get('landuse')=='forest' or t.get('natural')=='wood':
            if area(pts)<3e-6: continue
            k='park'; eps=0.0001
        elif t.get('railway')=='subway' or (t.get('railway')=='light_rail'): k='metro'; eps=0.0001
        elif t.get('railway')=='rail': k='rail'; eps=0.0001
        if not k: continue
        if len(pts)>4 and pts[0]==pts[-1]:
            h=len(pts)//2; s=dp(pts[:h+1],eps)[:-1]+dp(pts[h:],eps)
        else: s=dp(pts,eps)
        out[k].append([[round(x,5),round(y,5)] for x,y in s])
res={k:v for k,v in out.items()}; res['stations']=stations
for k,v in res.items(): print(k,len(v))
json.dump(res,open(sys.argv[2],'w'),separators=(',',':'))
