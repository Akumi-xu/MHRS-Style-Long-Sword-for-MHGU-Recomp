"""Make one merge-install Relink ZIP from the two linked libraries and the
staged trimmed RiseLS overlays used by flow_trial.py. Never read a ZIP back.
"""
from configparser import ConfigParser
from pathlib import Path
import sys
from resources import files,require_reactions
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(root/'06_tools'))
from runtime_universal import package,overlay

def build(run, *, candidate=False):
    if run.parent!=root/'02_build/latest/runs' or not (run/'.mhgu-task').is_file():
        raise ValueError(run)
    meta=ConfigParser()
    meta.read(here/'mod.ini',encoding='ascii')
    key='rise-ls'
    version='v'+meta['mod']['version']+'-Relink'
    dest=run/'candidate' if candidate else root/'02_build/成品MOD/崛起风格太刀'
    out=dest/version/('崛起风格太刀_'+version+'.zip')
    win,arm=[overlay(run/p,key) for p in ('Windows','Android')]
    base='runtime_mods/'+key+'/'
    for payload,lib in [(win,'longsword.dll'),(arm,'librise_ls.so')]:
        if set(payload)!={base+'mod.ini',base+lib,base+'longsword.rgba'}:raise ValueError(list(payload))
        cfg=ConfigParser()
        cfg.read_string(payload[base+'mod.ini'].decode('ascii'))
        if dict(cfg['mod'])!=dict(meta['mod'],native=lib):raise ValueError(cfg['mod'])
    material=run/'ship/mods/RiseLS/romfs/nativeNX'
    require_reactions(material)
    extras={'mods/RiseLS/romfs/nativeNX/'+f:(material/f).read_bytes() for f in files}
    if len(extras)!=27 or not all(extras.values()):raise ValueError('Missing RiseLS resource')
    note=(here/'通用包说明.txt').read_text(encoding='utf-8-sig')
    if version not in note:raise ValueError('Update the installation guide')
    out.parent.mkdir(parents=True,exist_ok=True)
    package(out,key,win,arm,note,extras)
if __name__=='__main__':
    if len(sys.argv)<2 or sys.argv[2:] not in ([],['--candidate']):
        raise SystemExit('package_flow.py RUN [--candidate]')
    build(Path(sys.argv[1]).resolve(),candidate='--candidate' in sys.argv)
