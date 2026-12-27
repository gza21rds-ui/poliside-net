#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daily X (Twitter) Post Draft Generator & Slack Notifier for PoliSide Ecosystem.
- Runs in GitHub Actions every morning (07:45 JST) at $0 cost.
- Days 1-7: Delivers the curated, 140-char-verified initial week posts in order.
- Day 8+: Automatically rotates across PoliSide articles (including daily auto-published posts),
  PoliStep guides, and PoliDash guides, prioritizing newly published unseen articles.
- Generates crisp <= 272-weight (140 JP chars) parent post (no external URL) + UTM reply via Gemini API
  with strict X weight validation & safe deterministic fallback.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLES_PATH = os.path.join(BASE_DIR, "insight", "data", "articles.json")
QUEUE_PATH = os.path.join(BASE_DIR, "insight", "data", "x_post_queue.json")
HISTORY_PATH = os.path.join(BASE_DIR, "insight", "data", "x_post_history.json")

MAX_X_WEIGHT = 276  # Official X free cap is 280; leave 4-weight safety buffer


def x_weight(text: str) -> int:
    """Calculate X (Twitter) character weight (ASCII/newline=1, CJK/emoji=2, URL=23)."""
    normalized = re.sub(r"https?://\S+", "x" * 23, text)
    weight = 0
    for ch in normalized:
        weight += 1 if ord(ch) <= 0x7F else 2
    return weight


def trim_to_x_weight(text: str, max_weight: int = MAX_X_WEIGHT, suffix: str = "…\n\n続きはリプ欄👇") -> str:
    """Safely trim text so total X weight never exceeds max_weight."""
    if x_weight(text) <= max_weight:
        return text
    budget = max_weight - x_weight(suffix)
    out = []
    cur = 0
    for ch in text:
        w = 1 if ord(ch) <= 0x7F else 2
        if cur + w > budget:
            break
        out.append(ch)
        cur += w
    return "".join(out).rstrip("、。・ \n") + suffix


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_x_utm(url: str, campaign: str) -> str:
    sep = "&" if "?" in url else "?"
    safe_campaign = re.sub(r"[^a-zA-Z0-9_\-]", "_", campaign)[:50]
    return f"{url}{sep}utm_source=x&utm_medium=organic_social&utm_campaign={safe_campaign}&utm_content=reply_link"


def generate_post_with_gemini(item: dict) -> str:
    """Generate a high-retention Japanese X parent post (<=270 weight, no URL) using Gemini API."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    title = item["title"]
    lead = item.get("lead", "")
    product = item.get("product", "PoliSide")

    if api_key:
        prompt = (
            "あなたは2019年に27歳で無所属出馬し38票差で落選した経験を持つ、高野ヨウスケの個人Xアカウント（@takano_yosuke）の投稿作成パートナーです。\n"
            "現在は政治活動DXの5サービス（PoliStart・PoliStep・PoliDash・PoliReport・PoliSide）を2027年統一地方選まで無料開放中です。\n"
            "以下の記事をもとに、2026年のXで伸びやすい「個人アカウントの一人称リアル投稿」を1本だけ作成してください。\n\n"
            "【2026年Xで伸びる絶対条件】\n"
            "- X無料アカウントの文字数上限（全角130文字以内・改行込みで厳密に260ウェイト以内）に収めること。\n"
            "- 冒頭1〜2行に読者の手が止まる「実体験・本音・具体的な数字」フックを置くこと。\n"
            "- 企業公式っぽい硬い口調・宣伝臭を消し、後でブックマークしたくなる具体ポイントを3行程度でまとめること。\n"
            "- 最後に会話（リプライ）が生まれる自然な一言の問いかけを入れ、「（詳細はリプ欄👇）」等で締めること。\n"
            "- URLとハッシュタグ（#）は絶対に含めないこと。\n"
            "- 本業（LINEヤフー等）の社名・特定政党への偏りは絶対に含めないこと。\n"
            "- 出力はポスト本文のみ（前置き・解説・引用符・マークダウン記号なし）。\n\n"
            f"関連プロダクト: {product}\n"
            f"記事タイトル: {title}\n"
            f"記事概要: {lead}\n"
        )
        for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
            try:
                endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                gen_cfg = {"temperature": 0.65, "maxOutputTokens": 800}
                if model.startswith("gemini-2.5"):
                    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                payload = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": gen_cfg,
                }).encode("utf-8")
                req = urllib.request.Request(
                    endpoint,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                candidate = res["candidates"][0]["content"]["parts"][0]["text"].strip()
                # Strip any accidental markdown fences or URLs
                candidate = re.sub(r"^```[a-z]*\n?|```$", "", candidate).strip()
                candidate = re.sub(r"https?://\S+", "", candidate).strip()
                if 80 <= x_weight(candidate) <= MAX_X_WEIGHT:
                    return candidate
                if x_weight(candidate) > MAX_X_WEIGHT:
                    return trim_to_x_weight(candidate)
            except Exception as exc:
                print(f"[WARN] Gemini ({model}) failed: {exc}")

    # Deterministic fallback (always <= 276 weight)
    short_title = title.split("｜")[0].strip()
    body = f"【{product} 選挙・政治活動DXノウハウ】\n{short_title}\n\n{lead}\n\n実践ガイドはリプ欄👇"
    return trim_to_x_weight(body)


def fetch_remote_polistep_guides() -> list:
    """Fetch latest auto-published PoliStep guides from GitHub main branch so newly generated guides are promoted automatically."""
    url = "https://raw.githubusercontent.com/gza21rds-ui/polistep/main/src/data/polistepGuides.json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PoliSideXNotifier/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out = []
        for g in data:
            slug = g.get("slug")
            if not slug:
                continue
            raw_pub = str(g.get("published_at") or "2026-12-01")
            pub_iso = raw_pub if "T" in raw_pub else f"{raw_pub}T09:00:00+09:00"
            out.append({
                "id": f"polistep:{slug}",
                "product": "PoliStep",
                "title": g.get("title", ""),
                "lead": g.get("description", ""),
                "url": f"https://polistep.jp/guides/{slug}",
                "published_at": pub_iso,
            })
        return out
    except Exception as exc:
        print(f"[INFO] Remote PoliStep guides fetch skipped ({exc}); using local queue.")
        return []


def select_next_post(queue_data: dict, articles: list, history: list) -> dict:
    sent_map = {}
    for h in history:
        sent_map[h["id"]] = h.get("sent_at", "")

    # 1. Initial curated sequence first (Day 0 launch video + Days 1-7 + 0-yen campaign)
    for entry in queue_data.get("initial_week", []):
        if entry["id"] not in sent_map:
            return {
                "id": entry["id"],
                "label": entry["label"],
                "product": entry["product"],
                "account": entry.get(
                    "account",
                    "👤 個人（@takano_yosuke）で投稿 ／ 🏢 公式（@PoliSide_jp）からは引用・リポスト推奨",
                ),
                "parent": trim_to_x_weight(entry["parent"]),
                "reply": entry["reply"],
                "source": "initial_week",
            }

    # 2. Build PoliStep-first pool (80% PoliStep = 4 of every 5 days, 20% PoliSide/PoliDash)
    polistep_pool = []
    other_pool = []
    seen_ps = set()

    for g in fetch_remote_polistep_guides():
        if g["id"] not in seen_ps:
            polistep_pool.append(g)
            seen_ps.add(g["id"])

    for g in queue_data.get("sister_guides", []):
        item = {
            "id": g["id"],
            "product": g.get("product", "PoliSide"),
            "title": g["title"],
            "lead": g.get("lead", ""),
            "url": g["url"],
            "published_at": "2026-12-01T00:00:00+09:00",
        }
        if item["product"] == "PoliStep":
            if item["id"] not in seen_ps:
                polistep_pool.append(item)
                seen_ps.add(item["id"])
        else:
            other_pool.append(item)

    for art in articles:
        slug = art.get("slug")
        if not slug:
            continue
        other_pool.append({
            "id": f"poliside:{slug}",
            "product": art.get("primary_product", "PoliSide"),
            "title": art["title"],
            "lead": art.get("lead", ""),
            "url": f"https://poliside.net/insight/posts/{slug}",
            "published_at": art.get("published_at", ""),
        })

    # Balanced 50:50 rotation between PoliStep and PoliSide/PoliStart/PoliDash/PoliReport SEO pool
    is_other_slot = (len(history) % 2 == 1) and len(other_pool) > 0
    active_pool = other_pool if is_other_slot else (polistep_pool or other_pool)

    unseen = [p for p in active_pool if p["id"] not in sent_map]
    if unseen:
        unseen.sort(key=lambda x: x.get("published_at", ""), reverse=True)
        chosen = unseen[0]
    else:
        active_pool.sort(key=lambda x: sent_map.get(x["id"], ""))
        chosen = active_pool[0]

    parent_text = generate_post_with_gemini(chosen)
    short_title = chosen["title"].split("｜")[0].strip()
    utm_url = add_x_utm(chosen["url"], chosen["id"].replace(":", "_"))
    reply_text = f"▼ {short_title}\n{utm_url}"
    if x_weight(reply_text) > MAX_X_WEIGHT:
        reply_text = f"▼ 詳しい実践ガイドはこちら\n{utm_url}"

    return {
        "id": chosen["id"],
        "label": f"{chosen['product']}｜{short_title[:28]}",
        "product": chosen["product"],
        "account": "👤 個人（@takano_yosuke）で投稿 ／ 🏢 公式（@PoliSide_jp）からは引用・リポスト推奨",
        "parent": parent_text,
        "reply": reply_text,
        "source": "auto_rotation_5services_balanced",
    }


def send_slack(webhook_url: str, post: dict, date_str: str):
    p_weight = x_weight(post["parent"])
    r_weight = x_weight(post["reply"])
    account_note = post.get(
        "account",
        "👤 個人（@takano_yosuke）で投稿 ／ 🏢 公式（@PoliSide_jp）からは引用・リポスト推奨",
    )

    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"🐦 今日のX投稿ネタ（{date_str}）",
                "emoji": True,
            },
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"*テーマ:* {post['label']}\n*投稿先:* {account_note}\n*文字数:* 親ポスト {p_weight}/280　|　リプライ {r_weight}/280",
                }
            ],
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*【① 親ポスト（そのままコピーして投稿）】*",
            },
        },
        {
            "type": "section",
            "text": {
                "type": "plain_text",
                "text": post["parent"],
                "emoji": True,
            },
        },
        {"type": "divider"},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*【② リプライ（親ポストの返信欄に貼る・UTM計測付き）】*",
            },
        },
        {
            "type": "section",
            "text": {
                "type": "plain_text",
                "text": post["reply"],
                "emoji": True,
            },
        },
        {"type": "divider"},
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "💡 投稿時間：朝 7:30〜8:30 または 夜 20:00〜21:30　|　💬 リプライがついたら必ず返信すると伸びます　|　<https://x.com/compose/post|Xの投稿画面を開く ↗>",
                }
            ],
        },
    ]

    fallback_text = (
        f"🐦 今日のX投稿ネタ（{date_str}）: {post['label']}\n\n"
        f"【① 親ポスト】\n{post['parent']}\n\n"
        f"【② リプライ】\n{post['reply']}"
    )

    payload = json.dumps({"text": fallback_text, "blocks": blocks}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8", errors="ignore")
        if resp.status >= 300:
            raise RuntimeError(f"Slack returned HTTP {resp.status}: {body}")
    print(f"[SUCCESS] Sent Slack notification for '{post['id']}' (parent={p_weight}/280, reply={r_weight}/280)")


def main():
    dry_run = "--dry-run" in sys.argv
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
    now_jst = datetime.now(JST)
    date_str = now_jst.strftime("%Y/%m/%d")

    queue_data = load_json(QUEUE_PATH, {"initial_week": [], "sister_guides": []})
    articles = load_json(ARTICLES_PATH, [])
    history = load_json(HISTORY_PATH, [])

    # 同日（JST）の重複送信ガード（cron遅延や誤った連続実行での二重消費を防止）
    today_prefix = now_jst.strftime("%Y-%m-%d")
    force_send = os.environ.get("FORCE_SEND", "").strip() == "1"
    if not dry_run and not force_send:
        already_today = [h for h in history if str(h.get("sent_at", "")).startswith(today_prefix)]
        if already_today:
            print(f"[SKIP] Already sent today ({today_prefix} JST): {already_today[-1].get('id')}. Set FORCE_SEND=1 to override.")
            return

    post = select_next_post(queue_data, articles, history)
    print(f"[INFO] Selected post: {post['id']} ({post['label']})")
    print(f"[INFO] Parent weight: {x_weight(post['parent'])}/280 | Reply weight: {x_weight(post['reply'])}/280")

    if dry_run:
        print("\n--- PARENT ---\n" + post["parent"])
        print("\n--- REPLY ---\n" + post["reply"])
        return

    if not webhook_url:
        print("[ERROR] SLACK_WEBHOOK_URL is not set in environment / GitHub Secrets.", file=sys.stderr)
        sys.exit(1)

    send_slack(webhook_url, post, date_str)

    # Record history so next run picks the following item without duplicates
    history = [h for h in history if h.get("id") != post["id"]]
    history.append({
        "id": post["id"],
        "label": post["label"],
        "sent_at": now_jst.isoformat(),
        "parent_weight": x_weight(post["parent"]),
    })
    save_json(HISTORY_PATH, history)


if __name__ == "__main__":
    main()
