> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起风格太刀 / Rise-Style Long Sword v1.40.0-Recomp

[完整版 / Full](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.40.0-Recomp/MHRS-Style-Long-Sword-v1.40.0-Recomp-Full.zip) · [裁剪版 / ARC Trimmed](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.40.0-Recomp/MHRS-Style-Long-Sword-v1.40.0-Recomp-ARC-Trimmed.zip) · [发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.40.0-Recomp)

## 中文

- **1.40** 改善走路、跑步和持刀起步。短冲刺松杆后可以立即反推，持刀停步时也能直接起步。循环速度和摇杆死区不变。
- 疾翔和翔虫受身后更早恢复移动。向上疾翔持续推杆，中落地接跑从约 52 帧缩短至约 11 帧。按住 ZL 也能停步再跑。
- 修复落地切跑时可能漏掉的翻滚输入，保留连续疾翔、拔刀和疾替的预输入。

**混装顺序**　仅对已安装的项目排序，保留各自前置。自由幻化、GU Training → SDK → 砦蟹、Estrellian → 崛起太刀 → 峯山龙、MHGU Utilities。水战不在兼容范围内。本包只含太刀。

- 太刀技能菜单可选纳刀术、神威蓄力回避距离、寒气炼成、风绕、蓄力大师五选三。特殊纳刀与神威居合可分别调速，共用一个名额。开启寒气炼成后，练气槽右侧显示六花冰纹槽。
- 翔虫使 Lv3 常驻。按住 ZL 下拉右摇杆不会误触疾翔和拔刀。悬停时暂停虫槽回复，按键提示可关闭。
- 圆月改用精简的 GU 特效，移除跟随刃色变化的旧刀光，改善移动收刀过渡。震屏和特效固定为标准强度。

**安装与更新**　MHGU 1.4.0，支持 Forge 的 Recomp。只装一版。裁剪版需要运行时 ARC 合并，不确定时选完整版。安卓使用非 morerokk 版本时请选完整版。退出游戏，备份存档，将旧版及冲突的同武器动作 MOD 移出 mods。Windows 解压后应有 `mods/MHGU_Rise_Longsword/romfs/nativeNX/`。安卓可使用 Recomp 的 ZIP 导入。装备对应武器，在装备箱「更改风格・狩技」选择崛起风格，按 A 配置替换技，在书页按 X 进入设置。卸载前先切回原版风格，退出游戏后移除 MOD。

**验证范围**　Windows Recomp 0.23.4、Forge 2.0.0，60 fps 单人。改号前用独立存档实测短冲刺反推、持刀起停、青熊兽击飞后受身、连续疾翔、翻滚、拔刀和切书。轻推和走跑切换用 SDL 虚拟手柄测试。1.40 已重编并通过重定位检查。未实测最终安装包、实体手柄、安卓、联机或多 MOD 混装。

## English

- **1.40** Walking, running and moving with the sword drawn start sooner. Reverse direction immediately after a short sprint or restart during a drawn stop. Loop speeds and stick dead zones are unchanged.
- Regain movement sooner after Wiredash and Wirefall. With the stick held after an upward Wiredash, a medium landing hands control back to ground movement in about 11 frames, down from 52. You can stop and restart while holding ZL.
- Fixed a missed roll input when landing into a run. Buffered follow-up Wiredashes, draw attacks and Switch Skill Swaps retain priority.

**Load order**　For installed mods only, retain their dependencies. Free Transmog and GU Training → SDK → Shen Gaoren and Estrellian → Rise Long Sword → Jhen Mohran and MHGU Utilities. Underwater combat is outside the compatibility scope. This package contains only the Long Sword mod.

- Choose three of Quick Sheathe, Sacred Sheathe Evade Extender, Frostcraft, Wind Mantle and Charge Master. Special and Sacred Sheathe speeds can be set independently in one slot. Frostcraft adds an ice gauge to the right of the Spirit Gauge.
- Wirebug Whisperer Lv3 is always active. Holding ZL and moving the right stick down no longer triggers a Wiredash or draw attack. Hanging pauses Wirebug recovery. Button hints are optional.
- Harvest Moon uses lighter GU effects. Removed old aura-dependent slash trails and smoothed moving sheath transitions. Hit shake and effects use standard intensity.

**Installation and updates**　Use MHGU 1.4.0 with Forge-enabled Recomp. Install one edition. ARC Trimmed requires runtime ARC merging. Choose Full if unsure. On Android, use Full unless running morerokk/MHGURecomp. Close the game, back up your save and move older versions and conflicting movesets outside mods. On Windows extract to `mods/MHGU_Rise_Longsword/` so it contains romfs/nativeNX. On Android use ZIP import where available. Equip the weapon, select Rise Style under Change Style/Arts at the Item Box, press A for Switch Skills and X on either scroll for settings. To uninstall, switch to a stock style, close the game and remove the mod.

**Testing**　Windows Recomp 0.23.4, Forge 2.0.0, single-player at 60 fps. Tests on isolated saves before the version bump covered sprint reversals, drawn starts and stops, Wirefall after an Arzuros hit, chained Wiredashes, rolls, draw attacks and scroll swaps. Partial stick input and walk/run transitions used an SDL virtual controller. The 1.40 rebuild passed relocation checks. The final packages, physical controllers, Android, multiplayer and multi-mod setups were not tested.

[源码与构建 / Source and build](rise-v1/BUILD.md) · [GameBanana](https://gamebanana.com/mods/753541) · [早期演示 / Earlier gameplay](https://www.bilibili.com/video/BV11zCBzGEN6/)
