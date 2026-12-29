"""Read the Switch Long Sword graph into the isolated work directory."""
from pathlib import Path
import sys,struct,json
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path[:0]=[str(root/'01_plugins/rise_switch_axe'),str(root/'06_tools')]
import source_sa as sa

def parse(dest):
    name='longsword.motfsm2.43'
    info=sa.extract(dest,['player/fsm/longsword/'+name])
    print(info)
    if info[0][2:]!=(43,2167548) or not info[0][1].endswith('patch_015.pak'):
        raise ValueError('Review the Long Sword overlay')
    buf=(dest/name).read_bytes()
    doc=sa.MotfsmFile()
    doc.set_rsz_type_info_path(sa.REASY/'source/resources/data/dumps/rszmhrise.json')
    doc.read(buf)
    doc.type_registry.get_type_info(0x320b4a45)['crc']='15902356'
    graph=sa.MotfsmGraph(doc)
    start,at=struct.unpack_from('<QQ',buf,24)
    count,size=struct.unpack_from('<II',buf,48)
    assert at+36*size==len(buf)
    maps=dict(struct.iter_unpack('<Ii',buf[start:start+8*count]))
    def obj(a):
        if not a:return ['',{}]
        kind=a.class_name.split('.')[-1].replace('PlayerFsm2Action','').replace('PlayerFsm2Condition','')
        return [kind,{f.name:([getattr(x,'value',x) for x in f.data.values] if f.is_array else f.value)
                      for f in a.fields if f.name not in ('v1_GUID','v0_ID','v1_ID','v0_Enabled')}]
    rows=[]
    for i,n in enumerate(graph.nodes):
        acts=[]
        for ref in n.actions:
            a=doc.references.action(ref.id_hash,ref.ex_id)
            if a and not any(f.name=='v0_Enabled' and not f.value for f in a.fields):acts.append(obj(a))
        edges=[]
        for e in graph.outgoing[i]:
            if e.error:raise ValueError((i,e))
            if e.kind=='child':continue
            t=None
            if e.kind=='state':
                st=n.states[e.position]
                refs=st.mStates.values
                if st.TransitionMaps in maps:
                    _,flags,end,entry,blend=struct.unpack_from('<IIfff',buf,at+36*maps[st.TransitionMaps])
                    t=[end,entry,blend,flags]
            elif e.kind=='start': refs=n.transitions[e.position].mStartTransitionEvent.values
            else:refs=[]
            events=[obj(doc.references.object_instance('transition_events',x)) for x in refs]
            edges.append([e.target,e.kind,*obj(doc.references.object_instance('conditions',e.condition)),t,events])
        rows.append([graph.path(i),acts,edges])
    print(len(rows),len(graph.edges))
    (dest/'lsgraph.json').write_text(json.dumps(rows,default=str),encoding='utf8')
# Stable ids from patch_015. Keep the role of each edge explicit. Combo
# selectors and motion links are still resolved by the Long Sword adapter.
def emit(dest):
    rows=json.loads((dest/'lsgraph.json').read_text(encoding='utf8'))
    assert len(rows)==4478
    def edge(node,target,cmd,kind='PlayerFsm2Command'):
        match=[(d,t,e) for j,k,c,d,t,e in rows[node][2] if j==target and k=='state' and c.startswith(kind) and d.get('CmdType')==cmd]
        assert len(match)==1,(node,target,cmd,match)
        return match[0]
    lines=['/* Derived by source_flow.py from the Long Sword Switch patch_015 graph. */',
           '#pragma once','enum {']
    for label,i,j,cmd in [('ROLL_DRAW',5,111,21),('ROLL_SPIRIT',5,112,22),
        ('IAI_BIG',4261,4260,8),('IAI_SMALL',4256,4259,2),
        ('FAST_BIG',4264,4260,8),('FAST_SMALL',4265,4259,2)]:
        d,_,events=edge(i,j,cmd)
        lines.append(f'    LS_{label}={int(d["StartFrame"])}, LS_{label}_PRE={int(d["PreFrame"])},')
        if 'BIG' in label or 'SMALL' in label:assert events[0][1]['_LimitAngle']==60
    # A and B replay the same clip, but only B owns Cmd2. A is a
    # zero-blend Cmd8 shortcut. Keep the segment handoff in the export.
    assert [(j,c) for j,_,c,*_ in rows[302][2]]==[(4264,'LongSwordQuickSheath'),(4261,'')]
    def aim(e):
        return [(a['_AngleSetType'],a['_LimitAngle']) for _,a in e if '_AngleSetType' in a]
    for label,a,b,mot in [('IAI',4261,4256,151),('FAST',4264,4265,156)]:
        for node in (a,b):
            assert [v['v4_MotionID'] for k,v in rows[node][1] if k=='PlayerPlayMotion2']==[mot]
        assert any(k=='MotionSpdSkillWeaponOff' for k,_ in rows[a][1])==(mot==151)
        assert [d['CmdType'] for _,_,_,d,_,_ in rows[a][2] if 'CmdType' in d]==[8]
        assert [d['CmdType'] for _,_,_,d,_,_ in rows[b][2] if 'CmdType' in d]==[8,2]
        _,transfer,_=edge(a,b,None,'Fsm2ConditionMotionEnd')
        _,opening,events=edge(a,4260,8)
        assert aim(events)==[(4,60)] and transfer[2]==0 and transfer[1]==transfer[0]+1
        assert opening[:3]==[0,0,0]
        for node in (b,4257):
            for target,cmd in ((4260,8),(4259,2)):
                d,t,events=edge(node,target,cmd)
                assert aim(events)==[(4,60)] and t[:3]==[0,0,10]
                if node==4257 or cmd==8:assert d['StartFrame']==d['PreFrame']==0
        lines.append(f'    LS_{label}_A_END={int(transfer[0])}, LS_{label}_B={int(transfer[1])},')
    assert [d.get('CmdType') for _,_,_,d,_,_ in rows[4257][2]][:3]==[24,8,2]
    lines.append('    LS_IAI_A_BLEND=0, LS_IAI_B_BLEND=10, LS_IAI_TURN=60,')
    # Charged Cmd51 is the same command class as the sampled Spirit
    # combo. Plain attacks can also say 51 but have a different condition.
    for node,target,cost in [(4020,276,15),(4027,4029,20),(4078,288,25),
                             (4259,276,15),(4267,4029,20),(4168,4167,25)]:
        d,_,events=edge(node,target,51,'PlayerFsm2CommandLongSword')
        assert (d['_conditionWpEnum'],d['_commandWpEnum'],d['_Gauge'])==(1,0,cost)
        assert any(k=='PlayerFsm2EventLongSwordSubGauge' for k,_ in events)
    for target,cmd in [(4006,2),(4010,1)]:
        ok,transition,events=edge(4168,target,cmd)
        assert not aim(events)
        for node in (4169,4174):
            d,t,events=edge(node,target,cmd)
            assert d==ok and transition==t and aim(events)==[(5,20)]
    for label,i,j,cmd in [('ROLL_RUN',5,1867,2),('ROLL_DASH',5,1868,1),('ROLL_WALK',5,67,6),
        ('POKE_RUN',4010,252,3),('FADE_RUN',4060,252,3),('LEFT_RUN',4075,252,3),
        ('RIGHT_RUN',4061,252,3),('FRONT_RUN',240,237,3),('BACK_RUN',298,237,3),
        ('SIDE_L_RUN',299,237,3),('SIDE_R_RUN',300,237,3),
        ('BRIDGE_F',4187,822,3),('BRIDGE_B',4186,822,3),('STOW_RUN',4258,68,6),
        ('ROUND_RUN',4043,68,3),('PUT_RUN',4262,68,6)]:
        d,t,_=edge(i,j,cmd,'Stick')
        lines.append(f'    LS_{label}={int(d["CkFrame"])}, LS_{label}_ENTRY={int(t[1])}, LS_{label}_BLEND={int(t[2])},')
    lines+=['};','#ifdef LS_GRAPH_ACTIONS','/* X, A, R. Cmd3 accepts either face button. */',
        'typedef struct { unsigned char state,keys,mode,cap,entry,blend; } LsAim;',
        'static const LsAim ls_aim_edges[]={']
    for state,node in [(101,4006),(102,4019),(103,4060),(104,4010),(105,4014),(106,4020),
        (107,4027),(108,4038),(110,4062),(111,4078),(113,4075),(114,4061),(125,4072),
        (147,4169),(154,4259),(155,4267),(201,4044),('RISE_FOLLOWUP_THRUST_NODE',4044),
        ('RISE_DRAWN_RUN_NODE',237),('RISE_EVADE_WALK_FORWARD_NODE',4187),
        ('RISE_EVADE_WALK_BACK_NODE',4186)]:
        for target,k,c,d,t,events in rows[node][2]:
            if k!='state' or not c.startswith('PlayerFsm2Command'):continue
            cmd=d.get('CmdType')
            # Early X through 4189 uses the same aim and a different
            # motion entry. Its two entry frames are owned by rise_follow.
            if cmd not in (1,2,3,8,51) or target==4189:continue
            for _,ev in events:
                typ=ev.get('_AngleSetType',0)
                if typ not in (1,2,4,5):continue
                for key in {1:['ML_A'],2:['ML_X'],3:['ML_X','ML_A'],8:['ML_R'],51:['ML_R']}[cmd]:
                    lines.append('    {%s,%s,%d,%d,%d,%d}, /* %d -> %d */'%(state,key,typ,ev['_LimitAngle'],t[1],t[2],node,target))
    lines+=['};','#endif','']
    (dest/'flow_graph.h').write_text('\n'.join(lines),encoding='utf8')


# Only import player commands with an explicit GU destination. The adapter
# supplies the hit/gauge guards and the physical motion for each branch.
def windows(dest):
    rows=json.loads((dest/'lsgraph.json').read_text(encoding='utf8'))
    mapping={101:4006,102:4019,103:4060,104:4010,105:4014,106:4020,107:4027,
        108:4038,109:4043,110:4062,111:4078,112:4081,113:4075,114:4061,125:4072,
        147:4168,154:4259,155:(4260,4267),201:4044,203:4069,
        'RISE_FOLLOWUP_THRUST_NODE':4044,'RISE_SPIRIT_UPPER_NODE':4048,
        'RISE_DRAWN_RUN_NODE':237,'RISE_DRAWN_STOP_NODE':236,
        'RISE_FRONT_EVADE_NODE':240,'RISE_LEFT_EVADE_NODE':299,
        'RISE_RIGHT_EVADE_NODE':300,'RISE_BACK_EVADE_NODE':298,
        'RISE_EVADE_WALK_FORWARD_NODE':4187,'RISE_EVADE_WALK_BACK_NODE':4186,
        'RISE_JUMP_LAND':4123,'RISE_LAND_LOW':4133,'RISE_LAND_MID':4162,
        'RISE_LAND_RED':4145,'RISE_LAND_RED_FAR':4147}
    commands={1:['A'],2:['X'],3:['A','X'],4:['AX'],5:['AR'],8:['R'],23:['Y'],
              24:['B'],51:['R'],142:['A'],155:['BR']}
    result=['carrier,buttons,from,to,cmd,open,pre,end']
    for state,nodes in mapping.items():
        seen=set()
        for node in nodes if isinstance(nodes,tuple) else [nodes]:
            for j,k,t,d,link,events in rows[node][2]:
                cmd=d.get('CmdType')
                if k!='state' or not t.startswith('PlayerFsm2Command') or cmd not in commands:continue
                # Both sheathe books accept the same command. Select the
                # concrete skill at execution, as in the settings adapter.
                if state=='RISE_DRAWN_STOP_NODE' and cmd==23:continue
                for buttons in commands[cmd]:
                    gate=tuple(int(d[f]) for f in ('StartFrame','PreFrame','EndFrame'))
                    if (buttons,gate) in seen:continue
                    seen.add((buttons,gate))
                    result.append(','.join(map(str,(state,buttons,node,j,cmd,*gate))))
    (dest/'flow_windows.csv').write_text('\n'.join(result)+'\n',encoding='utf8')
    print('Mapped command windows:',len(result)-1)
if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    assert dest.parent==root/'02_build/latest/runs' and (dest/'.mhgu-task').is_file()
    parse(dest)
    emit(dest)
    windows(dest)
