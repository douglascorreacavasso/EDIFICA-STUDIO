'use strict';
const fs=require('fs'),p=require('path'),vm=require('vm'),assert=require('assert/strict'),crypto=require('crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
(async()=>{
 const root=p.join(process.env.LOCALAPPDATA,'Programs','Mesa3D','PROGRAMA','web');
 const f=p.join(root,'malha.js'),tf=p.join(root,'vendor','three','three.module.min.js');
 const raw=fs.readFileSync(f),three=fs.readFileSync(tf);
 assert.equal(sha(raw),'05c88daea3bba884144ce80bcb3e7e8cf0bb8a4bb974f167f7f819fcff4c580c');assert.equal(sha(three),'3e690ac7d180b0aadf0891bea39eec643e29e2d3e75c99b18689518665f69ba6');
 const ctx=vm.createContext({console,TextDecoder,TextEncoder,Uint8Array,Float32Array,Uint32Array,DataView,ArrayBuffer,setTimeout,clearTimeout,performance});
 const tm=new vm.SourceTextModule(three.toString('utf8'),{context:ctx,identifier:'mesa-three'});
 await tm.link(()=>{throw Error('Unexpected native dependency')});await tm.evaluate();
 const mod=new vm.SourceTextModule(raw.toString('utf8'),{context:ctx,identifier:'mesa-malha'});
 await mod.link(s=>{assert.equal(s,'three');return tm});await mod.evaluate();
 const historical=JSON.parse(fs.readFileSync(p.join(__dirname,'evidencia-mesa3d-input.json'),'utf8')).cases;
 const current=JSON.parse(require('child_process').execFileSync(process.env.EDIFICA_PYTHON||'python',['-B','-c',`import edifica_core as M,json
cases=[]
for i in range(24):
 p=M.sample(i)
 p["rooms"]=[{"id":"R0","name":"Fixture","level":"L0","a":[100,100],"b":[2300,2000],"provenance":"user_declared_visual"}]
 if i>=20:p["walls"][1]["b"][0]+=123.25
 sc=M.build_scene(p);vs=[v for m in sc["mesh_refs"] for v in m["vertices"]];cases.append({"obj":M.obj_text(p),"bounds":[[min(v[k] for v in vs) for k in range(3)],[max(v[k] for v in vs) for k in range(3)]],"triangles":sum(2*len(m["faces"]) for m in sc["mesh_refs"])})
print(json.dumps(cases))`],{cwd:__dirname,encoding:'utf8',maxBuffer:2*1024*1024}));
 const fixture={cases:[...historical,...current]};let n=0, exact=0, triangles=0, maxError=0;
 for(const x of fixture.cases){const geo=mod.namespace.lerOBJ(x.obj);geo.computeBoundingBox();const bbox=geo.boundingBox;const actual=[bbox.min.toArray(),bbox.max.toArray()];for(let a=0;a<2;a++)for(let i=0;i<3;i++)assert(Math.abs(actual[a][i]-x.bounds[a][i])<.02);assert.equal(geo.index.array.length/3,x.triangles);n++;
 const vertices=[],expected=[];for(const line of x.obj.split(/\r?\n/)){const q=line.trim().split(/\s+/);if(q[0]==='v')vertices.push([+q[1],-q[3],+q[2]]);else if(q[0]==='f'){const f=q.slice(1).map(i=>vertices[+i-1]);for(let i=1;i+1<f.length;i++)expected.push(...f[0],...f[i],...f[i+1]);}}
 const pos=geo.attributes.position.array,idx=geo.index.array;assert.equal(expected.length,idx.length*3);
 for(let j=0;j<idx.length;j++)for(let k=0;k<3;k++){const a=pos[3*idx[j]+k],b=expected[3*j+k];assert.equal(a===Math.fround(b),true,'native weld or face order drift');maxError=Math.max(maxError,Math.abs(a-b));}
 exact++;triangles+=idx.length/3;}
 console.log(JSON.stringify({parser:'Mesa3D/web/malha.js:lerOBJ',parser_sha256:sha(raw),three_sha256:sha(three),cases:n,historical:historical.length,current:current.length,exactFloat32TriangleSequence:exact,triangles,maxErrorSourceMm:maxError,axis:'Y-up→Z-up',max_tolerance_mm:.02,hardware:false,printing:false}));
})().catch(e=>{console.error(e);process.exitCode=1});
