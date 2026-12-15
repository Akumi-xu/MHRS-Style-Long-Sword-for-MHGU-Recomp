> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起风格太刀 / Rise-Style Long Sword v1.31.0-Recomp

**安卓用户请注意**　除 [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp) 外，其他安卓版本请下载**完整版**。两版功能相同，只装一份。

**Android users**　If you use any build other than [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp), download **Full**. Both editions have the same features. Install only one.

| 下载 / Download | 如何选择 / Which to use |
| --- | --- |
| [完整版 / Full · 32 MiB](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.31.0-Recomp/MHRS-Style-Long-Sword-v1.31.0-Recomp-Full.zip) | 已合并 23 个 ARC，不依赖运行时合并。 / Includes 23 pre-merged archives. No runtime merging required. |
| [ARC 裁剪版 / ARC Trimmed · 11.3 MiB](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.31.0-Recomp/MHRS-Style-Long-Sword-v1.31.0-Recomp-ARC-Trimmed.zip) | 适用于支持 ARC 差分合并的 Recomp。 / For Recomp builds that support ARC merging. |

[发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.31.0-Recomp)

### 1.31 更新

- 调整猎人语音，减少重复喊声。登龙和神威解放斩使用勇气语音。
- 收刀翻滚后更快恢复移动，可提前按 B 连滚或 X 拔刀。
- 特殊纳刀和神威纳刀支持纳刀研磨。神威解放斩三刀都享受 GU 拔刀术【技】的会心加成，拔刀术【力】和居合术只为首刀增加眩晕与减气。自动、手动反击均无拔刀加成。
- 更新时请完整替换旧版，插件和 `w07.arc` 必须配套。

### What's new in 1.31

- Reduced repeated hunter calls. Spirit Helm Breaker and Sacred Sheathe’s finishing cut use the Valor voice cue.
- Move sooner after a sheathed roll. Tap B or X early to roll again or draw.
- Special Sheathe and Sacred Sheathe support Challenge Sheath. All three Spirit Release Slash hits get GU’s Critical Draw bonus. Punishing Draw and Sheath Control add stun and exhaust only to the opening cut. Neither Sacred Sheathe counter gets draw bonuses.
- Replace the entire old mod so the plugin and `w07.arc` match.

### 安装和设置 / Installation and settings

MHGU 1.4.0 · Recomp + Forge

退出游戏，备份存档并移出旧版及其他太刀招式 MOD。Windows 将 ZIP 内的 `romfs` 解压至 `mods/MHGU_Rise_Longsword/`。安卓使用 Recomp 的 ZIP 导入功能。装备太刀，在装备箱的「更改风格・狩技」中选择「崛起风格」。A 设置替换技，X 打开共用设置，L/R 翻页。卸载前换回原生风格，退出游戏后移除本 MOD。

Close the game, back up your save and remove older versions and conflicting Long Sword movesets. On Windows extract `romfs` to `mods/MHGU_Rise_Longsword/`. On Android use Recomp's ZIP import. Equip a Long Sword and select Rise Style under Change Style/Hunter Arts at the Item Box. Press A for Switch Skills, X for shared settings and L/R to change pages. To uninstall, select a vanilla style, exit and remove the mod.

打包前在 Windows Recomp 0.22.2、Forge 2.0.0 单人任务中测试了翻滚派生、神威三刀和两种反击，并核对了语音触发。未另测正式 ZIP、安卓和联机。

Single-player checks before packaging covered roll follow-ups, all three release hits, both Sacred Sheathe counters and voice triggers on Windows Recomp 0.22.2 with Forge 2.0.0. The final ZIPs, Android and multiplayer were not tested separately.

[源码与构建 / Source and build](rise-v1/BUILD.md) · [GameBanana](https://gamebanana.com/mods/753541) · [早期演示 / Earlier gameplay](https://www.bilibili.com/video/BV11zCBzGEN6/)
