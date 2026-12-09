# 崛起风格太刀 / Rise-Style Long Sword

**V1.0 · v1.0.0-Recomp** · MHGU 1.4.0 · Recomp 0.21.7 · Forge 2.0.0

[Windows 普通版 / Standard](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.0.0-Recomp/MHRS-Style-Long-Sword-v1.0.0-Recomp-Windows-Standard.zip) · [Android 普通版 / Standard](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.0.0-Recomp/MHRS-Style-Long-Sword-v1.0.0-Recomp-Android-Standard.zip) · [发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.0.0-Recomp)

## 中文

给 MHGU 太刀追加「崛起风格」。在村庄道具箱进入「更改风格・狩技」后选择该风格。支持红蓝书替换技、大居合、小居合、神威居合、疾替、合气与铁虫丝技。共用设置可切换按键 HUD、原生与分离肩键模式，以及特殊纳刀和神威居合各自的四档纳刀速度。

V1.0 中，大小居合在出刀时按左摇杆方向左右各最多转 60°。大居合刀身命中后，镜头短暂转向斩中的位置。招式震动随游戏设置。普通斩中和弹刀使用 GU 原声，独立反击、蓄力、疾替和合气提示仍保留。本版删除了 23 个动作辅助声请求，包含神威蓄力垫步的四个共用声。

| 版本 | 动作与音效 | 视觉与启动 |
| --- | --- | --- |
| 普通版 | 共用同一套招式、输入、音效与震动 | 使用 Forge MOD 和 GU 引擎内特效，从现有 Recomp 入口启动。 |
| 全特效版 | 同一套玩法与音效 | 增加宿主绘制的多层刀光、场景折射等效果，需要对应的定制 Recomp 宿主和场景资源。 |

**安装与更新**

1. 退出游戏，备份旧版并将其移出模组目录。一次启用一个太刀招式 MOD。
2. Windows 将 ZIP 内的 `romfs/` 解压到 `mods/MHGU_Rise_Longsword/`。Android 在现有 Recomp 的「设置 → Android → Import mod (zip)」导入整个 ZIP。
3. 重新启动，去道具箱选择崛起风格。卸载前先给太刀换回原生风格，退出后移除 MOD。Android 用 MOD 管理器移除。

Windows 普通版与全特效版已在 60 fps 实测此次小居合转向。Retroid Pocket 5 已验证全特效版原位更新、存档挂载及新版插件加载。Android 普通版和跨分支转换本轮未做狩猎实测。

[Windows 与 Android 全特效分支转换](docs/full-effects.md#中文) · [源码与构建](rise-v1/BUILD.md)

**世界风格太刀已转交给我的朋友继续制作。** [世界风格太刀的新维护仓库](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)

## English

Adds **Rise Style** to Long Sword in MHGU. Select it from **Change Style / Hunter Arts** at the village item box. It includes Red and Blue Scroll switch skills, both Iai slashes, Sacred Sheathe, Switch Skill Swap, Redirection and Silkbind attacks. Shared settings control the button HUD, native or split shoulder buttons, and four independent sheathe speed levels for Special Sheathe and Sacred Sheathe.

In V1.0, both Iai slashes sample the left stick when the attack begins and can turn up to 60° in either direction. The camera briefly turns toward the first blade hit of Iai Spirit Slash. Move rumble follows the game setting. Ordinary blade hits and deflections use GU audio. Dedicated counter, charge, swap and Redirection cues remain. This release removes 23 incidental motion sound requests, including the four shared Sacred Sheathe charge-step sounds.

| Edition | Gameplay and audio | Effects and launch |
| --- | --- | --- |
| Standard | Shared moves, inputs, audio and rumble | Uses Forge and native GU effects through the existing Recomp launcher. |
| Full effects | Same gameplay and audio | Adds host-rendered effects such as layered slash trails and scene refraction. Requires the matching custom Recomp host and scene assets. |

**Install and update**

1. Quit the game, back up the old version and move it out of the mods folder. Enable one Long Sword moveset mod at a time.
2. On Windows, extract `romfs/` into `mods/MHGU_Rise_Longsword/`. On Android, open **Settings → Android → Import mod (zip)** in your existing Recomp app and import the entire ZIP.
3. Restart and select Rise Style at the item box. Before uninstalling, switch the Long Sword back to a native style, quit and remove the mod. Use the mod manager on Android.

The Small Iai steering change was tested at 60 fps in both Windows editions. The Retroid Pocket 5 check covered the in-place full-effects update, the existing save mount and the new plugin load. The standard Android ZIP and cross-branch ports did not receive a hunt test for this release.

[Full-effects conversion on Windows and Android](docs/full-effects.md#english) · [Source and build notes](rise-v1/BUILD.md)

**World-Style Long Sword has been handed over to my friend for continued development.** [Current World-Style Long Sword repository](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)

## Credits

本项目基于 MHGU Recomp 与 Forge，代码和验证流程有 Codex 协助。 / This project builds on MHGU Recomp and Forge. Codex assisted with code and verification.
