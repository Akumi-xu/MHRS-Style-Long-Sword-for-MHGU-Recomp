# 崛起风格太刀 / Rise Long Sword v3.4-Recomp

MHGU 1.4.0 · rise-ls · Relink Native ABI 17

这里公开运行时逻辑、构建模板、脚本和配置。仅凭这些文件无法编译。游戏文件、派生素材表、密钥、存档、反编译源码和二进制均未附带。游玩请使用对应版本的通用安装包。

This tree contains runtime logic, build templates, scripts and configuration. It cannot compile on its own. Game files, derived asset tables, keys, saves, decompiled code and binaries are excluded. Use the matching universal release for play.

## 本地依赖 / Prerequisites

Windows x64, Python 3 (assertions enabled), pyelftools, NumPy, Pillow, UCRT64 Clang, arm-none-eabi-gcc, Android NDK r27c.

将编译器加入 PATH，设置 RISE_LS_NDK_ROOT。按原许可自备 Relink SDK（参考 abi17-992），保留许可和 runtime/mod_api.h、runtime/mod_native.h 的目录结构。下表以 01_plugins/mhw_ls_rebuild/ 为基准，列出需从合法持有的本地资源恢复的主要输入。部分私有转换工具未公开。

Put the compilers on PATH and set RISE_LS_NDK_ROOT. Obtain the Relink SDK separately (reference abi17-992), retaining the upstream license and the runtime/mod_api.h and runtime/mod_native.h layout. Restore matching inputs from lawfully held local resources. The main gaps are listed relative to 01_plugins/mhw_ls_rebuild/. Some private converters are unavailable here.

| 路径 / Path | 本地输入 / Local inputs |
| --- | --- |
| rise_sources/ls-sdk12/std/plugin/c/ | 动作、挂点、音频、震动、命中和状态机表 / Motion, attachment, audio, vibration, hit and state-machine tables |
| rise_sources/ls-armor-input/ | 装备、姿态、移动和 HUD 头文件，含 ls_common/ / Equipment, pose, movement and HUD headers including ls_common/ |
| rise_sources/ls-armor-input/flow_dash_path.inc, flow_motion_path.inc | 公开副本改为本地引用两段轨迹。分别填入 MOT41 的 55 对水平坐标和训练记录 2179–2222 的 44 个累计距离值，仅写 C 数组元素 / Public headers reference local tracks. Supply C initializer elements for 55 horizontal coordinate pairs from MOT41 and 44 cumulative distances from training ticks 2179–2222, respectively |
| std_vfx/ | left_grips.inc 与 frost_hud.png / Grip samples and HUD texture |
| runtime/ | 用 source_flow.py 和外部 source_sa 在任务目录生成 flow_graph.h 和 flow_windows.csv 后放到此处 / Use source_flow.py with external source_sa to produce these two files in the run directory, then place them here |
| runtime/scene_bake.py | 自备原作、REasy 8c35b7c、RSZ 数据、sunbreak_fx 和专用转换工具（含 build_assets），生成场景表与图集 / Requires game resources, REasy 8c35b7c, matching RSZ data, sunbreak_fx and private converters including build_assets to bake scene tables and the atlas |

## 构建入口 / Build entry points

在完整工作区根目录执行。将 $run 设为 02_build/latest/runs/ 下含 .mhgu-task 标记的新任务目录，$sdk 设为 SDK 根目录。Rust 文件与 Cargo.toml 用于预处理。第一条命令生成双端库和图集。第二条仅在按 runtime/resources.py 备齐 27 个同版资源到任务目录的 ship/mods/RiseLS/romfs/nativeNX/ 后使用。

Run from the complete workspace root. Set $run to a new task directory under 02_build/latest/runs/ containing a .mhgu-task marker and $sdk to the SDK root. Rust files and Cargo.toml are preprocessing templates. The first command builds both libraries and the atlas. Use the second only after staging the 27 matching resources specified by runtime/resources.py under ship/mods/RiseLS/romfs/nativeNX/ in the run directory.

```powershell
python -B 01_plugins/mhw_ls_rebuild/runtime/build.py $run $sdk --stage
python -B 01_plugins/mhw_ls_rebuild/runtime/package_flow.py $run
```

本公开目录未做独立编译或打包验证。 / This public tree has not been independently compiled or packaged.
