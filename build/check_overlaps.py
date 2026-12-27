import re, sys, itertools
s=open(sys.argv[1],encoding='utf-8').read()
for db in re.finditer(r"<dashboard name='([^']+)'>(.*?)</dashboard>", s, re.S):
    name, body = db.group(1), db.group(2)
    zs=[]
    for m in re.finditer(r"<zone floating='true' h='(\d+)' id='(\d+)' w='(\d+)' x='(\d+)' y='(\d+)' ([^>]*)>", body):
        h,i,w,x,y,rest=m.groups(); h,w,x,y=[int(v)*k/100000 for v,k in ((h,960),(w,1400),(x,1400),(y,960))]
        if "type-v2='empty'" in rest: continue
        inner = body[m.end():m.end() + 400]
        kind = re.search(r"name='([^']+)'", rest).group(1) if "name='" in rest else ("blocker" if "clear.png' type-v2='bitmap'" in rest else ("rail" if "bitmap" in rest else ("blocker" if "dashboard-object" in rest and "Image/clear.png</image-path>" in inner else ("button" if "dashboard-object" in rest else "text"))))
        snip = re.sub(r"<[^>]+>","",body[m.end():m.end()+400])[:40] if kind=="text" else ""
        zs.append((kind+(":"+snip if snip else ""),x,y,w,h))
    for a,b in itertools.combinations(zs,2):
        if a[0] in("blocker","rail") or b[0] in ("blocker","rail"): continue
        if abs(a[1]-b[1])<1 and abs(a[2]-b[2])<1 and abs(a[3]-b[3])<1: continue  # same rect: peek overlay
        ox=min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1]); oy=min(a[2]+a[4],b[2]+b[4])-max(a[2],b[2])
        if ox>0.5 and oy>0.5: print(f"{name}: [{a[0]}] x{a[1]:.0f} y{a[2]:.0f} {a[3]:.0f}x{a[4]:.0f}  <->  [{b[0]}] x{b[1]:.0f} y{b[2]:.0f} {b[3]:.0f}x{b[4]:.0f}  overlap {ox:.0f}x{oy:.0f}")
