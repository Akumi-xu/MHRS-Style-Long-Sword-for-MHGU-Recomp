"""Local Switch Long Sword sources for the ordinary Relink scene pass only.

No PAK, serialized RE object, or editor dump is an installation input. Resolve
the enabled groups on each provider, including duplicate ids with different
parents. Seek named files in descending patch order.
"""
from pathlib import Path
from types import SimpleNamespace
import json
import sys

def camera_depth(attrs):
    """EFX property 127, in metres. Zero pairs disable the respective ramp."""
    fade=attrs.get('FadeByDepth')
    if fade is None:return [0.]*4
    ns,ne,fs,fe=values=[fade[k] for k in ('NearStart','NearEnd','FarStart','FarEnd')]
    if not (0<=ns<=ne<float('inf') and 0<=fs<=fe<float('inf')):raise ValueError(fade)
    return values

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT/'06_tools'), str(HERE.parent/'vfx_extract')]
from sunbreak_fx import DUMP, read_dump, load, read_efx, document_data, Scene
from tools.cli.formats.rsz import query
from file_handlers.motion.mhr.codec import MHR_MOTION_FORMAT_CODEC as codec

REGISTRY = ROOT/'.tools/reasy-8c35b7c/source/resources/data/dumps/rszmhrise.json'
BANK = 'plw_longsword_100.motlist.528'
PROVIDERS = {
    'vfx/provider/epv_pl/epv_l-swd/epvs-prg_0004_l-swd_00_0000.pfb.17': 0,
    'vfx/provider/epv_pl/epv_l-swd/epvs-mot_0004_l-swd_00_0000.pfb.17': 10000,
    'vfx/provider/epv_pl/epv_l-swd/epvs_0004_l-swd_00_0000.pfb.17': 25000,
    'vfx/provider/epv_pl/epv_pl-cm/epvs-prg_0004_pl-cm_00_0000.pfb.17': 30000,
    'vfx/provider/epv_pl/epv_pl-cm/epvs-prg_0004_pl-cm_64_0000.pfb.17': 50000,
}

def bindings(run):
    wire = 'player/prefab/hunterwirebase.pfb.17'
    raw = read_dump(DUMP, [*PROVIDERS,wire])
    if b'epvc_0004_pl-cm_64_0000.pfb' not in raw[wire].lower().replace(bytes([0]),b''):
        raise ValueError('unexpected hunterwirebase provider')
    for path,base in PROVIDERS.items():
        f = run/Path(path).name
        f.write_bytes(raw[path])
        items = query(SimpleNamespace(source=f, registry=REGISTRY, limit=5000,
                    klass=None,type_id=None,instance=None,field=None,strings=None))
        obj = {o['instance']: {k:v['value'] for k,v in o['fields'].items()}
               for o in items['instances']}
        for o in obj.values():
            if 'ID' not in o or 'v0' not in o:
                continue
            if base==30000 and o['ID'] not in (4020,4030,4600):
                continue
            if base==50000 and o['ID'] not in (13,20,21,22,23):
                continue
            groups = [obj[j]['GroupNameLv0'] for j in o['GroupNameParameters'] if obj[j]['Enable']]
            params = [obj[j] for j in o.get('ExternParameters',[]) if j in obj]
            yield dict(o,id=o['ID']+base,group=groups,params=params)

def events(run):
    # Keep the raw clock in the graph. GU offsets and charge eligibility
    # belong in the combat adapter, never in the resource compiler.
    import source_flow
    if not (run/'lsgraph.json').is_file():
        source_flow.parse(run)
    if not (run/BANK).is_file():
        source_flow.sa.extract(run,['player/mot/'+BANK])
    graph = json.loads((run/'lsgraph.json').read_text(encoding='utf8'))
    def frame(node,element,container=150):
        row, = (a for k,a in graph[node][1] if k.startswith('SetEffect') and
                a.get('containerID')==container and a.get('_ElementID')==element)
        return int(row['_Frame'])
    indexes = (4219,4027,4038,4038,4038,4040,4286,4078,4081,4081,4138,
               4138,4142,4139,4139,4139,4135,4132)
    keys = {'LS_EDGE_%d'%k:frame(i,k) for k,i in enumerate(indexes,10)}
    keys.update(LS_DRAW=frame(2,9000),LS_HIDE=frame(3,9001),LS_HIDE_MOVE=frame(7,9001),
                LS_SAKURA_END=frame(4097,9001),LS_TEMPERED_ARM=frame(4300,4030,100),
                LS_TEMPERED_HIT=frame(4300,30),LS_TEMPERED_MISS=frame(4301,30),
                LS_TEMPERED_BEGIN=frame(4298,300),LS_SACRED_1=frame(4330,553),
                LS_SACRED_2=frame(4320,552),LS_SACRED_3A=frame(4317,551),
                LS_SACRED_3B=frame(4317,550),LS_IAI_CUT=frame(4267,500),
                LS_FORESIGHT=frame(4166,300),LS_SAKURA_PAID=frame(4094,100))
    for key,n in zip(('I','II','III','ROUND','UPPER','SPLIT','RECKON','AIR1','AIR2','AIR3','IAI'),
                     (4219,4027,277,278,4286,287,4081,4132,4138,4139,4267)):
        keys['LS_BODY_'+key]=frame(n,100)
    moon,=(a for k,a in graph[4343][1] if k=='SetEffectAndScale')
    assert moon['_ElementID']==3010 and moon['containerID']==150
    keys['LS_MOON_BASE']=int(moon['_BaseScale'])
    keys['LS_MOON_RADIUS']=int(moon['_CurrentScale'])
    for create,detach,key,hand in ((4093,4100,'LS_KICK',False),(4094,4095,'LS_SAKURA',True)):
        take,=(a for k,a in graph[create][1] if k=='HunterWireCreate')
        end,=(a for k,a in graph[detach][1] if k=='HunterWireDetach')
        if take['_IsRightHand']!=hand or not take['_IsCogBase'] or take['_RegisterNo'] or take['_MotType'] or end['_Time']:
            raise ValueError(('unexpected wire route',create))
        keys[key+'_THREAD']=int(take['_StartTime'])
        keys[key+'_TRAVEL']=int(take['_MoveTime'])
        for field in ('StartPos','EndPos'):
            for axis,d in zip('XYZ',take['_'+field]):
                keys[key+'_'+field[:-3].upper()+'_'+axis]=int(round(d*100))
    assert keys['LS_IAI_CUT']==50 and frame(4333,553)==keys['LS_SACRED_1']
    assert frame(4145,22)==keys['LS_EDGE_22']
    for i in range(2961,2965):
        assert frame(i,9000)==0 and any(a.get('_OldState')==2 for _,a in graph[i][1])
    def walk(n):
        yield n
        for c in n.children:
            yield from walk(c)
    clips={(151,'50-200'):'LS_NORMAL_GATHER',(151,'50-201'):'LS_NORMAL_CLICK',
           (156,'50-200'):'LS_QUICK_GATHER',(156,'50-201'):'LS_QUICK_CLICK',
           (127,'50-4000'):'LS_SERENE_CUT',(135,'50-100'):'LS_HELM_CUT',
           (159,'100-4600'):'LS_TEMPERED_THREAD',(161,'50-6000'):'LS_SACRED_HOLD'}
    doc=codec.parse((run/BANK).read_bytes(),label=BANK)
    for slot in doc.slots:
        if not slot.payload:continue
        for seq in slot.payload.value.sequences:
            for n in walk(seq.clip.root):
                if not n.name.endswith('.VFXRangeTrack'):continue
                for prop in n.properties:
                    if prop.name!='EffectId' or not prop.keys:continue
                    key=clips.pop((slot.motion_id,prop.keys[0].value),None)
                    if not key:continue
                    keys[key]=int(prop.keys[0].frame)
                    if len(prop.keys)>1:
                        keys[key+'_END']=int(prop.keys[-1].frame)
    if clips:raise ValueError(('Unresolved VFX ranges',clips))
    return keys

def shell_sources(run):
    # Original hit and movement records are deliberately separate. Keep
    # only the effect explicitly bound to a LongSwordShell main list.
    names=('muiltihit_spining','muiltihit_spining2','iaisuccess','kabutowari','spacing','spacingaddslash')
    targets={f'player/shell/longsword/shell/longswordshell{kind:03}/user_data/effect/{name}_effect.user.2':name
             for name,kind in zip(names,(0,0,0,0,10,20))}
    mapping={}
    for path,raw in read_dump(DUMP,targets).items():
        f=run/Path(path).name
        f.write_bytes(raw)
        rows=query(SimpleNamespace(source=f,registry=REGISTRY,limit=30,
                    klass=None,type_id=None,instance=None,field=None,strings=None))
        obj={o['instance']:{k:v['value']for k,v in o['fields'].items()}for o in rows['instances']}
        parent,=(x for x in obj.values() if '_mainEffectList'in x)
        key,=(obj[k] for k in parent['_mainEffectList'] if obj[k]['_enable'])
        mapping[targets[path]]=[key['_containerID'],key['_elementID']]
    if mapping!={name:([250,11] if i<2 else [-999,-999]) for i,name in enumerate(names)}:
        raise ValueError(('Unknown LS shell effect links',mapping))
    (run/'ls_shell_links.json').write_text(json.dumps(mapping,indent=2),encoding='ascii')

def groups(run):
    shell_sources(run)
    records=list(bindings(run))
    if [sum(base<=e['id']<end for e in records) for base,end in
            ((0,10000),(10000,25000),(25000,30000))]!=[54,5,2]:
        raise ValueError('Unexpected Long Sword EPV input')
    # Both the trigger group and delayed counter cut come from the same
    # providers as the spirit levels. Never load the retired GU assets.
    keep={*range(10,28),30,100,300,310,500,550,551,552,553,
          2000,2001,2002,2010,2011,2012,2020,2021,3000,3001,3005,3010,9000,9001,
          10100,10200,10201,14000,16000,25011,34020,34030,34600,50013,50020,50021,50022,50023}
    paths=[e['v0'][0]+'.2818730' for e in records if e['id'] in keep]
    scenes={s.path:s for s in load(paths,geometry=False)}
    # Read only the shared Slash flares and two fragment populations.
    # Do not modify ordinary physical or elemental hit feedback.
    from sunbreak_fx import UvsFile
    hit='vfx/editor/efd_cm/efd_0004_cm_00_0000.efx.2818730'
    doc=document_data(read_efx(read_dump(DUMP,[hit])[hit],hit))
    base=next(iter(scenes.values()))
    group={g['name']:set(g['indices']) for g in doc['groups']}
    assert {3,8,9,10} <= group['0:Slash_L'] & group['1:Slash_S']
    scenes[hit]=Scene(hit,doc,base.blobs,base.sequences)
    uvpaths=set()
    for index in (3,8,9,10):
        uv=next(a['fields']for a in doc['entries'][index]['attributes'] if a['type']=='UVSequence')
        uvpaths.add(uv['UVSPath'].lower()+'.7')
    for k,raw in read_dump(DUMP,sorted(uvpaths)).items():
        uv=UvsFile()
        uv.read(raw,7)
        base.sequences[k]=uv
    base.blobs.update(read_dump(DUMP,sorted({t.path.lower()+'.28' for k in uvpaths
                          for t in base.sequences[k].textures if t.path})))
    records.append(dict(id=40001,group=['1:Slash_S'],v0=[hit[:-8]],JointName='',
                       RelationChildId=-1,RelationType=1,UnparentFrame=0,params=[],
                       Offset=dict(x=0,y=0,z=0),Scale=dict(x=1,y=1,z=1),DelayFrame=0))
    result=[]
    for e in records:
        uid=e['id']
        if uid not in keep|{40001}:continue
        scene=scenes[e['v0'][0]+'.2818730']
        doc=scene.document
        if e['group'] and doc['groups']:
            group,=(g for g in doc['groups'] if g['name']==e['group'][0])
            indices=group['indices']
        else:indices=range(len(doc['entries']))
        for i in indices:
            a={v['type']:v['fields'] for v in doc['entries'][i]['attributes']}
            if 'Spawn' not in a or ('TypeNoDraw' in a and 'PtBehavior' not in a):continue
            if uid==40001 and i not in (3,8,9,10):continue
            result.append((e,scene,i,a))
    return result
