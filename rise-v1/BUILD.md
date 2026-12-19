# v1.37.0-Recomp

当前源码在 rise-v1。使用下方编译参数，另需本地生成的 shared-items/std_scroll_tiles.h（含寒气槽图集）和 plugin/c/std_silk_hands.h。旧版本打包脚本仅供历史参考。

Use rise-v1 and the build flags below. Also supply locally generated shared-items/std_scroll_tiles.h with the Frostcraft atlas and plugin/c/std_silk_hands.h. Older packaging scripts are historical.

1.37 还需本地生成 plugin/c/rise_side_arm.inc 和 rise_side_grip.inc。用本地动作工具环境的 import_rise_silk、build_motions、NumPy、SciPy 和自备曙光 patch_001 数据运行 python bake_side_stow.py。游戏提取数据不入仓。

For 1.37, run python bake_side_stow.py with the local import_rise_silk and build_motions tooling, NumPy, SciPy and your own Sunbreak patch_001 data. This generates plugin/c/rise_side_arm.inc and rise_side_grip.inc locally. Extracted game data is excluded.

## 构建 / Build

普通版使用 plugin、shared 和 shared-items。host 与根目录旧工具仅供历史版本参考。使用 Rust nightly、rust-src、ARM GNU Embedded 和 cargo-mhgu-forge。在下方输入目录准备本地生成的装备、音效、动作和特效头文件及 ls_common，包括 body_iai_keys.h、body_sacred_data.h、std_silk.h, std_silk_hands.h、aura_keys.h、veil_keys.h 和圆月数据。游戏资源与生成输入不随源码分发，单独克隆无法生成完整安装包。配合本版 romfs 使用，无需改启动器。

The standard build uses plugin, shared and shared-items. The host and legacy root tools are historical. Install Rust nightly, rust-src, ARM GNU Embedded and cargo-mhgu-forge. Supply locally generated equipment, sound, animation and VFX headers, including the files listed above, Harvest Moon data and ls_common in the input directory. A clean checkout excludes game assets and generated inputs and cannot reproduce the whole ZIP by itself. Pair the NRO with this release’s romfs. No launcher modifications are needed.

```powershell
$env:RISE_LS_BUILD_INPUTS = 'D:/local/v1-build-inputs'
$env:ML_WORLD_COMBAT = '1'
$env:ML_WORLD_INPUT_VM = '1'
$env:ML_WORLD_PRESENTATION = '1'
$env:ML_WORLD_STYLE_ENHANCED = '1'
Set-Location plugin
cargo forge build --release
python ../check_relocations.py mhw_ls_rebuild.nro
```
