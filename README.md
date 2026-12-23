# 家长十分钟（jiazhang10）· 独立工作仓库

本仓库是「家长十分钟 / 十分钟家长」单账号的独立工作副本，从自媒体矩阵项目（`zimeiti-matrix`）里拆出：**公共规则 + 该账号自己的规则、记忆、素材、样稿和工具**。接手这个号的 agent 只读本仓库即可开工。

- 快照时间：2026-12-23
- 账号：家长十分钟（account id `jiazhang10`），小红书号，对外名「十分钟家长」
- 形态：小红书贴图（7 张，3:4，1080×1440），笔记正文纯文本、不出正文配图

## 目录

```
_shared/                 公共规则与模板（全号通用）
  rules/                 口径.md（最高优先）、排版元素库.md、低创红线.md、人话检测.md、
                         标题库.md、视频语言.md、banned-words.md、publish.md、redlines.*
  prompts/               账号 Agent 开工提示
  templates/             选题卡、selfcheck、preview 模板
  radar/                 雷达权重
_hub/                    中枢：补题目检.md、选题池、bus 总线和脚本（bus.py 等）
accounts/jiazhang10/     本号的全部内容
  AGENT.md               ★ 本号的总入口，先读它
  persona_v2.md          定位、判据、边界（persona_v1.md 仅存档）
  style/spec.json        字数下限、贴图张数、字体、配色、画布尺寸
  写作记忆.md
  memory/                00-读者 / 01-判据 / 02-顺序 / 03-失败样本 / 04-边界 / 05-贴图 / 06-差异化
  docs/                  五份口径（合并裁决 / 人设 / 写文 / 排版 / 素材与运营）
  issues/                各期成稿（选题卡、素材、cards、deliver、preview）
  assets/                字体、IP 动作台账、贴纸、场景、样稿
  tools/                 陪读测一测、错题重做打卡格、30天重做打卡格、陪读工具箱等
  bin/                   自检与出图脚本（init.py、shoot_cards.mjs、measure.mjs）
```

## 开工顺序（别跳）

1. `accounts/jiazhang10/AGENT.md`
2. `_shared/rules/口径.md`（十条现行口径，最高优先）
3. `accounts/jiazhang10/persona_v2.md`
4. `accounts/jiazhang10/style/spec.json`
5. `accounts/jiazhang10/写作记忆.md`
6. 当期目录 `issues/<发布日>-*/` 的 `选题卡.md`、`素材/原文.md`、`素材/拆解卡.md`
7. `memory/02-顺序.md` → `memory/05-贴图.md` → `memory/06-差异化.md`
8. 其余 memory 按 `AGENT.md` 顺序读

## 协作分工（重要）

- **选题由用户拍板**：可以出候选、写清痛点维/时间锚/凭什么/死法，但没拍板前不许开写。
- 拍板后才写稿；写什么怎么写按 `accounts/jiazhang10/` 与 `_shared/rules/口径.md`，不擅自替用户定口味。
- 推审 / 推稿只推线上平台。
- 补题必过五问，规则在 `_hub/补题目检.md`。

## 几条硬红线（详见 AGENT.md）

- 配图 / 封面 / 贴图底图必须搜实拍图落盘，不用大模型生图（唯一例外：IP 小人动作不够时可生成补姿势）。
- 正文纯文本，不掺图、不掺 Markdown、不出正文配图（`images/` 留空，`photos=0`），视觉全放贴图。
- 贴图不用三段式；每张一结构；图下不放说明小字（新元素红框标名除外）。
- 每期新增 1–2 个结构类排版元素，落 cards.json / meta.json / 台账三处。
- 每期必须新生成一个 IP 动作，登记 `assets/IP/动作台账.md`。
- 数字、政策、经历不许编，查不到记 `meta.pending_check`，展示件不写【待核】。
- 交付固定分件：title / titles / summary / body / tags / cover / images / slides（slide-XX.png + copy.md）/ meta.json / selfcheck.json（11 项全 pass）/ preview.html。
- 写完只回执一句：`家长十分钟 <期号> 写完，字数 N，自检 11/11，卡点在 X`，不贴正文。

## 说明

- 本仓库是单账号快照，不含矩阵里其他号的内容；`_hub/bus/` 里的总线数据也是快照。
- 图片、字体等素材都随仓库提交（原矩阵仓库把这些后缀 gitignore 了，这里没有）。