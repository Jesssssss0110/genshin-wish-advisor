#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
原神卡池抓取器
------------------------------------------------
从「米游宇宙共研社」(原 原神情報站) 的祈願公告分类抓取每期卡池，
解析出：版本 / 期数 / 起止时间 / 五星角色 / 四星角色 / 五星武器 / 集录祈愿。

只用标准库，不需要 pip 安装任何东西。
"""
import json
import re
import sys
import html as H
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

BASE = "https://miyouverse.reh.tw"
CATEGORY = BASE + "/archives/category/wish"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
TZ = timezone(timedelta(hours=8))

CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5}

WEAPON_TYPES = ("單手劍", "雙手劍", "長柄武器", "法器", "弓")

# 繁体 -> 简体（只覆盖原神角色/武器/卡池名里会出现的字，够用且不误伤）
T2S = str.maketrans({
    "亞": "亚", "倫": "伦", "劍": "剑", "動": "动", "堅": "坚", "塢": "坞",
    "夢": "梦", "奧": "奥", "婭": "娅", "寧": "宁", "彌": "弥", "愛": "爱",
    "攜": "携", "斷": "断", "時": "时", "曉": "晓", "朮": "术", "楓": "枫",
    "槍": "枪", "樂": "乐", "歐": "欧", "湧": "涌", "溫": "温", "爾": "尔",
    "琺": "珐", "瑤": "瑶", "瑪": "玛", "瓏": "珑", "碩": "硕", "禮": "礼",
    "簾": "帘", "納": "纳", "結": "结", "絲": "丝", "維": "维", "綺": "绮",
    "織": "织", "聖": "圣", "茲": "兹", "萊": "莱", "萬": "万", "葉": "叶",
    "蒼": "苍", "蘿": "萝", "蝕": "蚀", "術": "术", "衝": "冲", "裡": "里",
    "語": "语", "諭": "谕", "諾": "诺", "護": "护", "變": "变", "賽": "赛",
    "輝": "辉", "迴": "回", "達": "达", "鉤": "钩", "鋸": "锯", "鐘": "钟",
    "鑰": "钥", "長": "长", "閃": "闪", "雲": "云", "靜": "静", "韻": "韵",
    "頌": "颂", "顯": "显", "風": "风", "馬": "马", "鷲": "鹫", "齊": "齐",
    "龍": "龙", "華": "华", "儀": "仪", "誌": "志", "賦": "赋", "鑄": "铸",
    "遠": "远", "憶": "忆", "塵": "尘", "淵": "渊", "熾": "炽", "燼": "烬",
    "緩": "缓", "繫": "系", "腳": "脚", "蹤": "踪", "繞": "绕", "續": "续",
    "羅": "罗", "聯": "联", "臉": "脸", "藍": "蓝", "蘭": "兰", "虛": "虚",
    "螢": "萤", "蠍": "蝎", "襲": "袭", "識": "识", "譜": "谱", "護": "护",
    "讚": "赞", "豐": "丰", "貝": "贝", "負": "负", "財": "财", "貴": "贵",
    "費": "费", "資": "资", "賜": "赐", "質": "质", "蹤": "踪", "軌": "轨",
    "軍": "军", "軒": "轩", "軟": "软", "輕": "轻", "載": "载", "輪": "轮",
    "辭": "辞", "邊": "边", "鄉": "乡", "鄰": "邻", "釀": "酿", "釋": "释",
    "針": "针", "鈍": "钝", "鈴": "铃", "銅": "铜", "鋪": "铺", "鋼": "钢",
    "錘": "锤", "鍊": "炼", "鎖": "锁", "鎚": "锤", "鎧": "铠", "鐵": "铁",
    "闇": "暗", "閣": "阁", "闊": "阔", "關": "关", "陣": "阵", "陸": "陆",
    "陽": "阳", "階": "阶", "隱": "隐", "雖": "虽", "離": "离", "難": "难",
    "霧": "雾", "靈": "灵", "頂": "顶", "項": "项", "順": "顺", "須": "须",
    "颯": "飒", "飛": "飞", "飯": "饭", "養": "养", "餘": "余", "館": "馆",
    "駒": "驹", "驗": "验", "體": "体", "髮": "发", "鬥": "斗", "魯": "鲁",
    "鮮": "鲜", "鳴": "鸣", "麗": "丽", "齒": "齿", "龜": "龟", "么": "么",
    "讀": "读", "擊": "击", "換": "换", "擺": "摆", "擇": "择", "擁": "拥",
    "擔": "担", "據": "据", "攏": "拢", "敗": "败", "敵": "敌", "數": "数",
    "斷": "断", "於": "于", "昇": "升", "書": "书", "條": "条", "極": "极",
    "構": "构", "樓": "楼", "標": "标", "機": "机", "權": "权", "歡": "欢",
    "歐": "欧", "歲": "岁", "歷": "历", "殘": "残", "殺": "杀", "氣": "气",
    "氫": "氢", "決": "决", "沒": "没", "淚": "泪", "淨": "净", "渦": "涡",
    "測": "测", "湯": "汤", "滾": "滚", "滿": "满", "潔": "洁", "澤": "泽",
    "濃": "浓", "濕": "湿", "濟": "济", "灣": "湾", "煉": "炼", "煙": "烟",
    "熱": "热", "營": "营", "爺": "爷", "牆": "墙", "犧": "牺", "狀": "状",
    "猶": "犹", "獲": "获", "現": "现", "環": "环", "產": "产", "畫": "画",
    "異": "异", "當": "当", "療": "疗", "皺": "皱", "盜": "盗", "睜": "睁",
    "礙": "碍", "礎": "础", "祕": "秘", "禍": "祸", "禪": "禅", "禱": "祷",
    "種": "种", "稱": "称", "穩": "稳", "窮": "穷", "窯": "窑", "竊": "窃",
    "競": "竞", "筆": "笔", "節": "节", "範": "范", "築": "筑", "簡": "简",
    "籃": "篮", "類": "类", "糧": "粮", "紅": "红", "純": "纯", "紙": "纸",
    "級": "级", "紀": "纪", "約": "约", "紋": "纹", "細": "细", "終": "终",
    "組": "组", "絕": "绝", "統": "统", "經": "经", "綠": "绿", "緊": "紧",
    "線": "线", "練": "练", "縣": "县", "縫": "缝", "總": "总", "繁": "繁",
    "縱": "纵", "繡": "绣", "繞": "绕", "繼": "继", "罰": "罚", "罷": "罢",
    "羅": "罗", "義": "义", "習": "习", "聲": "声", "職": "职", "聽": "听",
    "肅": "肃", "脅": "胁", "腦": "脑", "膽": "胆", "臨": "临", "舉": "举",
    "艙": "舱", "藝": "艺", "藥": "药", "蘇": "苏", "處": "处", "號": "号",
    "蟲": "虫", "術": "术", "衛": "卫", "衝": "冲", "補": "补", "裝": "装",
    "製": "制", "複": "复", "見": "见", "規": "规", "視": "视", "覺": "觉",
    "觀": "观", "觸": "触", "計": "计", "訂": "订", "訓": "训", "託": "托",
    "記": "记", "訪": "访", "設": "设", "許": "许", "訴": "诉", "診": "诊",
    "註": "注", "評": "评", "詞": "词", "試": "试", "詩": "诗", "話": "话",
    "誰": "谁", "課": "课", "調": "调", "談": "谈", "請": "请", "諸": "诸",
    "謀": "谋", "謂": "谓", "講": "讲", "證": "证", "譯": "译", "議": "议",
    "護": "护", "讀": "读", "貝": "贝", "貞": "贞", "負": "负", "貢": "贡",
    "貧": "贫", "貨": "货", "販": "贩", "貪": "贪", "貫": "贯", "責": "责",
    "賢": "贤", "賣": "卖", "賴": "赖", "購": "购", "賽": "赛", "讚": "赞",
    "贏": "赢", "趙": "赵", "趨": "趋", "躍": "跃", "車": "车", "軒": "轩",
    "軟": "软", "軸": "轴", "較": "较", "輝": "辉", "輪": "轮", "轉": "转",
    "辦": "办", "辭": "辞", "邊": "边", "遼": "辽", "達": "达", "遷": "迁",
    "還": "还", "這": "这", "連": "连", "週": "周", "遊": "游", "運": "运",
    "過": "过", "遞": "递", "遠": "远", "選": "选", "遺": "遗", "鄧": "邓",
    "鄭": "郑", "醫": "医", "釋": "释", "鐘": "钟", "鎮": "镇", "鏡": "镜",
    "鐵": "铁", "鑄": "铸", "鑑": "鉴", "門": "门", "閉": "闭", "開": "开",
    "閒": "闲", "間": "间", "閣": "阁", "閱": "阅", "關": "关", "陣": "阵",
    "陳": "陈", "陰": "阴", "陸": "陆", "陽": "阳", "隊": "队", "階": "阶",
    "隨": "随", "險": "险", "隱": "隐", "雙": "双", "雜": "杂", "雞": "鸡",
    "離": "离", "難": "难", "雲": "云", "電": "电", "靈": "灵", "靜": "静",
    "韓": "韩", "頁": "页", "順": "顺", "須": "须", "預": "预", "領": "领",
    "頭": "头", "顏": "颜", "願": "愿", "類": "类", "風": "风", "飛": "飞",
    "飾": "饰", "養": "养", "餐": "餐", "餘": "余", "館": "馆", "馬": "马",
    "駕": "驾", "駐": "驻", "驗": "验", "髮": "发", "鬥": "斗", "魚": "鱼",
    "鳥": "鸟", "鳴": "鸣", "麗": "丽", "黃": "黄", "點": "点", "黨": "党",
    "齊": "齐", "龍": "龙", "歲": "岁", "與": "与", "萬": "万", "為": "为",
    "麼": "么", "義": "义", "樂": "乐", "書": "书", "鳥": "鸟", "門": "门",
})


def t2s(text):
    if not text:
        return text
    return text.translate(T2S)



def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "zh-TW,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    for enc in ("utf-8", "big5"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "ignore")


def to_text(page):
    """HTML -> 纯文本（保留换行，方便定位段落）"""
    s = re.sub(r"<script.*?</script>", " ", page, flags=re.S)
    s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|div|li|h\d|tr)>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = H.unescape(s)
    s = s.replace("\u3000", " ").replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s


def parse_times(text):
    """返回 (start_iso, end_iso)；支持「7.2版本更新後-2026/11/24 17:59」这种写法"""
    m = re.search(
        r"(20\d\d)/(\d\d)/(\d\d)\s*(\d\d):(\d\d)\s*[-–—]\s*(20\d\d)/(\d\d)/(\d\d)\s*(\d\d):(\d\d)",
        text,
    )
    if m:
        g = list(map(int, m.groups()))
        start = datetime(g[0], g[1], g[2], g[3], g[4], tzinfo=TZ)
        end = datetime(g[5], g[6], g[7], g[8], g[9], tzinfo=TZ)
        return start.isoformat(), end.isoformat()

    # 「X版本更新後-2026/11/24 17:59」：起点是版本更新日（未知），只取结束时间
    m = re.search(
        r"版本更新後\s*[-–—]\s*(20\d\d)/(\d\d)/(\d\d)\s*(\d\d):(\d\d)", text
    )
    if m:
        g = list(map(int, m.groups()))
        end = datetime(g[0], g[1], g[2], g[3], g[4], tzinfo=TZ)
        return None, end.isoformat()
    return None, None


def parse_chars(text, kind):
    """kind: 五星角色 / 四星角色
    支持两种写法：
      「称号·名字(元素)」的祈願抽取機率將大幅提升
      四星角色「A·甲(岩)」、「B·乙(水)」、「C·丙(岩)」的祈願抽取機率
    """
    out = []

    def add(name, element):
        name = name.strip()
        if name and name not in [c["name"] for c in out]:
            out.append({"name": name, "element": element})

    # 优先：kind 后面连续跟着若干个「...」
    for group in re.findall(kind + r"((?:「[^」]{1,40}」[、，,]?\s*)+)", text):
        for inner in re.findall(r"「([^」]{1,40})」", group):
            m = re.search(r"·\s*([^·(]{1,14}?)\s*\((\S)\)", inner)
            if m:
                add(m.group(1), m.group(2))
            elif re.match(r"^[\u4e00-\u9fa5A-Za-z·\-]{1,12}$", inner):
                add(inner, "")
    # 兜底：零散写法
    if not out:
        for name, element in re.findall(
            kind + r"「[^」]{0,40}?·([^」(]{1,14}?)\s*\((\S)\)」", text
        ):
            add(name, element)
    return out


def parse_weapons(text):
    five, four = [], []
    for seg in re.findall(r"五星武器「(.{0,120}?)」的祈願抽取機率", text):
        for t, n in re.findall(r"(%s)·([^」、「]{1,20})" % "|".join(WEAPON_TYPES), seg):
            if n not in five:
                five.append(n)
    for seg in re.findall(r"四星武器「(.{0,200}?)」", text):
        for t, n in re.findall(r"(%s)·([^」、「]{1,20})" % "|".join(WEAPON_TYPES), seg):
            if n not in four:
                four.append(n)
    return five, four


def parse_mixed(text):
    """集錄祈願：五星角色：A/B/C"""
    m = re.search(r"五星角色[：:]\s*([^\n]{2,120})", text)
    if not m:
        return []
    raw = m.group(1).strip()
    names = [x.strip() for x in re.split(r"[/／、]", raw) if x.strip()]
    return [n for n in names if re.match(r"^[\u4e00-\u9fa5A-Za-z·\-]{1,12}$", n)]


def parse_post(url, title):
    page = fetch(url)
    text = to_text(page)
    # 只保留正文主体，避免侧边栏干扰
    body = text
    idx = body.find("祈願時間")
    if idx > 0:
        body = body[max(0, idx - 400):]

    start, end = parse_times(body) or parse_times(text)

    version = None
    m = re.search(r"(\d+\.\d+)版本", title) or re.search(r"(\d+\.\d+)版本", text)
    if m:
        version = m.group(1)

    phase = None
    m = re.search(r"第([一二三四五])期", title)
    if m:
        phase = CN_NUM.get(m.group(1))
    else:
        # 第一期公告有时标题不带「第一期」
        m = re.search(r"第([一二三四五])期", text[:2000])

    entry = {
        "version": version,
        "phase": phase,
        "start": start,
        "end": end,
        "url": url,
        "title": title,
        "characters": [],
        "weapons": {"five": [], "four": []},
        "mixed": [],
    }

    # 角色池：按「活動祈願」段落切分，每段一个池子
    sections = re.split(r"(?=「[^」]{1,20}」祈願：)", body)
    for sec in sections:
        m = re.match(r"「([^」]{1,20})」祈願", sec)
        if not m:
            continue
        pool_name = m.group(1)
        five = parse_chars(sec, "五星角色")
        four = parse_chars(sec, "四星角色")
        if "集錄祈願" in sec or "集录祈愿" in sec:
            names = parse_mixed(sec)
            if names:
                entry["mixed"] = names
            w5, _ = parse_weapons(sec)
            entry["weapons"]["five"] += [w for w in w5 if w not in entry["weapons"]["five"]]
            continue
        if "神鑄賦形" in pool_name or "神铸赋形" in pool_name:
            w5, w4 = parse_weapons(sec)
            entry["weapons"]["five"] += [w for w in w5 if w not in entry["weapons"]["five"]]
            entry["weapons"]["four"] += [w for w in w4 if w not in entry["weapons"]["four"]]
            continue
        if five:
            entry["characters"].append({
                "title": pool_name,
                "five": five,
                "four": four,
            })
        if "集錄祈願" in sec or "集录祈愿" in sec:
            entry["mixed"] = parse_mixed(sec)
    return simplify_entry(entry)


def simplify_entry(entry):
    """繁体 -> 简体"""
    entry["title"] = t2s(entry.get("title"))
    for p in entry["characters"]:
        p["title"] = t2s(p["title"])
        for x in p["five"] + p["four"]:
            x["name"] = t2s(x["name"])
    entry["mixed"] = [t2s(n) for n in entry["mixed"]]
    entry["weapons"]["five"] = [t2s(w) for w in entry["weapons"]["five"]]
    entry["weapons"]["four"] = [t2s(w) for w in entry["weapons"]["four"]]
    return entry


def find_posts(pages=6):
    posts = []
    seen = set()
    for p in range(1, pages + 1):
        url = CATEGORY if p == 1 else "%s/page/%d" % (CATEGORY, p)
        try:
            page = fetch(url)
        except Exception:
            break
        for href, raw_title in re.findall(
            r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S
        ):
            title = re.sub(r"<[^>]+>", "", raw_title).strip()
            title = H.unescape(title)
            if "祈願公告" not in title and "祈愿公告" not in title:
                continue
            if href in seen:
                continue
            seen.add(href)
            posts.append((href, title))
    return posts


def collect(pages=3, workers=4):
    posts = find_posts(pages)
    entries = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(parse_post, u, t) for u, t in posts]
        for f in futures:
            try:
                e = f.result()
                if e["version"] and e["end"]:
                    entries.append(e)
            except Exception as exc:
                print("[warn] 解析失败:", exc, file=sys.stderr)
    # 去重：同版本同期只留一条，优先保留时间完整的
    uniq = {}
    for e in entries:
        key = (e.get("version"), e.get("phase"))
        score = (1 if e.get("start") else 0) + (1 if e.get("end") else 0)
        old = uniq.get(key)
        if old is None or score > old[0]:
            uniq[key] = (score, e)
    entries = [e for _, e in uniq.values()]

    # 按结束时间排成时间线
    entries.sort(key=lambda e: e.get("end") or "")

    # 补全「X版本更新後」缺失的开始时间：用前一期结束时间近似
    prev_end = None
    for e in entries:
        if not e.get("start") and prev_end:
            e["start"] = prev_end
            e["startInferred"] = True
        if e.get("end"):
            prev_end = e["end"]

    return entries


def pick_current(entries):
    """当期 = 结束时间最晚且还没结束的那期；都不满足则取最新一期"""
    now = datetime.now(TZ)
    alive = []
    for e in entries:
        try:
            end = datetime.fromisoformat(e["end"])
        except Exception:
            continue
        if end > now:
            alive.append((end, e))
    if alive:
        alive.sort(key=lambda x: x[0])
        return alive[0][1]
    return entries[-1] if entries else None


def build(pages=6):
    entries = collect(pages)
    cur = pick_current(entries)
    now = datetime.now(TZ)
    history = []
    for e in entries:
        if cur and e is cur:
            continue
        history.append(e)
    return {
        "updated": now.isoformat(),
        "source": "miyouverse.reh.tw",
        "current": cur,
        "history": history,
    }


if __name__ == "__main__":
    pages = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    data = build(pages)
    out = sys.argv[2] if len(sys.argv) > 2 else None
    txt = json.dumps(data, ensure_ascii=False, indent=2)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(txt)
        print("已写入", out)
    else:
        print(txt)
