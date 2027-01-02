> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 曙光太刀 / Sunbreak Long Sword · v3.8-Relink

[下载通用包 / Download ZIP](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v3.8-Relink/SunbreakLongSword_v3.8-Relink.zip) · [发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v3.8-Relink) · [构建说明 / Build](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/blob/v3.8-Relink/relink/BUILD.md)

`rise-ls` · MHGU 1.4.0 · MHGUXX-Relink

提供 Windows x64 与 Android ARM64 共用的 Relink 包。仅限离线单人。验证范围见随包说明，本次未重新实机测试。

One Relink package supports Windows x64 and Android ARM64. Use offline in single-player. See the included guide for test coverage. No fresh device tests were run for this upload.

退出游戏并备份存档和配置，停用同功能旧版。将 ZIP 合并到当前 Relink 数据根目录，保留个人设置和启用顺序。启用 `rise-ls` 后重启。卸载时停用并移出该模块和随附的专用资源。

Exit the game and back up saves and settings. Disable older equivalents. Merge the ZIP into the active Relink data root, preserving personal settings and load order. Enable `rise-ls` and restart. To uninstall, disable the module and remove its folder and dedicated resources.

[操作、设置与限制 / Controls, settings and limitations](docs/guide-v3.8-Relink.txt)

---

## 旧版资料 / Previous versions

# 崛起风格太刀 / Rise-Style Long Sword v3.4-Recomp

崛起式居合、气刃派生与铁虫丝技。 Rise-style Iai, Spirit combos and Silkbind attacks.

## 选择安装包 / Choose your download

根据游戏加载器选择一份。两个版本请分开安装。常规维护和技术支持仍仅面向 [MHGUXX-Relink](https://github.com/MHRelink/MHGUXX-Relink)。

Choose one package for your loader. Keep the two editions in separate installations. Ongoing maintenance and technical support remain limited to [MHGUXX-Relink](https://github.com/MHRelink/MHGUXX-Relink).

| 加载器 / Loader | 下载 / Download | 源码 / Source |
| --- | --- | --- |
| MHGUXX-Relink · Native ABI 17 · Windows x64 / Android ARM64 | [RiseLS_v3.4-Recomp.zip](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v3.4-Recomp/RiseLS_v3.4-Recomp.zip) | [Relink](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/blob/v3.4-Recomp/recomp/BUILD.md) |
| MHGURecomp 0.24.2 · Forge + mhgu-sdk · Windows | [RiseLS_ForgeSDK.zip](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v3.4-Recomp/RiseLS_ForgeSDK.zip) | [Forge SDK](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/tree/main/forge-sdk) |

[发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v3.4-Recomp) · MHGU 1.4.0

本页新增 Forge SDK 合作版，原 Relink 附件和标签保持不变。GitHub 自动生成的源码压缩包对应原标签，Forge 开发请使用表格中的 Forge SDK 源码链接。

The Forge SDK edition is an additional download. The original Relink attachment and tag are unchanged. GitHub's automatic source archives follow the original tag. Use the Forge SDK source link above for the new plugin.

## Forge SDK 合作版 / Forge SDK edition

1. 使用 [MHGURecomp 0.24.2](https://github.com/morerokk/MHGURecomp/releases/tag/0.24.2)，另装一份兼容的 [mhgu-sdk 运行时](https://github.com/super-wzk/mhgu-mods/tree/0f76432b9c780df37a0de1ccea74eff04a1abcae/plugins/mhgu-sdk-runtime)。备份存档与配置并退出游戏。合并附件中的 `mods`，保留加载顺序文件，在 F1 模组页确保 SDK 先于 `6-gumod-rise-ls` 启用。中文补字 `6-gumod-forge-font` 只需一份，重启后生效。
2. 装备对应武器，在道具箱「更改风格·狩技」选择「崛起太刀」（ID 20999）。可用方向键左右翻页。选好崛起太刀后重新打开风格列表，按 X 编辑双书，L/R 换书，X 进入设置，B 返回。任务内可从 Forge 菜单调 HUD。
3. 卸载前切回原生风格、存档并退出，移走本武器目录。保留其他模组仍使用的 SDK 和字体。

**兼容性**　保留 GU 的命中反馈。部分光效用屏幕绘制，提示可能穿过场景物体。其他覆盖 w07、太刀装备动作或任务界面的模组可能冲突。

**Forge 验证范围**　已在 Windows 验证道具箱切换、双书、居合命中，以及与极之型、霸玉太刀同装切换。 未验证联机、其他平台或全部招式。

1. Use [MHGURecomp 0.24.2](https://github.com/morerokk/MHGURecomp/releases/tag/0.24.2) with one compatible [mhgu-sdk runtime](https://github.com/super-wzk/mhgu-mods/tree/0f76432b9c780df37a0de1ccea74eff04a1abcae/plugins/mhgu-sdk-runtime), installed separately. Back up saves and settings, then quit. Merge `mods` and keep your load order file. Use F1 to enable the SDK before `6-gumod-rise-ls`. Keep one copy of the optional `6-gumod-forge-font` and restart.
2. Equip the weapon and select Rise-Style Long Sword (ID 20999) at the Item Box. Use left and right to change pages. Reopen the style list and press X to edit scrolls. Use L/R to switch scrolls, X for settings and B to return. Adjust the HUD in the Forge menu during a quest.
3. To uninstall, select a stock style, save, quit and remove this weapon's folder. Keep the SDK and fonts needed by other mods.

**Compatibility**　GU hit feedback is retained. Some screen-space effects can show through objects. Other edits to w07, Long Sword weapon animations or the quest HUD may conflict.

**Forge test coverage**　Windows tests covered style switching, scrolls, Iai hits and switching between Rise, Extreme and Hagyoku Long Sword. Multiplayer, other platforms and the full move set remain untested.


## Relink 安装与更新

1. 下载 `RiseLS_v3.4-Recomp.zip`。GitHub 自动生成的 Source code 压缩包仅供开发使用。请使用支持按平台选库与 ARC 差分合并的 Relink。
2. 换回原版风格，存档并退出游戏。备份存档、个人配置和旧版目录。移走同一武器的旧版和 Forge 插件，避免重复加载。
3. 将 ZIP 中的 `mods` 和 `runtime_mods` 一起合并到当前 Relink 数据根目录，保留两端的库文件。启用 `mods/RiseLS` 和 `runtime_mods/rise-ls`，保留其他 MOD 的顺序。操作和设置见包内说明。
4. 卸载时先换回原版风格并存档退出，再禁用并移走上述两个目录。回退时成对恢复备份。

**Relink 验证范围**　Windows x64 已完成相关场景实测。Android ARM64 仅编译。 未验证联机。

## Relink installation and updates

1. Download `RiseLS_v3.4-Recomp.zip`. GitHub's Source code archives are for developers. Use a Relink build with platform-specific library selection and ARC delta merging.
2. Switch to a stock style, save and quit. Back up your save, settings and previous installation. Remove older copies of this weapon mod and its Forge plugin.
3. Merge both `mods` and `runtime_mods` into the active Relink data root. Keep both native libraries. Enable `mods/RiseLS` and `runtime_mods/rise-ls` without reordering other mods. See the bundled guide for controls and settings.
4. To uninstall, return to a stock style, save and quit, then disable and remove both directories. Restore both backups together to roll back.

**Relink test coverage**　Tested the affected scenes on Windows x64. Android ARM64 was compiled only. Multiplayer was not tested.

## 开发 / Development

Relink 的[构建说明](recomp/BUILD.md)列出了所需工具链、游戏资源和本地生成数据。Forge SDK 的[独立源码和编译方法](forge-sdk/README.md)可直接重编插件，动作与音效等资源可从 Forge SDK 附件复用。

The [Relink build notes](recomp/BUILD.md) list the required tools, game assets and locally generated data. The [Forge SDK source and build instructions](forge-sdk/README.md) let you rebuild the plugin and reuse the animations and audio from the Forge SDK attachment.

## 许可说明 / Licensing

本版原创内容未设置项目许可证。第三方材料保留各自的版权与许可声明。

No project license is specified for the original work in this version. Third-party terms and copyright notices still apply.
