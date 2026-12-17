> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起风格太刀 / Rise-Style Long Sword v1.34.0-Recomp

**安卓用户请注意**　除 [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp) 外，其他安卓版本请下载**完整版**。两版功能相同，只装一份。

**Android users**　If you use any build other than [morerokk/MHGURecomp](https://github.com/morerokk/MHGURecomp), download **Full**. Both editions have the same features. Install only one.

| 下载 / Download | 如何选择 / Which to use |
| --- | --- |
| [完整版 / Full](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.34.0-Recomp/MHRS-Style-Long-Sword-v1.34.0-Recomp-Full.zip) | 已合并 23 个 ARC，不依赖运行时合并。 / Includes 23 pre-merged archives. No runtime merging required. |
| [ARC 裁剪版 / ARC Trimmed](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.34.0-Recomp/MHRS-Style-Long-Sword-v1.34.0-Recomp-ARC-Trimmed.zip) | 适用于支持 ARC 差分合并的 Recomp。 / For Recomp builds that support ARC merging. |

[发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.34.0-Recomp)

### 1.34 更新

- 修复了圆月与居合特效密集时可能引发的怪物换区崩溃（[#14](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/issues/14)）。太刀特效不再抢占怪物正在使用的特效对象。场面繁忙时会减少部分装饰光效。
- 圆月外圈简化为一条青色细线，靠近边界时变红。GU 绘制外圈，怪物可以挡住身后的线。Forge 绘制施放波纹、触边提示和圆月追加斩光。圆月范围、保气判定和追加伤害不变。

### What's new in 1.34

- Fixed a crash that could occur when monsters changed areas after overlapping Harvest Moon and Iai effects ([#14](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/issues/14)). Long Sword effects no longer evict effects held by monsters. Some decorative effects may be reduced in busy scenes.
- Harvest Moon now has a thin cyan outline that turns red near the edge. GU draws the line so monsters can obscure it. Forge draws the casting ripples, boundary cues and Harvest Moon follow-up slashes. The radius, Spirit Gauge protection and follow-up damage are unchanged.

### 安装和设置 / Installation and settings

MHGU 1.4.0 · Recomp + Forge

圆月的施放和追加斩光需要 Forge ImGui 支持。这些效果可能显示在怪物前方。

Harvest Moon cast and follow-up effects require Forge ImGui support and may appear in front of monsters.

退出游戏，备份存档并移出旧版及其他太刀招式 MOD。Windows 将 ZIP 内的 `romfs` 解压至 `mods/MHGU_Rise_Longsword/`。安卓使用 Recomp 的 ZIP 导入功能。装备太刀，在装备箱的「更改风格・狩技」中选择「崛起风格」。A 设置替换技，X 打开共用设置，L/R 翻页。卸载前换回原生风格，退出游戏后移除本 MOD。

Close the game, back up your save and remove older versions and conflicting Long Sword movesets. On Windows extract `romfs` to `mods/MHGU_Rise_Longsword/`. On Android use Recomp's ZIP import. Equip a Long Sword and select Rise Style under Change Style/Hunter Arts at the Item Box. Press A for Switch Skills, X for shared settings and L/R to change pages. To uninstall, select a vanilla style, exit and remove the mod.

### 验证范围 / Testing

Windows 单人测试中，换区修复版在 Recomp 0.22.4 通过独眼黑狼鸟 III 和白疾风迅龙 IX 换区测试。随后在 0.22.2 测试了圆月混合绘制，确认怪物遮挡、边界变色及大居合反击后的六次追加。最终打包后未另测两个安装包，安卓和联机未测。

In Windows single-player tests, the crash fix passed area changes in Deadeye III and Silverwind IX on Recomp 0.22.4. Subsequent tests of the new Harvest Moon visuals on 0.22.2 confirmed monster occlusion, the boundary colour change and six follow-up hits after an Iai Spirit Slash counter. The final ZIPs were not separately playtested. Android and multiplayer remain untested.

[源码与构建 / Source and build](rise-v1/BUILD.md) · [GameBanana](https://gamebanana.com/mods/753541) · [早期演示 / Earlier gameplay](https://www.bilibili.com/video/BV11zCBzGEN6/)
