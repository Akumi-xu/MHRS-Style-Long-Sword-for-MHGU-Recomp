> 世界风格太刀已经转交给我的朋友制作，地址：[https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD)
>
> My friend [CDD0321](https://github.com/CDD0321/MHGU-WORLD-STYLE-LONG-SWORD) has taken over development of the World-Style Long Sword.

# 崛起风格太刀 / Rise-Style Long Sword v1.38.0-Recomp

[完整版 / Full](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.38.0-Recomp/MHRS-Style-Long-Sword-v1.38.0-Recomp-Full.zip) · [裁剪版 / ARC Trimmed](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/download/v1.38.0-Recomp/MHRS-Style-Long-Sword-v1.38.0-Recomp-ARC-Trimmed.zip) · [发布页 / Release](https://github.com/Akumi-xu/MHRS-Style-Long-Sword-for-MHGU-Recomp/releases/tag/v1.38.0-Recomp)

## 中文

- **1.38** 按《曙光》动作数据补齐拔刀二连斩、神威居合派生、疾替和部分铁虫丝技的霸体与抗硬直时段，修正部分动作结束后仍保留抗硬直的问题。
- 有练气时，见切斩反击判定延长至 45 个动作帧（F0–44）。成功时播放《冰原》的提示音，取消同时响起的 GU 提示音。
- 修复樱花铁虫气刃斩收刀时刀身穿过人物的问题（#17）。刀身和刀鞘分别恢复该外观的背负位置与缩放。
- 太刀技能菜单可选纳刀术、神威蓄力回避距离、寒气炼成、风绕、蓄力大师五选三。特殊纳刀与神威居合可分别调速，共用一个名额。开启寒气炼成后，练气槽右侧显示六花冰纹槽。
- 翔虫使 Lv3 常驻。按住 ZL 下拉右摇杆不会误触疾翔和拔刀。悬停时暂停虫槽回复，按键提示可关闭。
- 圆月改用精简的 GU 特效，移除跟随刃色变化的旧刀光，改善移动收刀过渡。震屏和特效固定为标准强度。

**安装与更新**　MHGU 1.4.0，支持 Forge 的 Recomp。只装一版。裁剪版需要运行时 ARC 合并，不确定时选完整版。安卓使用非 morerokk 版本时请选完整版。退出游戏，备份存档，将旧版及冲突的同武器动作 MOD 移出 mods。Windows 解压后应有 `mods/MHGU_Rise_Longsword/romfs/nativeNX/`。安卓可使用 Recomp 的 ZIP 导入。装备对应武器，在装备箱「更改风格・狩技」选择崛起风格，按 A 配置替换技，在书页按 X 进入设置。卸载前先切回原版风格，退出游戏后移除 MOD。

**验证范围**　Windows Recomp 0.22.2、Forge 2.0.0 单人候选版使用「绝望」外观复现并复测了樱花收刀。未逐招验证所有霸体和反击时段，未另测最终安装包、安卓或联机。

## English

- **1.38** Updated armor and flinch resistance windows for Drawn Double Slash, Sacred Sheathe follow-ups, Switch Skill Swap and several Silkbind attacks using Sunbreak action data. Fixed lingering resistance after certain moves.
- With Spirit Gauge available, Foresight Slash can counter for 45 animation frames (F0–44). Successful counters play the Iceborne cue without the overlapping GU cue.
- Fixed the blade clipping through the hunter when sheathing after Silkbind Sakura Slash (#17). The blade and scabbard now recover their individual placement and scale.
- Choose three of Quick Sheathe, Sacred Sheathe Evade Extender, Frostcraft, Wind Mantle and Charge Master. Special and Sacred Sheathe speeds can be set independently in one slot. Frostcraft adds an ice gauge to the right of the Spirit Gauge.
- Wirebug Whisperer Lv3 is always active. Holding ZL and moving the right stick down no longer triggers a Wiredash or draw attack. Hanging pauses Wirebug recovery. Button hints are optional.
- Harvest Moon uses lighter GU effects. Removed old aura-dependent slash trails and smoothed moving sheath transitions. Hit shake and effects use standard intensity.

**Installation and updates**　Use MHGU 1.4.0 with Forge-enabled Recomp. Install one edition. ARC Trimmed requires runtime ARC merging. Choose Full if unsure. On Android, use Full unless running morerokk/MHGURecomp. Close the game, back up your save and move older versions and conflicting movesets outside mods. On Windows extract to `mods/MHGU_Rise_Longsword/` so it contains romfs/nativeNX. On Android use ZIP import where available. Equip the weapon, select Rise Style under Change Style/Arts at the Item Box, press A for Switch Skills and X on either scroll for settings. To uninstall, switch to a stock style, close the game and remove the mod.

**Testing**　Reproduced and retested Sakura Slash sheathing with the Cawscythe appearance on a Windows single-player candidate using Recomp 0.22.2 and Forge 2.0.0. Testing did not cover every armor or counter window, the final ZIPs, Android or multiplayer.

[源码与构建 / Source and build](rise-v1/BUILD.md) · [GameBanana](https://gamebanana.com/mods/753541) · [早期演示 / Earlier gameplay](https://www.bilibili.com/video/BV11zCBzGEN6/)
