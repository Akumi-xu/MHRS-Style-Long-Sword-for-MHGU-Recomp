"""Extend the already trimmed w07 overlay in the isolated Runtime stage."""
from pathlib import Path
import sys, struct, zlib, json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'tools'))
from import_rise_silk import read_member, MotionList, convert, encode_bank, gu_lmt
# w07 403..424. node, bank, motion, source end (0 for condition exits).
rows=[(1157,100,455,70),(1156,1,455,70),(1154,1,45,0),(1159,1,46,0),
      (336,100,400,35),(337,100,403,35),(601,1,5,0),(606,1,6,0),
      (605,100,450,56),(602,1,450,56),(610,100,451,50),(607,1,451,50),
      (384,1,15,0),(391,1,21,0),(388,1,30,0),(396,1,33,0),
      (383,1,16,0),(392,1,22,0),(386,100,452,70),(385,1,452,70),
      (395,100,453,70),(394,1,453,70)]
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
    from resources import source
    arc=bytearray((source/path).read_bytes())
    entry,flags,bank=read_member(arc)
    size,_,offset=struct.unpack_from('<III',arc,entry+68)
    assert offset+size==len(arc) and entry==172
    graph=json.loads((run/'lsgraph.json').read_text(encoding='utf8'))
    lists={k:MotionList((run/name).read_bytes()) for k,name in
           [(100,'plw_longsword_100.motlist.528'),(1,'plc_damage_001.motlist.528')]}
    clips=[]
    for i,(node,b,m,end) in enumerate(rows):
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
        clip.update(index=i,native_index=101,frames=frames)
        clips.append(clip)
    encoded=bytearray(encode_bank(bank,clips))
    for clip,h in zip(clips,gu_lmt.anims(encoded),strict=True):
        struct.pack_into('<II4f',encoded,h+8,clip['frames'],0xffffffff,0,0,0,0)
        struct.pack_into('<II',encoded,h+0x30,0x00800000,0)
    bank=gu_lmt.splice(bank,encoded,[(i,403+i) for i in range(len(rows))])
    data=zlib.compress(bank,9)
    struct.pack_into('<II',arc,entry+68,len(data),flags|len(bank))
    dest=run/'ship/mods/RiseLS/romfs/nativeNX'/path
    dest.write_bytes(arc[:offset]+data)
    print('w07 403..424', [x['frames'] for x in clips])
if __name__=='__main__':bake(Path(sys.argv[1]).resolve())
