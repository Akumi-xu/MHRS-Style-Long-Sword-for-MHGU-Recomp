"""Keep Wirebug and airborne weapon commands in the native sPad namespace."""


def apply(patch):
    # sPad reports right-stick down as 0x80400000. Its high bit must stay
    # available to the camera, including on a second edge during a Wiredash.
    patch('rise_ls_chords.inc', [
        ('    if(mode==1&&ml_ls_item_weapon_sample(0))raw|=LS_PAD_VIRTUAL_WEAPON;\n', ''),
        ('const unsigned aim_key=mode==1?0x800u|LS_PAD_VIRTUAL_WEAPON:0x800u;',
         'const unsigned aim_key=LS_PAD_ZR; /* sPad bit 31 belongs to the right stick. */'),
    ])
    patch('../../shared-items/counter.inc', [
        ('enum { LS_PAD_VIRTUAL_WEAPON = 1u << 31 };\n', ''),
        ('if (rise_control_mode() == 1) return LS_PAD_VIRTUAL_WEAPON;',
         'if (rise_control_mode() == 1) return SETTINGS_MORPH; /* physical ZR */'),
        ('(pressed & LS_PAD_VIRTUAL_WEAPON) || ml_ls_item_weapon_sample(1)',
         '(pressed & SETTINGS_MORPH) || ml_ls_item_weapon_sample(1)'),
    ])
    # Suppress both the native input and the split mapping for a consumed ZR.
    # A fresh ZR in flight still reaches the buffered weapon command.
    patch('gu_adapter.c', [
        ('LS_PAD_ZR=0x800, LS_PAD_VIRTUAL_WEAPON=1u<<31', 'LS_PAD_ZR=0x800'),
        ('weapon=!(rise_ls_blocked_faces&LS_PAD_VIRTUAL_WEAPON)&&ml_ls_item_weapon_sample(0);',
         'weapon=!(rise_ls_blocked_faces&rise_ls_physical_weapon())&&ml_ls_item_weapon_sample(0);'),
        ('word(slot,offset)&~(mask&~LS_PAD_VIRTUAL_WEAPON)', 'word(slot,offset)&~mask'),
        ('if(mask&LS_PAD_VIRTUAL_WEAPON)mapped|=LS_JOY_WEAPON|rise_ls_dash_mask();',
         'if(rise_ls_control_mode==1&&(mask&LS_PAD_ZR))mapped|=LS_JOY_WEAPON|rise_ls_dash_mask();'),
        ('if(mask&(LS_PAD_VIRTUAL_WEAPON|rise_ls_physical_weapon()))held&=~ML_R;',
         'if(mask&rise_ls_physical_weapon())held&=~ML_R;'),
    ])
    patch('rise_ls_split_input.inc', [
        ('!(rise_ls_blocked_faces&(LS_PAD_ZR|LS_PAD_VIRTUAL_WEAPON))',
         '!(rise_ls_blocked_faces&LS_PAD_ZR)'),
    ])
    patch('../src/lib.rs', [
        ('Rise LS standard installed (FX reserve,', 'Rise LS standard installed (WireFix, FX reserve,'),
    ])
