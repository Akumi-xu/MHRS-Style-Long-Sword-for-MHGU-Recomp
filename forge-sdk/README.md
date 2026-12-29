> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起太刀 / Rise-Style Long Sword · Forge SDK

[安装包 / Download](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v3.4-Recomp/RiseLS_ForgeSDK.zip) · [发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v3.4-Recomp) · [风格 ID 20999 / Style ID](styles.json) · [Forge](forge/src/lib.rs)

[gu_adapter.c](ls/native/build/plugin/c/gu_adapter.c) · [forge_guard.c](ls/native/build/plugin/c/forge_guard.c) · [bridge.c](01_plugins/forge_sdk_coop/ls/bridge.c)

## 构建

在此目录运行下面的命令。使用 Python 3.10 以上、Arm GNU Toolchain（arm-none-eabi-gcc、arm-none-eabi-objcopy）、带 rust-src 的 Rust nightly 及 cargo-forge 1.5.0。确保这些命令都在 PATH 中。首次构建需获取 Cargo 依赖，已有缓存时可在命令末尾加 `--offline`。

~~~powershell
python -B -X utf8 build.py
~~~

产物位于 `out/mods/6-gumod-rise-ls/romfs/nativeNX/plugins`。工具会从 [编译参数](ls/compile.json)、`ls/native`、`01_plugins` 和 `forge` 编译插件。请编辑这些源码，`out` 会在下一次构建时更新。共享代码只编入本武器。

要同时生成可安装的目录，先将本页 Forge SDK 附件的 `mods` 放到 `forge-sdk/assets/mods`。脚本只复用其中的资源和字体，NRO 始终从源码编译。另一种方法是将编译结果替换到已解压的同版 Forge SDK 安装包中。重制资源需要另备素材与原始制作工具。游戏内需要一个兼容的 [SDK 运行时](https://github.com/super-wzk/mhgu-mods/tree/0f76432b9c780df37a0de1ccea74eff04a1abcae/plugins/mhgu-sdk-runtime)。

太刀的共用道具代码含未启用的其他武器分支。ARM GCC 会提示部分静态函数未定义，发布构建中这些符号没有成为最终的动态导入。

The shared item code contains inactive paths for other weapons. ARM GCC warns about some static declarations. Those names are absent from the linked plugin's dynamic imports.

## Build

Run the command above from this directory. Put Python 3.10+, Arm bare-metal GCC and objcopy, Rust nightly with rust-src, and cargo-forge 1.5.0 on PATH. The first build needs Cargo dependencies. Add `--offline` if they are cached.

Edit `ls/native`, `01_plugins`, `forge` and the [compile steps](ls/compile.json). The generated plugin goes to `out/mods/6-gumod-rise-ls/romfs/nativeNX/plugins`. Changes under `out` are temporary. Shared code builds into this weapon only.

To stage a full installation folder, place the Forge SDK attachment's `mods` under `forge-sdk/assets/mods` before building. The script reuses its assets and fonts and compiles the NRO from source. Alternatively, replace the NRO in the extracted Forge SDK package with your build. Recreating the asset overlays requires separate materials and tools. Install one compatible [SDK runtime](https://github.com/super-wzk/mhgu-mods/tree/0f76432b9c780df37a0de1ccea74eff04a1abcae/plugins/mhgu-sdk-runtime) in game.

## 第三方声明 / Third-party notices

[SDK 绑定及链接模板 / SDK bindings and linker template](https://github.com/super-wzk/mhgu-mods/tree/0f76432b9c780df37a0de1ccea74eff04a1abcae) · [SDK MIT](notices/mhgu-sdk-MIT.txt) · [Forge MIT](notices/forge-rs-MIT.txt)

以上许可分别适用于各自的第三方材料。原创部分未另设项目许可证。字体声明随安装包内的可选字体提供。

The notices apply to the respective third-party materials. No project license is specified for the original work. The optional font ships with its own OFL notice.
