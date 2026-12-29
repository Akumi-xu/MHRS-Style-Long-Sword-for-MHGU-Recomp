"""Switch model pass for ordinary LS. Input is the source EPV group.

The two local timeline streams are source extractions (vfx_extract), with
neither guest PEL ids nor HU/GU joint matrices. Geometry, alpha, materials,
mesh animation and the remaining emitters are resolved directly here.
"""
import struct
import numpy as np
from PIL import Image
from scene_source import DUMP,read_dump,HERE,camera_depth
from sunbreak_fx import MeshFile,MESH_VERSION
from harvest_cast_assets import mesh_keys,rotation,series

SOURCE=HERE.parent/'rise_sources/vfx_inputs/sunbreak'
def bc1_switch(data):
    # 2010_ALBA is BC1 sRGB. One 16-byte GOB element holds two blocks.
    magic,ver,w,h,depth,_,fmt,layout=struct.unpack_from('<4sI4HII',data)
    offset,stored,padded=struct.unpack_from('<QII',data,40)
    if (magic,ver,w,h,depth,fmt,layout)!=(b'TEX\0',28,256,256,1,72,1) or not (0<stored<=padded==32768 and offset+stored<=len(data)):
        raise ValueError('Unexpected Long Sword BC1 albedo')
    raw=np.zeros(padded,np.uint8)
    raw[:stored]=np.frombuffer(data,np.uint8,stored,offset)
    y,x=np.indices((h//4,w//8))
    gx,gy=1<<data[33],1<<(data[32]&15)
    group=(y//(8*gy)*(w//(32*gx))+x//(gx*4))*gx*gy
    gob=group+x//4%gx*gy+y//8%gy
    unit=((x&2)<<3)|((x&1)<<1)|((y&6)<<1)|(y&1)
    linear=raw[(gob*32+unit)[...,None]*16+np.arange(16)].tobytes()
    return Image.frombytes('RGBA',(w,h),linear,'bcn',1)

def props(m):
    return {z['PropertyNameUTF8Hash']:struct.unpack('<4f',bytes(z['rawValue']))
            for z in m['properties'] if len(z['rawValue'])==16}

def packed(atlas,m,part):
    paths=[n.lower()+'.28' for n in m['texPaths']]
    tex=paths[0]
    if len(paths)==1:
        return atlas.put(tex,atlas.read(tex).copy(),0)
    extra=paths[1]
    if extra not in atlas.images and '_2010_' in extra:
        atlas.images[extra]=bc1_switch(atlas.files[extra])
    src=atlas.read(tex)
    aux=atlas.read(extra)
    if '_2000_' in tex:
        # Original narrow HDR highlight. The Switch fragment shader filters
        # a 2-row line. Integrate its original texels over the GU footprint
        # and modulate by the real 0010 specular / 2010 albedo, in one pass.
        a=np.asarray(src,'f')/255
        if a.shape!=(16,256,4):raise ValueError(tex)
        cov=np.sqrt(a[7:9,:,3]*a[7:9,:,0]).mean(0)
        level=props(m)[683451600]
        size=128
        x,y=np.meshgrid((np.arange(size)+.5)/size,(np.arange(size)+.5)/size)
        b=np.asarray(aux.resize((size,size),Image.Resampling.LANCZOS),'f')/255.
        if '_0010_msk4' in extra:
            gain=(.25+.75*b[:,:,2])*np.sqrt(b[:,:,3])
        elif '_2010_alba' in extra:
            gain=b[:,:,0]
        else:raise ValueError(extra)
        # Bin width depends on the UV scale. Real 1310 strands are ~6 GU
        # units wide, 1301 ~35. Preserve the zeroes on both outer vertices.
        boxes=11 if '_0010_msk4' in extra else 17
        sample=127.5+(x-.5)*256*level[2]
        radius=max(1,256*level[2]/boxes)
        area=sum(np.interp(sample+h,np.arange(256),cov,left=0,right=0)
                 for h in np.linspace(-radius,radius,13))/13
        if '_0010_msk4' in extra:
            # The nine crossing sheets are added in SDR by Relink. Use the
            # filtered coverage once. Squaring the HDR response here would
            # hide both the web gaps and the hunter in the initial burst.
            coverage=area*(.45+.55*gain)*np.sqrt(props(m)[3856540929][2]/16)
        else:
            # Two crossed surfaces and up to three overlapping ages.
            # Preserve the signed profile instead of saturating the entire
            # centre. Limit the total exposure of simultaneous passes.
            coverage=area*(.45+.55*gain)*np.sqrt(props(m)[3856540929][2]/(16*2*3))
        img=Image.new('RGBA',(size,size),'white')
        img.putalpha(Image.fromarray(np.rint(255*np.clip(coverage,0,1)).astype('uint8')))
        return atlas.put(tex+'+'+extra+'#coverage',img,part)
    if '_0006_' not in tex or '_2010_' not in extra:raise ValueError(paths)
    rgba=np.array(src)
    matte=np.array(aux.resize(src.size,Image.Resampling.LANCZOS),'f')[:,:,0]/255
    rgba[:,:,3]=np.rint(rgba[:,:,3]*matte).astype('uint8')
    return atlas.put(tex+'+'+extra,Image.fromarray(rgba),0)

def simplify(code,raw):
    obj=MeshFile()
    obj.read(raw,file_version=MESH_VERSION)
    m=obj.mesh_buffer
    p=np.array(m.positions).reshape(-1,3)
    c=np.array(m.colors).reshape(-1,4)
    uv=np.array(m.uv0).reshape(-1,2)
    t=np.array(m.faces).reshape(-1,3)
    v,inv=np.unique(np.column_stack([p,uv,c[:,3]/255]),axis=0,return_inverse=True)
    tri=inv.reshape(-1)[t]
    tri=tri[np.unique(np.sort(tri,axis=1),axis=0,return_index=True)[1]]
    if code in ('1301','1310'):
        # Crossed, two-sided authored sheets. Do not replace with a plane.
        if len(tri)!=({'1301':256,'1310':108}[code]):raise ValueError(code)
        if code=='1301':
            # Store each original sheet in its actual longitudinal order.
            sheets=[]
            for idx in range(2):
                address=np.unique(t[idx*128:(idx+1)*128])
                rows=np.unique(inv.reshape(-1)[address])
                if len(rows)!=130:raise ValueError('1301 seam')
                lane=v[rows]
                lane=lane[np.lexsort((lane[:,3],-lane[:,4]))]
                if not np.allclose(lane[::2,4],.5-np.arange(65)/64):raise ValueError('1301 UV')
                sheets.extend(lane)
            return np.array(sheets),np.empty((0,3),dtype='i')
        return v,tri
    # The four UV islands on 1102/1103/1107 describe the same path, each
    # twice with flipped winding. Keep both perpendicular surfaces. 1111
    # contains three independent paths, so keep all three. Only resample
    # along the path, preserving the authored centre line, alpha and seams.
    groups=[]
    for face in tri:
        cols=set(v[face,3])
        for old in groups[:]:
            if old&cols:
                cols.update(old)
                groups.remove(old)
        groups.append(cols)
    islands=sorted(sorted(g)for g in groups)
    if len(islands)!=(3 if code=='1111'else 4):raise ValueError(code)
    points=[];faces=[]
    for group in islands[:3 if code=='1111' else 2]:
        if len(group)!=3:raise ValueError((code,group))
        ids=np.array([np.where(v[:,3]==col)[0] for col in group])
        ids=np.take_along_axis(ids,np.argsort(v[ids,4],axis=1),axis=1)
        step=4 if code=='1103' else 2
        if len(ids[0])not in (25,33):raise ValueError(code)
        first=len(points)
        for n,ix in enumerate(ids.T[::step]):
            points.extend(v[ix])
            if n:
                k=first+3*n
                faces.extend([(k-3,k-2,k),(k-2,k+1,k),(k-2,k-1,k+1),(k-1,k+2,k+1)])
    return np.asarray(points),np.asarray(faces)

def fixed(e,i,a,ks):
    # Ring scales are instance parameters. Retarget the 12.75m source
    # centre line to the actual 20m GU field. The expanding ring uses its
    # own EFX scale expression. Height comes from the material, never HUD.
    m=a['TypeMesh']
    l=a['Life']
    f=props(m)
    anim=a.get('ScaleAnim',{})
    spin=a.get('RotateAnim',{})
    pos=np.array(a['Transform3D']['LocalPosition'])*100
    delay=a.get('ScaleAnimDelayFrame',{}).get('frameDelay',0)
    signed=lambda k:m[k][0]
    size=signed('ScaleMultiplier')
    axes=np.array([signed('Scale'+j) for j in 'XYZ'])
    angle=np.array([signed('Rotation'+j) for j in 'XYZ'])
    rise,hold,fade=(l[z][0]for z in ('AppearFrame','KeepFrame','VanishFrame'))
    u,v,s,t=f[683451600]
    color=np.array(struct.unpack('<4B',struct.pack('<I',m['Color'])))/255
    lifetime=rise+hold+fade
    vel=a.get('Velocity3D',{})
    for j in range(lifetime):
        age=max(j-delay,0)
        mat=np.eye(4)
        scale=size+series(anim.get('SizeScalarAdd',[0])[0],anim.get('SizeScalarCoef',[1])[0],age)
        extent=axes+[series(anim.get('Size'+k+'Add',[0])[0],anim.get('Size'+k+'AddCoef',[1])[0],age) for k in 'XYZ']
        angles=angle+[series(spin.get('RotationAdd'+k,[0])[0],spin.get('RotationCoef'+k,[1])[0],j) for k in 'XYZ']
        mat[:3,:3]=np.diag(100*scale*extent)@rotation(angles,m['RotationOrder'])
        if i==13:
            if a['Transform3DExpression']['expressionBits']!=[320]:raise ValueError(i)
            factor=ks['LS_MOON_RADIUS']/ks['LS_MOON_BASE']
        else:
            if a['TypeMeshExpression']['expressionBits']!=[2228224]:raise ValueError(i)
            factor=ks['LS_MOON_RADIUS']/(size*.5)
        mat[:3,[0,2]]*=factor
        mat[3,:3]=pos
        if vel:
            mat[3,1]+=vel['DirectionVectorY'][0]*series(vel['Speed'][0],vel['SpeedCoef'][0],j)
        tint=color.copy()
        tint[3]*=min(1,(j+1)/max(rise,1),(lifetime-j)/max(fade,1))
        yield np.r_[mat.ravel(),f[1800331099][2]+j*u/60,f[4240880131][2]+j*v/60,s,t,tint,f[3869964522][2]]

def web(rows):
    # The stored WAT1 transforms are deterministic samples of the nine
    # actual 4020 emitters. Verify their group and material against Switch.
    expected={}
    for e,_,i,a in rows:
        if e['id']==34020 and 'TypeMesh' in a:expected[i]=a
    b=(SOURCE/'water.timeline').read_bytes()
    if struct.unpack_from('<4sI',b)!=(b'WAT1',9):raise ValueError('Water Moon')
    o=8
    for j in range(9):
        key,start,life,hold,energy=struct.unpack_from('<4If',b,o)
        sample=np.frombuffer(b,'<f4',24*life,o+20).reshape(-1,24)
        o+=20+96*life
        i=key-4020
        a=expected[i];s=a['Spawn']
        f=props(a['TypeMesh'])
        if (start!=s['EmitterDelayFrame'][0]+j%3//s['SpawnNum'][0]*s['IntervalFrame'][0] or
            energy!=f[3856540929][2] or not np.allclose(sample[0,18:20],f[683451600][2:]) or
            not np.allclose(sample[0,20:23],np.array([43,159,215])/255)):
            raise ValueError(('Water Moon keys',key))
        yield i,start,hold,np.column_stack([sample,np.ones(life)])
    if o!=len(b):raise ValueError('Water Moon stream')

def silk(rows,out,array,val):
    _,_,_,a=next(row for row in rows if row[0]['id']==34600)
    b=(SOURCE/'tempered_silk.bin').read_bytes()
    sig,w,h,delay,rise,hold,fade=struct.unpack_from('<4s6I',b)
    q=np.frombuffer(b,'<f4',24,28)
    n=rise+hold+fade
    p=np.frombuffer(b,'<f4',n*3,124).reshape(-1,3)
    ribbon=a['TypeRibbonFollow']
    if (sig!=b'TSL2' or n!=108 or delay!=a['Spawn']['EmitterDelayFrame'][0] or
        a['ParentOptions']['BoneName']!='Cog' or not np.isclose(q[8],ribbon['StretchDistance'][0]*100)):
        raise ValueError('Tempered Silk')
    print(f'enum {{ LS_TEMPERED_DELAY={delay},LS_TEMPERED_RISE={rise},LS_TEMPERED_HOLD={hold},LS_TEMPERED_FADE={fade} }};',file=out)
    print('static const float ls_tempered_style[24]='+val(q)+';',file=out)
    array(out,'ReVec','ls_tempered_path',p+q[12:15])

def prepare_models(rows,ks,atlas,out,array,init,val):
    entries={(e['id'],i):(e,a)for e,_,i,a in rows if e['id']in (3000,3001,3010,34020)and 'TypeMesh'in a}
    inputs=set()
    for e,a in entries.values():
        m=a['TypeMesh']
        inputs.add(m['MeshPath'].lower()+'.'+str(MESH_VERSION))
        inputs.update(n.lower()+'.28' for n in m['texPaths'])
    atlas.files.update(read_dump(DUMP,sorted(inputs-set(atlas.files))))
    geos={};tiles={};tracks=[];keys=[];record=[]
    for (uid,i),(e,a)in entries.items():
        m=a['TypeMesh']
        code=m['MeshPath'][-9:-5]
        if code not in geos:
            path=m['MeshPath'].lower()+'.'+str(MESH_VERSION)
            v,faces=simplify(code,atlas.files[path])
            if len(v)>300:raise ValueError(('LS form vertex count',code))
            print(f'LS form {code}: {len(v)} points,',f'{len(faces)} triangles' if faces.size else '2 x 64 terrain-aligned quads')
            name='ls_form_'+code
            array(out,'LsPoint',name,[(q[:3],*q[3:])for q in v])
            if faces.size:array(out,'unsigned short',name+'_ix',faces.ravel())
            geos[code]=init(p=name,index=name+'_ix' if faces.size else 'NULL',np=len(v),n=faces.size)
        tiles[uid,i]=packed(atlas,m,i if uid==34020 else 0)
    def add(uid,i,start,samples,hold=0):
        e,a=entries[uid,i]
        kind={0:3010,86:3011,84:3012}[e['DelayFrame']] if uid==3010 else uid
        socket='LS_LEFT' if kind in (3010,3011) else 'LS_ROOT' if uid==34020 else 'LS_POINT'
        points=len(keys)
        code=a['TypeMesh']['MeshPath'][-9:-5]
        for k in samples:keys.append((k[:3],k[4:7],k[8:11],k[12:15],k[16:20],k[20:23],k[23],k[24]))
        n=len(keys)-points
        par=a['ParentOptions']
        gap=a['Spawn']['IntervalFrame'][0] if uid==3001 else 0
        tracks.append(init(id=kind,part=i,depth=camera_depth(a),geom=list(geos).index(code),tile=tiles[uid,i],socket=socket,
                           at=start,start=points,life=n,hold=hold,cycle=gap,cap=a['Spawn']['MaxParticles'],
                           inherit=par['ConstInheritRate'][0],release=par['ConstReleaseFrame'][0]))
        record.append([kind,i,code,start,n,hold,gap])
    for i,start,hold,samples in web(rows):add(34020,i,start,samples,hold)
    for (uid,i),(e,a)in sorted(entries.items()):
        if uid==34020:continue
        s=a['Spawn']
        start=s['EmitterDelayFrame'][0]
        if uid in (3000,3001) or i==13:
            if uid!=3010:start+=int(e['DelayFrame'])
            add(uid,i,start,fixed(e,i,a,ks))
            continue
        rng=np.random.default_rng(3010*64+i)
        for k in range(s['LoopNum'][0]):
            for j in range(s['SpawnNum'][0]):
                life,raw=mesh_keys(a,rng,i in (14,15))
                add(uid,i,start+k*s['IntervalFrame'][0],np.frombuffer(raw,'<f4').reshape(life,25))
    array(out,'LsFormGeo','ls_form_geo',geos.values())
    array(out,'LsFormKey','ls_form_keys',keys)
    array(out,'LsForm','ls_forms',tracks)
    # EFX 0071 fires ten 1103 surfaces at the left hand in a single EPV.
    # Derive the shared launch interval from the two short-lived groups.
    burst={i:[(code,start,n) for uid,part,code,start,n,_,_ in record if uid==3011 and part==i]
           for i in (21,22,23)}
    if (tuple(len(burst[i]) for i in burst)!=(2,4,4) or
        any(code!='1103' or start for group in burst.values()for code,start,_ in group) or
        any(entries[3010,i][1]['Spawn']['MaxParticles']!=len(group)for i,group in burst.items())):
        raise ValueError('Review Harvest Moon left hand emitters')
    wide,={n for _,_,n in burst[21]}
    core,={n for _,_,n in burst[22]}
    if not 0<core<wide<min(n for _,_,n in burst[23]):raise ValueError('Harvest Moon fan timing')
    print(f'enum {{ LS_MOON_CORE={core}, LS_MOON_FAN={wide} }};',file=out)
    silk(rows,out,array,val)
    e,_,_,a=next(row for row in rows if row[0]['id']==3001 and row[2]==9)
    outer=entries[3001,1][1]
    mod=outer['Transform3DModifier']
    spread=[outer['TypeMesh']['Rotation'+s][1]+mod['unkn'+str(8+2*j)] for j,s in enumerate('XYZ')]
    print('static const float ls_outer_rate='+val(mod['unkn35'])+';',file=out)
    print('static const ReVec ls_outer_spread='+val(spread)+';',file=out)
    print('static const float ls_outer_height='+val(100*outer['EmitterShape3D']['RangeY'][1])+';',file=out)
    print('static const float ls_outer_spin='+val(outer['RotateAnim']['RotationAddY'][1])+';',file=out)
    m=a['TypeRibbonFollow']
    radius=a['AngularVelocity3D']['Radius'][0]*100*ks['LS_MOON_RADIUS']/12.75
    speed=a['AngularVelocity3D']['RotationAxisY'][0]
    width=m['SizeScalar'][1]*m['Width'][1]*100
    style=[radius,speed,a['Transform3D']['LocalPosition'][1]*100,width,
           m['HeadScale'],m['ScalePlace1'],m['StretchDistance'][0]*100,
           m['AlphaRate']*a['TextureFilter']['TexelAlphaRate'],m['ColorPlace1Ratio']]
    print('static const float ls_outer_style[9]='+val(style)+';',file=out)
    print('static const unsigned ls_outer_colors[2]='+val([str(m[x])+'u'for x in ('HeadColor','ColorPlace1')])+';',file=out)
    print('enum {LS_OUTER_TRAIL=%d,LS_FIELD_RADIUS=%d};'%(e['DelayFrame']+a['Spawn']['EmitterDelayFrame'][0],ks['LS_MOON_RADIUS']*100),file=out)
    print('LS animation tracks, frame samples:',len(tracks),len(keys))
    return dict(tracks=record,samples=len(keys),geometry=list(geos),
                materials=sorted(n for n in inputs if n.endswith('.28')))
