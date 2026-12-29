from pathlib import Path
import os,sys,runpy,shutil,subprocess
here=Path(__file__).resolve().parent
root=here.parents[2]
s=here.parent/'std_vfx'
run=Path(sys.argv[1]).resolve()
src=Path(sys.argv[2]).resolve()
assert run.parent==root/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
sys.path.insert(0,str(s))
import profile_ls
import flow
version=next(x.split('=',1)[1].strip() for x in (here/'mod.ini').read_text(encoding='ascii').splitlines() if x.startswith('version ='))
assert len(version.split('.'))==2 and all(v.isdigit() for v in version.split('.'))
# Cargo requires three numbers. Relink accepts the short version.
profile_ls.RELEASE=version+'.0'
inputs=here.parent/'rise_sources/ls-armor-input'
os.environ['RISE_LS_BUILD_INPUTS']=str(inputs)
ndk=root/'.tools/android-ndk-r27c'
if not ndk.is_dir() and os.environ.get('RISE_LS_NDK_ROOT'):
    ndk=Path(os.environ['RISE_LS_NDK_ROOT']).resolve()
fast='--incremental' in sys.argv
stage=run/'build'
if '--stage' in sys.argv:
    profile_ls.checked_stage=lambda root:stage
    assert not stage.exists()
    original_argv=sys.argv
    try:
        for name in ['build.py']:
            sys.argv=[name,'--release12','--scene-runtime']
            runpy.run_path(str(s/name),run_name='__main__')
    finally:sys.argv=original_argv
cc=shutil.which('arm-none-eabi-gcc') or next((root/'.tools/arm-embedded-gcc').glob('*/bin/arm-none-eabi-gcc.exe'))
c=stage/'plugin/c'
# Limit additions to the Runtime staging tree. Keep the Forge preflight intact.
adapter=c/'world_adapter.inc'
text=adapter.read_text(encoding='utf8')
if '#include "mixed.h"' not in text:
    for old,new in [
        ('#include "world_damage_compat.h"', '#include "world_damage_compat.h"\n#include "mixed.h"'),
        ('if(!valid && !world_shared_handler(', 'if(!valid && !ls_mixed_entry(entries[i][0],entry,detour) && !world_shared_handler('),
        ('if(!world_damage_entry_matches(monster_entry,monster_detour))',
         'if(!world_damage_entry_matches(monster_entry,monster_detour) && !ls_mixed_entry(0x170968,monster_entry,monster_detour))')]:
        if text.count(old)!=1:raise RuntimeError('Review mixed-mode guard: '+old)
        text=text.replace(old,new)
    adapter.write_text(text,encoding='utf8')
if 'ls_mixed_entry(WORLD_GUI_POLYGON_DRAW' not in text:
    old='if(draw[0]!=0xe92d4ff0u||draw[1]!=0xe24dd004u||'
    if text.count(old)!=1:raise RuntimeError('Review spirit draw guard')
    text=text.replace(old,"""if(((draw[0]!=0xe92d4ff0u||draw[1]!=0xe24dd004u) &&
        !ls_mixed_entry(WORLD_GUI_POLYGON_DRAW,draw,(const u32 *)(uptr)draw[1]))||""")
    adapter.write_text('static int ls_mixed_entry(unsigned,const u32 *,const u32 *);\n'+text,encoding='utf8')
shutil.copyfile(here/'mixed.h',c/'mixed.h')
flow.install(c)
import scene_install
prepared='--source-kit' in sys.argv
scene_install.install(c,run,fast,prepared)
import sdk_compat
sdk_compat.install(c)
elf=run/'logic.elf'
flags='-mcpu=cortex-a15 -marm -mfloat-abi=softfp -mfpu=vfpv3-d16 -O2 -fPIC -ffreestanding -fno-builtin -fno-common -fvisibility=hidden -fdata-sections -ffunction-sections -nostdlib -shared -Wl,-Bsymbolic,--gc-sections,--build-id=none -DRISE_LS_INTEGRATED -DML_WORLD_COMBAT=1 -DML_WORLD_INPUT_VM=1 -DML_WORLD_STYLE_ENHANCED=1 -DML_WORLD_PRESENTATION=1'.split()
obj=[]
for name in ['moveset','world_core','gu_adapter','world_style_save','world_style_menu','style','entry']:
    file=stage/'shared-items/style.c' if name=='style' else here/'entry.c' if name=='entry' else c/(name+'.c')
    out=run/(name+'.o')
    obj.append(out)
    extra=['-DRISE_LS_ITEMS','-I',inputs/'ls_common'] if name=='style' else []
    # Both style units include staged SDK compatibility code. Recompile them
    # even when reusing the expensive (unchanged) effect conversion.
    subprocess.run([cc,*flags,*extra,'-include',here/'names.h','-I',inputs,'-I',c,'-c',file,'-o',out],check=True)
subprocess.run([cc,*flags,*obj,'-o',elf],check=True)
from elftools.elf.elffile import ELFFile
import re
prefs=(stage/'plugin/src/settings.rs').read_text(encoding='utf8')
keys=re.findall(r'"(\w+)"',prefs.split('const KEYS:')[1].split('];')[0])
# The frozen template still lists the retired choice. Settings persist by
# name, so keep the split control at bit 21 while compacting the private API.
if keys[16:]!=['world_iai','split_dash_weapon']:raise ValueError('Review LS setting order')
keys.remove('world_iai')
(run/'keys.h').write_text(','.join('"'+k+'"' for k in keys))
with elf.open('rb') as f:
 e=ELFFile(f)
 segments=[s for s in e.iter_segments() if s['p_type']=='PT_LOAD']
 image=bytearray(max(s['p_vaddr']+s['p_memsz'] for s in segments))
 for s in segments:
    a=s['p_vaddr']
    image[a:a+s['p_filesz']]=s.data()
 # Verify the linked gameplay adapter, including normally inactive and
 # host-rejection branches. Sound cues are still owned by rise_ls_core.
 obsolete=(b'rise_ls_vfx_',b'effect/lsstd/',b'effect/pel/pl/rise_ls',b'effect/rise_ls/',
           b'rise_ls_wire',b'effect/ls_iai/',b'rise_ls_helm_landing',b'world_simple_fx')
 offenders=[p for p in obsolete if p in image]
 if offenders:raise RuntimeError(f'Old weapon effect resource references: {offenders}')
 symtab=e.get_section_by_name('.symtab')
 legacy=('std_show','std_load_bank','std_thread','std_iai_tick','world_fx_tick','std_gu_emit',
         'aura_emit','std_full_edge','sacred_body_emit','travel_fx_install','iai_bank_ready')
 actors=[s.name for s in symtab.iter_symbols()if s.name.split('.')[0]in legacy]
 if actors:raise RuntimeError(f'Old weapon effect routines: {actors}')
 print('LS ordinary ARM: 0 legacy weapon bank references, 0 retired emitters')
 retired=('大居合机制','世界模式','Iai mode','World uses the starting spirit level',
          'world_iai_blade','world_iai_follow','world_iai_flash','world_iai_streak')
 for label in retired:
    if label.encode() in image:raise RuntimeError('Retired Iai path: '+label)
 syms=e.get_section_by_name('.dynsym')
 symbols={s.name:s['st_value'] for s in syms.iter_symbols()}
 rel=[]
 imports=[]
 for sec in e.iter_sections():
    if sec['sh_type']!='SHT_REL':continue
    for r in sec.iter_relocations():
        typ,off=r['r_info_type'],r['r_offset']
        assert off+4<=len(image) and off%4==0
        if typ==23:rel.append(off)
        else:
            assert typ==22
            name=syms.get_symbol(r['r_info_sym']).name
            assert name.isidentifier() and not name.startswith('forge_')
            imports.append((name,off))
 services=(here/'runtime.c').read_text()+(here/'hud.inc').read_text()
 missing={n for n,_ in imports if 'case svc_'+n+':' not in services}
 if missing:raise RuntimeError(f'Unimplemented guest imports: {missing}')
 print('ARM image:' ,len(image),'bytes,',len(rel),'relocations,',len(imports),'local services')
 with (run/'logic.h').open('w') as h:
    for name in ['init','render','editor','update','hp_resume']:
        print('#define ENTRY_'+name,symbols[name],file=h)
    print('static unsigned char image[%d] = '%len(image),file=h)
    raw=image.rstrip(b'\0')
    for i in range(0,len(raw),128): print('"'+''.join('\\x%02x'%x for x in raw[i:i+128])+'"',file=h)
    print(';\nstatic const uint32_t reloc[]={'+','.join(map(str,rel))+'};',file=h)
    print('enum { '+','.join('svc_'+n for n,_ in imports)+', svc_count };',file=h)
    print('static const uint32_t imports[]={'+','.join(str(i) for _,i in imports)+'};',file=h)
common=['-DCB_RUNTIME_ONLY','-shared','-O2','-Wall','-Werror','-I',src/'runtime','-I',root/'06_tools','-I',run,here/'runtime.c']
def plugin(folder,compiler,flags,library):
    out=folder/'runtime_mods/rise-ls'
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run([compiler,*common,*flags,'-o',out/library],check=True)
    ini=(here/'mod.ini').read_text(encoding='ascii')
    ini=ini.replace('longsword.dll',library)
    (out/'mod.ini').write_text(ini,encoding='ascii',newline='\n')
    if not prepared:shutil.copyfile(run/'longsword.rgba',out/'longsword.rgba')
    print(out/library)

plugin(run/'Windows',shutil.which('clang') or r'C:\msys64\ucrt64\bin\clang.exe',[], 'longsword.dll')
if not ndk.is_dir():raise FileNotFoundError(ndk)
clang=ndk/'toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe'
plugin(run/'Android',clang,['--target=aarch64-linux-android29','-fPIC','-fvisibility=hidden',
        '-Wl,-z,defs,-z,relro,-z,now,-z,max-page-size=16384,-soname,librise_ls.so',
        '-ldl','-lm'], 'librise_ls.so')
