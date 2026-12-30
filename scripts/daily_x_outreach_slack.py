#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Daily X Outreach Candidate Notifier to Slack for @PoliSide_jp.
- Sends up to 5 non-incumbent rookie candidates per day (08:00 JST via GitHub Actions).
- Priority: Tier 1 (independent rookies) -> Tier 2 (party-affiliated rookies). Incumbents excluded.
- Designed for manual review/follow/like from @PoliSide_jp (zero automation risk).
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES_PATH = os.path.join(BASE_DIR, "insight", "data", "x_outreach_candidates.json")
HISTORY_PATH = os.path.join(BASE_DIR, "insight", "data", "x_outreach_history.json")
BATCH_SIZE = 15

TIER_LABEL = {
    "tier1_independent": "🥇 無所属・新人",
    "tier2_party_rookie": "🥈 政党所属・新人",
}


def load_json(path: str, default):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def select_batch(candidates: list, history: list, batch_size: int = BATCH_SIZE):
    sent_handles = {h.get("handle", "").lower() for h in history}
    unseen = [c for c in candidates if c.get("handle", "").lower() not in sent_handles]
    tier_order = {"tier1_independent": 0, "tier2_party_rookie": 1}
    unseen.sort(key=lambda c: tier_order.get(c.get("tier", ""), 9))
    batch = unseen[:batch_size]
    remaining = max(0, len(unseen) - len(batch))
    return batch, remaining


def send_slack(webhook_url: str, batch: list, remaining: int, date_str: str):
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"🎯 今日のX＆Threads フォロー候補（{len(batch)}名｜{date_str}）",
                "emoji": True,
            },
        },
        {
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"*対象:* 現職除外・これから立候補予定の新人のみ（無所属最優先）　|　*本日:* {len(batch)}名　|　*残り未通知:* {remaining}名",
                }
            ],
        },
        {"type": "divider"},
    ]

    for idx, c in enumerate(batch, 1):
        tier_txt = TIER_LABEL.get(c.get("tier", ""), "新人")
        links = f"<{c['x_url']}|X ({c['handle']}) ↗>"
        if c.get("instagram_handle"):
            ig = c["instagram_handle"].lstrip("@")
            links += f"　|　<https://www.threads.net/@{ig}|Threads ↗>　|　<https://www.instagram.com/{ig}|Insta ↗>"
        if c.get("go2senkyo_url"):
            links += f"　|　<{c['go2senkyo_url']}|選挙ドットコム ↗>"
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"*{idx}. {c['name']}*（{c['party']}）　`{tier_txt}`\n"
                    f"📍 {c['area']}\n"
                    f"📝 {c['note']}\n"
                    f"🔗 {links}"
                ),
            },
        })

    blocks.append({"type": "divider"})
    footer_lines = [
        "💡 *運用目安（手動・凍結防止）:* フォローしない人は飛ばしてOKです。Xは `@PoliSide_jp`、Threadsは `@takano_shinagawacity` から無理のない範囲でフォロー＆いいねしてください（1日フォロー10名・いいね30件目安）。"
    ]
    if remaining <= 15:
        footer_lines.append("⚠️ *残りリストが少なくなりました。追加リサーチで補充してください！*")

    blocks.append({
        "type": "context",
        "elements": [{"type": "mrkdwn", "text": "\n".join(footer_lines)}],
    })

    fallback_text = f"🎯 今日のX＆Threads フォロー候補（{len(batch)}名｜{date_str}）: " + ", ".join(
        f"{c['name']}({c['handle']})" for c in batch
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
    print(f"[SUCCESS] Sent Slack outreach list ({len(batch)} candidates, remaining={remaining})")


def main():
    dry_run = "--dry-run" in sys.argv
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
    now_jst = datetime.now(JST)
    date_str = now_jst.strftime("%Y/%m/%d")
    today_prefix = now_jst.strftime("%Y-%m-%d")

    candidates = load_json(CANDIDATES_PATH, [])
    history = load_json(HISTORY_PATH, [])

    force_send = os.environ.get("FORCE_SEND", "").strip() == "1"
    if not dry_run and not force_send:
        already_today = [h for h in history if str(h.get("sent_at", "")).startswith(today_prefix)]
        if already_today:
            print(f"[SKIP] Already sent outreach list today ({today_prefix} JST). Set FORCE_SEND=1 to override.")
            return

    batch, remaining = select_batch(candidates, history, BATCH_SIZE)
    if not batch:
        print("[INFO] All outreach candidates have been notified. Please add new candidates.")
        return

    print(f"[INFO] Selected {len(batch)} candidates (remaining={remaining}):")
    for idx, c in enumerate(batch, 1):
        print(f"  {idx}. [{c['tier']}] {c['name']} ({c['party']}) {c['handle']} | {c['area']}")
        print(f"     {c['x_url']} | {c['note']}")

    if dry_run:
        if remaining <= 15:
            print("[WARN] Remaining list is low (<= 15). Please replenish.")
        return

    if not webhook_url:
        print("[ERROR] SLACK_WEBHOOK_URL is not set in environment / GitHub Secrets.", file=sys.stderr)
        sys.exit(1)

    send_slack(webhook_url, batch, remaining, date_str)

    for c in batch:
        history.append({
            "handle": c["handle"],
            "name": c["name"],
            "tier": c["tier"],
            "sent_at": now_jst.isoformat(),
        })
    save_json(HISTORY_PATH, history)


if __name__ == "__main__":
    main()
