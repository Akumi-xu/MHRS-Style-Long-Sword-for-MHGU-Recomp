"""Build the Enhanced native particle library from Sunbreak EPV150 and its EFX/UVS sources."""
import argparse
import _ctypes
import math
import os
import shutil
import subprocess
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import numpy as np
from import_rise_longsword_fx import (ROOT, EFX, PEL, astc_decoder, entries, mtgu_tex,
    native_ean, pack, pel_groups, project_mesh, read_dump, texture)
sys.path.insert(0, str(ROOT / "01_plugins/rise_charge_blade"))
from build_counter_bursts import document_data, read_efx
from file_handlers.uvs.uvs_file import UvsFile
from tools.cli.formats.rsz import query
from rise_hud_inputs import decode_rise_texture

EPV = "vfx/provider/epv_pl/epv_l-swd/epvs-prg_0004_l-swd_00_0000.pfb.17"
REGISTRY = ROOT / ".tools/reasy-8c35b7c/source/resources/data/dumps/rszmhrise.json"
HEADER = ROOT / "01_plugins/mhw_ls_rebuild/research/source_v12_20261123/01_plugins/mhw_ls_rebuild/c/rise_ls_effect_data.h"


def source(dump, temp, *, common_program=(), weapon_program=(), weapon_shell=()):
    weapon_mot = EPV.replace("epvs-prg","epvs-mot")
    common = "vfx/provider/epv_pl/epv_pl-cm/epvs-mot_0004_pl-cm_00_0000.pfb.17"
    specifications = {EPV: (0, {*range(10,501),3001,3005,3010,9000,9001,*weapon_program}),
                      weapon_mot: (10000,{100,200,201,4000,6000}),
                      common.replace("epvs-mot","epvs-prg"): (30000,{4600,*common_program}),
                      common: (20000,{0,10,11,20,50})}
    if weapon_shell:
        specifications[EPV.replace("epvs-prg", "epvs")] = (25000, set(weapon_shell))
    elements = []
    for path,raw in read_dump(dump,specifications).items():
        epv = temp / Path(path).name
        epv.write_bytes(raw)
        data = query(SimpleNamespace(source=epv, registry=REGISTRY, limit=1000,
                                     klass=None, type_id=None, instance=None, field=None, strings=None))
        objects = {o["instance"]: {k:v["value"] for k,v in o["fields"].items()} for o in data["instances"]}
        base,ids = specifications[path]
        for o in objects.values():
            if o.get("ID") not in ids:
                continue
            group = [objects[g]["GroupNameLv0"] for g in o["GroupNameParameters"] if objects[g]["Enable"]]
            if path==common:
                # Use the authored soil group on GU's native floor.
                group = [(group[0]+"&&&" if group else "")+"01_soil"]
            provider=dict(o,ID=o["ID"]+base)
            if path==EPV and o["ID"] in (2000,2001,2002):
                color=[objects[ref]["Color"] for ref in o["ExternParameters"]
                       if objects[ref]["Name"]=="Color" and objects[ref]["Type"]==1]
                if color:
                    provider["ExternColor"],=color
            elements.append((provider,group))
    paths = {o["v0"][0]+".2818730" for o,_ in elements}
    docs = {p:document_data(read_efx(raw,p)) for p,raw in read_dump(dump,paths).items()}
    sources, bindings = {}, []
    for e,group in elements:
        path = e["v0"][0]+".2818730"
        doc = docs[path]
        if doc["groups"] and group:
            indices = next(g["indices"] for g in doc["groups"] if g["name"] == group[0])
        else:
            indices = range(1, len(doc["entries"]))
        for i in indices:
            fields = {v["type"]: v["fields"] for v in doc["entries"][i]["attributes"]}
            if any(t in fields for t in ("TypeNoDraw","TypeNodeBillboard","TypePolygon")):
                continue
            # Field ribbons have world-space topology and follow the terrain.
            # Their sibling sprites still run through the native GU particles.
            if e["ID"] in (3001,3010) and fields.get("TypeMesh",{}).get("MeshPath","").endswith(("1301.mesh","1107.mesh")):
                continue
            sources[path, i] = fields
            bindings.append((e, (path, i)))
    return sources, bindings


def build(dump, original, output, header=HEADER):
    with TemporaryDirectory() as temp:
        build_in(dump, original, output, header, Path(temp))


def build_in(dump, original, output, header, temp):
    sources, bindings = source(dump, temp)
    old = entries(original.read_bytes())
    catalog = {k: v for k, v in old.items() if k[0].startswith("effect/rise_ls/")}
    if len(catalog) != 14:
        raise ValueError("Expected the Enhanced v1.4.32 source effect bank")
    # These two native generator *layouts* are populated with Rise textures,
    # colour, lifetime and dimensions. Their original resources are omitted.
    flash = old["effect/world/flash_3f60", EFX][1]
    line = old["effect/world/iai_line", EFX][1]
    key = "effect/pel/pl/world_simple", PEL
    pel = old[key][1]
    old_rows = pel_groups(pel)[2]
    rows = [r["raw"] for r in old_rows if 0x3fe0 <= r["uid"] <= 0x3fe7]
    sample = next(r for r in old_rows if r["uid"] == 0x3fe0)
    tex_kind = next(k for (n,k),(_,v) in catalog.items() if v[:4]==b"TEX\0")
    ean_kind = next(k for (n,k),(_,v) in catalog.items() if v[:4]==b"EAN\0")
    def add(name, kind, data):
        catalog[name,kind] = (0x40000000 | len(data), bytes(data))
    uv_paths = {f["UVSequence"]["UVSPath"].lower()+".7" for f in sources.values() if "UVSequence" in f}
    uv = {}
    for p, raw in read_dump(dump, uv_paths).items():
        u = UvsFile()
        u.read(raw,7)
        uv[p] = u
    textures = read_dump(dump, {u.textures[0].path.lower()+".28" for u in uv.values()})
    if not shutil.which("gcc"):
        compiler = ROOT / ".tools/msys64/ucrt64/bin/gcc.exe"
        if not compiler.is_file():
            raise FileNotFoundError("A native gcc is required for the Recomp ASTC decoder")
        subprocess.run([str(compiler), "-shared", "-O2", "-std=c11",
                        str(ROOT / "05_reference/MHGURecomp/runtime/nvn/astc.c"), "-o", str(temp/"astc.dll")], check=True,
                       env={**os.environ, "PATH":str(compiler.parent)+os.pathsep+os.environ["PATH"]})
    decode = astc_decoder(temp)
    images = {}
    harvest_meshes = {}
    try:
        for i,(path,u) in enumerate(sorted(uv.items())):
            src = textures[u.textures[0].path.lower()+".28"]
            pixels = (np.asarray(decode_rise_texture(src)) if struct.unpack_from("<I",src,16)[0]==0x63
                      else texture(src,decode)).copy()
            h,w = pixels.shape[:2]
            name = f"effect/rise_ls/uv_{i:02d}"
            raw = mtgu_tex.swizzle_mip(np.ascontiguousarray(pixels), w,h,1,1,4)
            add(name,tex_kind,mtgu_tex._pack_tex(w,h,1,7,[0],raw,8,0,2,1,1))
            patterns = u.sequences[0].patterns
            frames = [SimpleNamespace(uv0=(p.left,p.top),uv1=(p.right,p.bottom)) for p in patterns]
            add(name,ean_kind,native_ean(frames,w,h))
            images[path] = name,w,h
        from import_rise_harvest_ribbons import build as build_ribbons
        build_ribbons(dump,decode,HEADER.parents[3]/".cache/mhw_ls_animation_port")
        # Render the authored wire meshes and UVs into native line-generator atlases.
        mesh_materials = sorted({(f["TypeMesh"]["MeshPath"],f["TypeMesh"]["texPaths"][0])
                                 for e,k in bindings if e["ID"]==3010
                                 for f in (sources[k],) if "TypeMesh" in f})
        for index,(mesh,tex) in enumerate(mesh_materials):
            mp,tp=mesh.lower()+".2008058288",tex.lower()+".28"
            src=read_dump(dump,[mp,tp])
            px=project_mesh(src[mp],texture(src[tp],decode),(0,2),repeat=True)
            h,w=px.shape[:2]
            name=f"effect/rise_ls/harvest_wire_{index}"
            raw=mtgu_tex.swizzle_mip(np.ascontiguousarray(px),w,h,1,1,4)
            add(name,tex_kind,mtgu_tex._pack_tex(w,h,1,7,[0],raw,8,0,2,1,1))
            add(name,ean_kind,native_ean([SimpleNamespace(uv0=(0,0),uv1=(1,1))],w,h))
            harvest_meshes[mesh,tex]=name
        mesh_path="vfx/mtu/mesh_0004_cm_10_1114.mesh.2008058288"
        tex_path="vfx/mtu/tex_0004_cm_04_0006_alba.tex.28"
        cut=read_dump(dump,[mesh_path,tex_path])
        mesh=cut[mesh_path]
        lod,=struct.unpack_from("<Q",mesh,24)
        head,=struct.unpack_from("<Q",mesh,lod+64)
        group,=struct.unpack_from("<Q",mesh,head+16)
        count,=struct.unpack_from("<I",mesh,group+8)
        buffers,=struct.unpack_from("<Q",mesh,80)
        _,vertices=struct.unpack_from("<2Q",mesh,buffers)
        points=np.frombuffer(mesh,"<f4",count*3,vertices).reshape(-1,3)
        axes=tuple(map(int,np.argsort(np.ptp(points,axis=0))[-2:]))
        pixels=project_mesh(mesh,texture(cut[tex_path],decode),axes)
        h,w=pixels.shape[:2]
        raw=mtgu_tex.swizzle_mip(np.ascontiguousarray(pixels),w,h,1,1,4)
        name="effect/rise_ls/silk_cut"
        add(name,tex_kind,mtgu_tex._pack_tex(w,h,1,7,[0],raw,8,0,2,1,1))
        add(name,ean_kind,native_ean([SimpleNamespace(uv0=(0,0),uv1=(1,1))],w,h))
    finally:
        _ctypes.FreeLibrary(decode._objects["0"]._handle)
    uids = {}
    primary = {k for e,k in bindings if e["ID"]<10000}
    ordered = sorted(primary)+sorted(set(sources)-primary)
    for index,key_src in enumerate(ordered):
        f = sources[key_src]
        uid = uids[key_src] = 0x4100+index
        mesh = f.get("TypeMesh")
        ribbon = next((v for t,v in f.items() if t.startswith("TypeRibbon")),None)
        shape = mesh or ribbon or f.get("TypeBillboard3D") or f["TypeGpuBillboard"]
        if mesh:
            if mesh["MeshPath"].endswith("1010.mesh"):
                image = "effect/rise_ls/trail"
            elif mesh["MeshPath"].endswith("1020.mesh"):
                image = "effect/rise_ls/divide"
            elif mesh["MeshPath"].endswith("1114.mesh"):
                image = "effect/rise_ls/silk_cut"
            else:
                image = harvest_meshes[mesh["MeshPath"],mesh["texPaths"][0]]
            w=h=256
        else:
            image,w,h = images[f["UVSequence"]["UVSPath"].lower()+".7"]
        data = bytearray(line if mesh or ribbon else flash)
        _,unit,life,_ = [48+(v>>8) for v in struct.unpack_from("<4I",data,48)]
        for pos in (0x70,0x130):
            data[unit+pos:unit+pos+64] = image.encode().ljust(64,b"\0")
        color = shape["Color"]
        gain = max(1.,min(5.,math.sqrt(shape.get("ColorRate",1.))))
        struct.pack_into("<f",data,unit+32,gain)
        struct.pack_into("<2I",data,unit+72,color,color)
        struct.pack_into("<2I",data,unit+96,w//2,h//2)
        struct.pack_into("<4I",data,life,*(max(0,f["Life"][k][0]) for k in ("AppearFrame","KeepFrame","VanishFrame")),0)
        if mesh or ribbon:
            if mesh:
                extent = abs(mesh["ScaleMultiplier"][0])*100
                width = max(1.,extent*max(mesh["ScaleZ"][0],.1))
                height = max(1.,extent*max(mesh["ScaleY"][0],.1))
            else:
                width = 100*max(shape["SizeScalar"])
                height = max(1.,25*max(shape["Width"]))
            struct.pack_into("<2I",data,unit+0x178,color,color)
            struct.pack_into("<f",data,unit+0x180,height*.5)
            struct.pack_into("<4f",data,unit+544,-width*.5,0,0,0)
            struct.pack_into("<4f",data,unit+560,width*.5,0,0,0)
        else:
            size = max(shape["SizeScalar"])
            if key_src[0].endswith(("0070.efx.2818730","0071.efx.2818730")) and "TypeGpuBillboard" in f:
                # The packed GPU layout stores the scalar value immediately
                # before its variance and the per-axis multipliers.
                size = abs(shape["Rotation"][1])+abs(shape["SizeScalar"][0])
            struct.pack_into("<f",data,unit+40,100*size/w)
        name = f"effect/rise_ls/fx_{uid:x}"
        add(name,EFX,data)
        row = bytearray(sample["raw"][sample["payload"]:])
        struct.pack_into("<H",row,48,uid)
        rows.append(bytes([len(name)])+name.encode()+b"\x01\0"+row)
    add(key[0],key[1],pel[:8]+struct.pack("<3I",0,0,len(rows))+b"".join(rows))
    if len(pel_groups(catalog[key][1])[2]) != len(rows):
        raise ValueError("Invalid native PEL")
    output.parent.mkdir(parents=True,exist_ok=True)
    packed=pack(catalog)
    checked=entries(packed)
    if set(checked)!=set(catalog):
        raise ValueError("Rise effect archive changed during packing")
    for r in pel_groups(checked[key][1])[2]:
        raw=r["raw"]
        name=raw[1:1+raw[0]].decode("ascii")
        fx=checked[name,EFX][1]
        unit=48+(struct.unpack_from("<I",fx,52)[0]>>8)
        for pos,kind in ((0x70,tex_kind),(0x130,ean_kind)):
            ref=fx[unit+pos:unit+pos+64].split(b"\0",1)[0].decode().replace("\\","/")
            if not ref.startswith("effect/rise_ls/") or (ref,kind) not in checked:
                raise ValueError(f"Unresolved native effect resource {name} -> {ref}")
    output.write_bytes(packed)
    lines = ["/* Generated by import_rise_iai_fx.py from EPV150 and its EFX groups. */",
             f"#define RISE_PRIVATE_FX_COUNT {len(catalog)}u",
             "static const struct { unsigned short epv,uid; unsigned char joint,delay; short detach; unsigned short life;",
             " float offset[3],rotation[3]; } rise_ls_emitters[]={"]
    def vector(values):
        return "{"+",".join(f"{n:.5f}f" for n in values)+"}"
    for e,k in bindings:
        f = sources[k]
        joint = {30:2,31:3}.get(e["RelationChildId"],int(e["JointName"]=="Neck_00"))
        if e["JointName"]=="L_Finger_06":joint=5
        if e["JointName"].lower()=="root" or (e["ID"]==3010 and not e["JointName"]):
            joint=4
        pos = f["Transform3D"]["LocalPosition"]
        offset = [100*(e["Offset"][a]+p) for a,p in zip("xyz",pos)]
        rotation = [e["Rotation"][a]+math.degrees(p) for a,p in zip("xyz",f["Transform3D"]["LocalRotation"])]
        delay = round(e["DelayFrame"]+f["Spawn"]["EmitterDelayFrame"][0])
        life = max(1,sum(f["Life"][phase][1] for phase in ("AppearFrame","KeepFrame","VanishFrame")))
        lines.append(" {%d,0x%x,%d,%d,%d,%d,%s,%s},"%(e["ID"],uids[k],joint,delay,e["UnparentFrame"],life,vector(offset),vector(rotation)))
    lines.append("};")
    # Read the weapon MOT495 CLIP43 effect range keys through the same codec
    # used for the Charge Blade port. End keys stop that individual EPV.
    from build_weapon_audio import MHR_MOTION_FORMAT_CODEC, nodes
    from import_rise_ground_hits import from_patch, BODY_ENTRY
    raw=from_patch(dump/"re_chunk_000.pak.patch_001.pak",BODY_ENTRY)
    document=MHR_MOTION_FORMAT_CODEC.parse(raw,label="Long Sword Bank 100")
    supported={e["ID"] for e,_ in bindings}
    lines.append("static const struct {unsigned short mot,epv,start,end;} rise_motion_fx_keys[]={")
    for motion in document.slots:
        if not motion.payload:continue
        for seq in motion.payload.value.sequences:
            for node in nodes(seq.clip.root):
                if node.name!="via.effect.script.VFXRangeTrack":continue
                for prop in node.properties:
                    if prop.name!="EffectId" or not prop.keys:continue
                    first=prop.keys[0]
                    container,elem=map(int,first.value.split("-"))
                    eid=elem+{50:10000,0:20000,100:30000}.get(container,40000)
                    if eid not in supported:continue
                    end=int(prop.keys[-1].frame) if len(prop.keys)>1 else 65535
                    lines.append(" {%d,%d,%d,%d},"%(motion.motion_id,eid,first.frame,end))
    lines.append("};")
    from import_rise_silk import SILK_CLIPS
    from import_rise_longsword_audio import SACRED_MOTIONS,SACRED_STEP_MOTIONS
    extra = {slot:mid for mid,slot,_ in SILK_CLIPS}
    extra.update({30:156,230:151,246:153,238:154,218:125,224:147,247:330})
    extra.update({slot:155 for slot in (239,240,241,245)})
    extra.update({slot:slot-37 for slot in range(47,51)})
    extra.update(enumerate(SACRED_MOTIONS,208))
    extra.update(enumerate(SACRED_STEP_MOTIONS,248))
    lines.append("static const unsigned short rise_extra_fx_motion[256]={")
    lines.extend(f" [{slot}]={mid}," for slot,mid in sorted(extra.items()))
    lines.append("};")
    header.write_text("\n".join(lines)+"\n",encoding="ascii")
    print(f"{len(catalog)} native resources, {len(sources)} generators, {len(bindings)} EPV bindings")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ("dump","original","output"):
        parser.add_argument(k,type=Path)
    args=parser.parse_args()
    build(args.dump,args.original,args.output)

