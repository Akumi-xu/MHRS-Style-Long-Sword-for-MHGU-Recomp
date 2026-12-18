use alloc::string::String;
use core::{fmt::Write, sync::atomic::{AtomicBool, AtomicU32, Ordering}};

#[path = "../../shared/native_prefs.rs"]
mod native_prefs;
#[path = "../../shared/native_settings.rs"]
mod native_settings;
use native_settings::{Setting, BOOL, CAPTION, COUNT, DESCRIBE, READ, WRITE};

const FILE: &str = "gu_world_style_settings.ini";
// Order is shared with the native equipment-box page.
const KEYS: [&str; 18] = [
    "red_dividing_slash", "blue_dividing_slash",
    "red_double_draw", "blue_double_draw",
    "red_sacred_sheathe", "blue_sacred_sheathe",
    "red_silk_x", "blue_silk_x", "red_silk_a", "blue_silk_a",
    "sacred_quick_sheathe_level", "special_quick_sheathe_level", "sacred_evade_extender", "frostcraft", "wind_mantle", "charge_master", "world_iai", "split_dash_weapon",
];
const SACRED_LEVEL: usize = 10;
const SPECIAL_LEVEL: usize = 11;
const SKILL_END: usize = SACRED_LEVEL + 6;
const MAX_ACTIVE: usize = 3;
const SHEATHE_DEFAULT: u32 = (3 << 17) | (3 << 19);
const LEGACY_MASK: u32 = SHEATHE_DEFAULT | (1 << 0) | (1 << 1) | (1 << 4) | (1 << 8) | (1 << 11) | (1 << 14);
const DEFAULT: u32 = SHEATHE_DEFAULT | (1 << 0) | (1 << 2) | (1 << 4) | (1 << 8) | (2 << 9) | (1 << 11) | (1 << 14);
const SHIFTS: [u32; KEYS.len()] = [1, 2, 3, 4, 7, 8, 9, 11, 13, 14, 17, 19, 22, 24, 27, 29, 26, 21];
fn value_mask(index: usize) -> u32 {
    if ITEMS[index].max > 1 { 3 } else { 1 }
}
fn value_at(values: u32, i: usize) -> u32 {
    (values >> SHIFTS[i]) & value_mask(i)
}
fn replace_value(values: u32, i: usize, value: u32) -> u32 {
    (values & !(value_mask(i) << SHIFTS[i])) | (value << SHIFTS[i])
}
static VALUES: AtomicU32 = AtomicU32::new(DEFAULT);
static READY: AtomicBool = AtomicBool::new(false);
static ITEMS: [Setting; KEYS.len()] = [
    Setting::new(c"红书 一文字斩和无双", c"", 0, 1, 1, BOOL),
    Setting::new(c"蓝书 一文字斩和无双", c"", 0, 1, 1, BOOL),
    Setting::new(c"红书 移动拔刀二连斩", c"", 0, 1, 1, BOOL),
    Setting::new(c"蓝书 移动拔刀二连斩", c"", 0, 1, 1, BOOL),
    Setting::new(c"红书 神威居合", c"", 0, 1, 1, BOOL),
    Setting::new(c"蓝书 神威居合", c"", 0, 1, 1, BOOL),
    Setting::new(c"红书 ZL+X 刚气刃/樱花/飞翔踢", c"", 0, 2, 1, 0),
    Setting::new(c"蓝书 ZL+X 刚气刃/樱花/飞翔踢", c"", 0, 2, 1, 0),
    Setting::new(c"红书 ZL+A 圆月（关为水月）", c"", 0, 1, 1, BOOL),
    Setting::new(c"蓝书 ZL+A 圆月（关为水月）", c"", 0, 1, 1, BOOL),
    Setting::new(c"神威居合纳刀速度", c"调整神威居合的入鞘与蓄力起手速度。两项都关闭时释放技能位。", 0, 3, 1, 0),
    Setting::new(c"特殊纳刀速度", c"调整特殊纳刀的入鞘速度。两项都关闭时释放技能位。", 0, 3, 1, 0),
    Setting::new(c"神威蓄力回避距离", c"增加神威居合蓄力时四向垫步的距离。", 0, 3, 1, 0),
    Setting::new(c"寒气炼成", c"纳刀时积蓄寒气。攻击命中时消耗寒气，提高威力。", 0, 3, 1, 0),
    Setting::new(c"风绕", c"发动铁虫丝技后加快翔虫回复。连续命中进一步强化，普通纳刀解除。", 0, 3, 1, 0),
    Setting::new(c"蓄力大师", c"提升神威居合蓄力斩的属性伤害和异常状态累积值。", 0, 3, 1, 0),
    Setting::new(c"大居合机制", c"关闭为崛起。开启后反击增伤保刃，失败降一刃。", 0, 1, 1, BOOL),
    Setting::new(c"分开冲刺与气刃键", c"关闭为原生模式。开启为分离模式，R 收刀及冲刺，ZR 执行气刃动作。", 0, 1, 1, BOOL),
];
static ITEMS_EN: [Setting; KEYS.len()] = [
    Setting::new(c"Red Scroll - Spirit Reckoning Combo", c"", 0, 1, 1, BOOL),
    Setting::new(c"Blue Scroll - Spirit Reckoning Combo", c"", 0, 1, 1, BOOL),
    Setting::new(c"Red Scroll - Drawn Double Slash", c"", 0, 1, 1, BOOL),
    Setting::new(c"Blue Scroll - Drawn Double Slash", c"", 0, 1, 1, BOOL),
    Setting::new(c"Red Scroll - Sacred Sheathe", c"", 0, 1, 1, BOOL),
    Setting::new(c"Blue Scroll - Sacred Sheathe", c"", 0, 1, 1, BOOL),
    Setting::new(c"Red Scroll - ZL+X: Tempered / Sakura / Kick", c"", 0, 2, 1, 0),
    Setting::new(c"Blue Scroll - ZL+X: Tempered / Sakura / Kick", c"", 0, 2, 1, 0),
    Setting::new(c"Red Scroll - ZL+A: Harvest Moon (off: Serene Pose)", c"", 0, 1, 1, BOOL),
    Setting::new(c"Blue Scroll - ZL+A: Harvest Moon (off: Serene Pose)", c"", 0, 1, 1, BOOL),
    Setting::new(c"Sacred Sheathe Speed", c"Adjusts sheathing and charge startup.\nTurn both off to free the slot.", 0, 3, 1, 0),
    Setting::new(c"Special Sheathe Speed", c"Adjusts Special Sheathe speed.\nTurn both off to free the slot.", 0, 3, 1, 0),
    Setting::new(c"Sacred Step Range", c"Extends all four steps while charging Sacred Sheathe.", 0, 3, 1, 0),
    Setting::new(c"Frostcraft", c"Sheathe to build frost.\nHits spend frost for extra damage.", 0, 3, 1, 0),
    Setting::new(c"Wind Mantle", c"Silkbinds speed up Wirebug recovery.\nLand hits to boost it. Sheathing normally ends it.", 0, 3, 1, 0),
    Setting::new(c"Charge Master", c"Boosts element and status buildup on charged\nSacred Sheathe attacks.", 0, 3, 1, 0),
    Setting::new(c"Iai Spirit Slash", c"Off: Rise. On: stronger World counters, lose one level on failure.", 0, 1, 1, BOOL),
    Setting::new(c"Separate Dash and Spirit", c"Off uses native controls. On assigns dash and sheathe to R and Spirit attacks to ZR.", 0, 1, 1, BOOL),
];

unsafe extern "C" { fn ml_ls_use_english() -> u32; }

fn sheathe_slot(values: u32) -> usize {
    usize::from(value_at(values, SACRED_LEVEL) != 0 || value_at(values, SPECIAL_LEVEL) != 0)
}

fn active_skills(values: u32) -> usize {
    sheathe_slot(values) + (SPECIAL_LEVEL+1..SKILL_END).filter(|&i| value_at(values, i) != 0).count()
}

fn parse_values(text: &str) -> u32 {
    let mut values = DEFAULT;
    let (mut quick, mut sacred, mut special, mut legacy) = (None, None, None, None);
    for line in text.lines() {
        let Some((key, value)) = line.split_once('=') else { continue };
        let Ok(value) = value.trim().parse::<u32>() else { continue };
        match key.trim() {
            "quick_sheathe_level" if value <= 3 => quick = Some(value),
            "special_quick_sheathe_level" if value <= 3 => special = Some(value),
            "sacred_quick_sheathe_level" if value <= 3 => sacred = Some(value),
            "sacred_quick_sheathe3" if value <= 1 => legacy = Some(value * 3),
            key => {
                let Some(i) = KEYS.iter().position(|name| *name == key) else { continue };
                if value <= ITEMS[i].max as u32 {
                    values = replace_value(values, i, value);
                }
            }
        }
    }
    // Preserve both speeds. A single shared level only fills missing keys.
    if let Some(level) = sacred.or(legacy).or(quick) {
        values = replace_value(values, SACRED_LEVEL, level);
    }
    if let Some(level) = special.or(quick) {
        values = replace_value(values, SPECIAL_LEVEL, level);
    }
    // Hand-edited over-limit files keep the first three in menu order.
    let mut used = sheathe_slot(values);
    for i in SPECIAL_LEVEL+1..SKILL_END {
        if value_at(values, i) != 0 {
            used += 1;
            if used > MAX_ACTIVE { values = replace_value(values, i, 0); }
        }
    }
    values
}

pub fn initialize() {
    let mut data = [0; 512];
    let mut values = DEFAULT;
    if let Some(length) = native_prefs::read(FILE, &mut data) {
        if let Ok(text) = core::str::from_utf8(&data[..length]) {
            values = parse_values(text);
        }
    }
    VALUES.store(values, Ordering::Relaxed);
    READY.store(true, Ordering::Release);
}

#[unsafe(no_mangle)]
pub extern "C" fn ml_world_setting_changes() -> u32 {
    VALUES.load(Ordering::Relaxed) ^ LEGACY_MASK
}

fn set_value(index: usize, value: u32) -> bool {
    let old = VALUES.load(Ordering::Relaxed);
    let next = replace_value(old, index, value);
    if active_skills(next) > MAX_ACTIVE {
        return false;
    }
    if next == old {
        return true;
    }
    let mut data = String::new();
    for (index, key) in KEYS.iter().enumerate() {
        let _ = writeln!(data, "{key} = {}", value_at(next, index));
    }
    if !native_prefs::write(FILE, &data) {
        return false;
    }
    VALUES.store(next, Ordering::Relaxed);
    true
}

#[unsafe(no_mangle)]
pub extern "C" fn gu_native_mod_settings_v1(command: u32, index: u32, value: i32) -> u32 {
    if !READY.load(Ordering::Acquire) {
        return 0;
    }
    let i = index as usize;
    match command {
        COUNT => ITEMS.len() as u32,
        CAPTION => if unsafe { ml_ls_use_english() } != 0 { c"Rise Style Long Sword".as_ptr() as u32 } else { c"崛起风格太刀".as_ptr() as u32 },
        DESCRIBE if i < ITEMS.len() => { let items = if unsafe { ml_ls_use_english() } != 0 { &ITEMS_EN } else { &ITEMS }; &items[i] as *const Setting as u32 },
        // Hidden, read-only Wirebug Whisperer. Never a skill slot.
        READ if i == 0xff => 3,
        READ if i < ITEMS.len() => value_at(VALUES.load(Ordering::Relaxed), i),
        WRITE if i < ITEMS.len() && (0..=ITEMS[i].max).contains(&value) => u32::from(set_value(i, value as u32)),
        _ => 0,
    }
}
