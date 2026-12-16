> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起风格太刀 / Rise-Style Long Sword v1.33.0-Recomp

**安卓用户请注意**　除 [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp) 外，其他安卓版本请下载**完整版**。两版功能相同，只装一份。

**Android users**　If you use any build other than [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp), download **Full**. Both editions have the same features. Install only one.

| 下载 / Download | 如何选择 / Which to use |
| --- | --- |
| [完整版 / Full](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.33.0-Recomp/MHRS-Style-Long-Sword-v1.33.0-Recomp-Full.zip) | 已合并 23 个 ARC，不依赖运行时合并。 / Includes 23 pre-merged archives. No runtime merging required. |
| [ARC 裁剪版 / ARC Trimmed](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.33.0-Recomp/MHRS-Style-Long-Sword-v1.33.0-Recomp-ARC-Trimmed.zip) | 适用于支持 ARC 差分合并的 Recomp。 / For Recomp builds that support ARC merging. |

[发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.33.0-Recomp)

### 1.33 更新

- 气刃连段、大回旋和无双斩采用 GU 原生满气刀光，统一为蓝青紫配色。一文字斩采用勇气刚气刃斩Ⅱ的刀光，分别适配原地和踏步派生。
- 恢复崛起式大居合反击成功后的圆弧音效，修复拔刀二连斩后接气刃斩时音效和特效缺失的问题。
- 针对怪物换区崩溃的反馈（#14），在延迟追击、镜头和居合追踪前检查目标是否仍在当前区域且有效。

### What's new in 1.33

- Spirit combos, Spirit Roundslash and Spirit Reckoning use GU’s full-gauge trails in blue, cyan and violet. Dividing Slash uses Valor Spirit Slash II trails aligned to both standing and stepping attacks.
- Restored the arc sound after a successful Rise-style Iai Spirit Slash counter and the missing sound and effects when chaining Drawn Double Slash into Spirit Blade.
- Added safeguards for the area-change crash report (#14). Delayed hits, camera tracking and Iai tracking now check that the target is still valid and in the current area.

### 安装和设置 / Installation and settings

MHGU 1.4.0 · Recomp + Forge

退出游戏，备份存档并移出旧版及其他太刀招式 MOD。Windows 将 ZIP 内的 `romfs` 解压至 `mods/MHGU_Rise_Longsword/`。安卓使用 Recomp 的 ZIP 导入功能。装备太刀，在装备箱的「更改风格・狩技」中选择「崛起风格」。A 设置替换技，X 打开共用设置，L/R 翻页。卸载前换回原生风格，退出游戏后移除本 MOD。

Close the game, back up your save and remove older versions and conflicting Long Sword movesets. On Windows extract `romfs` to `mods/MHGU_Rise_Longsword/`. On Android use Recomp's ZIP import. Equip a Long Sword and select Rise Style under Change Style/Hunter Arts at the Item Box. Press A for Switch Skills, X for shared settings and L/R to change pages. To uninstall, select a vanilla style, exit and remove the mod.

此前在 Windows Recomp 0.22.2 单人测试中，两项任务 Deadeye III 和 Silverwind IX 均观察到怪物正常换区。未复现原始崩溃，尚不能确认 #14 已解决。本次未另测正式安装包、安卓或联机。

Earlier single-player tests on Windows Recomp 0.22.2 observed monsters changing areas in Deadeye III and Silverwind IX without a crash. The original crash could not be reproduced, so #14 remains unconfirmed. The final packages, Android and multiplayer were not separately tested.

[源码与构建 / Source and build](rise-v1/BUILD.md) · [GameBanana](https://gamebanana.com/mods/753541) · [早期演示 / Earlier gameplay](https://www.bilibili.com/video/BV11zCBzGEN6/)
