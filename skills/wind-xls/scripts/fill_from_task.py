#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wind-xls: 把风洞(venturi)任务数据按行写入催收名单 Excel。

用法:
  python3 fill_from_task.py <风洞任务地址> <excel路径> [--sheet 名称] [--sample-row 2] [--start-row 3] [--clear]

规则:
  - 第1行=表头, 第2行=书写样例(保留), 数据从第3行写入
  - task 字段名 == Excel 表头名; 同义映射: 案件号->caseCode, 标签->labels
  - AJ 列及以后按样例行默认值复制
  - AJ 之前 task 没有的列(X/Y/Z/AB/AD/AE)留空
  - 数值列写成 int(样例行形态)
  - 样式(字体/对齐/边框/行高)从样例行复制
"""
import argparse
import json
import re
import sys
import urllib.request
from copy import copy

import openpyxl

FIELD_MAP = {"案件号": "caseCode", "标签": "labels"}

# 与样例行一致写成 int 的列（AJ 之前）
NUMERIC_HEADERS = {
    "机器人", "电话", "逾期总额", "逾期本金", "逾期利息", "逾期罚息", "逾期天数",
    "随机数", "催收欠款总额", "催收剩余本金", "需还款金额", "可减免金额",
    "产品类型", "分期周期", "totalArrearsAmount",
}

URL_RE = re.compile(r"/cases/(case-[0-9a-f]+)/tasks/(\d+)")


def task_api_url(page_url: str) -> str:
    m = URL_RE.search(page_url)
    if not m:
        sys.exit(f"[wind-xls] 无法从地址解析 caseId/taskNo: {page_url}")
    case_id, task_no = m.group(1), m.group(2)
    return f"https://venturi.oceanus.qihoo.net/venturi/api/cases/{case_id}/tasks/{task_no}"


def fetch_task(page_url: str) -> dict:
    url = task_api_url(page_url)
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if not body.get("success"):
        sys.exit(f"[wind-xls] API 返回失败: {body.get('message') or body}")
    return body["data"]


def convert(header: str, value):
    if value in (None, ""):
        return None
    if header in NUMERIC_HEADERS:
        try:
            return int(value)
        except (TypeError, ValueError):
            try:
                return float(value)
            except (TypeError, ValueError):
                return value
    return value


def fill(xlsx: str, page_url: str, sheet_name=None, sample_row=2, start_row=3, clear=False):
    data = fetch_task(page_url)
    rows = (data.get("dataPreparation") or {}).get("rows") or []
    if not rows:
        sys.exit(f"[wind-xls] 任务无数据行: #{data.get('taskNo')} {data.get('name')}")

    wb = openpyxl.load_workbook(xlsx)
    ws = wb[sheet_name] if sheet_name else wb.worksheets[0]

    header2col = {}
    for c in range(1, ws.max_column + 1):
        h = ws.cell(row=1, column=c).value
        if h is not None and h not in header2col:
            header2col[h] = c
    if not header2col:
        sys.exit("[wind-xls] 表头为空(要求第1行是表头)")

    # AJ 起为默认值区；若无 AJ 列则以样例行最后一个有值列为界
    default_from = openpyxl.utils.column_index_from_string("AJ")
    if default_from > ws.max_column:
        default_from = ws.max_column + 1
    last_col = ws.max_column

    if clear:
        ws.delete_rows(start_row, max(ws.max_row - start_row + 1, 1))

    written, skipped_fields = 0, set()
    for i, r in enumerate(rows):
        er = start_row + i
        fields = {x["name"]: x["value"] for x in r.get("values", [])}
        for name, val in fields.items():
            header = FIELD_MAP.get(name, name)
            col = header2col.get(header)
            if col is None or col >= default_from:
                skipped_fields.add(name)
                continue
            ws.cell(row=er, column=col).value = convert(header, val)
        for c in range(default_from, last_col + 1):
            ws.cell(row=er, column=c).value = copy(ws.cell(row=sample_row, column=c).value)
        for c in range(1, last_col + 1):
            src, dst = ws.cell(row=sample_row, column=c), ws.cell(row=er, column=c)
            dst.font = copy(src.font)
            dst.alignment = copy(src.alignment)
            dst.border = copy(src.border)
            dst.number_format = src.number_format
        if sample_row in ws.row_dimensions and ws.row_dimensions[sample_row].height:
            ws.row_dimensions[er].height = ws.row_dimensions[sample_row].height
        written += 1

    wb.save(xlsx)

    print(f"[wind-xls] 任务: #{data.get('taskNo')} {data.get('name')}")
    if data.get("remark"):
        print(f"[wind-xls] 备注: {data['remark']}")
    print(f"[wind-xls] sheet: {ws.title}  写入 {written} 行 (第{start_row}~{start_row + written - 1}行)")
    if skipped_fields:
        print(f"[wind-xls] 跳过的 task 字段(Excel 无对应列): {', '.join(sorted(skipped_fields))}")
    import os
    print(f"[wind-xls] 已保存: {os.path.abspath(xlsx)}")


def main():
    p = argparse.ArgumentParser(description="风洞任务数据 -> 催收名单 Excel")
    p.add_argument("url", help="风洞任务地址")
    p.add_argument("xlsx", help="Excel 文件路径")
    p.add_argument("--sheet", default=None, help="sheet 名(默认第一个)")
    p.add_argument("--sample-row", type=int, default=2, help="样例行号(默认2)")
    p.add_argument("--start-row", type=int, default=3, help="数据起始行(默认3)")
    p.add_argument("--clear", action="store_true", help="先清空 start-row 起的旧数据")
    a = p.parse_args()
    fill(a.xlsx, a.url, a.sheet, a.sample_row, a.start_row, a.clear)


if __name__ == "__main__":
    main()
