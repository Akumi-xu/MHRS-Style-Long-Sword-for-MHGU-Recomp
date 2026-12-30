"""Long Sword weapon Gla channels and source blade coverage, separate from CLIP.
Keep only a small view-independent SEM lookup. No source weapon mesh is shipped.
"""
from pathlib import Path
import struct
import numpy as np
from PIL import Image
from scene_source import DUMP,REGISTRY,read_dump,query,SimpleNamespace
from sunbreak_fx import MeshFile,MESH_VERSION

def sem_switch(data):
    # Gla uses the SEM channel, Switch BC4 UNORM in 2-block GOB pairs.
    magic,ver,w,h,depth,_,fmt,layout=struct.unpack_from('<4sI4HII',data)
    offset,stored,padded=struct.unpack_from('<QII',data,40)
    if ((magic,ver,w,h,depth,fmt,layout)!=(b'TEX\0',28,512,512,1,80,1) or
        not (0<stored<=padded==w*h//2 and offset+stored<=len(data))):
        raise ValueError('Unexpected LS SEM texture')
    raw=np.zeros(padded,np.uint8)
    raw[:stored]=np.frombuffer(data,np.uint8,stored,offset)
    y,x=np.indices((h//4,w//8))
    gx,gy=1<<data[33],1<<(data[32]&15)
    group=(y//(8*gy)*(w//(32*gx))+x//(gx*4))*gx*gy
    gob=group+x//4%gx*gy+y//8%gy
    unit=((x&2)<<3)|((x&1)<<1)|((y&6)<<1)|(y&1)
    linear=raw[(gob*32+unit)[...,None]*16+np.arange(16)].tobytes()
    return np.asarray(Image.frombytes('L',(w,h),linear,'bcn',4))

def coverage(mesh,tex):
    # Rasterise each *original* cross-section in blade space. The two
    # sides share a mask. Reproject by longitudinal distance and relative
    # blade width, not by GU's unrelated material UVs.
    obj=MeshFile()
    obj.read(mesh,file_version=MESH_VERSION)
    body,=(s for s in obj.meshes[0].lods[0].mesh_groups[0].submeshes
           if obj.material_names[s.material_index]=='Body')
    buf=obj.mesh_buffer
    k=body.faces_index_offset
    tri=np.array(buf.faces[k:k+body.indices_count]).reshape(-1,3)+body.verts_index_offset
    p=np.array(buf.positions).reshape(-1,3)[tri]
    uv=np.array(buf.uv0).reshape(-1,2)[tri]
    zhi=float(p[:,:,2].max())
    assert 2.6<zhi<2.62 and np.all((uv>=0)&(uv<=1))
    sem=sem_switch(tex).astype(np.float32)
    h,w=256,48
    rows=np.zeros((h,w),np.float32)
    for iz,z in enumerate((np.arange(h)+.5)*zhi/h):
        mask=(p[:,:,2].min(1)<=z)&(p[:,:,2].max(1)>z)
        section=np.concatenate([p[mask][:,:,[0,2]],uv[mask]],axis=2)
        edges=np.roll(section,-1,axis=1)
        hit=(section[:,:,1]<=z)!=(edges[:,:,1]<=z)
        a=section[hit]
        v=edges[hit]-a
        x=a+v*((z-a[:,1:2])/v[:,1:2])
        if not x.size:continue
        left,right=x[:,0].min(),x[:,0].max()
        mid=left+(np.arange(w)+.5)*(right-left)/w
        for a,b in x.reshape(-1,2,4):
            if abs(a[0]-b[0])<1.e-7:continue
            t=(mid-a[0])/(b[0]-a[0])
            valid=(t>=0)&(t<=1)
            if not valid.any():continue
            u,v=(a[2:]+(b[2:]-a[2:])*t[valid,None]).T
            # Sample the BC4 channel in linear space at texel centres. A
            # nearest lookup both shifted the gradient and dropped thin
            # highlights at the original blade boundary.
            su=np.clip(u*512-.5,0,511)
            sv=np.clip(v*512-.5,0,511)
            x0,y0=su.astype(int),sv.astype(int)
            x1,y1=np.minimum(511,x0+1),np.minimum(511,y0+1)
            fx,fy=su-x0,sv-y0
            top=sem[y0,x0]*(1-fx)+sem[y0,x1]*fx
            bottom=sem[y1,x0]*(1-fx)+sem[y1,x1]*fx
            rows[iz,valid]=np.maximum(rows[iz,valid],top*(1-fy)+bottom*fy)
    if rows[:40].max()!=0 or rows[-32:].mean()<30:raise ValueError('Unexpected blade coverage')
    img=Image.new('RGBA',(w,h),'white')
    img.putalpha(Image.fromarray(np.rint(rows).astype('uint8')))
    return img

def rank_data(run,atlas,out,array):
    mat=[f'weapon/longsword/gimmick/materialgimmick/longsword_matgmk{k:03}.user.2' for k in (0,2,5)]
    prefix='weapon/longsword/l_swd003/'
    mdf=prefix+'ls_swd003.mdf2.23'
    geo=prefix+'ls_swd003.mesh.'+str(MESH_VERSION)
    sem=prefix+'l_swd003_sem_msk1.tex.28'
    blobs=read_dump(DUMP,[*mat,mdf,geo,sem])
    m=blobs[mdf]
    def path(address):
        start=struct.unpack_from('<Q',m,address)[0]
        end=start
        while end<len(m)-1 and m[end:end+2]!=b'\0\0':end+=2
        return m[start:end].decode('utf-16le')
    if m[:4]!=b'MDF\0' or path(16)!='Body':raise ValueError('LS MDF')
    # Look up identifiers stored in the two resources, without inferring
    # shader names from neighbouring entries.
    tex_at=struct.unpack_from('<Q',m,64)[0]
    slot={path(tex_at+i*32):path(tex_at+i*32+16)for i in range(struct.unpack_from('<I',m,36)[0])}
    assert slot['WE_EmissiveMap'].lower()+'.28'==sem
    prop_at=struct.unpack_from('<Q',m,56)[0]
    prop={struct.unpack_from('<I',m,prop_at+i*24+8)[0]:path(prop_at+i*24)
          for i in range(struct.unpack_from('<I',m,32)[0])}
    assert {'Gla_color','Gla_Emissive_Intensity','Rim_Emissive_Blend','Rim_Emissive_Blur',
            'Rim_Emissive_intensity','UseWEMI_RGBA_or_R'}<=set(prop.values())
    # This model selects the single SEM channel. The second material
    # uses NullBlack for its own emissive map, not the blade lookup.
    base=struct.unpack_from('<Q',m,80)[0]
    use=next(prop_at+i*24 for i in range(len(prop)) if path(prop_at+i*24)=='UseWEMI_RGBA_or_R')
    assert struct.unpack_from('<f',m,base+struct.unpack_from('<I',m,use+16)[0])[0]==1
    assert path(96)=='Body__TWO'
    secondary=struct.unpack_from('<Q',m,144)[0]
    assert {path(secondary+i*32):path(secondary+i*32+16).lower() for i in
            range(struct.unpack_from('<I',m,116)[0])}['WE_EmissiveMap']=='systems/rendering/nullblack.tex'
    matrix=[]
    for name in mat:
        f=run/Path(name).name
        f.write_bytes(blobs[name])
        doc=query(SimpleNamespace(source=f,registry=REGISTRY,limit=60,klass=None,
                   type_id=None,instance=None,field=None,strings=None))
        data={o['instance']:{k:v['value']for k,v in o['fields'].items()}for o in doc['instances']}
        channels={prop[x['_MaterialVariableNameHash']]:x for x in data.values() if '_KijinLv0'in x}
        def track(channel):
            q=channels[channel]
            for name in ('_WeaponOff','_Shop'):
                event=data[q[name]]
                val=event['_Value']
                assert event['_Enable'] and not (any(val.values()) if isinstance(val,dict)else val)
            values=[data[q['_KijinLv'+str(i)]]for i in range(4)]
            assert all(t['_Enable']for t in values)
            return [t['_Value'] for t in values]
        matrix.append([[color[k] for k in 'xyzw']+[level]
                       for color,level in zip(track('Gla_color'),track('Gla_Emissive_Intensity'))])
    assert matrix[0]==matrix[1]==matrix[2] and matrix[0][0]==[0]*5
    table=matrix[0]
    array(out,'LsGlaRank','ls_gla_levels',[[v[:3],v[3]*v[4]]for v in table])
    img=coverage(blobs[geo],blobs[sem])
    tile=atlas.put(sem+'#blade',img,0)
    print('enum { LS_GLA_TILE='+str(tile)+' };',file=out)
    return dict(source=[*mat,mdf,geo,sem],levels=table,extent=img.size,
                profile=[round(x,2)for x in np.asarray(img)[:,:,3].reshape(8,-1).mean(1)])
