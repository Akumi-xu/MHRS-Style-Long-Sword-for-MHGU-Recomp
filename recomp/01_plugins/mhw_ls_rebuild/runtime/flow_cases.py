"""Scripted local hunter tests for flow_trial.py. Numbers after keys are
durations and optional delays, in gameplay updates. No player save is used.
Only the noted cases prepare stations, initial resources or pending impacts.
"""
import sys,time

def stride(t):
    record,state=t.record,t.state
    record('short',1.9,'STICK_RIGHT 9;STICK_LEFT 16 13')
    record('run',4,'STICK_UP 78;STICK_RIGHT 40 78;STICK_LEFT 59 118')
    record('draw',2,'X 4')
    record('pivot',2,'STICK_RIGHT 9;STICK_LEFT 17 13')
    record('turn',4.2,'STICK_LEFT 80;STICK_UP 36 80;STICK_DOWN 60 116')
    record('snap',2.1,'STICK_UP 12;STICK_RIGHT 18 16')
    record('brake',4,'STICK_RIGHT 50;A 3 48;X 4 86;STICK_RIGHT 5 86')
    record('swing',3.8,'A 4;X 4 36;STICK_RIGHT 6 36')
    record('slide',3.5,'STICK_DOWN 65;B 5 26;STICK_LEFT 68 66')
    record('rest',1)

def finalkeys(t):
    record,state=t.record,t.state
    def seek(label,cmd,slot,frame=0,limit=4):
        pred=lambda v:v[2]==slot and v[4]>=frame
        v=record(label,limit,cmd,pred)
        if not pred(v):raise ValueError((label,slot,v))
    def idle(label):
        v=record(label,5,'',lambda v:v[:2]==(1,0) and v[2]==32 and v[4]>=7)
        assert v[2]==32
    seek('sroll','STICK_UP 20;B 5 9',432,30)
    seek('draw','X 3',32,8,5)
    seek('poke','A 4',36,29)
    seek('upper','X 4;STICK_RIGHT 4',37,25)
    idle('hold')
    for name,key,slot in [('small','X',238),('big','R',239)]:
        seek(name+'_poke','A 4',36,23)
        seek(name+'_stow','R 5;B 4 2',30,36)
        seek(name,key+' 4;STICK_LEFT 4',slot,15)
        idle(name+'_end')
    seek('poke2','A 4',36,24)
    seek('see','R 5;A 4 1',224,34)
    seek('transition','R 5;B 5',30,39)
    seek('small2','X 4',238,10)
    idle('ready')
    seek('poke3','A 4',36,24)
    seek('stand','R 5;B 4',246,30,9)
    record('moveoff',2.8,'STICK_RIGHT 66')
    record('rest',1)

def packet(t,kind,hp):
    a,read,send=t.a,t.read,t.send
    assert (kind,hp) in ((43,0),(5,0),(42,0),(18,0),(19,0),(2,6),(4,6),(1,3))
    assert read(a)==0x194cf64 and read(read(0x1a85b58)+0x1c)==a and not read(a+0x31e0,'<B') and read(a+0x13d6,'<h')>hp
    def mask(off,m,bits):
        return 'poke %x %08x'%(a+off,(read(a+off)&~m)|bits)
    send(';'.join([mask(0x3214,0xff0000,kind<<16),mask(0x321c,0xffff,hp),mask(0x31e0,255,1)]))

def react(t):
    record,state=t.record,t.state
    a,read,send=t.a,t.read,t.send
    def start(label):
        if not state()[3]:record(label+'_draw',3.7,'X 5')
        v=record(label+'_wait',5,'',lambda v:v[0:2]==(1,0) and v[2]==32 and v[4]>6)
        if not v[3]:raise RuntimeError(v)

    for label,kind,mot,frame,buttons in [
        ('late',42,268,72,'X 10'), ('early',42,268,53,'X 4'),
        ('env',18,26,67,'X 12'),('run',19,26,146,'STICK_RIGHT 44'),
        ('prone',2,285,59,'B 10;STICK_UP 12'), ('wf',2,284,8,'ZL 17;B 5 1;STICK_LEFT 60 1')]:
        start(label)
        packet(t,kind,0 if kind!=2 else 6)
        pred=lambda v:v[0]==64 and v[2]==mot-1280 and v[4]>=frame
        v=record(label,3.9,'',pred)
        if not pred(v):
            # A pending environmental reaction may have been ignored. Only
            # retry if still fully idle and no native request is pending.
            if kind not in (18,19,42) or state()[:2]!=(1,0):raise RuntimeError((label,v))
            packet(t,kind,0)
            v=record(label+'_retry',4,'',pred)
            if not pred(v):raise RuntimeError((label,v))
        print('phase',read(a+5,'<B'),read(a+0x2505,'<B'))
        record(label+'_key',3.6,buttons)
    record('rest',1)

def counter(t):
    record,state=t.record,t.state
    a,read,send=t.a,t.read,t.send

    def wait_at(label,cmd,slot,frame,limit=4):
        goal=lambda v:v[2]==slot and v[4]>=frame
        v=record(label,limit,cmd,goal)
        if not goal(v):raise ValueError((label, v))
        return v
    def recover(label):
        record(label+'wait',5,'',lambda v:v[:2]==(1,0) and v[2]==32 and v[4]>10)
        assert state()[:2]==(1,0) and state()[3] and read(a)==0x194cf64
    def full():
        assert read(a+0x2780)<=100 and read(a)==0x194cf64 and read(a+0x13d6,'<h')>0
        send('poke %x 00000064'%(a+0x2780))
        time.sleep(.09)
    record('draw',3.3,'X 4')
    for key,seq in [('together','R 5;X 5'),('rfirst','R 3;X 4 4'),('xfirst','X 4;R 4 2')]:
        recover(key)
        full()
        v=record(key,3.4,seq)
        print(key,'end gauge',v[10],flush=True)
    recover('fs')
    full()
    wait_at('poke','A 4',36,25)
    wait_at('counter','R 4;A 4',224,6)
    packet(t,2,6)
    record('result',3.8,'R 4 83')
    if not state()[3]:record('again',2.3,'X 4')
    recover('iai')
    wait_at('poke2','A 4',36,23)
    wait_at('special','R 5;B 5',30,35)
    wait_at('big','R 4',239,1)
    packet(t,2,6)
    record('result2',3.9,'R 4 67;B 4 68')
    record('rest',3.2)

def air(t):
    record,state=t.record,t.state
    def at(label,key,slot,frame,limit=3):
        check=lambda v:v[2]==slot and v[4]>=frame
        v=record(label,limit,key,check)
        if not check(v):raise RuntimeError((label,slot,frame,v))
    at('sheath_roll','STICK_UP 20;B 5 9',432,30)
    record('pull',3.6,'X 4;STICK_RIGHT 14')
    record('put',2.0,'Y 4')
    at('sheath_roll2','STICK_RIGHT 19;B 5 8',432,30)
    record('rollrun',2.5,'STICK_LEFT 55')
    at('sheath_roll3','STICK_RIGHT 19;B 5 8',432,30)
    record('reroll',2.5,'B 5 12;STICK_LEFT 65')
    record('air',4,'ZL 12;X 6 2;STICK_RIGHT 120')
    record('airx',4.5,'ZL 12;X 6 2;STICK_LEFT 99;X 4 74')
    record('rest',1.5)
    if not state()[3]:record('draw',2.0,'X 5')
    record('wire',4,'ZL 13;X 6 2')
    record('swap',3,'ZL 12;X 6 2;A 6 4')
    record('silk2',5,'ZL 12;A 6 2')
    record('rest2',1)

def split(t):
    record,state=t.record,t.state
    record('sprint',3.3,'R 74;STICK_RIGHT 80')
    record('free',3,'',lambda v:v[:2]==(1,0))
    record('splitdraw',3.3,'ZR 5')
    record('splitpoke',2.6,'A 4')
    record('splitrx',3.5,'ZR 6;X 4 2')
    record('split_iai',4.7,'A 4;ZR 6 27;B 4 29;X 4 75')
    record('sheathe',2.8,'R 6;STICK_UP 90')
    record('rollsplit',3.7,'STICK_UP 20;B 4 9;ZR 5 43')
    record('rest',1)
    record('split_short',3.3,'ZR 2;X 5 3')

def charged(t):
    record,state=t.record,t.state
    a,read,send=t.a,t.read,t.send
    def at(label,keys,slot,frame,limit=4):
        target=lambda v:v[2]==slot and v[4]>=frame
        v=record(label,limit,keys,target)
        if not target(v):raise RuntimeError(label)
    at('draw','X 4',32,8)
    at('pre','A 4',36,24)
    record('manual',4,'R 21;B 5 2;X 4 68;STICK_LEFT 4 68')
    at('ready','',32,12)
    assert read(a)==0x194cf64 and read(a+0x3330)==0 and read(a+0x13d6,'<h')>0
    send('poke %x 00000003;poke %x 45bb8000'%(a+0x3330,a+0x332c))
    time.sleep(.14)
    assert read(a+0x3330)==3
    at('poke','A 4',36,24)
    at('charge','R 383;B 5 2',210,65,6)
    record('evades',3.1,'B 5;STICK_RIGHT 8;B 5 44;STICK_LEFT 13 43')
    record('release',5)
    record('rest',2)
    record('swap',2.8,'ZL 12;X 2 1;A 3 4')
    record('end',1)

def spirit(t,contact=False):
    record,state=t.record,t.state
    a,read,send=t.a,t.read,t.send
    root,em=t.root,t.em
    sys.path.insert(0,str(root/'01_plugins/foldstring_blade'))
    from damage42 import station
    def place(distance,basis=False):
        assert em and read(em)==0x19dc3c8 and read(em+0x1428) and read(em+0x17b0)>0
        assert read(a)==0x194cf64 and read(a+0x13d6,'<h')>0 and read(em+0x1054,'<B')==read(a+0x1054,'<B')
        x,y,z=read(a+0x40,'<3f')
        send(';'.join(station(em,x,y,z-distance,True)+(station(a,x,y,z) if basis else [])))
    def follow(label,keys,slot,f,distance=785,limit=3):
        last=0
        def reached(v):
            nonlocal last
            t=time.monotonic()
            if t-last>.055:
                place(distance)
                last=t
            return v[2]==slot and v[4]>=f
        v=record(label,limit,keys,reached)
        print(label,'gauge',v[10],'rank',read(a+0x3330),flush=True)
        if slot and (v[2]!=slot or v[4]<f):raise RuntimeError(('missing',slot,f))
    place(780,True)
    follow('draw','X 5',32,10)
    place(780,True)
    assert read(a+0x2780)<=100 and read(a+0x3330)==0
    send('poke %x 00000064'%(a+0x2780))
    time.sleep(.12)
    assert 90<=read(a+0x2780)<=100
    if contact:
        follow('spirit_i','R 4',38,60,160)
        follow('spirit_ii','R 3',39,54,160)
        follow('spirit_iii','R 3',40,97,160)
    else:
        follow('spirit_i','R 4',38,48)
        follow('spirit_ii','R 4',39,40)
        follow('spirit_iii','R 4',40,97)
    place(150)
    follow('round','R 4',41,58,168)
    follow('exit','STICK_RIGHT 125',0,0,780,4.6)
    record('rest',1)

def contact(t):
    spirit(t,True)

def combat(t):
    record,state=t.record,t.state
    a,read,send=t.a,t.read,t.send
    root,em=t.root,t.em
    sys.path.insert(0,str(root/'01_plugins/foldstring_blade'))
    from damage42 import station
    assert em and read(em+0x1428) and read(em+0x17b0)>0 and read(em+0x1054,'<B')==read(a+0x1054,'<B')
    for tag0,buttons,seconds in [('draw','X 5',2),('link','A 4;X 5 36',3.8),('thrust','R 6;X 6',3.9)]:
        pos=read(a+0x40,'<3f')
        send(';'.join(station(em,pos[0],pos[1],pos[2]-145,True)+station(a,*pos)))
        time.sleep(.12)
        print('begin',tag0,read(a+0x2780),read(em+0x17b0),flush=True)
        prev=0
        def align(v):
            nonlocal prev
            t=time.monotonic()
            if t-prev>=.03 and read(em)==0x19dc3c8 and read(em+0x17b0)>0 and read(em+0x1054,'<B')==read(a+0x1054,'<B'):
                pos=read(a+0x40,'<3f')
                send(';'.join(station(em,pos[0],pos[1],pos[2]-162,True)))
                prev=t
        v=record(tag0,seconds,buttons,align)
        print('end',tag0,v[10],v[-1],flush=True)
    record('rest',1.5)

def core(t):
    record,state=t.record,t.state
    record('short',1.6,'STICK_RIGHT 9;STICK_LEFT 16 13')
    record('draw',2,'X 4')
    record('pivot',1.8,'STICK_RIGHT 9;STICK_LEFT 17 13')
    record('poke_turn',3.1,'A 4;STICK_RIGHT 8 26;X 4 28')
    record('late_combo',3.5,'A 4;X 4 36;STICK_RIGHT 6 36')
    record('xa',3.0,'X 4;A 4 2')
    record('r_b',4.5,'A 4;R 6 23;B 4 25;X 4 70')
    record('iai_r',5.3,'A 4;R 5 25;B 4 25;R 5 69')
    record('roll_early',3,'A 4;STICK_LEFT 60 26;B 5 27;X 5 68')
    record('travel',3.5,'Y 5;STICK_RIGHT 93')
    record('sroll',3.5,'B 4;X 4 44')
    record('rest',1)

def orders(t):
    record=t.record
    def seek(label,keys,slot,frame,seconds=5):
        target=lambda v:v[2]==slot and v[4]>=frame
        v=record(label,seconds,keys,target)
        if not target(v):raise RuntimeError((label,slot,v))
    seek('draw','X 4',32,6)
    for tag,key in [('br','B 6;R 4 2'),('rb','R 6;B 4 2')]:
        seek(tag+'_poke','A 4',36,23)
        seek(tag+'_sheath',key,30,36)
        seek(tag+'_iai','X 3;STICK_RIGHT 3',238,6)
        seek(tag+'_wait','',32,6)
    seek('ar_poke','A 4',36,23)
    seek('ar_see','A 6;R 4 2',224,35)
    seek('ar_stow','B 6;R 4 2',30,36)
    seek('ar_iai','R 4',239,12)
    seek('ar_wait','',32,6)
    seek('roll_poke','A 4',36,34)
    seek('roll','B 5;R 5 3',47,8)
    record('rest',2.5)

def angles(t):
    record=t.record
    def seek(label,keys,slots,frame,seconds=5):
        pred=lambda v:v[2] in slots and v[4]>=frame
        v=record(label,seconds,keys,pred)
        if not pred(v):raise RuntimeError((label,v))
    seek('draw','X 4',[32],8)
    seek('bridge','STICK_UP 64;B 4 26',[273,275],3)
    seek('bridge_x','X 4;STICK_LEFT 6',[33],30)
    for suffix in ('','_repeat'):
        seek('rest'+suffix,'',[32],10)
        seek('pre'+suffix,'A 4',[36],24)
        seek('sheath'+suffix,'R 5;B 4',[30],35)
        seek('big'+suffix,'R 4',[239],1)
        packet(t,2,6)
        seek('active'+suffix,'',[239],69)
        msg=t.log.read_text(errors='replace')
        if 'ML_REBUILD: world_counter ' in msg:break
        # A console packet may miss the damage callback entirely. Retry
        # only that missing stimulus, never an observed failed counter.
        if 'ML_REBUILD: world_incoming ' in msg or t.read(t.a+0x31e0,'<B'):
            raise RuntimeError('incoming damage did not resolve as an Iai counter')
    else:raise RuntimeError('Iai stimulus was not delivered')
    seek('after','X 4;STICK_DOWN 10',[33],32)
    record('end',2.6)

def training(t):
    """Match the 100:4 and 100:104 training-room observations in GU's slots."""
    def await_pose(label,keys,slot,frame,timeout=4):
        p=lambda v:v[2]==slot and v[4]>=frame
        val=t.record(label,timeout,keys,p)
        if not p(val):raise RuntimeError((label,val))
    def idle(label):await_pose(label,'',32,8,5)
    t.record('field',4,'STICK_RIGHT 64;STICK_UP 39 64;STICK_DOWN 54 103')
    await_pose('draw','X 4',32,8)
    t.record('running',4,'STICK_RIGHT 72;STICK_LEFT 60 72;STICK_UP 38 132')
    t.record('restart',2.8,'STICK_RIGHT 47;STICK_LEFT 42 60')
    for name,f,key in [('early',19,'X 4'),('released',24,'X 4;STICK_RIGHT 6'),
                       ('held',24,'X 4;STICK_RIGHT 20'),('changed',25,'X 4;STICK_RIGHT 4;STICK_LEFT 16 5')]:
        await_pose(name+'_104','A 4',36,f)
        t.record(name,1.08,key)
        idle(name+'_idle')
    await_pose('pre','A 4',36,21)
    await_pose('stow','R 5;B 5;STICK_DOWN 17',30,36)
    t.record('small',3,'X 4;STICK_RIGHT 8')
    idle('rest')

def links(t):
    def seek(name,cmd,slot,frame):
        v=t.record(name,5,cmd,lambda v:v[2]==slot and v[4]>=frame)
        if v[2]!=slot or v[4]<frame:raise RuntimeError((name,v))
    seek('draw','X 4',32,8)
    for name,f,keys in [('early',13,'R 2;A 2'),('see',19,'R 2;A 2;STICK_RIGHT 3'),
                        ('splitai',24,'B 2;R 3 3'),('joint',24,'B 6;R 3 3;X 4 85'),
                        ('offset',16,'R 2;A 3 4')]:
        seek(name+'_poke','A 3',36,f)
        seek(name,keys,32,8)
    a=t.a
    assert t.read(a)==0x194cf64 and t.read(a+0x2780)<=100
    t.send('poke %x 00000064'%(a+0x2780))
    time.sleep(.12)
    assert 90<=t.read(a+0x2780)<=100
    seek('first','R 4',38,60)
    seek('second','R 2',39,54)
    t.record('partner',3.8,'R 2;A 3 5')

def pivot(t):
    t.record('reverse',2.5,'STICK_RIGHT 47;STICK_LEFT 48 47')
    t.record('stop',2.7,'STICK_LEFT 64;STICK_RIGHT 9 64')
    t.record('roll',3.3,'STICK_RIGHT 65;STICK_LEFT 48 65;B 4 75')
    t.record('quarter',3.5,'STICK_UP 65;STICK_RIGHT 46 65')
    t.record('draw',2.5,'STICK_LEFT 64;STICK_RIGHT 54 64;X 4 74')

def dashpivot(t):
    for label,key in [('reverse','R 126;STICK_RIGHT 68;STICK_LEFT 58 68'),
                      ('quarter','R 116;STICK_UP 68;STICK_RIGHT 48 68'),
                      ('release','R 76;STICK_LEFT 68;STICK_RIGHT 55 68'),
                      ('roll','R 100;STICK_RIGHT 68;STICK_LEFT 32 68;B 5 84'),
                      ('draw','R 96;STICK_LEFT 68;STICK_RIGHT 46 68;X 5 88')]:
        t.record(label,3.8,key)

def dashhandoff(t):
    # Reset only the isolated quest's neutral spawn and yaw between trials.
    import struct
    a=t.a
    spawn=t.read(a+0x40,'<3f')
    yaw=t.read(a+0xfec,'<H')
    for label,key in [('quarter','R 116;STICK_RIGHT 68;STICK_DOWN 48 68'),
                      ('release','R 76;STICK_RIGHT 68;STICK_LEFT 55 68'),
                      ('roll','R 100;STICK_RIGHT 68;STICK_LEFT 32 68;B 5 84'),
                      ('draw','R 96;STICK_RIGHT 68;STICK_LEFT 46 68;X 5 88')]:
        assert t.read(a)==0x194cf64 and t.state()[:2]==(1,0) and not t.state()[3] and yaw==0
        restore=['poke %x %08x'%(a+64+4*i,struct.unpack('<I',struct.pack('<f',v))[0]) for i,v in enumerate(spawn)]
        t.send(';'.join(restore+['poke %x 0'%(a+i) for i in (0xfec,0x14a0)]))
        time.sleep(.2)
        t.record(label,4,key)

def dashdistance(t):
    t.record('reverse',3.8,'R 126;STICK_RIGHT 68;STICK_LEFT 58 68')

def iai23(t):
    """Observe actual X delivery, the earlier R branch, and dry Foresight exits."""
    def seek(name,cmd,slot,f):
        goal=lambda v:v[2]==slot and v[4]>=f and bool(v[3])
        v=t.record(name,6,cmd,goal)
        if not goal(v):raise RuntimeError((name,v))
    seek('draw','X 4',32,8)
    for name,key in [('fsx','X 3;STICK_RIGHT 20'),('fsa','A 3;STICK_LEFT 20')]:
        seek(name+'_poke','A 3',36,23)
        seek(name+'_see','R 3;A 3',224,79)
        seek(name,key,32,8)
    slow='normal' in t.flags
    slot=230 if slow else 30
    for name,frame,key in [('early',67 if slow else 31,'X 3;B 3 70'),
                           ('small',69 if slow else 34,'X 3;STICK_RIGHT 2;STICK_LEFT 16 3'),
                           ('late',98 if slow else 45,'X 3;STICK_RIGHT 3'),
                           ('partner',98 if slow else 46,'X 2;R 3 4;STICK_RIGHT 16'),
                           ('big',70 if slow else 32,'R 2;STICK_LEFT 11')]:
        seek(name+'_poke','A 3',36,23)
        seek(name+'_stow','R 3;B 3',slot,frame)
        seek(name,key,32,8)

def follow23(t):
    """Default Lv3. Seed gauge only in this isolated copy; packet is a counter fixture."""
    def seek(name,cmd,slot,f):
        goal=lambda v:v[2]==slot and v[4]>=f and bool(v[3])
        v=t.record(name,6,cmd,goal)
        if not goal(v):raise RuntimeError((name,v))
    def gauge(n=100):
        assert t.read(t.a)==0x194cf64 and t.read(t.a+0x2780)<=100
        t.send('poke %x %08x'%(t.a+0x2780,n))
        time.sleep(.09)
        assert n-2<=t.read(t.a+0x2780)<=n
    seek('draw','X 4',32,8)
    for name,key in [('solo','R 2;STICK_RIGHT 15'),('pair','R 2;A 3 5;STICK_LEFT 15'),
                     ('short','R 2')]:
        gauge(12 if name=='short' else 100)
        seek(name+'_poke','A 3',36,23)
        seek(name+'_stow','R 3;B 3',30,36)
        seek(name+'_iai','X 3;STICK_LEFT 2;STICK_RIGHT 11 3',238,57)
        seek(name,key,32,8)
    def accepted(name,slot):
        # GU can clear an injected packet before world_damage observes it.
        # Only retry a missing stimulus inside this same parry window.
        start=t.log.stat().st_size
        for frame in ((13,22,31,39) if slot==224 else (5,9,13)):
            if t.sample()[2]!=slot or t.sample()[4]>=frame:continue
            if not t.read(t.a+0x31e0,'<B'):packet(t,2,6)
            seek(name+'_event','',slot,frame)
            with t.log.open('rb') as f:
                f.seek(start)
                msg=f.read()
            if b'ML_REBUILD: world_counter ' in msg:return True
            if b'ML_REBUILD: world_incoming ' in msg:break
        print(name,'counter not confirmed',flush=True)
        return False
    for name,key in [('saved','X 3;STICK_LEFT 20'),('savepair','R 2;B 3 5;X 3 55')]:
        gauge()
        seek(name+'_poke','A 3',36,23)
        seek(name+'_see','R 3;A 3',224,6)
        ok=accepted(name,224)
        if ok and name=='savepair':gauge()
        seek(name+'_resume','',224,79 if name=='saved' else 90)
        seek(name,key,32,8)
    for name,key in [('miss','R 3;B 3'),('savediai','R 2;B 3 5;X 3 55')]:
        gauge()
        seek(name+'_poke','A 3',36,23)
        seek(name+'_stow','R 3;B 3',30,33)
        seek(name+'_big','R 3;STICK_LEFT 14',239,1)
        if name=='savediai':accepted(name,239)
        seek(name+'_resume','',239,78)
        seek(name,key,32,8)

def contact23(t,probe=False):
    """A live Arzuros takes the Iai cuts. As in contact(), only station and gauge are prepared."""
    sys.path.insert(0,str(t.root/'01_plugins/foldstring_blade'))
    from damage42 import station
    a,em,read=t.a,t.em,t.read
    def place(distance,reset=False):
        assert em and read(em)==0x19dc3c8 and read(em+0x1428) and read(em+0x17b0)>0
        assert read(a)==0x194cf64 and read(a+0x13d6,'<h')>0 and read(em+0x1054,'<B')==read(a+0x1054,'<B')
        x,y,z=read(a+0x40,'<3f')
        t.send(';'.join(station(em,x,y,z-distance,True)+(station(a,x,y,z) if reset else [])))
    captured=[]
    def seek(name,cmd,slot,frame,contact=False):
        last=0
        def goal(v):
            nonlocal last
            if probe and name.endswith('_pair') and v[2]==238:
                pad=read(read(0x2326888)+0x1d0)
                if not captured and pad&512:captured.append(v[4])
                if captured and not pad&(512|8192) and read(a+0x1c,'<f')>1.0001:
                    captured.append(v[4])
            now=time.monotonic()
            if now-last>.047:
                place(156 if contact and v[2]==238 and v[4]<40 else 940)
                last=now
            return v[2]==slot and v[4]>=frame
        v=t.record(name,5,cmd,goal)
        if v[2]!=slot or v[4]<frame:raise RuntimeError((name,v))
    place(940,True)
    seek('draw','X 4',32,10)
    place(940,True)
    assert read(a+0x2780)<=100
    t.send('poke %x 00000032'%(a+0x2780))
    time.sleep(.1)
    if probe:
        # Narrow repeat of just the unobserved long update, without clock
        # writes. Stop at the first candidate between R release and A.
        for trial in range(3):
            captured.clear()
            name='probe%d'%trial
            place(940,True)
            seek(name+'_poke','A 3',36,23)
            seek(name+'_stow','R 3;B 3',30,37)
            seek(name+'_small','X 3',238,(52,57,63)[trial],True)
            seek(name+'_pair','R 2;A 3 5;STICK_LEFT 16',224,4)
            print(name,'pad and long-step samples',captured,flush=True)
            seek(name+'_rest','',32,8)
            if len(captured)>1:break
        return
    seek('live_poke','A 3',36,23)
    seek('live_stow','R 3;B 3',30,37)
    seek('live_small','X 3',238,57,True)
    seek('live_partner','R 2;A 3 5;STICK_LEFT 16',224,79)
    seek('live_see','X 3;STICK_RIGHT 4;STICK_LEFT 14 5',32,8)
    # Same hit station, one input update later. Spirit II must already own the exit.
    place(940,True)
    seek('late_poke','A 3',36,23)
    seek('late_stow','R 3;B 3',30,37)
    seek('late_small','X 3',238,57,True)
    seek('late_partner','R 2;A 3 6;STICK_LEFT 16',39,17)
    seek('late_rest','',32,8)

def clock23(t):
    contact23(t,True)

def recover24(t,entries=None):
    """Native recovery only. Gate the input on the observed GU pose, never edit the timer."""
    def idle(v):return v[:2]==(1,0) and v[2]==32 and v[3] and v[4]>=12
    def seek(name,kind,action,motion,frame):
        goal=lambda v:v[:2]==(64,action) and v[2]==motion and v[4]>=frame
        for attempt in range(3):
            if not idle(t.sample()):
                if not idle(t.record(name+'_ready',5,'',idle)):raise RuntimeError((name,'not idle'))
            packet(t,kind,0)
            v=t.record(name+'_prep',3.8,'',goal)
            if goal(v):return
            if not idle(v) or t.read(t.a+0x31e0,'<B'):break
            # Retry a missing event only after a full idle. No timer writes.
            time.sleep(.09)
        raise RuntimeError((name,'missing packet',v))
    if not idle(t.record('draw',4,'X 4',idle)):raise RuntimeError('draw')
    for label,kind,action,motion,frame,cmd in entries or [
          ('xa',42,80,268-1280,70,'X 10;A 9 1'),
          ('ax',42,80,268-1280,70,'A 10;X 9 1'),
          ('release',42,80,268-1280,70,'X 1;A 9 2'),
          ('oldr',42,80,268-1280,61,'R 20;X 10 10'),
          ('roll',42,80,268-1280,70,'B 10;STICK_RIGHT 2;STICK_LEFT 10 2'),
          ('long',43,12,403,64,'X 10;A 9 1'),
          ('wind',5,16,282-1280,68,'A 10;X 9 1')]:
        seek(label,kind,action,motion,frame)
        t.record(label,3.7,cmd,lambda v:idle(v) and not t.read(t.read(0x2326888)+0x1d0))
        if not t.state()[3]:t.record(label+'_draw',3.6,'X 4',idle)
        time.sleep(.48 if entries else .2)

def turn24(t):
    # Compare the entry into 2/0 against a live, neutral, or expired B.
    recover24(t,[
        ('roll',42,80,268-1280,71,'B 10;STICK_RIGHT 1;STICK_LEFT 10 1'),
        ('oldrb',42,80,268-1280,62,'R 20;B 10 10;STICK_LEFT 1 10;STICK_RIGHT 9 11'),
        ('expired',42,80,268-1280,64,'B 19;STICK_RIGHT 17'),
        ('rollneutral',42,80,268-1280,72,'B 10'),
        ('axlate',42,80,268-1280,72,'A 10;X 9 1'),
        ('xa_turn',42,80,268-1280,72,'A 10;X 9 1;STICK_RIGHT 1;STICK_LEFT 10 1'),
        ('wind',5,16,282-1280,69,'A 10;X 9 1')])

def attack24(t):
    # diagattack24 first delivered these commands before the walk clip bound.
    recover24(t,[
          ('pairturn',42,80,268-1280,71,'A 10;X 9 1;STICK_RIGHT 1;STICK_LEFT 10 1'),
          ('xtilt',42,80,268-1280,72,'X 10;STICK_RIGHT 10'),
          ('atilt',42,80,268-1280,72,'A 10;STICK_LEFT 10'),
          ('both',42,80,268-1280,71,'X 10;A 10;STICK_RIGHT 10'),
          ('rtilt',42,80,268-1280,71,'R 10;STICK_LEFT 10'),
          ('oldrb',42,80,268-1280,62,'R 20;B 10 10;STICK_LEFT 1 10;STICK_RIGHT 9 11')])

SCENES={fn.__name__:fn for fn in (recover24,turn24,attack24,iai23,follow23,contact23,clock23,dashdistance,dashhandoff,dashpivot,pivot,contact,links,training,angles,orders,stride,finalkeys,react,counter,air,split,charged,spirit,combat,core)}
