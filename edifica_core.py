"""EDIFICA visual planning model. Millimetres; not structural or construction design."""
from __future__ import annotations
import copy, json, math, re, hashlib
from pathlib import Path
SCHEMA="edifica.plan/1"
MATERIALS={"alvenaria":"#8ca9ba","madeira":"#8f6952","vidro":"#3d9cae","concreto visual":"#7e8996","metal visual":"#7b90a0"}
CATALOG={"mesa":(1600,800,750),"sofá":(1800,900,850),"cama":(2000,1400,500),"armário":(1000,550,2100),"escada esquemática":(1800,900,1200)}
ID=re.compile(r"^[A-Za-z0-9_-]{1,64}$")
def require(condition,msg):
    if not condition: raise ValueError(msg)
def num(x):
    require(type(x) in (int,float) and math.isfinite(x) and abs(x)<=50000,"Medida inválida (mm, limite visual 50 m)")
    return float(x)
def pos(x): x=num(x); require(x>0,"Medida positiva exigida"); return x
def point(p): require(isinstance(p,list) and len(p)==2,"Ponto inválido"); return [num(v) for v in p]
def name(x): require(isinstance(x,str) and 1<=len(x)<=100 and not any(ord(c)<32 for c in x),"Nome inválido"); return x
def new_plan(title="Planta visual"):
    return {"schema":SCHEMA,"units":"mm","title":title,"revision":0,"levels":[{"id":"L0","name":"Térreo","z":0,"height":2800}],"walls":[],"openings":[],"object_refs":[],"constraints":[],"rooms":[]}
def length(w): return math.dist(w["a"],w["b"])
def validate(raw):
    require(isinstance(raw,dict) and raw.get("schema")==SCHEMA and raw.get("units")=="mm","Esquema/unidade desconhecidos. Converter explicitamente antes de importar.")
    p=copy.deepcopy(raw);p.setdefault("rooms",[]);name(p.get("title")); require(type(p.get("revision")) is int and p["revision"]>=0,"Revisão inválida")
    lists={"levels":30,"walls":300,"openings":300,"object_refs":300,"constraints":300,"rooms":300};seen=set()
    for k,maxn in lists.items():
        require(isinstance(p.get(k),list) and len(p[k])<=maxn,f"Lista inválida: {k}")
        for v in p[k]:
            require(isinstance(v,dict) and isinstance(v.get("id"),str) and ID.fullmatch(v["id"]) and v["id"] not in seen,"Identidade inválida ou duplicada")
            seen.add(v["id"])
    levels={x["id"]:x for x in p["levels"]};require(levels,"Ao menos um nível")
    zs=set()
    for l in levels.values():
        name(l["name"]);l["z"]=num(l["z"]);l["height"]=pos(l["height"]);require(l["z"] not in zs,"Cotas de nível duplicadas");zs.add(l["z"]);require(abs(l["z"]+l["height"])<=50000,"Limite visual")
    walls={w["id"]:w for w in p["walls"]}
    for w in walls.values():
        require(w.get("level") in levels,"Nível de parede desconhecido");w["a"]=point(w["a"]);w["b"]=point(w["b"]);require(length(w)>=10,"Parede degenerada");w["thickness"]=pos(w["thickness"]);w["height"]=pos(w["height"]);require(w["height"]<=levels[w["level"]]["height"],"Parede excede altura visual do nível");name(w["material"])
    for o in p["openings"]:
        require(o.get("wall") in walls and o.get("kind") in ("porta","janela"),"Abertura desconhecida")
        w=walls[o["wall"]];o["offset"]=num(o["offset"]);o["width"]=pos(o["width"]);o["sill"]=num(o["sill"]);o["height"]=pos(o["height"])
        require(o["offset"]>=0 and o["offset"]+o["width"]<=length(w)+1e-7 and o["sill"]>=0 and o["sill"]+o["height"]<=w["height"]+1e-7,"Abertura fora da parede")
    for wall_id in walls:require(sum(o["wall"]==wall_id for o in p["openings"])<=32,"Limite visual: até 32 aberturas por parede")
    for i,o in enumerate(p["openings"]):
        for q in p["openings"][i+1:]:
            if o["wall"]==q["wall"]:
                require(not (min(o["offset"]+o["width"],q["offset"]+q["width"])>max(o["offset"],q["offset"])+1e-7 and min(o["sill"]+o["height"],q["sill"]+q["height"])>max(o["sill"],q["sill"])+1e-7),"Aberturas sobrepostas")
    for o in p["object_refs"]:
        require(o.get("level") in levels,"Nível de objeto desconhecido");name(o["kind"]);o["at"]=point(o["at"]);o["w"]=pos(o["w"]);o["d"]=pos(o["d"]);o["h"]=pos(o["h"]);require(o["h"]<=levels[o["level"]]["height"],"Objeto excede nível");name(o["material"])
    for r in p["rooms"]:
        require(r.get("level") in levels,"Nivel de comodo desconhecido");name(r.get("name"))
        r["a"]=point(r["a"]);r["b"]=point(r["b"])
        require(all(r["a"][i]<r["b"][i] for i in range(2)),"Comodo retangular declarado exige cantos crescentes")
        require(r.get("provenance")=="user_declared_visual","Origem do comodo deve ser declarada; nao inferida")
    for c in p["constraints"]:
        name(c["kind"]);require(isinstance(c.get("targets"),list) and all(isinstance(t,str) for t in c["targets"]),"Alvo de restrição inválido");c["tolerance"]=num(c["tolerance"]);require(c["tolerance"]>=0,"Tolerância inválida")
    return p
def solve_subset(plan):
    p=validate(plan);walls={w["id"]:w for w in p["walls"]};result=[]
    for c in p["constraints"]:
        w=walls.get(c["targets"][0]) if len(c["targets"])==1 else None;kind=c["kind"];v=None
        if w and kind in ("horizontal","vertical"):v=abs(w["b"][1 if kind=="horizontal" else 0]-w["a"][1 if kind=="horizontal" else 0])
        elif w and kind=="length" and type(c.get("value")) in (int,float) and math.isfinite(c["value"]):v=abs(length(w)-c["value"])
        result.append({"id":c["id"],"state":"unknown" if v is None else "ok" if v<=c["tolerance"] else "incompatible","error_mm":v})
    return result
def propose_alignment(plan,constraint_id):
    p=validate(plan);c=next((x for x in p["constraints"] if x["id"]==constraint_id),None);require(c and len(c["targets"])==1,"Restrição sem alvo único")
    w=next((x for x in p["walls"] if x["id"]==c["targets"][0]),None);require(w,"Alvo desconhecido")
    if c["kind"]=="horizontal":w["b"][1]=w["a"][1]
    elif c["kind"]=="vertical":w["b"][0]=w["a"][0]
    elif c["kind"]=="length":
        v=pos(c["value"]);scale=v/length(w);w["b"]=[w["a"][i]+(w["b"][i]-w["a"][i])*scale for i in range(2)]
    else:raise ValueError("Restrição unknown; não inventar geometria")
    p["revision"]+=1;return validate(p)
FACES=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(a,b,side,z0,z1,material,ref):
    # ring counter-clockwise along segment and left-normal
    v=[(a[0]-side[0],a[1]-side[1]),(b[0]-side[0],b[1]-side[1]),(b[0]+side[0],b[1]+side[1]),(a[0]+side[0],a[1]+side[1])]
    return {"ref":ref,"material":material,"vertices":[[x,y,z] for z in (z0,z1) for x,y in v],"faces":FACES}
def wall_cells(w,openings,z):
    d=length(w);u=[(w["b"][i]-w["a"][i])/d for i in range(2)];t=w["thickness"]/2;side=[-u[1]*t,u[0]*t]
    xs=sorted({0.,d,*[v for o in openings for v in (o["offset"],o["offset"]+o["width"])]});zs=sorted({0.,w["height"],*[v for o in openings for v in (o["sill"],o["sill"]+o["height"])]})
    out=[]
    for x0,x1 in zip(xs,xs[1:]):
        for z0,z1 in zip(zs,zs[1:]):
            x,zmid=(x0+x1)/2,(z0+z1)/2
            if any(o["offset"]<x<o["offset"]+o["width"] and o["sill"]<zmid<o["sill"]+o["height"] for o in openings):continue
            if x1-x0<1e-7 or z1-z0<1e-7:continue
            a,b=([w["a"][i]+s*u[i] for i in range(2)] for s in (x0,x1));out.append(box(a,b,side,z+z0,z+z1,w["material"],w["id"]))
    return out
def overlap_xy(a,b,tol=1e-7):
    # Convex rectangular footprints, positive-area overlap, not edge contact.
    for poly in (a,b):
        for i,q in enumerate(poly):
            r=poly[(i+1)%len(poly)];axis=[q[1]-r[1],r[0]-q[0]]
            norm=math.hypot(*axis)
            if norm<=tol:return False
            u=[v/norm for v in axis]
            x=[v[0]*u[0]+v[1]*u[1] for v in a];y=[v[0]*u[0]+v[1]*u[1] for v in b]
            if min(max(x),max(y))-max(min(x),min(y))<=tol:return False
    return True
def room_rect(r):
    a,b=r["a"],r["b"];return [a,[b[0],a[1]],b,[a[0],b[1]]]
def footprint_checks(plan,wall_mesh,object_mesh):
    warnings=[];tested=0
    for o in object_mesh:
        u=o["vertices"];z0,z1=u[0][2],u[4][2];refs=set()
        for w in wall_mesh:
            if w["ref"] in refs:continue
            tested+=1
            if tested>100000:
                warnings.append({"ref":"footprint","reason":"HOLD: limite da verificacao geometrica; pares restantes nao avaliados"})
                return warnings
            v=w["vertices"]
            if min(z1,v[4][2])-max(z0,v[0][2])<=1e-7:continue
            if any(min(max(q[i] for q in u[:4]),max(q[i] for q in v[:4]))-max(min(q[i] for q in u[:4]),min(q[i] for q in v[:4]))<=1e-7 for i in range(2)):continue
            if overlap_xy(u[:4],v[:4]):
                refs.add(w["ref"]);warnings.append({"ref":o["ref"]+"/"+w["ref"],"reason":"intersecao visual objeto/parede solida (nao contato)","kind":"object_wall_overlap"})
    for i,r in enumerate(plan["rooms"]):
        for q in plan["rooms"][i+1:]:
            if r["level"]==q["level"] and overlap_xy(room_rect(r),room_rect(q)):
                warnings.append({"ref":r["id"]+"/"+q["id"],"reason":"sobreposicao de referencias de comodos declarados","kind":"room_reference_overlap"})
    return warnings
def build_scene(plan):
    p=validate(plan);levels={l["id"]:l for l in p["levels"]};mesh=[];unknown=[]
    for w in p["walls"]:
        if w["material"] not in MATERIALS:unknown.append({"ref":w["id"],"reason":"material visual desconhecido"})
        mesh+=wall_cells(w,[o for o in p["openings"] if o["wall"]==w["id"]],levels[w["level"]]["z"]);require(len(mesh)<=12000,"Cena excede limite visual; divida por níveis")
    walls_only=list(mesh)
    for o in p["object_refs"]:
        x,y=o["at"];z=levels[o["level"]]["z"];mesh.append(box([x,y+o["d"]/2],[x+o["w"],y+o["d"]/2],[0,o["d"]/2],z,z+o["h"],o["material"],o["id"]))
        if o["kind"] not in CATALOG:unknown.append({"ref":o["id"],"reason":"referência externa sem confirmação geométrica"})
    unknown += [{"ref":r["id"],"reason":"restrição "+r["state"]} for r in solve_subset(p) if r["state"]!="ok"]
    # Visual bounding-box overlap is a warning, not a structural result.
    for i,a in enumerate(p["object_refs"]):
        for b in p["object_refs"][i+1:]:
            if min(levels[a["level"]]["z"]+a["h"],levels[b["level"]]["z"]+b["h"])-max(levels[a["level"]]["z"],levels[b["level"]]["z"])>1e-7 and all(min(a["at"][k]+a[("w","d")[k]],b["at"][k]+b[("w","d")[k]])>max(a["at"][k],b["at"][k]) for k in range(2)):unknown.append({"ref":a["id"]+"/"+b["id"],"reason":"sobreposição visual de volumes de mobiliário"})
    unknown+=footprint_checks(p,walls_only,mesh[len(walls_only):])
    return {"room_refs":copy.deepcopy(p["rooms"]),"schema":"edifica.scene/1","units":"mm","mesh_refs":mesh,"dimensions":[{"ref":w["id"],"mm":length(w)} for w in p["walls"]],"unresolved":unknown,"scope":"visual only; not construction/structural"}
def room_area_summary(plan):
    """Exact rectangle union of declared references, never inferred usable/legal area."""
    from fractions import Fraction
    p=validate(plan)
    rows=[]
    def rect(room):return tuple(Fraction(str(v)) for v in (*room["a"],*room["b"]))
    def union(rects):
        xs=sorted({v for r in rects for v in (r[0],r[2])})
        total=Fraction(0)
        for a,b in zip(xs,xs[1:]):
            ys=sorted((r[1],r[3]) for r in rects if r[0]<=a and b<=r[2])
            if not ys:continue
            start,end=ys[0];covered=Fraction(0)
            for c,d in ys[1:]:
                if c<=end:end=max(end,d)
                else:covered+=end-start;start,end=c,d
            total+=(b-a)*(covered+end-start)
        return total
    f=lambda x:round(float(x/1000000),6)
    totals=[Fraction(0),Fraction(0)]
    for level in p["levels"]:
        rooms=[r for r in p["rooms"] if r["level"]==level["id"]]
        rects=[rect(r) for r in rooms]
        individual=[(r[2]-r[0])*(r[3]-r[1]) for r in rects]
        summed=sum(individual,Fraction(0));covered=union(rects)
        totals[0]+=summed;totals[1]+=covered
        rows.append({"level":level["id"],"room_count":len(rooms),"summed_m2":f(summed),"union_m2":f(covered),"duplicate_counted_m2":f(summed-covered),"overlap_detected":summed>covered,"rooms":[{"id":r["id"],"name":r["name"],"area_m2":f(a)} for r,a in zip(rooms,individual)]})
    return {"schema":"edifica.declared-room-area/1","levels":rows,"sum_declared_m2":f(totals[0]),"sum_level_union_m2":f(totals[1]),"duplicate_counted_m2":f(totals[0]-totals[1]),"provenance":"user_declared_visual","inferred_room_boundaries":False,"scope":"Referências retangulares por nível; união evita contar sobreposições duas vezes; não área útil, construída, legal ou medição física."}
def quantities(plan):
    p=validate(plan)
    return {"wall_centerline_m":round(sum(length(w) for w in p["walls"])/1000,6),"wall_visual_face_m2":round((sum(length(w)*w["height"] for w in p["walls"])-sum(o["width"]*o["height"] for o in p["openings"]))/1e6,6),"openings":len(p["openings"]),"objects":len(p["object_refs"]),"declared_room_area":room_area_summary(p),"warning":"Geometria visual; paredes sobrepostas, encontros, perdas e espessuras úteis não descontados. Não é orçamento ou quantitativo executivo."}
def dumps(plan):return json.dumps(validate(plan),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)
def _unique_pairs(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"Chave JSON duplicada");d[k]=v
    return d
def loads(text):
    require(isinstance(text,str) and len(text.encode("utf8"))<=2_000_000,"Arquivo excede limite")
    return validate(json.loads(text,object_pairs_hook=_unique_pairs))
def roundtrip(plan):
    a=dumps(plan);b=dumps(loads(a));return {"identical":a==b,"sha256":hashlib.sha256(a.encode()).hexdigest()}
def obj_text(plan):
    sc=build_scene(plan);lines=["# EDIFICA visual only; units mm; OBJ Y-up (Mesa3D x,-z,y recovers Z-up)","# Not print-ready; separate visual cell meshes may overlap at wall junctions."]
    n=1
    for i,m in enumerate(sc["mesh_refs"]):
        lines.append(f"o {m['ref']}_{i}")
        for x,y,z in m["vertices"]:lines.append(f"v {x:.6f} {z:.6f} {-y:.6f}")
        for f in m["faces"]:lines.append("f "+" ".join(str(j+n) for j in f))
        n+=len(m["vertices"])
    return "\n".join(lines)+"\n"
def svg_text(plan,level):
    import html
    p=validate(plan);require(any(l["id"]==level for l in p["levels"]),"Nivel desconhecido");rooms=[r for r in p["rooms"] if r["level"]==level];walls=[w for w in p["walls"] if w["level"]==level];objects=[o for o in p["object_refs"] if o["level"]==level]
    points=[pt for w in walls for pt in [[w["a"][0]-w["thickness"]/2,w["a"][1]-w["thickness"]/2],[w["b"][0]+w["thickness"]/2,w["b"][1]+w["thickness"]/2],[w["a"][0]+w["thickness"]/2,w["a"][1]+w["thickness"]/2],[w["b"][0]-w["thickness"]/2,w["b"][1]-w["thickness"]/2]]]+[pt for r in rooms for pt in (r["a"],r["b"])]+[pt for o in objects for pt in (o["at"],[o["at"][0]+o["w"],o["at"][1]+o["d"]])]
    x=min([q[0] for q in points]+[0])-500;y=min([q[1] for q in points]+[0])-500;w=max([q[0] for q in points]+[1000])-x+500;h=max([q[1] for q in points]+[1000])-y+500
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}mm" height="{h}mm">','<rect width="100%" height="100%" fill="#142734"/>','<g stroke-linecap="butt">']
    for r in rooms:
        a,b=r["a"],r["b"];out.append(f'<rect x="{a[0]}" y="{a[1]}" width="{b[0]-a[0]}" height="{b[1]-a[1]}" fill="#284b51" opacity=".35" stroke="#80cfc7" stroke-dasharray="80 40"/><text x="{a[0]+120}" y="{a[1]+180}" fill="#d7f9ed" font-size="120">{html.escape(r["name"])} (declarado)</text>')
    for a in walls:
        x0,y0=a["a"];x1,y1=a["b"];out.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="{MATERIALS.get(a["material"],"#e3a24a")}" stroke-width="{a["thickness"]}"/>')
        for o in [o for o in p["openings"] if o["wall"]==a["id"]]:
            d=length(a);t0=o["offset"]/d;t1=(o["offset"]+o["width"])/d;out.append(f'<line x1="{x0+(x1-x0)*t0}" y1="{y0+(y1-y0)*t0}" x2="{x0+(x1-x0)*t1}" y2="{y0+(y1-y0)*t1}" stroke="#26d9dc" stroke-width="{a["thickness"]}"/>')
        out.append(f'<text x="{(x0+x1)/2}" y="{(y0+y1)/2-110}" fill="#eefbff" font-size="120">{length(a)/1000:.2f} m</text>')
    for o in objects:out.append(f'<rect x="{o["at"][0]}" y="{o["at"][1]}" width="{o["w"]}" height="{o["d"]}" stroke="#d3dfea" fill="{MATERIALS.get(o["material"],"#e3a24a")}" opacity=".7"/>')
    out.append('</g><desc>'+html.escape("Estudo visual. Sem certificação estrutural.")+'</desc></svg>');return "\n".join(out)
def sample(index=0):
    p=new_plan("Planta sintética "+str(index+1));w=5000+100*index;d=3600+70*index
    for i,(a,b) in enumerate(zip([[0,0],[w,0],[w,d],[0,d]],[[w,0],[w,d],[0,d],[0,0]])):
        p["walls"].append({"id":f"W{i}","level":"L0","a":a,"b":b,"thickness":150,"height":2800,"material":"alvenaria"})
    p["openings"]=[{"id":"D0","wall":"W0","kind":"porta","offset":500,"width":900,"sill":0,"height":2100},{"id":"J0","wall":"W2","kind":"janela","offset":900,"width":1400,"sill":900,"height":1000}]
    p["object_refs"]=[{"id":"O0","level":"L0","kind":"mesa","at":[1200,1200],"w":1600,"d":800,"h":750,"material":"madeira"}]
    p["constraints"]=[{"id":"C0","kind":"horizontal","targets":["W0"],"tolerance":1},{"id":"C1","kind":"length","targets":["W0"],"value":w,"tolerance":1}]
    if index%3==1:
        p["levels"].append({"id":"L1","name":"Superior","z":3000,"height":2600});p["walls"].append({"id":"W4","level":"L1","a":[300,300],"b":[w-300,300],"thickness":120,"height":2600,"material":"madeira"})
    if index%5==4:p["constraints"].append({"id":"CX","kind":"curvature","targets":["W0"],"tolerance":1})
    return validate(p)
