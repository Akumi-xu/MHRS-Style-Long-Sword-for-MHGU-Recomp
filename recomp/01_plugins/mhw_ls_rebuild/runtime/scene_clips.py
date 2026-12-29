"""MeshMaterialEffectEvent is a TypeNoDraw event, not a sprite.
Keep only the use sites enabled by the local Long Sword providers.
"""
from pathlib import Path
import json
import struct
from scene_source import ROOT, DUMP, read_dump
from file_handlers.clip.clip_file import ClipFile

def material_tracks(rows, out, array, init):
    enum_path=ROOT/'.tools/reasy-8c35b7c/source/resources/data/enums/mhrise_enums.json'
    parts=json.loads(enum_path.read_text(encoding='utf8'))['snow.MeshMaterialEffectEvent.EffectEventPlParts']
    bits={k['name']:k['value'] for k in parts}
    assert (bits['Weapon'],bits['WeaponSub'],bits['Arm'])==(128,256,2)
    selected={}
    for e,scene,i,a in rows:
        uid=e['id']
        if 'PtBehavior' not in a:continue
        b=a['PtBehavior']
        if b['behaviorString']!='snow.MeshMaterialEffectEvent':continue
        assert 'TypeNoDraw'in a and not e['DelayFrame'] and not a['Spawn']['EmitterDelayFrame'][0]
        props={z['behaviorProperty']:z['variable'] for z in b['properties']}
        mask=int.from_bytes(bytes(props['_partsEnable']['data']),'little')
        path=bytes(props['_materialChangeClip']['data']).decode('utf-16le').rstrip('\0')+'.43'
        assert path.startswith('vfx/clip/clip_pl/clip_0004_pl_')
        loop=props.get('_loopClip',{}).get('value',0)
        life=tuple(a['Life'][k][0] for k in ('AppearFrame','KeepFrame','VanishFrame'))
        row=(path,mask,loop,life)
        # 9000 and 9001 each bind the identical material event to children
        # 30 and 31. It affects Weapon exactly once, never both sockets.
        if uid in selected:assert selected[uid]==row and uid in (9000,9001)
        selected[uid]=row
    assert {u:z[1] for u,z in selected.items()}=={2001:386,2002:386,2010:130,2011:130,
                                                 2012:130,9000:128,9001:128}
    blobs=read_dump(DUMP,sorted({x[0]for x in selected.values()}))
    frames=[]
    data=[]
    result=[]
    for uid,(path,mask,loop,life) in sorted(selected.items()):
        m=ClipFile()
        m.read(blobs[path])
        doc=m.parsed
        assert doc.nodes[-1].name=='PlayerMaterialParts'
        props={k.name:k for k in doc.properties}
        assert {'_RimEmissive','_Color'}<=set(props)
        tracks={}
        for name in ('_Blur','_Intensity','_Blend','x','y','z','w'):
            channel=props[name].keys
            assert all(k.interpolation_type==2 and not k.interpolation_ref for k in channel[:-1])
            tracks[name]=[(k.frame,struct.unpack('<d',struct.pack('<II',k.raw0,k.raw1))[0])for k in channel]
        if not all(0<=x<=255 for k in 'xyz' for _,x in tracks[k]) or not all(0<=w<=1 for _,w in tracks['w']):
            raise ValueError(('unexpected RimEmissive color ranges',path))
        def sample(name,t):
            seq=tracks[name]
            for (a,v),(b,w) in zip(seq,seq[1:]):
                if a<=t<=b:return v+(w-v)*(t-a)/(b-a)
            raise ValueError((name,t))
        times=sorted({t for seq in tracks.values()for t,_ in seq})
        assert len(times)>=2 and times[0]==0 and times[-1]==doc.header.total_frame
        data.append(init(id=uid,parts=mask,start=len(frames),count=len(times),loop=loop,
                         appear=life[0],keep=life[1],vanish=life[2]))
        for t in times:
            frames.append(init(t=t,blur=sample('_Blur',t),intensity=sample('_Intensity',t),
                       blend=sample('_Blend',t),rgb=[sample(k,t)for k in 'xyz'],w=sample('w',t)))
        result.append(dict(id=uid,mask=mask,life=life,clip=Path(path).name,loop=loop,tracks=tracks))
    array(out,'LsRimKey','ls_rim_keys',frames)
    array(out,'LsRimTrack','ls_rim_tracks',data)
    return result
