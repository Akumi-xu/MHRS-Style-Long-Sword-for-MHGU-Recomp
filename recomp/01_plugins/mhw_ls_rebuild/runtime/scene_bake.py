"""Compile the normal LS scene overlay from local Switch assets. No GU bank edits."""
import json
import struct
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scene_source import HERE,ROOT,DUMP,groups,events,read_dump,camera_depth
from sunbreak_fx import MeshFile,crop,unpack_effect_texture,MESH_VERSION
from sunbreak_fx.textures import astc_decoder
from build_assets import slash_mesh_keys

def val(x):
    if isinstance(x,str):return x
    if isinstance(x,(tuple,list,np.ndarray)):return '{'+','.join(map(val,x))+'}'
    if isinstance(x,(int,np.integer)):return str(int(x))
    if not np.isfinite(x):raise ValueError('Non-finite input')
    f=f'{x:.8g}'
    return f+'f' if '.' in f or 'e' in f else f

def init(**fields):
    return '{'+','.join('.'+k+'='+val(v) for k,v in fields.items())+'}'

def array(out,kind,name,rows):
    print('static const '+kind+' '+name+'[]={',file=out)
    for row in rows:print(val(row)+',',file=out)
    print('};',file=out)
    if name in ('ls_mesh','ls_layers','ls_forms'):
        # Keep the authored event order and original row index (particle seed).
        # Validate the table instead of baking revision-dependent offsets in C.
        spans={}
        for j,row in enumerate(rows):
            if not row.startswith('{.id='):raise ValueError((name,j))
            ident=int(row[5:].split(',',1)[0])
            if ident not in spans:spans[ident]=[j,j]
            if spans[ident][1]!=j:raise ValueError(('split LS event',name,ident))
            spans[ident][1]=j+1
        print('static inline bool '+name+'_range(unsigned id,unsigned *first,unsigned *end){',file=out)
        print('    switch(id){',file=out)
        for ident,(begin,end) in spans.items():
            print(f'    case {ident}:*first={begin};*end={end};return true;',file=out)
        print('    default:return false;\n    }\n}',file=out)

class Atlas:
    def __init__(self,scene,dec):
        self.files=scene.blobs
        self.seqs=scene.sequences
        self.dec=dec
        self.images={}
        self.refs={}
        self.tiles=[]
        self.ids=[]
        self.catalog=[]
        self.empty_cutouts=[]
        self.tones=[]
        self.moments={}
        self.tails={}

    def read(self,p):
        if p not in self.images:self.images[p]=unpack_effect_texture(self.files[p],self.dec)
        return self.images[p]

    def put(self,path,img,index):
        key=(path,index)
        if key in self.refs:return self.refs[key]
        # MSK4 is shader input, not an RGB image. Keep authored opacity and
        # specular variation. Never render normal channels as a colour.
        if '_msk4.' in path:
            a=np.asarray(img,dtype='f')/255
            opacity=np.sqrt(a[:,:,3])*(.25+.75*a[:,:,2])
            img=Image.new('RGBA',img.size,'white')
            img.putalpha(Image.fromarray(np.rint(255*opacity).astype('uint8')))
        if '_10_0091_' in path:
            # Material 1010 packs four independent 16x128 strips. RGB and
            # alpha already contain the same subpixel value. Filter each
            # strip separately in linear light before GU's additive pass,
            # avoiding a second multiplication of the coverage.
            if img.size!=(64,128):raise ValueError((path,img.size))
            a=np.asarray(img,dtype='f')/255
            signal=np.sqrt(a[:,:,0]*a[:,:,3]).reshape(128,4,16)
            x=np.arange(16,dtype='f')
            delta=x[:,None]-x
            soften=np.exp(-.5*(delta/.90)**2)
            halo=np.exp(-.5*(delta/2.24)**2)
            coverage=signal@(.20*soften+.048*halo)+.51*signal
            coverage[:,:,[0,15]]=0
            img=Image.new('RGBA',img.size,'white')
            img.putalpha(Image.fromarray(np.rint(np.clip(coverage,0,1)*255).astype('uint8').reshape(128,64)))
        if '_04_0041_' in path:
            # Its shader clamps a cropped rainbow to the disc at the rim.
            x,y=np.meshgrid(np.linspace(-1,1,img.width),np.linspace(-1,1,img.height))
            radius=np.sqrt(x*x+y*y)
            mask=np.clip((1-radius)*12,0,1)
            img.putalpha(Image.fromarray(np.rint(np.asarray(img.getchannel('A'))*mask).astype('uint8')))
        size=96 if any(x in path for x in ('_02_1100_', '_07_0101_')) else 256
        img.thumbnail((size,size),Image.Resampling.LANCZOS)
        self.refs[key]=len(self.tiles)
        self.tiles.append(img)
        self.catalog.append([path,index,img.width,img.height])
        return self.refs[key]

    def uv(self,a,uid,part):
        q=a['UVSequence']
        seq=self.seqs[q['UVSPath'].lower()+'.7']
        start,count=q['PatternNo']
        if q['SequenceNo']!=[0,1]:raise ValueError(q)
        pats=seq.sequences[0].patterns
        if start<0 or count<=0 or start+count>len(pats):raise ValueError((q,len(pats)))
        first=len(self.ids)
        empty=False
        for i in range(start,start+count):
            pat=pats[i]
            path=seq.textures[pat.texture_index].path.lower()+'.28'
            pic=self.read(path)
            src=crop(pic,pat)
            if pat.cutout_uvs:
                mask=Image.new('1',src.size)
                shape=[(round((u-pat.left)*pic.width),round((v-pat.top)*pic.height))
                       for u,v in pat.cutout_uvs]
                ImageDraw.Draw(mask).polygon(shape,fill=1)
                src=Image.composite(src,Image.new('RGBA',src.size),mask)
            z=a.get('AlphaCorrection')
            if z and z['Flags']&1:
                # Smooth the transition between the two source cutoffs in
                # opacity space, before scaling. Distinct emitters may use
                # precisely the same atlas frame with different settings.
                lo,hi=sorted([z['LowPass'],z['HighPass']])
                if not (0<=lo<hi<=1 and z['CurveConst']==0):raise ValueError(z)
                alpha=np.asarray(src.getchannel('A'),'f')/255.
                v=np.clip((alpha-lo)/(hi-lo),0,1)
                filtered=v*v*(3-2*v)
                if (uid,part)==(50023,3):
                    # 160/23, 00_9010:3 uses CutoutTfAc. Approximate its
                    # high-pass on the original texels BEFORE correction
                    # turns the midtones into an opaque circular sheet.
                    tf=a['TextureFilter']
                    hp,rate=tf['TexelAlphaHPThreshold'],tf['TexelAlphaRate']
                    if ('_06_0051_' not in path or tf['TexelAlphaHPMinValue']!=0
                            or not 0<=rate<=1 or not hi<hp<=1):raise ValueError((path,tf))
                    filtered*=np.where(alpha>=hp,1.,rate)
                    path+=f'#Tf{hp:.8g},{rate:.8g}'
                if np.any(filtered) or not np.any(alpha):
                    src=src.copy()
                    src.putalpha(Image.fromarray(np.rint(255*filtered).astype('uint8')))
                    path+=f'#Ac{lo:.8g},{hi:.8g}'
                else:
                    # 00_9010:1 peaks at 250/255, below 0.99. Honour the
                    # empty mask. Keep its table row (seed) and the shared
                    # 0001 texels for other users, never draw them here.
                    if not ((uid,part)==(50023,1) and count==1 and '_04_0001_' in path
                            and lo>.98):raise ValueError((path,i,lo,hi))
                    empty=True
                    self.empty_cutouts.append((uid,part,path,i,lo,hi,float(alpha.max())))
            self.ids.append(self.put(path,src,i))
        return first,count,q['PlaySpeed'][0],q['Flags'],empty

    def write(self,run,out):
        width=1024
        rows=[None]*len(self.tiles)
        x=y=line=0
        for i in sorted(range(len(self.tiles)),key=lambda i:-self.tiles[i].height):
            im=self.tiles[i]
            if x+im.width+4>width:
                x=0
                y+=line
                line=0
            rows[i]=(x+2,y+2)
            x+=im.width+4
            line=max(line,im.height+4)
        height=y+line
        if height>2048:raise ValueError(('Atlas exceeds Relink limit',height))
        pix=Image.new('RGBA',(width,height))
        rects=[]
        for img,(x,y) in zip(self.tiles,rows):
            pix.paste(img,(x,y))
            rects.append(init(u=(x+.5)/width,v=(y+.5)/height,w=(img.width-1)/width,h=(img.height-1)/height))
        revision=0x30401
        (run/'longsword.rgba').write_bytes(struct.pack('<4s4I',b'LSX1',width,height,len(rows),revision)+pix.tobytes())
        print(f'enum {{ LS_W={width}, LS_H={height}, LS_ATLAS_VERSION={revision:#x} }};',file=out)
        array(out,'ReTile','ls_tiles',rects)
        array(out,'unsigned short','ls_frames',self.ids)
        print(f'LS textures: {len(self.images)} sources, {len(rows)} cells, {width}x{height}')

# Geometry retains UV seams, vertex alpha and authored 3D thickness.
# Collapse identical and reverse-wound triangles for a two-sided draw.
def geometry(raw,key,out):
    obj=MeshFile()
    obj.read(raw,file_version=MESH_VERSION)
    mesh=obj.mesh_buffer
    pos=np.array(mesh.positions).reshape(-1,3)
    uv=np.array(mesh.uv0).reshape(-1,2)
    alpha=np.array(mesh.colors).reshape(-1,4)[:,3]/255
    faces=np.array(mesh.faces).reshape(-1,3)
    if np.min(faces)<0 or np.max(faces)>=len(pos):raise ValueError(key)
    points,indices=np.unique(np.column_stack([pos,uv,alpha]),axis=0,return_inverse=True)
    remap=indices.reshape(-1)[faces]
    tri=remap[np.unique(np.sort(remap,axis=1),axis=0,return_index=True)[1]]
    if len(points)>224 or len(tri)>256:raise ValueError(('LS mesh budget',key))
    rows=[(v[:3],*v[3:])for v in points]
    if key=='1010':
        # The ridge remains at the same 43 points. Each 16-texel subcell
        # has <=5/255 effective intensity at 0..3 and 12..15. Trim the
        # outer support, not the centreline or the leading and trailing tips.
        # Use the same decimal positions as the previous public table.
        q=[[float(val(k).rstrip('f'))for k in v]for v in points]
        ridge={v[4]:v for v in q if v[3]==.5}
        if len(points)!=172 or len(ridge)!=43:raise ValueError('LS 1010 ridge')
        for k,v in enumerate(q):
            if v[3]==.5:continue
            base=ridge[v[4]]
            t=.58 if v[3]==0 else .51
            for j in range(4):v[j]=base[j]+(v[j]-base[j])*t
            rows[k]='{{%.9g,%.9g,%.9g},%.9g,%.9g,%.9g}'%tuple(v)
    array(out,'LsPoint','ls_geo_'+key,rows)
    array(out,'unsigned char','ls_ix_'+key,tri.ravel())
    print(f'LS mesh {key}: {len(pos)} -> {len(points)} points, {len(faces)} -> {len(tri)} triangles')
    return init(p='ls_geo_'+key,index='ls_ix_'+key,np=len(points),n=len(tri)*3)

def blade_materials(used,atlas):
    # Resolve the property names by the source MDF, then read the EFX
    # instance values. Switch bool pairs use x,y, scalar pairs use z,w.
    name,={a['TypeMesh']['MaterialPath'].lower()+'.23' for _,_,a,*_ in used}
    raw=read_dump(DUMP,[name])[name]
    if raw[:4]!=b'MDF\0':raise ValueError(name)
    fields={}
    table,_,_,values=struct.unpack_from('<4Q',raw,56)
    count=struct.unpack_from('<I',raw,32)[0]
    for j in range(count):
        ptr,_,key,offset,length=struct.unpack_from('<Q4I',raw,table+j*24)
        if length!=1:continue
        end=ptr
        while end<len(raw)-1 and raw[end:end+2]!=b'\0\0':end+=2
        fields[raw[ptr:end].decode('utf-16le')]=(key,struct.unpack_from('<f',raw,values+offset)[0])
    keys=('EmissiveIntensity','AlphaPow','useVertexAlpha')
    assert [fields[k]for k in keys]==[(3856540929,1),(3869964522,1),(659121308,0)]
    levels={}
    catalog=[]
    for e,i,a,code,_,tex in used:
        shape=a['TypeMesh']
        props={z['PropertyNameUTF8Hash']:struct.unpack('<4f',bytes(z['rawValue']))
               for z in shape['properties'] if len(z['rawValue'])==16}
        def scalar(k):
            tag,default=fields[k]
            if tag not in props:return default
            x=props[tag]
            index=0 if k=='useVertexAlpha' else 2
            if x[index]!=x[index+1]:raise ValueError(('Unexpected variable blade channel',k,e['id']))
            return x[index]
        power,alpha,vertex=map(scalar,keys)
        if not (power>0 and vertex in (0,1) and alpha in (1,2) and shape['ColorRate']==1):
            raise ValueError((e['id'],shape['MeshPath']))
        rgba=list(shape['Color'].to_bytes(4,'little'))
        levels[code]=max(levels.get(code,0),power)
        catalog.append(dict(id=e['id'],part=i,mesh=code,tex=Path(tex).name,rgba=rgba,
                            emission=power,alphaPow=alpha,vertexAlpha=int(vertex)))
    # One SDR reference per mesh family; never normalize each cast separately.
    for d in catalog:d['reference']=levels[d['mesh']]
    atlas.blades=dict(source=name,properties={k:fields[k] for k in keys},rows=catalog)
    return catalog

def blade_tile(atlas,tex,alpha):
    if alpha==1:return atlas.put(tex,atlas.read(tex),0)
    # The 1114 secondary shapes share images with unrelated UV sequences.
    # Power is applied to the texture alpha only. Leave source RGB, vertex
    # alpha, the emitter fade, and unrelated users of the image alone.
    image=atlas.read(tex).copy()
    a=np.asarray(image.getchannel('A'),'f')/255.
    image.putalpha(Image.fromarray(np.rint(255*a**alpha).astype('uint8')))
    return atlas.put(tex+f'#AlphaPow{alpha:g}',image,0)

def meshdata(rows,atlas,out):
    meshes={}
    keys=[]
    defs=[]
    used=[]
    for e,s,i,a in rows:
        if 'TypeMesh' not in a:continue
        m=a['TypeMesh']
        key=m['MeshPath'][-9:-5]
        # Non-blade geometry has its own animation, masks and topology.
        if key not in ('1010','1020','1114'):continue
        used.append((e,i,a,key,m['MeshPath'].lower()+'.'+str(MESH_VERSION),m['texPaths'][0].lower()+'.28'))
    atlas.files.update(read_dump(DUMP,sorted({path for row in used for path in row[-2:]})))
    for (e,i,a,key,path,tex),look in zip(used,blade_materials(used,atlas),strict=True):
        if key not in meshes:meshes[key]=geometry(atlas.files[path],key,out)
        tile=blade_tile(atlas,tex,look['alphaPow'])
        delay,life,raw=slash_mesh_keys(e,a,{'1010':'arc','1020':'dividing','1114':'edge'}[key],(1,1),authored_order=True)
        part=np.frombuffer(raw,dtype='<f4').reshape(-1,24)
        start=len(keys)
        # The legacy transform sampler already scales k.rgb by sqrt(power).
        # Use its motion/UV/opacity only. Pack the unscaled source tint here.
        rgb=np.asarray(look['rgba'][:3])/255.
        for k in part:
            keys.append((k[:3],k[4:7],k[8:11],k[12:15],k[16:20],rgb,k[23]))
        detach=e['UnparentFrame'] if a['ParentOptions']['ParticleUseLocal'] else 0
        if e['id'] not in (14000,500,550,551,552,553,*range(10,28),30):raise ValueError(e['id'])
        defs.append(init(id=e['id'],part=i,depth=camera_depth(a),mesh=list(meshes).index(key),tex=tile,delay=delay,detach=int(detach),
                         start=start,life=life,uvwrap=int(key=='1114'),strip=int(key=='1010'),
                         emission=look['emission'],reference=look['reference'],vertexAlpha=look['vertexAlpha']))
    array(out,'LsGeo','ls_geo',list(meshes.values()))
    array(out,'LsKey','ls_key',keys)
    array(out,'LsMesh','ls_mesh',defs)
    return len(keys),len(defs)

def sprite(e,scene,i,a,atlas):
    uid=e['id']
    # 9001 is the same blade and sheath pair as 9000. Other logical ids
    # sharing a source file have different tints, roles or origins.
    if uid==9001 or 'TypeMesh'in a:return
    if 'Distortion'in a and '_05_00' in a.get('UVSequence',{}).get('UVSPath',''):return
    if 'UVSequence' not in a:raise ValueError((uid,i,list(a)))
    typ=next(k for k in a if k.startswith('Type'))
    kind={'TypeBillboard3D':'CARD','TypeRibbonLength':'LINE','TypeRibbonFollow':'FOLLOW',
          'TypeRibbonLightweight':'THREAD','TypeGpuBillboard':'GPU','TypeLightning3D':'SPECULAR',
          'TypeNodeBillboard':'CLOUD'}[typ]
    b=a[typ]
    tx,frames,rate,flags,empty=atlas.uv(a,uid,i)
    mv=a.get('Velocity3D',{})
    shape=a.get('EmitterShape3D',{})
    life=a['Life']
    t=a['Transform3D']
    anim=a.get('ScaleAnim',{})
    spin=a.get('RotateAnim',{})
    spawn=a['Spawn']
    child=e['RelationChildId']
    joint=e['JointName'].lower()
    parent=('SHEATH' if child==31 else 'BLADE' if child==30 else
            {'cog':'COG','neck_00':'NECK','l_finger_06':'LEFT','r_arm_03':'RIGHT',
             'root':'ROOT','':'POINT'}[joint])
    if a.get('ParentOptions',{}).get('BoneName') in ('L_Arm_03','L_Finger_06'):parent='LEFT'
    if uid==3010:
        if e['DelayFrame']==84:uid=3012
        elif e['DelayFrame']==86:uid=3011
        else:parent='LEFT'
    def xyz(d,k,at=0):
        return [d.get(k+c,[0,0])[at]for c in 'XYZ']
    def vec(d):
        return [d[k]for k in 'xyz']
    col=b.get('Color',b.get('Area0Color',b.get('color0',0xffffffff)))
    varied=b.get('ColorRange',col)
    power=b.get('ColorRate',b.get('Area0BlendParam',[1])[0])
    tint=next((q['Color']for q in e['params'] if q['Name']=='Color'and q['Type']==1),None)
    if tint:
        col=varied=int.from_bytes(bytes(tint[k]for k in 'rgba'),'little')
    brightness=a['ShaderSettings']['ColorBrightness']
    if not 0<=brightness<=1:raise ValueError((uid,i,brightness))
    size=[1,1,1]
    spread=[0,0,0]
    roll=rollrange=0
    cloud=[]
    if kind in ('CARD','GPU'):
        # Switch .2818730 packs its rotation one float earlier than the
        # editor labels. Use the paired bases tested by cut_flash_assets.
        roll=b['EdgeBlendRange']
        rollrange=b['Rotation'][0]
        size=[b['Rotation'][1],b['SizeScalar'][1],b['SizeX'][1]]
        spread=[b['SizeScalar'][0],b['SizeX'][0],b['SizeY'][0]]
        if kind=='GPU':size[1:]=[1,1];spread[1:]=[0,0]
    elif kind in ('LINE','FOLLOW'):
        size=[b['SizeScalar'][1],b.get('Length',b.get('StretchDistance',[0]))[0],b['Width'][1]]
        spread[0]=b['SizeScalar'][0]
        if kind=='FOLLOW':
            spread[1]=b['StretchDistance'][1]
            # In .2818730 the first scalar is adjacent to the width fields.
            # Keep this multiplier separate from the colour's packed alpha.
            size[2]*=b['AlphaRate']
    elif kind=='CLOUD':
        cloud=[b['Area%dPosition'%j]for j in range(4)]+[b['Area%dSize'%j]for j in range(4)]
        size[0],spread[0]=b['ParticleSize']
    elif kind=='THREAD':
        size=[1,b['unkn2_3'],b['unkn2_5']]
    elif kind=='SPECULAR':
        # These are untexturable refraction rays in RE, not an extra
        # slash mesh. Fold their typed specular signal into 550:1 only.
        assert uid==550 and i in (9,10) and frames==1
        dist=a['Distortion']
        assert dist['DistortionType']==1 and not dist['SpecularPower']
        tile=np.asarray(atlas.tiles[atlas.ids[tx]],dtype='f')/255.
        col=varied=dist['SpecularColor']
        power=dist['SpecularIntensity']*dist['Influence']
        size=[float(np.mean(tile[:,:,3]*tile[:,:,:3].max(axis=2))),b['unkn2_4'],b['unkn2_11']]
    xyzscale=[e['Scale'][k]*z for k,z in zip('xyz',t['LocalScale'])]
    if not all(abs(z-xyzscale[0])<.001 for z in xyzscale):raise ValueError((uid,i,xyzscale))
    args=dict(id=uid,part=i,depth=camera_depth(a),kind='LFX_'+kind,socket='LS_'+parent,
              local=a.get('ParentOptions',{}).get('ParticleUseLocal',0),
              bind=a.get('ParentOptions',{}).get('ConstFrame',[0])[0],
              release=a.get('ParentOptions',{}).get('ConstReleaseFrame',[0])[0],mask=int('Distortion' in a),
              tx=tx,frames=frames,rate=rate,flags=flags,
              n=spawn['SpawnNum'][0],loops=spawn['LoopNum'][0],interval=spawn['IntervalFrame'][0],
              delay=spawn['EmitterDelayFrame'][0],
              cap=0 if empty else b.get('instanceCount',b.get('MaxParticles',spawn['MaxParticles'])),
              rise=life['AppearFrame'],stay=life['KeepFrame'],fade=life['VanishFrame'],
              color=hex(col)+'u',other=hex(varied)+'u',power=power,brightness=brightness,size=size,spread=spread,
              localScale=xyzscale[0],pos=t['LocalPosition'],rot=t['LocalRotation'],offset=vec(e['Offset']),
              roll=roll,rollrange=rollrange,spin=spin.get('RotationAddX',[0])[0],
              add=[anim.get('Size'+s+'Add',[0])[0] for s in ('Scalar','X','Y')],
              coef=[anim.get('Size'+s,[1])[0] for s in ('ScalarCoef','XAddCoef','YAddCoef')],
              growAt=a.get('ScaleAnimDelayFrame',{}).get('frameDelay',0),
              velocity=xyz(mv,'DirectionVector'),cone=xyz(mv,'DirectionVector',1),
              speed=mv.get('Speed',[0,0]),drag=mv.get('SpeedCoef',[1])[0],
              gravity=mv.get('GravityRate',[0])[0],shape=shape.get('ShapeType',0),
              box=xyz(shape,'Range'),range=xyz(shape,'Range',1),
              shapeRot=shape.get('LocalRotation',[0]*3),angle=shape.get('ScaleHorizontal',[0,0]))
    # Capture each finite detached batch at birth. The two bursts of
    # 100 keep their link for 15f after *each* spawn, not 15f per EPV.
    gap=max(1,args['interval'])
    if args['loops'] and (not args['local'] or uid==100 and args['bind']) and parent!='POINT':
        stamps={args['delay']+j*gap+args['bind'] for j in range(args['loops'])}-{0}
        if stamps:atlas.moments.setdefault(uid,set()).update(stamps)
    if uid in (3010,34030,14000):
        assert args['loops']
        end=args['delay']+(args['loops']-1)*gap+sum(max(args[k]) for k in ('rise','stay','fade'))
        atlas.tails[uid]=max(atlas.tails.get(uid,0),end)
    if kind=='LINE':
        assert uid==9000 and b['BasingPoint']==[.5,.5] and b['ShapeDivision']==2
        assert [b['Direction'+k][0]for k in 'XYZ']==[0,0,1] and b['TextureRepeatNum'] in (1,2)
        args.update(line=[b['AlphaRate'],b['TextureRepeatNum'],a.get('FadeByAngle',{}).get('Spread',0)])
    bl=a.get('Blink')
    if bl:
        args['blink']=[bl['MinRate'],bl['MaxRate'],bl['HighFrequency'][0],bl['HighFrequencyWidth'][0],
                       bl['HighFrequency'][1],bl['LowFrequency'][0],bl['LowFrequency'][1],bl['LowFrequencyWidth'][0]]
    atlas.tones.append(dict(id=uid,part=i,depth=args['depth'],kind=kind,socket=parent,brightness=brightness,
        color=list(col.to_bytes(4,'little')),other=list(varied.to_bytes(4,'little')),power=power,
        shader=Path(a.get('EffectShader',{}).get('shaderPath','')).name,blink=bl,alpha=a.get('AlphaCorrection')))
    twist=a.get('AngularVelocity3D')
    if twist:
        if twist['RotationOrder']!=2:raise ValueError(('orbit order',uid,i))
        args.update(radius=twist['Radius'],radiusStep=twist['AddRadius'],radial=twist['AddRadiusCoef'],
                    angles=xyz(twist,'RotationAxis'),variance=xyz(twist,'RotationAxis',1),
                    turn=xyz(twist,'AddRotationAxis'),turnVar=xyz(twist,'AddRotationAxis',1),
                    spinCoef=twist['AddRotationCoef'])
    if cloud:
        args.update(cloud=cloud,speed=b['Speed'],streak=b['StretchSize'][0]*b['Stretch'],
                    stops=[hex(b[f'Area{j}Color'])+'u' for j in range(4)])
    return init(**args)

def wiredata(rows,atlas,out):
    # HunterWireObj group 160. Program 20 becomes 21 after the flight
    # timer exceeds ten. The two 21 meshes never overlap.
    layers=sorted([(e['id'],i,a) for e,s,i,a in rows if e['id'] in (50020,50021)])
    if [(uid,i) for uid,i,a in layers]!=[(50020,1),(50021,1),(50021,2)]:raise ValueError('wire layers')
    transit=layers[1][2]['Life']['KeepFrame'][0]
    if layers[2][2]['Spawn']['EmitterDelayFrame'][0]!=transit:raise ValueError('wire gap')
    clip=layers[0][2]['TypeMeshClip']['clipData']
    one,two=clip['frames']
    if clip['indices']!=[8] or one['frameTime'] or two['frameTime']!=clip['clipDuration']:raise ValueError('wire material')
    print('enum {LS_WIRE_CROSS=%d};'%transit,file=out)
    print('static const float ls_glint[3]='+val([one['value'],two['value'],two['frameTime']])+';',file=out)
    items={}
    defs=[]
    for uid,i,a in layers:
        m=a['TypeMesh']
        path=m['MeshPath'].lower()+'.'+str(MESH_VERSION)
        textures=[t.lower()+'.28' for t in m['texPaths']]
        if path not in items:
            atlas.files.update(read_dump(DUMP,[path,*[x for x in textures if x not in atlas.files]]))
            shape=MeshFile()
            shape.read(atlas.files[path],file_version=MESH_VERSION)
            buf=shape.mesh_buffer
            pos=np.array(buf.positions).reshape(-1,3)
            y=np.unique(pos[:,1])
            uvs=np.array(buf.uv0).reshape(-1,2)
            col=np.array(buf.colors).reshape(-1,4)
            if len(y) not in (5,257) or not np.allclose(uvs[:,1],.5-pos[:,1],atol=.0003):raise ValueError(path)
            steps=y[::4] if len(y)==257 else y
            name='ls_wire_'+m['MeshPath'][-9:-5]
            profile=[]
            for t in steps:
                pick=pos[:,1]==t
                # Both perpendicular sheets have the same width and fade.
                x,z=np.max(np.abs(pos[pick,::2]),axis=0)
                if abs(x-z)>.00001:raise ValueError(path)
                profile.append([t,x*100.,np.mean(col[pick,3])/255.])
            array(out,'LsWireNode',name,profile)
            items[path]=name,len(steps)
        name,count=items[path]
        if len(textures)==2 and uid==50020:
            # A moving two-texel highlight on 2000 is combined with the
            # authored 0094 albedo on the vertices of the same two sheets.
            glow=np.array(atlas.read(textures[0]),dtype='f')/255.
            if glow.shape!=(16,256,4):raise ValueError(textures)
            print('static const float ls_glow[256]='+val((glow[:,:,0]*glow[:,:,3]).max(axis=0))+';',file=out)
        tex=atlas.put(textures[-1],atlas.read(textures[-1]).copy(),0)
        defs.append(init(nodes=name,n=count,tx=tex,depth=camera_depth(a),color=hex(m['Color'])+'u',scale=m['ScaleX'][0],
                         spin=a.get('RotateAnim',{}).get('RotationAddY',[0])[0]))
    array(out,'LsWireMesh','ls_wires',defs)

def prepare(run):
    from scene_models import prepare_models
    from scene_clips import material_tracks
    from scene_gla import rank_data
    ks=events(run)
    rows=groups(run)
    with astc_decoder(run)as decoder,(run/'ls_scene_data.h').open('w',encoding='ascii')as out:
        atlas=Atlas(rows[0][1],decoder)
        print('/* Local Long Sword Switch event tables. Generated by scene_bake.py. */',file=out)
        materials=material_tracks(rows,out,array,init)
        rows=[z for z in rows if 'TypeNoDraw' not in z[-1]]
        profiles=[[e['id'],e['DelayFrame'],i,camera_depth(a)]for e,s,i,a in rows if 'FadeByDepth' in a]
        frames,meshes=meshdata(rows,atlas,out)
        wiredata(rows,atlas,out)
        models=prepare_models(rows,ks,atlas,out,array,init,val)
        table=[]
        selection=[]
        for e,s,i,a in sorted(rows,key=lambda row:row[0]['id']):
            row=sprite(e,s,i,a,atlas)
            if row:table.append(row)
            selection.append([e['id'],e['JointName'],e['RelationChildId'],e['DelayFrame'],
                              Path(s.path).name,i,'specular on 550:1' if 'TypeLightning3D' in a else 'sprite' if row else 'wire' if e['id'] in (50020,50021) else
                              'mesh' if 'TypeMesh' in a and a['TypeMesh']['MeshPath'][-9:-5] in ('1010','1020','1114')
                              else 'form' if 'TypeMesh' in a else 'shared draw' if e['id']==9001 else 'refraction omitted'])
        array(out,'LsLayer','ls_layers',table)
        moments={k:sorted(z) for k,z in atlas.moments.items()}
        longest=max(map(len,moments.values()))
        if longest>12 or max(max(z) for z in moments.values())>255:raise ValueError(moments)
        print('enum {LS_STAMPS=%d,LS_WATER_TAIL=%d,LS_TEMPER_TAIL=%d,LS_MOON_TAIL=%d};'%(
              longest,atlas.tails[14000],atlas.tails[34030],atlas.tails[3010]),file=out)
        print('typedef struct {unsigned id;unsigned char frames[LS_STAMPS];} LsSchedule;',file=out)
        array(out,'LsSchedule','ls_schedules',[(uid,vals)for uid,vals in sorted(moments.items())])
        gla=rank_data(run,atlas,out,array)
        atlas.write(run,out)
        count=len(table)
    (run/'ls_scene_keys.h').write_text('enum {\n'+',\n'.join(f'    {k}={v}' for k,v in ks.items())+'\n};\n',encoding='ascii')
    (run/'scene_sources.json').write_text(json.dumps(dict(keys=ks,layers=selection,atlas=atlas.catalog,
        depth=profiles,mesh_frames=frames,meshes=meshes,emitters=count,models=models,material=materials,gla=gla,
        blade=atlas.blades,tones=atlas.tones,empty_cutouts=atlas.empty_cutouts,moments=moments,tails=atlas.tails),indent=1,ensure_ascii=False),encoding='utf8')
    print('LS scene authored keys, meshes, mesh frames, sprite layers:',len(ks),meshes,frames,count)

if __name__=='__main__':
    run=Path(sys.argv[1]).resolve()
    if run.parent!=ROOT/'02_build/latest/runs' or not (run/'.mhgu-task').is_file():raise ValueError(run)
    prepare(run)
