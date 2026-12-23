# 口播精剪 Skill（koubo-finecut）

免费给大家用。把「什么时候用什么特效、密度多少、音效怎么配」这套判断打包成 skill，
给 AI 一条口播素材或稿子，它拆句打标签、自动配特效和音效、出剪辑清单给你审，
确认后按实测参数渲染。

## 有什么
- **35 个特效编号**：章节进度条、字幕关键词黄高亮、手绘圈注、编号章节卡、
  UI 模拟卡、全屏 B-roll 硬切、数字滚动、价格黑牌、点阵大字、方法卡片等，
  按句子类型（钩子/数字/列举/转折/结论）自动配，不靠喜好挑。
- **27 个音效**（`sfx/`）：6 个自合成无版权（whoosh/pop/pencil/ding/thump/click）
  + 21 个 Freesound CC0（原 7 个 count/price/typewriter/glitch/paper/bell/whoosh2，
  2026-12-23 按快手「最全音效合集第1弹」补 14 个同类 CC0：opening_dong/water_drop/
  eerie_drip/suspense_knock/double_thump/grab/lid_pop/cartoon_bounce/stapler/page_turn/
  spacebar/switch_toggle/chat_switch/mouse_click，非剪映原素材；来源与许可见 `sfx/SOURCES.md`）。
- **密度上限**：10 秒最多 1 个大特效，圈注最多 3 处，克制才丝滑。
- **音效注意事项**：ding 只给重点句（60 秒 5–8 次），音量低人声 10–12dB
  并 sidechain 闪避 3dB，音效提前 2–3 帧，B-roll 硬切不配声。
- **实测参数**：章节卡左滑 11 帧回弹过冲约卡宽 7%、错峰 7 帧；圈注 12 帧画完；
  字幕整句上浮、高亮延迟 4 帧；转场单帧硬切。逐帧拆解实测，非估计。
- **风格包**：实测黑底黄字 / 教程米白卡片 / 快讯大字报，先选包再填特效。

## 怎么装
把本仓库下载下来，整个文件夹发给你的 AI（Muse / Claude Code 等支持 skill 的工具），
说一句：「把这个 skill 装上，以后剪口播按它走。」

## 演示说明
35 特效图鉴与音效演示视频见作者 X 帖（视频逐个编号演示，8 张图滑动看全）。
剪口播按编号点单即可，如「开场 20 点阵大字，重点句 04 圈注，结尾 35 方法卡片」。

## 边界
补的是选特效、配音效的判断层自动化；自动切气口、语义配 B-roll 还没有，
剪辑清单仍要人审一遍。22 号字压人物后、33 号定格贴纸需真抠像，仅示意。

## 许可
SKILL.md 与合成音效免费使用；21 个下载音效为 CC0，见 sfx/SOURCES.md。
