# _hub · 中枢

总线四张表 + 一个脚本 + 日志/归档。**状态只由脚本改，人不手改 CSV。**

## 目录

| 路径 | 内容 |
|---|---|
| `bus/topics.csv` | 唯一总线：一行一个选题的一生（19 列） |
| `bus/candidates.csv` | 候选池：雷达进来的题，`pick=1` 表示你要用 |
| `bus/publish-queue.csv` | 发布单元：一篇稿按形态拆成 1–3 个单元 |
| `bus/metrics.csv` | 回采：T+3 / T+7 数据 |
| `ops/bus.py` | 全部状态操作（import / dispatch / gate / claim / settle / review / publish / collect / check / status） |
| `ops/make_persona.py` | 从现有档案生成人设卡与版式 spec（改了档案才重跑） |
| `ops/common.py` | 路径、账号表、状态机 |
| `logs/` | 每次操作一行，出问题先看这里 |
| `outbox/` | 给平台的导出物（清单、复制块） |
| `archive/` | 发布满 30 天的期目录整包搬进来 |

## 状态机

```
候选 → 已选 → 已派发 → 写作中 → 待审 → 已审 → 待发布 → 已发布 → 复盘
                     ↑fix↓                    ↑             ↑
                  写作中 ←                 候选(打回)     发布异常
```

- 只允许前进一步；回退只允许 `fix / fail`（脚本里 `advance(..., allow_back=True)`）。
- `已废` 是终态，从待审/已审可进。
- 跳步会直接报 `[状态机] 拒绝`，退出码非 0。

## 命令速查

```bash
cd /Users/baixueliang/Desktop/自媒体

python3 _hub/ops/bus.py import --day 2026-12-09        # 雷达池 → 候选
python3 _hub/ops/bus.py dispatch                       # pick=1 → 已选
python3 _hub/ops/bus.py gate --all                     # 三查 → 已派发 / 打回
python3 _hub/ops/bus.py status                         # 卡在哪
python3 _hub/ops/bus.py init                           # 七个号目录体检（缺的会自动补）
python3 _hub/ops/bus.py claim --account adai --json    # 子 Agent 领工单
python3 _hub/ops/bus.py settle --id 2026-12-10-001     # 校验落盘 → 待审
python3 _hub/ops/bus.py review --list                  # 你终审
python3 _hub/ops/bus.py review --id ... --verdict pass|fix|kill --note "..."
python3 _hub/ops/bus.py publish plan                   # 出清单
python3 _hub/ops/bus.py publish apply --file urls.csv   # 回写链接（列：unit_id,publish_url）
python3 _hub/ops/bus.py collect --id ... --views ... --d3 ... --d7 ...
python3 _hub/ops/bus.py check                          # 全表校验
python3 _hub/ops/import_stats.py ~/Downloads/内容分析.xls  # 后台导出 → bus/stats.csv（--to-metrics 顺带回填）
python3 _hub/ops/check_text.py <期号>                      # 口径 17/18/19 的五个数（诊断，不拦推审）
```

## 字段（topics.csv）

| 列 | 谁写 | 说明 |
|---|---|---|
| `id` | 脚本 | `YYYY-MM-DD-NNN`，生产日 + 当日序号，永不复用 |
| `account` `platform` `form` | 脚本 | 号、平台、形态（可多，逗号分隔） |
| `owner` | 脚本 | 等于 account，子 Agent 只领 owner 是自己的行 |
| `status` | 脚本 | 见状态机 |
| `claimed_at` | 脚本 | 乐观锁；有值不可领 |
| `topic` `angle` | 你/雷达 | 题目与角度，子 Agent 不许改 |
| `template_id` | 脚本 | 用哪套形态参数 |
| `file_path` | 脚本 | 主稿路径，目录 = 认领单位 |
| `assets_need` | 脚本 | 几张、什么类型；缺了不许过闸 |
| `selfcheck` | 脚本 | 子 Agent 的自检摘要（pass/score/red） |
| `verdict` | 你 | pass / fix / kill + 一句原因 |
| `metrics` | 脚本 | d3 / d7 摘要 |
| `gate` | 脚本 | pass 或 fail:原因 |
| `publish_url` | 脚本 | 已发布链接 |
| `updated_at` `reason` | 脚本 | 时间戳与打回原因 |

## 三条防错

1. `save()` 先写 `.tmp` 再原子替换，崩了不会写半张表。
2. 目录有内容就跳过认领——比"再查一次"可靠。
3. 每次操作落 `logs/ops-<日期>.log`，谁在什么时候改了什么都能回溯。
