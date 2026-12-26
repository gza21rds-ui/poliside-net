#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cloud Daily Publisher for GitHub Actions (Runs in the cloud even when Mac is closed/off).
Picks the next pending topic from insight/data/topic_queue.json, loads its vetted draft from
insight/drafts/<id>.json (or builds a compliant structured article), and invokes publish_article.py.
"""

import base64
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

JST = timezone(timedelta(hours=9))
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLES_JSON_PATH = os.path.join(BASE_DIR, "insight", "data", "articles.json")
TOPIC_QUEUE_PATH = os.path.join(BASE_DIR, "insight", "data", "topic_queue.json")
DRAFTS_DIR = os.path.join(BASE_DIR, "insight", "drafts")
IMAGES_INSIGHT_DIR = os.path.join(BASE_DIR, "images", "insight")
PUBLISH_SCRIPT = os.path.join(BASE_DIR, "scripts", "publish_article.py")


def resolve_or_generate_thumbnail(topic):
    """Use per-article 16:9 thumbnail if present; optionally generate via Imagen API if GEMINI_API_KEY is set."""
    slug = topic["slug"]
    local_jpg = os.path.join(IMAGES_INSIGHT_DIR, f"{slug}.jpg")
    if os.path.exists(local_jpg):
        return f"/images/insight/{slug}.jpg"

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        prompt = (
            "16:9 widescreen gentle, warm contemporary Japanese magazine editorial illustration "
            "(soft-lined, airy daylight, sunlit cafe or lounge atmosphere), featuring fresh-faced "
            "approachable 30s Japanese adults in relaxed smart-casual attire (soft unstructured navy "
            "jacket over white tee or clean knit sweater, NO stiff corporate suit, NO tie, NO election sash, "
            "ZERO facial wrinkles). Color palette: sky blue (#0EA5E9), coral orange (#F97316), "
            "slate navy (#1E293B), airy off-white (#F8FAFC). Strictly zero text, no letters, no watermarks, "
            f"safe 80% central framing. Theme: {topic.get('title', slug)} ({topic.get('category', '選挙')})."
        )
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict?key={api_key}"
            payload = json.dumps({
                "instances": [{"prompt": prompt}],
                "parameters": {"sampleCount": 1, "aspectRatio": "16:9", "outputOptions": {"mimeType": "image/jpeg"}}
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            b64 = data["predictions"][0]["bytesBase64Encoded"]
            os.makedirs(IMAGES_INSIGHT_DIR, exist_ok=True)
            with open(local_jpg, "wb") as img_f:
                img_f.write(base64.b64decode(b64))
            print(f"[INFO] Generated 16:9 thumbnail via Gemini Imagen API: {local_jpg}")
            return f"/images/insight/{slug}.jpg"
        except Exception as exc:
            print(f"[WARN] Thumbnail generation skipped/failed ({exc}); falling back to topic thumbnail.")

    fallback = topic.get("thumbnail", "/images/insight/political_mindset.jpg")
    fallback_abs = os.path.join(BASE_DIR, fallback.lstrip("/"))
    if os.path.exists(fallback_abs):
        return fallback
    return "/images/insight/political_mindset.jpg"


def generate_article_with_gemini(topic, published_at):
    """Generate a unique, high-value SEO/AEO article via Gemini API when no vetted draft JSON exists."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    title = topic["title"]
    category = topic.get("category", "選挙")
    primary_product = topic.get("primary_product", "PoliSide")
    aeo_q = topic.get("aeo_question", f"{title}のポイントは何ですか？")
    keywords = ", ".join(topic.get("target_keywords", ["地方選挙", "PoliSide", "PoliStep"]))

    prompt = f"""あなたは若手政治家・地方選挙の新人候補者向け支援メディア「PoliSide（ポリサイド）」の編集長です。
以下のテーマについて、検索意図に的確に答える具体的・実践的な記事を純粋なJSONオブジェクトのみで出力してください。

【テーマ】
- タイトル: {title}
- カテゴリ: {category}
- 関連プロダクト: {primary_product}
- 5サービス構成: PoliStart(https://polistep.jp/start 出馬手続き解説リスト) / PoliStep(https://polistep.jp/ 活動マップ・ペース管理) / PoliDash(https://polidash.jp/ ポスター掲示板AI最短ルート) / PoliReport(https://polistep.jp/report 領収書AI仕分け・様式第14号出力) / PoliSide(https://poliside.net/ 伴走支援・初期HP制作0円モニター)
- 狙いキーワード: {keywords}
- 読者の核心質問: {aeo_q}

【絶対ルール】
- 汎用的な精神論や使い回しテンプレ文は一切書かず、このテーマ固有の具体的な数字・手順・比較表・チェックリスト・失敗例を盛り込むこと。
- テーマに関連するサービス（特に PoliStart や PoliReport など）へ本文内から自然なHTMLリンク（例: `<a href="https://polistep.jp/start">PoliStart</a>`）を入れること。
- 公職選挙法・政治資金規正法の遵守（事前運動・戸別訪問禁止、最終確認は管轄の選管へ）を自然な文脈で記載すること。
- lead は 90〜120文字でこの記事固有の結論と読者ベネフィットを書くこと。
- content_html は <h2> を3〜4個、比較 <table> を1個、<ul> チェックリストを1個以上含め、本文文字数 2,200〜3,200文字程度にすること。
- 出力は純粋なJSONのみ（コードフェンス不要）。

【JSONスキーマ】
{{
  "lead": "90〜120文字のメタディスクリプション",
  "tldr": "140〜190文字の30秒要約",
  "polidash_note": "45〜65文字のPoliDash向け1行紹介",
  "polistep_note": "45〜65文字のPoliStep向け1行紹介",
  "content_html": "<p>導入...</p><h2>1. ...</h2>...",
  "faqs": [
    {{"q": "質問1", "a": "具体的な回答1"}},
    {{"q": "質問2", "a": "具体的な回答2"}},
    {{"q": "質問3", "a": "具体的な回答3"}}
  ]
}}"""

    for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            payload = json.dumps({
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.5, "responseMimeType": "application/json"},
            }).encode("utf-8")
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            parsed = json.loads(raw_text)
            html_body = parsed.get("content_html", "")
            lead = parsed.get("lead", "")
            if len(html_body) >= 1200 and "<h2" in html_body and 50 <= len(lead) <= 150:
                return {
                    "id": topic["id"],
                    "slug": topic["slug"],
                    "title": title,
                    "category": category,
                    "lead": lead,
                    "tldr": parsed.get("tldr", lead),
                    "polidash_note": parsed.get("polidash_note", f"【{category}解説】{title[:32]}"),
                    "polistep_note": parsed.get("polistep_note", f"【{category}解説】{title[:32]}"),
                    "primary_product": primary_product,
                    "target_keywords": topic.get("target_keywords", ["地方選挙", "PoliSide", "PoliStep"]),
                    "thumbnail": topic.get("thumbnail", "/images/insight/political_mindset.jpg"),
                    "published_at": published_at,
                    "content_html": html_body,
                    "faqs": parsed.get("faqs", []),
                }
        except Exception as exc:
            print(f"[WARN] Gemini article generation ({model}) failed: {exc}")
    return None


def main():
    now_jst = datetime.now(JST)
    today_str = now_jst.strftime("%Y-%m-%d")
    published_at = f"{today_str}T09:00:00+09:00"

    # 1. Check if today's article is already published (prevents duplicate run on same day)
    if os.path.exists(ARTICLES_JSON_PATH):
        with open(ARTICLES_JSON_PATH, "r", encoding="utf-8") as f:
            articles = json.load(f)
        for art in articles:
            if art.get("published_at", "")[:10] == today_str:
                print(f"[INFO] Article for {today_str} already published ({art.get('slug')}). Nothing to do.")
                return

    # 2. Find first pending topic in topic_queue.json
    if not os.path.exists(TOPIC_QUEUE_PATH):
        print("[ERROR] topic_queue.json not found.")
        sys.exit(1)

    with open(TOPIC_QUEUE_PATH, "r", encoding="utf-8") as f:
        queue = json.load(f)

    next_topic = None
    for item in queue:
        if item.get("status") == "pending":
            next_topic = item
            break

    if not next_topic:
        print("[INFO] No pending topics remaining in topic_queue.json.")
        return

    topic_id = next_topic["id"]
    draft_path = os.path.join(DRAFTS_DIR, f"{topic_id}.json")

    if os.path.exists(draft_path):
        print(f"[INFO] Loading pre-vetted draft: {draft_path}")
        with open(draft_path, "r", encoding="utf-8") as f:
            article_data = json.load(f)
        article_data["published_at"] = published_at
    else:
        print(f"[INFO] Draft not found for {topic_id}; attempting Gemini API generation...")
        article_data = generate_article_with_gemini(next_topic, published_at)
        if not article_data:
            print(f"[SKIP] Skipping publish for {topic_id} to avoid low-quality boilerplate fallback. Add insight/drafts/{topic_id}.json or configure GEMINI_API_KEY.")
            return

    article_data["thumbnail"] = resolve_or_generate_thumbnail(next_topic)

    tmp_json = "/tmp/cloud_daily_article.json"
    with open(tmp_json, "w", encoding="utf-8") as f:
        json.dump(article_data, f, ensure_ascii=False, indent=2)

    subprocess.run([sys.executable, PUBLISH_SCRIPT, tmp_json], check=True)
    print(f"[SUCCESS] Published {topic_id} ({article_data['slug']}) for {today_str}")


if __name__ == "__main__":
    main()
