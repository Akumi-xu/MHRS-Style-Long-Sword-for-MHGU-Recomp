"""Isolated Relink tests on the real LS hunter. One host, reuse the installed resources read-only."""
import ctypes as C, time,os,sys,subprocess,shutil,csv,re,struct
from pathlib import Path
from flow_cases import SCENES
root=Path(__file__).resolve().parents[3]
game=root/'Windows-MHGUXX-Relink'
run=Path(sys.argv[1]).resolve()
assert run.parent==root/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
tag=sys.argv[2]
case=sys.argv[3].removesuffix('.py')
if case.startswith('fx_'):
    import scene_trial
    play=getattr(scene_trial,case)
else:play=SCENES[case]
flags=set(sys.argv[4:])
if flags-{'base','hit','mix','round','sacred','split','exitfix','normal','noatlas','rimhost'}:raise ValueError(flags)
if case in ('spirit','combat','contact'):flags.add('hit')
if case in ('spirit','contact'):flags.add('round')
if case=='charged':flags.add('sacred')
if case=='split':flags.add('split')
assert re.fullmatch('[a-z0-9_]+',tag)
lab=run/tag
lab.mkdir()
for d in ['save/save_0','cheats','engine_modules','shots']:(lab/d).mkdir(parents=True)
shutil.copy2(root/'04_assets/test_fixtures/rise_longsword/system',lab/'save/save_0/system')
options=scene_trial.settings(case) if case.startswith('fx_') else []
if 'normal' in flags:options.append('special_quick_sheathe_level = 0')
if 'sacred' in flags:options.extend(['red_sacred_sheathe = 1','blue_sacred_sheathe = 1'])
if 'split' in flags:options.append('split_dash_weapon = 1')
if 'round' in flags:options.extend(['red_dividing_slash = 0','blue_dividing_slash = 0'])
if options:(lab/'save/save_0/gu_world_style_settings.ini').write_text('\n'.join(options)+'\n')
ini=(root/'01_plugins/foldstring_blade/inputs/fixtures/fold_handoff_27_f/mhgurecomp.ini').read_text('utf-8-sig')
ini=re.sub('(?m)^SaveLocation = .*$',lambda _: 'SaveLocation = '+str(lab/'save'),ini)
assert 'FPS = 60' in ini and 'ConfirmExit = Off' in ini
cfg=lab/'mhguxx-relink.ini'
cfg.write_text(ini,'utf8')
ctrl=lab/'control.txt'
ctrl.touch()
from resources import stage_runtime
mods=stage_runtime(run).parents[2]
if not (mods/'load_order.txt').exists():
    (mods/'load_order.txt').write_text('RiseLS\n')
rt=lab/'runtime_mods'
if 'mix' in flags:
    mods=game/'ls-runtime-profile'
    source=game/'ls-runtime-mods'
    listed=(source/'enabled.txt').read_text('utf-8-sig')
    if 'rise-ls' not in listed.splitlines():raise ValueError('Inactive Long Sword profile')
    for x in listed.splitlines():
        x=x.strip()
        if not x or x.startswith('#') or x=='rise-ls':continue
        assert re.fullmatch('[a-zA-Z0-9_-]+',x)
        if x in ('cb-combat','rise-sa') or (source/x).is_junction():raise ValueError(x)
        shutil.copytree(source/x,rt/x)
else:listed='rise-ls\n'
folder=game/'ls-runtime-mods' if 'base' in flags else run/'Windows/runtime_mods'
shutil.copytree(folder/'rise-ls',rt/'rise-ls')
if 'base' not in flags:
    # Exercise the exact platform keys on the Windows host before packaging.
    dest=rt/'rise-ls'
    shutil.copyfile(run/'Android/runtime_mods/rise-ls/librise_ls.so',dest/'librise_ls.so')
    ini=dest/'mod.ini'
    ini.write_text(ini.read_text(encoding='ascii').rstrip()+'\nnative_windows_x86_64 = longsword.dll\nnative_android_aarch64 = librise_ls.so\n',encoding='ascii',newline='\n')
if 'noatlas' in flags:
    assert 'base' not in flags and 'mix' not in flags and case.startswith('fx_')
    tex=rt/'rise-ls/longsword.rgba'
    assert tex.resolve().is_relative_to(lab.resolve()) and not (lab/'withheld.rgba').exists()
    tex.rename(lab/'withheld.rgba')
(rt/'enabled.txt').write_text(listed)
area='5' if 'hit' in flags else '1'
env={k:v for k,v in os.environ.items() if not k.startswith('MHGU_')}
env.update(MHGU_HOME=str(lab),MHGU_CONFIG=str(cfg),MHGU_GAME_DIR=str(game/'data'),
    MHGU_SAVE_DIR=str(lab/'save'),MHGU_CONTROL=str(ctrl),MHGU_QUICKHUNT='229',
    MHGU_MODS_DIR=str(mods),MHGU_LDN_SERVER='127.0.0.1:9',MHGU_PAD='__ls_flow__',
    MHGU_HIDDEN='1',MHGU_CHEATS_DIR=str(lab/'cheats'),MHGU_ENGINE_MODULES_DIR=str(lab/'engine_modules'),
    MHGU_NO_LAUNCHER='1',MHGU_START_AREA=area,MHGU_EMTRACE='1',MHGU_LOG_MOVES='1',
    MHGU_RUNTIME_MODS_DIR=str(rt),MHGU_KILL_AFTER='260')
si=subprocess.STARTUPINFO()
si.dwFlags=subprocess.STARTF_USESHOWWINDOW
si.wShowWindow=0
log=lab/'game.log'
exe=game/'mhguxx-relink.exe'
if 'rimhost' in flags:
    # A private host build supplied for an ABI comparison, under this run only.
    exe=run/'rimhost'/'mhguxx-relink.exe'
    if 'exitfix' in flags or exe.resolve()!=exe or not exe.is_file():raise ValueError(exe)
    print('local RimEmissive comparison',exe,flush=True)
elif 'exitfix' in flags:
    # Only to compare shutdown on the local, callback-draining e71f45d host.
    # Its dependencies live beside this private copy, never in the ZIP.
    candidate=root/'02_build/制作资料/曙光双刀_v0.7-Recomp/Relink-e71f45d-退出修复/mhguxx-relink.exe'
    if not candidate.is_file() or candidate.resolve()!=candidate:raise ValueError(candidate)
    work=lab/'host'
    work.mkdir()
    exe=work/candidate.name
    shutil.copy2(candidate,exe)
    for name in ('mhgugame.dll','libiconv-2.dll','libshaderc_shared.dll','libusb-1.0.dll','mhgu_cloud.dll','SDL3.dll'):
        shutil.copy2(game/name,work/name)
    font=run/'rimhost'/'mhguxx-relink-cjk.otf'
    if font.is_file() and font.resolve()==font:shutil.copy2(font,work/font.name)
    print('local exit-fix comparison',candidate,flush=True)
with log.open('xb') as f:
    p=subprocess.Popen([exe,game/'data'],cwd=lab,env=env,stdout=f,stderr=f,
        startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW)
k=C.WinDLL('kernel32')
k.OpenProcess.restype=C.c_void_p
h=C.c_void_p(k.OpenProcess(0x1010,False,p.pid))
def read(at,fmt='<I'):
    b=C.create_string_buffer(struct.calcsize(fmt))
    if not k.ReadProcessMemory(h,C.c_void_p(0x10000000000+at),b,len(b),None):return 0
    v=struct.unpack(fmt,b.raw)
    return v[0] if len(v)==1 else v
def send(command):
    with ctrl.open('a',encoding='ascii') as f:f.write(command.replace(';','\n')+'\n')
def state():
    return (read(a+0x2506,'<H'),read(a+0x250a,'<H'),read(a+0x4b4,'<H')-1280,read(a+0x2749,'<B')&1)
def motion(m):
    if not 0<=m<200:return m
    bank=read(read(a+0xf18)+0x64)
    addr=read(bank+8+m*4)
    n=min(600,read(bank+6,'<H'))
    if not addr or n<=201:return m
    v=read(bank+808,'<%dI'%(n-200))
    return 200+v.index(addr) if v and addr in v else m
def sample():
    g,ac,m,w=state()
    return (g,ac,motion(m),w,round(read(a+0x500,'<f'),2),read(a+0xfec,'<H'),read(a+0x1410,'<H'),*[round(x,2) for x in read(a+0x40,'<3f')],read(a+0x2780),round(read(a+0x13e0,'<f'),2),read(a+0x13d6,'<h'),read(em+0x17b0) if em else 0)
def record(label,seconds,keys='',until=None):
    if keys:send(keys)
    start=time.monotonic()
    prev=None
    trace=[]
    while time.monotonic()-start<seconds:
        if p.poll()!=None:raise RuntimeError(p.returncode)
        t=time.monotonic()-start
        v=sample()
        if v!=prev:
            writer.writerow([label,round(t,4),*v,state()[2],read(a+0x3330),read(a+5,'<B'),read(a+0x2505,'<B'),read(read(0x2326888)+0x1d0),read(read(0x2326888)+0x1e0),round(read(a+0x1c,'<f'),7)])
            if not prev or v[:4]!=prev[:4]:
                trace.append('%d/%d:%d@%g'%(v[0],v[1],v[2],v[4]))
            prev=v
        if until and until(v):break
        time.sleep(.004)
    print(label,' '.join(trace[:28]),'hp',v[-2:],flush=True)
    return v
try:
    for _ in range(700):
        if p.poll()!=None:raise RuntimeError(p.returncode)
        a=read(read(0x1a85b58)+0x1c)
        if a and state()[:2]==(1,0) and read(a+0x13d6,'<h')>0:break
        time.sleep(.1)
    else:raise TimeoutError
    time.sleep(2)
    data=log.read_text(errors='replace')
    print(*[x for x in data.splitlines() if 'Rise LS initialized' in x or 'Runtime Mods:' in x or 'loaded rise-ls ' in x],sep='\n',flush=True)
    assert 'Rise LS initialized' in data and read(a)==0x194cf64
    em=0
    if area=='5':
        em=int(re.findall(r'\[em\] ([\da-f]{8}) \(vtable 019dc3c8\)',data)[-1],16)
    with (lab/'trace.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('case seconds group action slot drawn frame yaw stick x y z gauge stamina hp target raw rank phase physics held press delta'.split())
        record('skip',1,'A 5')
        play(sys.modules[__name__])
finally:
    if p.poll() is None:
        send('sdlquit')
        try:p.wait(8)
        except subprocess.TimeoutExpired:p.terminate();p.wait()
    k.CloseHandle(h)
    print('exit',p.returncode,flush=True)
if p.returncode:raise RuntimeError(p.returncode)

