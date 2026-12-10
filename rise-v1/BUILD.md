# V1.0 源码与构建 / V1.0 source and build

## 中文

`plugin/` 是当前 Windows 双语普通版 NRO 使用的 C/Rust 实现，附 Cargo 锁文件、目标配置和链接脚本。`shared/` 和 `shared-items/` 提供其共用实现。`host/` 提供全特效宿主的接入源码。仓库根目录的旧 World Style 构建文件仅用于对应历史版本。

游戏专用的生成输入留在本机。使用自己的游戏文件准备 V1.0 对应的生成目录，包含 `attachment_data.h`、`rise_*_attachment.h`、`rise_ground_audio.h`、`rise_travel_audio.h`、`rise_sheathe330.h`、`rise_silk_vertical.h`、`rise_silk_hands.h` 和 `ls_common/`。圆月的附加声库需包含当前 Windows 版的请求 40–47 与独立圆月 ARC。生成音效表须和 V1.0 的 17 项武器声库配套，`rise_ground_audio.h` 需含 `RISE_COMPACT_WEAPON_AUDIO` 与 `rise_weapon_request_map`。公开仓库提供插件源码和接入样例，整套资源从干净仓库重建仍需要本地生成输入。

准备 Rust nightly / rust-src、ARM GNU Embedded 和兼容 Forge 构建工具。PowerShell 示例（从本目录运行）：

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

测试时用副本存档，让 NRO 和同版 `romfs/` 成套加载。[全特效分支转换](../docs/full-effects.md)

## English

`plugin/` contains the C and Rust code used by the current bilingual Windows standard NRO, along with its Cargo lockfile, target configuration and linker script. `shared/` and `shared-items/` contain the shared implementation. `host/` contains the full-effects integration source. The old World Style build files at the repository root apply to archived builds.

Prepare the matching V1.0 generated data from your own game files. The directory needs `attachment_data.h`, `rise_*_attachment.h`, `rise_ground_audio.h`, `rise_travel_audio.h`, `rise_sheathe330.h`, `rise_silk_vertical.h`, `rise_silk_hands.h` and `ls_common/`. The Windows Harvest Moon bank needs aliases 40–47 and the separate field audio ARC. The generated audio table must match the 17-request V1.0 weapon bank. Its `rise_ground_audio.h` must define `RISE_COMPACT_WEAPON_AUDIO` and `rise_weapon_request_map`. A clean checkout provides the plugin source and integration example. An end-to-end asset rebuild also requires the local generated inputs.

Install Rust nightly with `rust-src`, ARM GNU Embedded, and the compatible Forge build tooling. Run the PowerShell sequence above from this directory and test on a copied save, pairing the rebuilt NRO with its matching `romfs/` assets. [Full-effects conversion guide](../docs/full-effects.md)
