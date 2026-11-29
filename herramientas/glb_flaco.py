import json,struct,sys
src,out=sys.argv[1:3]
b=open(src,'rb').read();jl=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+jl]);BIN=b[20+jl+8:]
nombre={i:n.get('name','') for i,n in enumerate(j['nodes'])}
for a in j['animations']:
    keep=[c for c in a['channels'] if c['target']['path']=='rotation' or (c['target']['path']=='translation' and 'Hips' in nombre[c['target']['node']])]
    usados=sorted({c['sampler'] for c in keep}); m={o:i for i,o in enumerate(usados)}
    a['samplers']=[a['samplers'][o] for o in usados]
    for c in keep: c['sampler']=m[c['sampler']]
    a['channels']=keep
# accesores usados
usa=set()
def walk(x):
    pass
for me in j['meshes']:
    for p in me['primitives']:
        usa.update(p['attributes'].values()); 
        if 'indices' in p: usa.add(p['indices'])
for s in j.get('skins',[]):
    if 'inverseBindMatrices' in s: usa.add(s['inverseBindMatrices'])
for a in j['animations']:
    for s in a['samplers']: usa.update([s['input'],s['output']])
usa=sorted(usa); am={o:i for i,o in enumerate(usa)}
bvs=sorted({j['accessors'][i]['bufferView'] for i in usa}|{im['bufferView'] for im in j.get('images',[])})
bm={o:i for i,o in enumerate(bvs)}
partes=[];off=0;nbv=[]
for o in bvs:
    v=dict(j['bufferViews'][o]);d=BIN[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
    v['byteOffset']=off;partes.append(d+b'\0'*((-len(d))%4));off+=len(d)+((-len(d))%4);nbv.append(v)
j['accessors']=[dict(j['accessors'][o],bufferView=bm[j['accessors'][o]['bufferView']]) for o in usa]
j['bufferViews']=nbv
for im in j.get('images',[]): im['bufferView']=bm[im['bufferView']]
for me in j['meshes']:
    for p in me['primitives']:
        p['attributes']={k:am[v] for k,v in p['attributes'].items()}
        if 'indices' in p: p['indices']=am[p['indices']]
for s in j.get('skins',[]):
    if 'inverseBindMatrices' in s: s['inverseBindMatrices']=am[s['inverseBindMatrices']]
for a in j['animations']:
    for s in a['samplers']: s['input']=am[s['input']];s['output']=am[s['output']]
nb=b''.join(partes);j['buffers'][0]['byteLength']=len(nb)
js=json.dumps(j,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
open(out,'wb').write(b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(nb))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(nb))+b'BIN\0'+nb)
print('canales',[(a['name'],len(a['channels'])) for a in j['animations']],len(nb)//1024,'KB')
