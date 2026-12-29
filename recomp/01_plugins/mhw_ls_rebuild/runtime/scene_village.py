"""Finish a village harvest tour with the local LS lib, then enter the pub.
Invoke through rise_common/with_trial.ps1. All input goes to the lab file.
"""
from pathlib import Path
import sys,shutil
HERE=Path(__file__).resolve().parent
DUAL=HERE.parents[1]/'rise_dual_blades'
sys.path.insert(0,str(DUAL))
from village import session,lab_driver

def prepare(run,label,args):
    lab,ctrl,env=session(run,label,['ls','bare'])
    stage=run/args[0]
    if stage.resolve().parent!=run or not (run/'.mhgu-task').is_file():raise ValueError(stage)
    for key,name in [('mods','RiseLS'),('runtime_mods','rise-ls')]:
        shutil.copytree(stage/key/name,lab/key/name)
    (lab/'mods/load_order.txt').write_text('RiseLS\n',encoding='ascii')
    (lab/'runtime_mods/enabled.txt').write_text('rise-ls\n',encoding='ascii')
    if 'field' in args:
        dst=lab/'save/save_0/gu_world_style_settings.ini'
        with dst.open('x',encoding='ascii')as handle:handle.write('red_silk_a = 1\n')
    env['MHGU_PAD']='__ls_efx_village__'
    return lab,ctrl,env

def drive(run,label,stage,args):
    if run.parent!=HERE.parents[2]/'02_build/latest/runs' or not (run/'.mhgu-task').is_file():
        raise ValueError(run)
    if not label.isalnum() or not label.isascii():raise ValueError(label)
    path=run/(label+'.txt')
    # Reuse the locally measured village/Guild fixture route. Replace its
    # DB commands with the LS draw and stance while GU counts down the tour.
    src=DUAL/'验证/v0.4.0-Recomp/data/scenes/camp_final/steps.txt'
    rows=src.read_text(encoding='utf-8-sig').splitlines()
    begin=rows.index('shot real_received')+1
    end=rows.index('shot real_ending')
    ls=['X','1.50','A','0.13','R 6|B 5 2','0.95','shot seat',
        'X','2.6','ZL 11|X 6 1','0.38','shot first_silk','8.5']
    commands=rows[:begin]+ls+rows[end:rows.index('shot pubfull')+1]+['end']
    if 'field' in args:
        at=commands.index('shot newquest')+1
        commands[at:at]=['X','1.43','ZL 11|A 5 2','1.21','shot moonrise','1.96','shot field','Y','1.68']
    # The number of desk dialogue advances can vary if presentation slows.
    # The shared driver already accepts more lines in its private file.
    # In stepped mode check the quest selection before any acceptance.
    if 'stepped' in args:
        split=commands.index('shot q2selection')+1
        with (run/(label+'.suggested')).open('x',encoding='ascii') as plan:
            plan.write('\n'.join(commands[split:])+'\n')
        commands=commands[:split]
    with path.open('x',encoding='ascii')as queue:
        queue.write('\n'.join(commands)+'\n')
    lab_driver.make_session=prepare
    lab_driver.trial(run,label,[stage,*args])

if __name__=='__main__':
    drive(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3],sys.argv[4:])
