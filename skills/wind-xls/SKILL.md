---
name: wind-xls
description: 把风洞（venturi.oceanus.qihoo.net）任务数据按行写入催收名单 Excel。给定风洞任务地址 + Excel 路径，自动拉取任务 JSON、按表头映射写行、AJ 列及以后按示例行（第 2 行）填默认值。触发词：风洞、催收名单 excel、wind-xls。
---

# wind-xls — 风洞任务数据 → 催收名单 Excel

## 用途

把风洞（venturi）平台一个任务里配置的造数行，按行写入催收名单 Excel 模板。

**输入：**
1. 风洞任务地址，如 `https://venturi.oceanus.qihoo.net/venturi/cases/case-xxx/tasks/53`
2. Excel 路径（如 `催收名单-20261203.xlsx`），要求：
   - 第 1 行 = 表头（A~BT 共 72 列，中英文混合）
   - 第 2 行 = **书写样例**（保留不动，作为 AJ 列及以后的默认值来源 + 样式来源）
   - 数据从第 3 行开始写

## 用法

```bash
python3 ~/.claude/skills/wind-xls/scripts/fill_from_task.py <风洞任务地址> <excel路径>
```

可选参数：
- `--sheet 名称`：默认第一个 sheet（模板 sheet 名为「生产模版」）
- `--sample-row N`：样例行号，默认 2
- `--start-row N`：数据起始行，默认 3
- `--clear`：先清空 start-row 起的旧数据再写

## 核心机制（脚本已实现）

1. **任务地址 → JSON API**：页面是 SPA，数据在
   `https://venturi.oceanus.qihoo.net/venturi/api/cases/{caseId}/tasks/{taskNo}`
   直接 `curl` 即可（内网无需鉴权）。返回 `data.dataPreparation.rows[]`，每行
   `values: [{name, value}]`，含 36 个中文字段。
2. **字段映射**：task 字段名 == Excel 表头名，直接对齐；仅两个同义映射：
   `案件号 → caseCode`、`标签 → labels`。
3. **AJ 列及以后**（age/custAddress/…/history_long_overdue_days）：task 里没有，
   按**示例行（第 2 行）原值复制**。
4. **AJ 之前 task 里没有的列**（X idCard、Y overdue_date、Z prologueRemark、
   AB totalArrearsAmount、AD hotline、AE contactCallable）：task 无数据，留空。
   如需默认值，往样例行对应列填上即可（脚本会把 AJ 之后的照抄；X~AE 想照抄可自行加白名单）。
5. **数字类型**：`机器人/电话/逾期总额/逾期本金/逾期利息/逾期罚息/逾期天数/随机数/
   催收欠款总额/催收剩余本金/需还款金额/可减免金额/产品类型/分期周期/totalArrearsAmount`
   写成 int（样例行就是 int，避免「'5500'」字符串）。
6. **样式**：新行字体/对齐/边框/行高全部从样例行复制（宋体 11、thin 边框、行高 44.25）。
   表头样式不动。数据校验（下拉框：角色/是,否/br,bn,lxr/男,女/队列/Y,N）随 sheet 保留。
7. **行序**：按 task 返回顺序（sortNo 1..9）逐行写。

## 注意

- Excel 若在 WPS/Excel 中打开（存在 `~$催收名单*.xlsx` 锁文件），先让用户关闭再写，否则 save 失败/写坏。
- task 里有 7 个字段 Excel 没有对应列，脚本自动跳过：`是否清除极光缓存/是否有特征推送/
  实验随机数/总档位/本金拆分档位/分期拆分档位/息费拆分档位`。
- task 值为空串 `''` → 写 None（空单元格），与样例行「分期周期」为空的形态一致。
- 写完用 openpyxl 复读一遍核对行数和关键列（姓名/电话/客户号/随机数）。

## 示例

```bash
# 把任务 53 写入当日名单（在 Excel 所在目录执行）
python3 ~/.claude/skills/wind-xls/scripts/fill_from_task.py \
  "https://venturi.oceanus.qihoo.net/venturi/cases/case-111ece2071c4468fb7493a5b4b844320/tasks/53" \
  催收名单-20261203.xlsx
```

写入后输出：任务名、行数、写入的行号区间、Excel 绝对路径。
