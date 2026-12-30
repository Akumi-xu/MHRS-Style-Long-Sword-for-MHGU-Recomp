"""Extend the already trimmed w07 overlay in the isolated Runtime stage."""
from pathlib import Path
import sys, struct, zlib, json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tools'))
from import_rise_silk import read_member, MotionList, convert, encode_bank, gu_lmt, qslerp
# w07 403..424. node, bank, motion, source end (0 for condition exits).
rows=[(1157,100,455,70),(1156,1,455,70),(1154,1,45,0),(1159,1,46,0),
      (336,100,400,35),(337,100,403,35),(601,1,5,0),(606,1,6,0),
      (605,100,450,56),(602,1,450,56),(610,100,451,50),(607,1,451,50),
      (384,1,15,0),(391,1,21,0),(388,1,30,0),(396,1,33,0),
      (613,1,20,0),(633,1,26,0),(616,100,451,50),(615,1,451,50),
      (636,100,450,56),(635,1,450,56)]

def long_down(graph,common,slot,clip):
    # GU freezes the landing clock during the optional wait. Match both
    # sides to the first pose of the LS down loop without advancing GU.
    back=slot in (420,423,424)
    loop,lead,split=(637,634,632) if back else (617,614,612)
    def common_clip(node,m,frames):
        motion=next(v for k,v in graph[node][1] if k=='PlayerPlayMotion2')
        assert (motion['v3_BankID'],motion['v4_MotionID'])==(1,m)
        c=convert(common,m,fps=60)
        assert c['frames']==frames
        return c
    rest=common_clip(loop,28 if back else 27,119)
    landing=slot<=420
    if landing:
        assert clip['frames']==(129 if back else 123)
    else:
        assert any(e[0]==lead for e in graph[loop][2])
        assert any(e[0]==split for e in graph[lead][2])
        assert any(e[0]==rows[slot-403][0] for e in graph[split][2])
        start=common_clip(lead,7 if back else 11,36 if back else 59)
        clip['frames']+=start['frames']-1
    for i,t in enumerate(clip['tracks']):
        if t['usage']==4:
            t['values']=[(0.,0.,0.,1.)]*clip['frames']
            continue
        def keys(c):
            u=c['tracks'][i]
            assert (t['bone'],t['usage'])==(u['bone'],u['usage'])
            return u['values']
        def mix(a,b,w):
            if t['usage'] in (0,3):return qslerp(a,b,w)
            return tuple(x+(y-x)*w for x,y in zip(a,b))
        v=t['values']
        if not landing:
            first=keys(start)
            # Fade the small sheathed variant offset over the splice.
            for j in range(4):
                v[j]=mix(v[j],first[-1],1-j/4)
            v[:0]=first[:-1]
        for j in range(4):
            k=-1-j if landing else j
            v[k]=mix(v[k],keys(rest)[0],1-j/4)
        assert len(v)==clip['frames']

def bake(run):
    assert run.parent==here.parents[2]/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
    if not (run/'lsgraph.json').is_file():
        from source_flow import parse
        parse(run)
    missing=[name for name in ('plw_longsword_100.motlist.528','plc_damage_001.motlist.528') if not (run/name).is_file()]
    if missing:
        from source_flow import sa
        sa.extract(run,['player/mot/'+name for name in missing])
    path=Path('arc/player/quest/w07.arc')
    from resources import source, reaction_layout
    arc=bytearray((source/path).read_bytes())
    entry,flags,bank=read_member(arc)
    size,_,offset=struct.unpack_from('<III',arc,entry+68)
    assert offset+size==len(arc) and entry==172
    graph=json.loads((run/'lsgraph.json').read_text(encoding='utf8'))
    lists={k:MotionList((run/name).read_bytes()) for k,name in
           [(100,'plw_longsword_100.motlist.528'),(1,'plc_damage_001.motlist.528')]}
    first=reaction_layout(source)
    if first==22:raise ValueError('Long knockdowns already present')
    if first==16:
        # The input profile already owns 403..424. Only replace its six
        # verified short slots in the in-memory copy, leaving aliases alone.
        bank=bytearray(bank)
        struct.pack_into('<6I',bank,8+419*4,*([0]*6))
    clips=[]
    for i,(node,b,m,end) in enumerate(rows[first:],first):
        name,actions,edges=graph[node]
        motion=next(v for k,v in actions if k=='PlayerPlayMotion2')
        assert name.startswith('root.damage.') and (motion['v3_BankID'],motion['v4_MotionID'])==(b,m)
        assert not end or any(k=='Fsm2ConditionMotionEnd' and t[0]==end for _,_,k,_,t,_ in edges)
        assert not gu_lmt.anims(bank)[403+i]
        clip=convert(lists[b],m,fps=60)
        frames=end+1 if end else clip['frames']
        for t in clip['tracks']:
            assert len(t['values'])>=frames,(node,clip['frames'])
            t['values']=t['values'][:frames]
            if t['usage']==4:t['values']=[(0.,0.,0.,v[3]) for v in t['values']]
        clip.update(index=len(clips),native_index=101,frames=frames)
        if i>=16:long_down(graph,lists[1],403+i,clip)
        clips.append(clip)
    encoded=bytearray(encode_bank(bank,clips))
    for clip,h in zip(clips,gu_lmt.anims(encoded),strict=True):
        struct.pack_into('<II4f',encoded,h+8,clip['frames'],0xffffffff,0,0,0,0)
        struct.pack_into('<II',encoded,h+0x30,0x00800000,0)
    bank=gu_lmt.splice(bank,encoded,[(i,403+first+i) for i in range(len(clips))])
    data=zlib.compress(bank,9)
    struct.pack_into('<II',arc,entry+68,len(data),flags|len(bank))
    dest=run/'ship/mods/RiseLS/romfs/nativeNX'/path
    dest.write_bytes(arc[:offset]+data)
    print(f'w07 {403+first}..424', [x['frames'] for x in clips])
if __name__=='__main__':bake(Path(sys.argv[1]).resolve())
