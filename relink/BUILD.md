# 崛起风格太刀 / Rise-Style Long Sword · v3.8-Relink

`rise-ls` · MHGU 1.4.0 · Relink Native ABI 17 · Windows x64 / Android ARM64

[mod.ini](01_plugins/mhw_ls_rebuild/runtime/mod.ini) · [构建入口 / Build entry](01_plugins/mhw_ls_rebuild/runtime/build.py)

## 中文

清单版本为 `3.8`。`runtime/build.py --stage` 先调用 `std_vfx/build.py` 准备普通版源码，再应用 `flow.py`、场景、风格菜单及 `compat_hs/` 兼容逻辑。`rise_sources/ls-sdk12/std/` 下收录本版仍编译使用的自制 C 模板和设置键。`runtime/build.py` 从清单设置本次版本。

公开副本可以审阅双端模块和构建流程。单独克隆无法编译或生成安装包。请在配套工作区中补齐以下输入。

- 在 `01_plugins/mhw_ls_rebuild/` 下准备 `rise_sources/ls-armor-input/`、完整的 `rise_sources/ls-sdk12/std/` 模板输入（含动作、命中、握持、按键、震动及音效表），以及 `std_vfx/left_grips.inc` 和 `std_vfx/frost_hud.png`。本版仍需生成的静态表和 HUD 素材未随源码分发。
- `runtime/source_flow.py` 在任务目录生成 `flow_graph.h` 和 `flow_windows.csv`，经核对后由工作区提供给 `runtime/`。`runtime/scene_bake.py` 以自备素材生成场景头文件及 `longsword.rgba`。第三方模块兼容签名另行保留在本机，需另备 `runtime/mixed.h` 和模板中的 `plugin/c/world_damage_compat.h`。
- 为避免分发入口样本与逐帧曲线，公开副本在原声明位置引用两个本地文件。`runtime/compat_hs/layer_signatures.inc` 提供 `gu[4]`、`hs_layer[12]`、`hs_equip[12]` 三个 `static const uint32_t` 数组。`rise_sources/ls-armor-input/ls_pivot_path.inc` 提供 `static const float path[44]`。请使用匹配的本机输入，保留全部校验。
- 编译输出为 `longsword.dll` 和 `librise_ls.so`。`runtime/package_flow.py` 还需两端相同的图集，以及 `ship/mods/RiseLS/romfs/nativeNX/` 下 `resources.py` 列出的 27 个差分文件。

### 构建环境

在独立的完整工程副本中使用本页命令。相对路径以本目录为根，沿用 `01_plugins/` 和 `06_tools/` 的布局。工作区助手 `00_env/work.ps1` 创建 `02_build/latest/runs/` 下带 `.mhgu-task` 标记的新目录。工作区助手、游戏和 SDK 均需另备。不要在游戏安装目录中运行构建脚本。

- Windows x64 上使用 Python 3.11+、pyelftools、NumPy、SciPy、Pillow、zstandard、`arm-none-eabi-gcc` 和 UCRT64 Clang。编译器须在 `PATH` 中。Android ARM64 使用 `.tools/android-ndk-r27c/`。
- 将 `RELINK_SDK` 指向具有 `runtime/mod_native.h` 和 `runtime/mod_api.h` 的 Relink Native ABI 17 SDK 根目录。两端共用同一套 ARM 逻辑。
- 素材转换需要自备合法的 MHGU 与《曙光》Switch 资源、REasy 及配套类型库、ASTC 解码器和本地格式工具。`gu_lmt`、`mtgu_tex`、`build_effect_assets` 和 mhw-anim-tools 的 Python 模块由工作区提供。公开代码去掉了开发机的绝对路径。

### 完整工作区命令 / Full workspace commands

```powershell
$sdk = (Resolve-Path -LiteralPath $env:RELINK_SDK).Path
$r = .\00_env\work.ps1 -New risels
python -B 01_plugins/mhw_ls_rebuild/runtime/build.py $r $sdk --stage
```

## English

The manifest version is `3.8`. `runtime/build.py --stage` prepares the standard source with `std_vfx/build.py`, then applies `flow.py`, the scene and style menu passes and `compat_hs/`. The project-owned C templates and settings keys under `rise_sources/ls-sdk12/std/` are active build inputs. `runtime/build.py` takes the version from the manifest.

This source snapshot supports inspection of the native module and build pipeline. A clean checkout alone cannot compile the libraries or reproduce the package. Supply the following inputs in a matching workspace.

- Under `01_plugins/mhw_ls_rebuild/`, supply `rise_sources/ls-armor-input/`, the remaining `rise_sources/ls-sdk12/std/` template inputs (including generated motion, hit, grip, command, vibration and audio tables), `std_vfx/left_grips.inc` and `std_vfx/frost_hud.png`. Generated data and HUD assets are excluded.
- `runtime/source_flow.py` generates `flow_graph.h` and `flow_windows.csv` in the task directory. Review and supply them in `runtime/`. `runtime/scene_bake.py` generates the scene headers and `longsword.rgba` from local assets. Third-party compatibility signatures remain local. Supply `runtime/mixed.h` and the template's `plugin/c/world_damage_compat.h`.
- Two local includes replace embedded signature samples and a frame curve at their declaration sites. `runtime/compat_hs/layer_signatures.inc` must declare three `static const uint32_t` arrays named `gu[4]`, `hs_layer[12]` and `hs_equip[12]`. `rise_sources/ls-armor-input/ls_pivot_path.inc` must declare `static const float path[44]`. Use matching local inputs and keep all guards enabled.
- Compilation produces `longsword.dll` and `librise_ls.so`. `runtime/package_flow.py` also requires the same atlas on both targets and the 27 overlay files listed by `resources.py` under `ship/mods/RiseLS/romfs/nativeNX/`.

### Build environment

Run the commands above in an isolated copy of the full development workspace. Paths are relative to this directory and preserve the original `01_plugins/` and `06_tools/` layout. The external workspace helper `00_env/work.ps1` creates a fresh directory marked with `.mhgu-task` under `02_build/latest/runs/`. Supply the helper, games and SDK separately. Keep builds outside the game installation.

- On Windows x64, use Python 3.11+, pyelftools, NumPy, SciPy, Pillow, zstandard, Arm GNU `arm-none-eabi-gcc` and UCRT64 Clang. Put both compilers on `PATH`. Android ARM64 uses `.tools/android-ndk-r27c/`.
- Set `RELINK_SDK` to a Relink Native ABI 17 SDK root containing `runtime/mod_native.h` and `runtime/mod_api.h`. Both targets use the same ARM logic.
- Asset conversion requires your own authorized MHGU and Sunbreak Switch resources, REasy with matching type definitions, an ASTC decoder and local format tools. Supply `gu_lmt`, `mtgu_tex`, `build_effect_assets` and the mhw-anim-tools Python modules in the workspace. Machine-specific absolute paths have been removed.

模板中的 `plugin/Cargo.toml` 和 `plugin/src/lib.rs` 保留构建脚本匹配的原始字符串。实际运行版本由 `runtime/mod.ini` 指定。

The template manifest and Rust shim retain the original strings consumed by the staging script. The runtime version comes from `runtime/mod.ini`.
