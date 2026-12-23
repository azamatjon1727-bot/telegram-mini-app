#!/usr/bin/env python3
"""
Konami eFootball rasmiy yangiliklarini kuzatib, Telegram kanalga e'lon qiladi.

Faqat standart kutubxonalar ishlatiladi (o'rnatish shart emas).

Ishlatish:
  python3 scripts/efootball_news.py --seed      # birinchi marta: post qilmay, hozirgilarni belgilab qo'yadi
  python3 scripts/efootball_news.py --dry-run   # nima post qilinishini ko'rsatadi, yubormaydi
  python3 scripts/efootball_news.py             # yangilarini kanalga yuboradi

Muhit o'zgaruvchilari:
  TELEGRAM_BOT_TOKEN  (majburiy, yuborish uchun)  — GitHub secret'dan keladi
  TELEGRAM_CHAT_ID    (majburiy, yuborish uchun)  — masalan @pes_newuz
"""

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SOURCE_URL = "https://www.konami.com/efootball/en/"
BASE = "https://www.konami.com"
STATE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "posted.json")
QUEUE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "queue.json")
UA = "efootball-news-bot/1.0 (+https://github.com/topics/telegram-bot)"

# Konami turkumlarining o'zbekcha nomi
TAGS_UZ = {
    "announcements": "E'lonlar",
    "announcement": "E'lon",
    "issue": "Muammolar",
    "issues": "Muammolar",
    "update": "Yangilanish",
    "updates": "Yangilanish",
    "maintenance": "Texnik ishlar",
    "campaign": "Kampaniya",
    "campaigns": "Kampaniya",
    "event": "Tadbir",
    "events": "Tadbir",
    "information": "Ma'lumot",
    "important": "Muhim",
}

EMOJI = {
    "Muammolar": "\u26a0\ufe0f",
    "Yangilanish": "\U0001f504",
    "Texnik ishlar": "\U0001f527",
    "Kampaniya": "\U0001f381",
    "Tadbir": "\u26bd",
    "Muhim": "\u2757",
}


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        charset = r.headers.get_content_charset() or "utf-8"
        return r.read().decode(charset, errors="replace")


ITEM_RE = re.compile(
    r'<a\s+href="(?P<url>/efootball/en/topic/news/(?P<id>\d+))"\s*>'
    r'.*?<span class="date">(?P<date>[^<]+)</span>'
    r'.*?<span class="tag">(?P<tag>[^<]*)</span>'
    r'.*?<p class="title">(?P<title>.*?)</p>',
    re.S,
)


def clean(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def parse_news(page_html):
    """Bosh sahifadagi 'latest' bloklaridan yangiliklarni ajratadi."""
    out, seen = [], set()
    for m in ITEM_RE.finditer(page_html):
        nid = m.group("id")
        if nid in seen:
            continue
        seen.add(nid)
        out.append(
            {
                "id": nid,
                "url": BASE + m.group("url"),
                "date": clean(m.group("date")),
                "tag": clean(m.group("tag")),
                "title": clean(m.group("title")),
            }
        )
    return out


def dup_key(item):
    """Bir xil yangilik turli ID bilan takrorlanishi mumkin — sarlavha+sana bo'yicha aniqlaymiz."""
    return item["date"].strip() + "|" + " ".join(item["title"].lower().split())


def sort_key(item):
    """DD/MM/YYYY -> tartiblash kaliti; sana o'qilmasa, oxiriga qo'yiladi."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", item["date"])
    if not m:
        return (9999, 99, 99, int(item["id"]))
    d, mo, y = (int(x) for x in m.groups())
    return (y, mo, d, int(item["id"]))


def load_queue():
    """Qo'lda yozilgan postlar navbati: [{"id": ..., "text": ..., "covers": [...]}]."""
    try:
        with open(QUEUE_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as e:
        print(f"XATO: queue.json o'qilmadi: {e}", file=sys.stderr)
        return None
    if not isinstance(data, list):
        print("XATO: queue.json ro'yxat (list) bo'lishi kerak", file=sys.stderr)
        return None
    out = []
    for i, item in enumerate(data):
        if not isinstance(item, dict) or not item.get("id") or not item.get("text"):
            print(f"XATO: queue.json dagi {i}-element noto'g'ri (id va text shart)", file=sys.stderr)
            return None
        out.append(item)
    return out


def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("posted"), list):
            data.setdefault("keys", [])
            return data
    except (OSError, ValueError):
        pass
    return {"posted": [], "keys": []}


def save_state(state):
    state["posted"] = state["posted"][-500:]  # ro'yxat cheksiz o'smasin
    state["keys"] = state.get("keys", [])[-500:]
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def build_message(item, channel):
    tag_uz = TAGS_UZ.get(item["tag"].strip().lower(), item["tag"].strip())
    icon = EMOJI.get(tag_uz, "\U0001f4f0")
    esc = lambda t: html.escape(t, quote=False)  # matn uchun: apostrof o'z holicha qolsin
    title = esc(item["title"])
    lines = [
        f"{icon} <b>eFootball rasmiy yangiligi</b>",
        "",
        f"<b>{title}</b>",
        "",
    ]
    if tag_uz:
        lines.append(f"\U0001f3f7 Turkum: {esc(tag_uz)}")
    if item["date"]:
        lines.append(f"\U0001f4c5 Sana: {esc(item['date'])}")
    lines += ["", f"\U0001f517 <a href=\"{html.escape(item['url'])}\">Konami rasmiy sahifasi</a>"]
    if channel and channel.startswith("@"):
        lines += ["", channel]
    return "\n".join(lines)


def send(token, chat_id, text):
    payload = urllib.parse.urlencode(
        {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    ).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"User-Agent": UA},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return True, json.loads(r.read().decode("utf-8")).get("ok", False)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        # Telegram'ning xato matnida token bo'lmaydi, shuning uchun ko'rsatish xavfsiz
        try:
            desc = json.loads(body).get("description", body)
        except ValueError:
            desc = body
        return False, f"HTTP {e.code}: {desc}"
    except urllib.error.URLError as e:
        return False, f"tarmoq xatosi: {e.reason}"


def run_queue(args):
    """data/queue.json dagi postlarni yuboradi."""
    queue = load_queue()
    if queue is None:
        return 1
    if not queue:
        print("Navbat bo'sh.")
        return 0

    state = load_state()
    posted = set(state["posted"])
    pending = [q for q in queue if f"q:{q['id']}" not in posted]

    if not pending:
        print("Navbatda yangi post yo'q.")
        return 0

    channel = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()

    if args.dry_run:
        for q in pending[: args.limit]:
            print("-" * 50)
            print(q["text"])
        print("-" * 50)
        print(f"({len(pending)} ta navbatdagi post, dry-run — hech narsa yuborilmadi)")
        return 0

    if not token or not channel:
        print("XATO: TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID sozlanmagan", file=sys.stderr)
        return 1

    sent = 0
    for q in pending[: args.limit]:
        ok, info = send(token, channel, q["text"])
        if not ok:
            print(f"XATO: '{q['id']}' yuborilmadi — {info}", file=sys.stderr)
            break
        print(f"Yuborildi (navbat): {q['id']}")
        posted.add(f"q:{q['id']}")
        # shu post qamrab olgan rasmiy yangiliklar avtomatik qayta post qilinmasin
        posted.update(str(c) for c in q.get("covers", []))
        sent += 1
        time.sleep(3)

    state["posted"] = sorted(posted)
    save_state(state)
    print(f"Jami yuborildi: {sent} ta.")
    return 0 if sent == len(pending[: args.limit]) else 1


def main():
    ap = argparse.ArgumentParser(description="eFootball yangiliklarini Telegram kanalga yuboradi")
    ap.add_argument("--seed", action="store_true",
                    help="post qilmay, hozirgi yangiliklarni 'yuborilgan' deb belgilaydi")
    ap.add_argument("--dry-run", action="store_true",
                    help="matnni ko'rsatadi, lekin yubormaydi va holatni o'zgartirmaydi")
    ap.add_argument("--queue", action="store_true",
                    help="data/queue.json dagi qo'lda yozilgan postlarni yuboradi")
    ap.add_argument("--limit", type=int, default=5,
                    help="bitta ishga tushishda ko'pi bilan nechta post (standart: 5)")
    args = ap.parse_args()

    if args.queue:
        return run_queue(args)

    try:
        page = fetch(SOURCE_URL)
    except Exception as e:  # noqa: BLE001 - tarmoq xatosini bildirib chiqamiz
        print(f"XATO: Konami sahifasini ocholmadim: {e}", file=sys.stderr)
        return 1

    items = parse_news(page)
    if not items:
        print("XATO: sahifadan birorta yangilik topilmadi — sahifa tuzilishi o'zgargan bo'lishi mumkin",
              file=sys.stderr)
        return 1
    print(f"Sahifada {len(items)} ta yangilik topildi.")

    state = load_state()
    posted = set(state["posted"])
    keys = set(state.get("keys", []))

    # ID bo'yicha ham, sarlavha+sana bo'yicha ham yangi bo'lganlari
    fresh, batch_keys = [], set()
    for item in items:
        k = dup_key(item)
        if item["id"] in posted or k in keys:
            continue
        if k in batch_keys:
            # shu ishga tushishdagi egizagi: ID ni belgilab qo'yamiz, lekin qayta post qilmaymiz
            for f in fresh:
                if dup_key(f) == k:
                    f["alias_ids"].append(item["id"])
                    break
            continue
        batch_keys.add(k)
        item["alias_ids"] = []
        fresh.append(item)

    # eskisidan yangisiga qarab yuboriladi, kanalda xronologik ko'rinsin
    fresh.sort(key=sort_key)

    if not fresh:
        print("Yangi narsa yo'q.")
        return 0

    if args.seed:
        state["posted"] = sorted(posted | {i["id"] for i in items})
        state["keys"] = sorted(keys | {dup_key(i) for i in items})
        save_state(state)
        print(f"Belgilab qo'yildi: {len(items)} ta yangilik (hech narsa yuborilmadi).")
        return 0

    channel = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()

    if args.dry_run:
        for item in fresh[: args.limit]:
            print("-" * 50)
            print(build_message(item, channel))
        print("-" * 50)
        print(f"({len(fresh)} ta yangi, dry-run — hech narsa yuborilmadi)")
        return 0

    if not token or not channel:
        print("XATO: TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID sozlanmagan", file=sys.stderr)
        return 1

    sent = 0
    for item in fresh[: args.limit]:
        ok, info = send(token, channel, build_message(item, channel))
        if not ok:
            print(f"XATO: {item['id']} yuborilmadi — {info}", file=sys.stderr)
            break  # holatni saqlab, keyingi safar qayta urinamiz
        print(f"Yuborildi: {item['id']} — {item['title']}")
        posted.add(item["id"])
        posted.update(item.get("alias_ids", []))
        keys.add(dup_key(item))
        sent += 1
        time.sleep(3)  # Telegram cheklovidan oshmaslik uchun

    state["posted"] = sorted(posted)
    state["keys"] = sorted(keys)
    save_state(state)
    print(f"Jami yuborildi: {sent} ta.")
    return 0 if sent == len(fresh[: args.limit]) else 1


if __name__ == "__main__":
    sys.exit(main())
