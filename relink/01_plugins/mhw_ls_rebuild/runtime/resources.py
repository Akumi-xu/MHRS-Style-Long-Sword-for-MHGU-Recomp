"""Only audio, moves, gauge and UI. Overwrite retired VFX names on merge."""
from pathlib import Path
import sys,shutil,struct,zlib
root=Path(__file__).resolve().parents[3]
source=root/'Windows-MHGUXX-Relink/ls-runtime-profile/RiseLS/romfs/nativeNX'
files=['arc/forge/rise_ls_'+n+'.arc' for n in ['core','vfx_data','vfx_std']]
files+=['arc/player/quest/w07.arc','GUI/99_texture/RiseSpiritGauge.tex']
files+=[f'arc/weapon/w07/g{i:02}.arc' for i in [0,1,2,4,7,8,10,11]]
for lang in ['chS','chT','eng','fre','ger','ita','spa']:
    files.extend([f'{lang}/arc/quest_{lang}.arc',f'{lang}/arc/village/common_{lang}.arc'])
def sound_core(path):
    # Retain compressed SRQR dependencies exactly, in group order. The
    # v1.40 input has the landing and travel particles between sound banks.
    data=path.read_bytes()
    magic,version,count,reserved=struct.unpack_from('<4sHHI',data)
    if (magic,version,reserved)!=(b'ARC\x00',17,0) or count not in (85,103):raise ValueError(path)
    keep=[]
    for j in range(count):
        row=12+80*j
        name=data[row:row+64].split(b'\0',1)[0].replace(b'\\',b'/')
        if count==103 and 52<=j<70:
            if not name.startswith(b'effect/'):raise ValueError(name)
            continue
        if not name.startswith(b'sound/se/forge/'):raise ValueError(name)
        keep.append(row)
    if len(keep)!=85:raise ValueError(keep)
    out=bytearray(12+80*len(keep))
    struct.pack_into('<4sHHI',out,0,magic,version,len(keep),0)
    for i,row in enumerate(keep):
        size,_,offset=struct.unpack_from('<III',data,row+68)
        if not size or offset<12+80*count or offset+size>len(data):raise ValueError('bad sound member')
        if count==85:continue
        out.extend(bytes((-len(out))&15))
        pos=12+80*i
        out[pos:pos+76]=data[row:row+76]
        struct.pack_into('<I',out,pos+76,len(out))
        out.extend(data[offset:offset+size])
    # A current Runtime profile has already been trimmed. Keep it byte for byte.
    return data if count==85 else out

def stage(dest):
    assert not dest.exists()
    for file in files:
        (dest/file).parent.mkdir(parents=True,exist_ok=True)
        if file==files[0]:
            (dest/file).write_bytes(sound_core(source/file))
        elif file in files[1:3]:
            # A valid empty 0x11 directory, never requested by this build.
            # Legacy owners cannot register old effects after a merge.
            (dest/file).write_bytes(struct.pack('<4sHHI',b'ARC\0',17,0,0))
        else:shutil.copy2(source/file,dest/file)

def stage_runtime(run):
    assert run.parent==root/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
    dest=run/'ship/mods/RiseLS/romfs/nativeNX'
    if not dest.exists():
        stage(dest)
        if has_reactions(dest):return dest
        from reaction_bank import bake
        bake(run)
    require_reactions(dest)
    return dest

def reaction_layout(dest):
    # Deployment may have updated the profile to the current Runtime bank.
    # Check the actual private slots, not the compressed size relative to it.
    path=dest/'arc/player/quest/w07.arc'
    arc=path.read_bytes()
    name,kind,size,flags,off=struct.unpack_from('<64sIIII',arc,172)
    if (struct.unpack_from('<4sHHI',arc)!=(b'ARC\0',17,3,0) or kind!=0x76820d81
            or name.rstrip(b'\0').replace(b'\\',b'/')!=b'player/mot/w07/w07'
            or off<252 or off+size!=len(arc)):raise ValueError(path)
    bank=zlib.decompress(arc[off:])
    magic,version,count=struct.unpack_from('<4sHH',bank)
    if len(bank)!=(flags&0x3fffffff) or magic!=b'LMT\0' or version!=67 or count<425:raise ValueError(path)
    clips=struct.unpack_from('<22I',bank,8+403*4)
    if not any(clips):return 0
    if not all(8+4*count<=pos<=len(bank)-12 for pos in clips):
        raise ValueError('Invalid w07 reaction pointers')
    frames=tuple(struct.unpack_from('<I',bank,pos+8)[0] for pos in clips)
    base=(71,71,27,38,36,36,41,57,57,57,51,51,53,53,49,41)
    if frames==base+(61,61,71,71,71,71):return 16
    if frames==base+(123,129,109,109,92,92):return 22
    raise ValueError('Unexpected w07 reaction slots 403..424')

def has_reactions(dest):
    return reaction_layout(dest)==22

def require_reactions(dest):
    if not has_reactions(dest):
        raise ValueError('Incomplete LS reaction bank. Run reaction_bank.py in this work directory.')

if __name__=='__main__':
    run=Path(sys.argv[1]).resolve()
    assert run.parent==root/'02_build/latest/runs' and (run/'.mhgu-task').is_file()
    stage_runtime(run)
