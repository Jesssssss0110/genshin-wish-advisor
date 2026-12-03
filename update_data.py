#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取最新祈愿公告 -> data.json（供 GitHub Pages 自动更新）"""
import json, os, sys, traceback
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import scrape

def main():
    pages = int(os.environ.get("SCRAPE_PAGES", "6"))
    data = scrape.build(pages)

    # 合并爆料数据（seed.json 里的 leaks 是人工维护的）
    seed_path = os.path.join(HERE, "seed.json")
    if os.path.isfile(seed_path):
        with open(seed_path, encoding="utf-8") as f:
            seed = json.load(f)
        data["leaks"] = seed.get("leaks", [])

    data["live"] = True
    data["generated"] = datetime.now().isoformat(timespec="seconds")

    out = os.path.join(HERE, "data.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    cur = data.get("current") or {}
    print("已生成 data.json")
    print("  当前期:", cur.get("version"), cur.get("phase"))
    print("  历史期数:", len(data.get("history") or []))

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
