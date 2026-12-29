"""Targeted local game captures. Enter through flow_trial.py under with_trial.ps1."""
import sys
import time

def settings(case):
    return {
        'fx_edge':['red_dividing_slash = 0','red_sacred_sheathe = 0'],
        'fx_final':['red_dividing_slash = 1','red_sacred_sheathe = 1'],
        'fx_charge':['red_sacred_sheathe = 1'],
        'fx_surfaces':['red_sacred_sheathe = 1'],
        'fx_single':['red_sacred_sheathe = 1','red_silk_x = 2','blue_silk_x = 1'],
        'fx_silk':['red_silk_x = 1','blue_silk_x = 2','red_silk_a = 1'],
        'fx_air':['red_silk_x = 2','red_silk_a = 0'],
        'fx_wire':['red_silk_x = 2','blue_silk_x = 1'],
        'fx_parry':['red_sacred_sheathe = 0','red_silk_a = 0'],
        'fx_sight':['red_sacred_sheathe = 0','red_silk_x = 0'],
        'fx_empty':['red_sacred_sheathe = 0','red_silk_x = 0','red_silk_a = 0'],
        'fx_counter':['red_sacred_sheathe = 0','red_silk_x = 0','red_silk_a = 0'],
        'fx_rim':['red_silk_a = 1','red_dividing_slash = 1'],
        'fx_boundary':['red_silk_a = 1','red_dividing_slash = 1'],
        'fx_iai':['red_sacred_sheathe = 0']
    }.get(case,[])

def funds(t,level=0,gauge=100):
    a=t.a
    assert t.read(a)==0x194cf64 and t.read(a+0x13d6,'<h')>0
    assert 0<=t.read(a+0x3330)<=3 and t.read(a+0x2780)<=100
    t.send('poke %x %08x;poke %x 45bb8000;poke %x %08x'%(a+0x3330,level,a+0x332c,a+0x2780,gauge))
    time.sleep(.1)
    assert t.read(a+0x3330)==level

def until(t,label,command,slot,frame,seconds=4):
    check=lambda v:v[2]==slot and v[4]>=frame
    result=t.record(label,seconds,command,check)
    if not check(result):raise RuntimeError((label,result))

def fx_edge(t):
    until(t,'draw','X 5;burst 52 draw',32,8)
    t.record('dry',2.7,'R 4')
    funds(t)
    until(t,'spirit_i','R 4;burst 65 first',38,48)
    until(t,'spirit_ii','R 4',39,40)
    until(t,'spirit_iii','R 4;burst 80 third',40,97)
    t.record('round',3.1,'R 4;burst 62 round')
    if t.state()[3]==0:until(t,'draw_again','X 5',32,8)
    until(t,'poke','A 4',36,24)
    t.record('special',2.45,'R 6;B 4 2;burst 113 special')
    until(t,'small','X 4',32,8)
    if t.state()[3]:
        until(t,'poke_2','A 4',36,24)
        t.record('sight',2.3,'R 5;A 4 2;burst 49 sight')
    t.record('rest',1)

def fx_charge(t):
    until(t,'draw','X 4',32,8)
    funds(t,3)
    until(t,'poke','A 4',36,24)
    until(t,'charge','R 355;B 5 2;burst 125 close',210,65,6)
    t.record('hold',2.3,'burst 94 charge')
    t.record('release',5.1,'burst 201 release')
    t.record('rest',1)

def fx_silk(t):
    if t.em:place(t,910,True)
    until(t,'draw','X 4',32,8)
    funds(t,2)
    chase(t,'circle',4.2,'ZL 12;A 5 2;burst 154 moon',950)
    chase(t,'silk',5.2,'ZL 13;X 5 2;burst 282 silk',148)
    t.record('swap',2.4,'ZL 12;X 5 2;A 4 3;burst 60 swap')
    t.record('rest',1)

def place(t,distance,reset=False):
    """The private arena, identical to the contact fixture in flow_cases."""
    sys.path.insert(0,str(t.root/'01_plugins/foldstring_blade'))
    from damage42 import station
    a,em,read=t.a,t.em,t.read
    assert em and read(em)==0x19dc3c8 and read(em+0x1428) and read(em+0x17b0)>0
    assert read(a)==0x194cf64 and read(a+0x13d6,'<h')>0 and read(em+0x1054,'<B')==read(a+0x1054,'<B')
    x,y,z=read(a+0x40,'<3f')
    if reset:
        x,y,z=-1000.,-30.,1600.
    if distance<500:y=-30.
    t.send(';'.join(station(em,x,y,z-distance,True)+(station(a,x,y,z)if reset else [])))

def chase(t,label,duration,command,distance):
    last=0
    def follow(v):
        nonlocal last
        now=time.monotonic()
        if t.em and v[-1] and v[-2] and now-last>.065:
            place(t,distance)
            last=now
        return False
    if t.em:
        place(t,distance)
        t.send('emact 2 5 1')
    t.record(label,duration,command,follow)

def fx_air(t):
    place(t,850,True)
    until(t,'draw','X 4',32,10)
    funds(t,3)
    chase(t,'kick',5.8,'ZL 11;X 5 2;R 134 18;burst 285 air',147)
    t.record('rest',1)

def charge(t,limit):
    em=t.em
    def entered(v):
        return (t.read(em+0x73e0)&0xffff)==0xe07 and t.read(em+0x4b4,'<H')==528 and t.read(em+0x500,'<f')>=limit
    # The initial AI can supersede a command as its idle times out.
    # Skip that last instant instead of testing a different attack.
    for i in range(3):
        t.record('arzuros_idle',.63,'',lambda v: t.read(em+0x500,'<f')<22)
        def changed(v):
            return entered(v) or (time.monotonic()-sent>.14 and (t.read(em+0x73e0)&0xffff)!=0xe07)
        sent=time.monotonic()
        v=t.record('enemy',1.6,'emact 7 14 0',changed)
        print('requested 7/14',hex(t.read(em+0x73e0)&65535),t.read(em+0x4b4,'<H'),t.read(em+0x500,'<f'),flush=True)
        if entered(v):return True
    return False

def to_face(t,gap):
    import math
    from damage42 import station
    em=t.em
    heading=t.read(em+0xfec,'<H')
    angle=heading*math.tau/65536
    x,y,z=t.read(t.read(em+0x1428)+0x40,'<3f')
    x+=gap*math.sin(angle)
    z+=gap*math.cos(angle)
    ops=station(t.a,x,t.read(t.a+0x44,'<f'),z)[:-2]
    for off in (0xfec,0x14a0):
        ops.append('poke %x %x'%(t.a+off,(heading+32768)&0xffff))
    t.send(';'.join(ops))

def fx_parry(t,contact=False):
    place(t,1200,True)
    t.send('emact 2 5 1')
    until(t,'draw','X 5',32,6)
    funds(t,2)
    until(t,'poke','A 5',36,26)
    until(t,'seat','R 6;B 5 1;burst 57 seat',30,44)
    place(t,430,True)
    if charge(t,45):to_face(t,430)
    confirm=close_return(t,248,29,68) if contact else None
    t.record('big_iai',3.8,'R 8;burst 183 big',confirm)
    t.record('rest',1)

def fx_sight(t):
    place(t,1200,True)
    t.send('emact 2 5 1')
    until(t,'draw','X 5',32,8)
    funds(t,2)
    place(t,1200,True)
    if not charge(t,4):raise RuntimeError('Missing real charge')
    until(t,'poke','A 5',36,26)
    t.record('enemy',1.2,'',lambda v:t.read(t.em+0x4b4,'<H')==528 and t.read(t.em+0x500,'<f')>=43)
    to_face(t,425)
    t.record('sight',3.2,'R 8;A 8;burst 126 sight',close_return(t,240,55,75))
    t.record('rest',1)

def close_return(t,action,start,end,slot=None):
    """Align a real target for the return slash. No writes to player actions, HP or hit state."""
    from damage42 import station
    import math
    last=0
    def align(v):
        nonlocal last
        now=time.monotonic()
        if (v[0:2]==(16,action) and (slot is None or v[2]==slot) and
            start<=v[4]<end and now-last>.05 and v[-1]>0):
            yaw=v[5]*math.tau/65536
            x,y,z=v[7:10]
            t.send(';'.join(station(t.em,x+120*math.sin(yaw),y,z+120*math.cos(yaw),True)))
            last=now
        return False
    return align

def fx_iai(t):
    fx_parry(t,True)

def fx_counter(t):
    place(t,1200,True)
    t.send('emact 2 5 1')
    until(t,'draw','X 5',32,6)
    funds(t,2)
    place(t,430,True)
    if charge(t,36):to_face(t,450)
    t.record('tempered',3.1,'ZL 11;X 5 1;burst 115 temper',close_return(t,254,34,61,53))
    place(t,430,True)
    t.send('emact 2 5 1')
    t.record('gap',1.4)
    if charge(t,36):to_face(t,450)
    t.record('serene',4,'ZL 11;A 5 1;burst 145 water',close_return(t,254,5,42,55))
    t.record('rest',1)

def fx_rim(t):
    until(t,'draw','X 5',32,6)
    funds(t,3)
    t.record('circle',4.1,'ZL 10;A 4 2;burst 142 circle')
    t.record('approach',6.3,'STICK_UP 315;L 4;burst 194 rim')
    t.record('warning',1.2,'burst 40 warn')
    t.record('sheathe',2.5,'Y 5;burst 79 stop')

def fx_boundary(t):
    """Same approach as fx_rim, capturing the gap before the stationary burst.
    Read the guest camera, never move it or alter walls, input or contact.
    """
    import csv,datetime,math
    until(t,'draw','X 5',32,6)
    funds(t,3)
    cam=t.read(t.read(0x1a4d750)+0x54)
    assert cam and t.read(cam+0x85c)==t.a
    with (t.lab/'camera.csv').open('x',encoding='ascii',newline='')as data:
        log=csv.writer(data)
        log.writerow('local,step,group,action,slot,frame,x,y,z,eyeX,eyeY,eyeZ,aimX,aimY,aimZ,zRoot'.split(','))
        previous=None
        def view(v):
            nonlocal previous
            if previous==v:return False
            previous=v
            if t.read(cam+0x85c)!=t.a:return False
            eye=t.read(cam+0x40,'<3f')
            aim=t.read(cam+0x60,'<3f')
            if not (eye and aim):return False
            z=tuple(a-b for a,b in zip(aim,eye))
            d=math.hypot(*z)
            if not d>1.e-4:return False
            rel=[a-b for a,b in zip(v[7:10],eye)]
            depth=sum(a*b for a,b in zip(z,rel))/d
            ts=datetime.datetime.now().strftime('%H:%M:%S.%f')[:12]
            log.writerow([ts,stage,*v[:3],v[4],*v[7:10],*eye,*aim,round(depth,3)])
            return False
        stage='circle'
        t.record(stage,4.1,'ZL 10;A 4 2',view)
        stage='approach'
        t.record(stage,3.95,'STICK_UP 315;L 4',view)
        stage='edge'
        t.record(stage,2.35,'burst 130 edge',view)
        stage='clear'
        t.record(stage,2.35,'Y 5',view)

def fx_final(t):
    until(t,'draw','X 5;burst 57 draw',32,8)
    funds(t,3)
    until(t,'spirit_i','R 4;burst 66 first',38,48)
    until(t,'spirit_ii','R 4',39,40)
    t.record('dividing',2.3,'R 4;burst 98 divide',lambda v:v[0:2]==(16,85)and v[4]>=56)
    t.record('reckoning',3.7,'R 4;burst 125 last')
    if t.state()[3]==0:until(t,'redraw','X 4',32,10)
    funds(t,3)
    until(t,'poke','A 4',36,24)
    until(t,'charge','R 355;B 5 2;burst 120 close',210,65,6)
    t.record('hold',2.3,'burst 115 charge')
    t.record('release',4.9,'burst 190 release')
    t.record('clear',1.4,'burst 22 rest')
    # A slow burst can outlast the wall-clock script. Observe through the
    # first neutral pose without sending another input.
    if t.state()[:2]!=(1,0):
        until(t,'recovery','burst 96 recovery',32,16,4.)

def fx_wire(t):
    """Unobstructed reference for 160/20 and 160/21 in camp. No pokes."""
    until(t,'draw','X 4',32,10)
    t.record('side',.42,'STICK_RIGHT 20')
    t.record('kick',4.6,'ZL 12;X 5 2;burst 103 kick')
    t.record('swap',2.25,'ZL 12;X 5 2;A 4 3')
    t.record('turn',.43,'STICK_LEFT 22')
    t.record('sakura',5.2,'ZL 12;X 5 2;burst 132 cherry')
    t.record('clear',1.15,'burst 9 clear')

def fx_empty(t):
    """Uncontested web and missed counter without contact graphics."""
    until(t,'draw','X 5',32,6)
    funds(t,3)
    t.record('tempered',3.15,'ZL 11;X 5 1;burst 114 temper')
    t.record('serene',4.1,'ZL 11;A 5 1;burst 177 water')
    t.record('recover',.48)
    until(t,'poke','A 4',36,24)
    until(t,'seat','R 6;B 5 1;burst 50 seat',30,43)
    t.record('no_hit',3.5,'R 7;burst 140 missed')
    t.record('rest',.6,'burst 12 clear')

def equipment(t):
    """Read the current player's equipped mesh instances in the isolated lab."""
    a=t.a
    assert t.read(a)==0x194cf64
    print('gear owner',hex(a),flush=True)
    for off in range(0x2384,0x23a8,4):
        m=t.read(a+off)
        if not 0x200000<m<0xff000000 or m%4:continue
        head=t.read(m)
        if not 0x1700000<=head<0x1c00000:continue
        res=t.read(m+0xf0)
        nm=t.read(res+8,'<72s') if 0x200000<res<0xfe000000 else b''
        nm=nm.split(b'\0')[0] if nm else b''
        print('gear',hex(off),hex(m),hex(head),hex(t.read(m+0x30)),hex(res),nm,
              *[hex(t.read(m+k))for k in (0x490,0x494,0x498)],flush=True)

def fx_native(t):
    """W07 full-timer and rank fixture. Do not open a private effect bank."""
    equipment(t)
    until(t,'draw','X 4',32,5)
    a=t.a
    h=t.read(a+0x3304)
    m=t.read(0x1a509e8)
    m2=t.read(0x1a8a0d4)
    ix=(h-t.read(m+0x64))//8
    assert 0<=ix<t.read(m+0x5c)
    pel=t.read(t.read(m+0x60)+4*ix)
    print('native',hex(m),hex(m2),hex(t.read(m)),ix,t.read(h+4),t.read(t.read(m+0x68)+4*ix),
          t.read(pel+8,'<48s').split(b'\0')[0],flush=True)
    for sequence,level in enumerate((0,3,0,2)):
        funds(t,level,100)
        t.record('rank%d'%level,.65,'burst 26 color%d'%sequence)
        print('level',level,t.read(a+0x3330),t.read(a+0x3328,'<f'),flush=True)
    t.send('poke %x 45bb8000'%(a+0x3328))
    t.record('full',.52,'burst 22 full')
    print('full',t.read(a+0x3328,'<f'),flush=True)
    until(t,'spirit_i','R 4;burst 69 first',38,48)
    until(t,'spirit_ii','R 4;burst 68 second',39,45)
    t.record('stop',2.1,'burst 27 third')

def fx_single(t):
    # One charge of Sacred Sheathe spends the red rank, leaving yellow.
    # Capture the blue-green 2010 pulse and a real switch to an aerial
    # whiff. No writes to the player's action, stance, timing or hit state.
    until(t,'draw','X 4',32,9)
    funds(t,3,100)
    until(t,'poke','A 4',36,24)
    until(t,'charge','R 171;B 5 2;burst 118 close',210,60,5)
    until(t,'one','burst 151 finish',32,12,4.6)
    t.record('rest',.7,'burst 13 clear')
    t.record('side',.42,'STICK_RIGHT 20')
    t.record('kick',4.6,'ZL 12;X 5 2;burst 103 kick')
    t.record('swap',2.25,'ZL 12;X 5 2;A 4 3')
    t.record('turn',.43,'STICK_LEFT 22')
    t.record('sakura',5.2,'ZL 12;X 5 2;burst 132 cherry')
    t.record('clear',1.15,'burst 9 end')

def fx_surfaces(t):
    equipment(t)
    until(t,'draw','X 4;burst 45 draw',32,9)
    for i in (0,1,2,3):
        funds(t,i,100)
        t.record('rank%d'%i,.6,'burst 22 level%d'%i)
    until(t,'poke','A 4',36,24)
    until(t,'charge','R 287;B 5 2;burst 130 close',210,65,6)
    t.record('hold',2.1,'burst 99 hold')
    t.record('level_two',4.45,'burst 184 second')
    t.record('clear',.7,'burst 15 clear')
    if not t.state()[3]:until(t,'redraw','X 4',32,10)
    funds(t,3,100)
    until(t,'poke2','A 4',36,24)
    until(t,'charge2','R 355;B 5 2;burst 135 close3',210,65,6)
    t.record('hold3',2.4,'burst 115 hold3')
    t.record('level_three',5.0,'burst 221 third')
    t.record('clear3',1.3,'burst 14 clear3')
