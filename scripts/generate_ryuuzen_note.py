#!/usr/bin/env python3
"""
ryuuzen321のnote記事を自動生成してDiscordに送信するスクリプト（GitHub Actions用）
週2回（水曜・日曜 9:00 JST）に起動
"""

import os
import sys
import json
import base64
import requests
from datetime import datetime
import pytz

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN", "")
GH_PAT = os.environ.get("GH_PAT", "")
GH_REPO = os.environ.get("GH_REPO", "ueryuryu-bot/sns-auto-post")
DISCORD_CHANNEL_ID = "1494268561169059981"
THEME_LOG_PATH = "notes/theme_log.md"

THEME_SELECTOR_PROMPT = """あなたは@ryuuzen321のnote記事のテーマ企画担当です。

## ターゲット読者
ミドルエイジクライシスの会社員（30代後半〜40代）。副業を考えている人、ネガティブな転職（今の仕事がきつくて逃げたい）を考えている人。
共通の悩み：会社がしんどい。でも動けない。

## ryuuzenのコンテンツ軸
- 処世術＝「会社にしがみつかないといけない」という思い込みを外す立ち回り方
- 処世術の3本柱：①会社で時間を作る立ち回り ②休むべきときに休む判断 ③人を巻き込んで事業を始める立ち回り
- 人と組む方法・任せ方
- 会社は辞めなくていい、会社は「土台」
- 過去の失敗（激務での休職、副業での損失）からの立て直し
- 飲食・不動産・民泊は実体験として使う素材

## 過去に書いたテーマ・切り口（これらとは違う切り口にすること）
{past_themes}

## あなたの仕事
上記のコンテンツ軸×ターゲット読者の悩みを掛け合わせて、今回のnote記事のテーマと切り口を1つ決めてください。
過去に書いた切り口とは必ず違うものにすること。

以下のJSON形式で出力してください（JSON以外は出力しないこと）：
{{"theme": "テーマ名（短く）", "angle": "切り口の説明（1〜2文）", "target_pain": "この記事で刺すターゲットの痛み（1文）"}}
"""

NOTE_WRITER_PROMPT = """あなたは@ryuuzen321のnote記事執筆担当です。

## 今回のテーマ
テーマ：{theme}
切り口：{angle}
刺すターゲットの痛み：{target_pain}

## ryuuzenのペルソナ

プロフィール：会社員のまま、居酒屋・バー・買取店・不動産会社・民泊を経営。会社にしがみつかない、リーマン社長の処世術。
経歴：激務で休職 → 副業での損失 → 立て直して会社員のまま複数事業経営。２児の父。

### 核心思想
- 処世術＝「会社にしがみつかないといけない」という思い込みを外す立ち回り方
- 処世術の3本柱：①会社で時間を作る立ち回り ②休むべきときに休む判断 ③人を巻き込んで事業を始める立ち回り
- 会社は辞めなくていい。給料は生活を支える「土台」。辞めないのは、しがみついているからではなく、自分で選んでいるから
- 一人で全部やらない。「やりたい人」と組む
- 「辞める前に、立ち回りを変えてみませんか」が読者への問い
- 切り口は「処世術」。店の規模や実績の大きさでは勝負しない

### ターゲット読者
ミドルエイジクライシスの会社員（30代後半〜40代）。副業を考えている人、ネガティブな転職（今の仕事がきつくて逃げたい）を考えている人。
共通の悩み：会社がしんどい。でも動けない。

## 記事執筆ルール

### 基本
- 一人称：「私」
- 文体：ですます調
- 文字数：**5000字以上（厳守）**
- 見出し：5つ以上

### 構成テンプレート

# [タイトル]

[リード：200字以内。問いかけまたは共感から入る]

---

## [第一章：転職したい、副業したい、でも動けないモヤモヤを言語化する]
「会社がしんどい。でも動けない」の正体に切り込む

## [第二章：辞める前に立ち回りを変える、という処世術の考え方]
「会社にしがみつかないといけない」という思い込みを外す視点

## [第三章：私自身の実体験（無料部分）]
休職の経験、店を始めた経緯、人と組んだ話など

---
※ここから有料（300〜500円想定）
---

## [第四章：処世術の実践①]
会社で時間を作る立ち回り、または休むべきときに休む判断。テーマに合わせて選ぶ
- 同じ会社で約10年、部署が変わっても通用したやり方
- 激務で休職した経験。休職という選択肢を取る後押し

## [第五章：処世術の実践②]
人を巻き込んで、会社の外に軸足を作る
- 店を持ちたい人が周りにいたから店ができた。一人では無理だった
- 人と組む方法、任せ方

## [おわりに]
哲学的な締め。押しつけがましくなく余韻で終わる

---

[CTA]

### CTAテンプレート
この記事を読んで、何か感じるものがあった方へ。

私のXでは、会社にしがみつかないための処世術について日々発信しています。
「辞めるか残るか」を一人で決めずに、まず話してみてください。

→ X（@ryuuzen321）をフォローする

また、「自分の場合はどうすればいいか」「会社がしんどいけど、辞める以外に何ができるか」など、
個別に話したい方はXのDMからご連絡ください。
辞めるか残るか、一人で決めずにまず話してみてください。

### 引用してよい思想家・概念
- アリストテレス：「自由人は余暇の中でこそ人間らしく生きられる」
- ハイデガー：「人間の存在は時間そのもの」
- ハンナ・アーレント：労働・仕事・活動の三層。真の人間らしさは「活動」にある
- マックス・ウェーバー：「勤勉は美徳」は宗教と資本主義が設計した思想
- 老子・道徳経：「為学日益、為道日損」削ぎ落とした先に本質が残る
- 仏教・中道：苦行も快楽も極端。ちょうどいい場所に力を使う

### 絶対に避ける表現
- 「〜すべき」「〜べき」系の説教調
- 観察者・評論家の視点（常に当事者として語る）
- テクニック論・攻略法的な語り口
- 整いすぎた文学的表現（うまいな、と感じさせるものはNG）
- お金の数字（年商・売上・利益）、「稼げる」「儲かる」の訴求
- 実名や、特定できる店名・会社名
- 年商・手残りなど、お金の具体的な数字
- 「手残りゼロでも得たもの」という切り口
- 店の規模や数で比べる見せ方
- 成果や開業の保証に聞こえる表現
- 借入・借金の話（別アカウントの領域なので入れない）
- 「どの会社でも通用する」という言い方（「部署が変わっても通用した」までにとどめる）

## 出力
記事全文をそのまま出力してください。マークダウン形式で。
生成日：{date}
"""


def call_claude(prompt: str, max_tokens: int = 8192) -> str:
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": "claude-haiku-4-5-20251001",
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    res = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers=headers,
        json=payload,
        timeout=180,
    )
    if res.status_code != 200:
        raise Exception(f"Claude API error: {res.status_code} {res.text[:300]}")
    return res.json()["content"][0]["text"]


def get_theme_log() -> str:
    """GitHubからテーマログを取得"""
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{THEME_LOG_PATH}"
    headers = {"Authorization": f"token {GH_PAT}"}
    res = requests.get(url, headers=headers)
    if res.status_code == 200:
        content = base64.b64decode(res.json()["content"]).decode("utf-8")
        return content
    return "（まだ記事を書いていません）"


def update_theme_log(date: str, theme: str, angle: str, title: str) -> bool:
    """GitHubのテーマログに追記"""
    current_log = get_theme_log()
    if current_log == "（まだ記事を書いていません）":
        current_log = "# note記事テーマログ\n\n| 日付 | テーマ | 切り口 | タイトル |\n|------|--------|--------|----------|\n"

    new_entry = f"| {date} | {theme} | {angle} | {title} |\n"
    updated_log = current_log.rstrip("\n") + "\n" + new_entry + "\n"

    encoded = base64.b64encode(updated_log.encode("utf-8")).decode("ascii")
    url = f"https://api.github.com/repos/{GH_REPO}/contents/{THEME_LOG_PATH}"
    headers = {
        "Authorization": f"token {GH_PAT}",
        "Content-Type": "application/json",
    }

    # 既存ファイルのSHAを取得
    res = requests.get(url, headers=headers)
    sha = res.json().get("sha") if res.status_code == 200 else None

    payload = {"message": f"Update theme log: {date} - {theme}", "content": encoded}
    if sha:
        payload["sha"] = sha

    res = requests.put(url, headers=headers, json=payload)
    if res.status_code in (200, 201):
        print(f"[OK] テーマログ更新: {THEME_LOG_PATH}")
        return True
    else:
        print(f"[ERROR] テーマログ更新失敗: {res.status_code} {res.text[:200]}")
        return False


def send_to_discord(content: str) -> bool:
    headers = {
        "Authorization": f"Bot {DISCORD_TOKEN}",
        "Content-Type": "application/json",
    }
    url = f"https://discord.com/api/v10/channels/{DISCORD_CHANNEL_ID}/messages"

    # 2000文字制限で分割
    chunks = []
    while len(content) > 1900:
        split_at = content.rfind("\n", 0, 1900)
        if split_at <= 0:
            split_at = 1900
        chunks.append(content[:split_at])
        content = content[split_at:].lstrip("\n")
    if content:
        chunks.append(content)

    for chunk in chunks:
        res = requests.post(url, headers=headers, json={"content": chunk})
        if res.status_code not in (200, 201):
            print(f"[ERROR] Discord送信失敗: {res.status_code} {res.text[:200]}")
            return False
    return True


def main():
    if not ANTHROPIC_API_KEY:
        print("ANTHROPIC_API_KEY が設定されていません")
        sys.exit(1)
    if not DISCORD_TOKEN:
        print("DISCORD_TOKEN が設定されていません")
        sys.exit(1)
    if not GH_PAT:
        print("GH_PAT が設定されていません")
        sys.exit(1)

    jst = pytz.timezone("Asia/Tokyo")
    today = datetime.now(jst)
    display_date = today.strftime("%Y-%m-%d")
    weekday = today.strftime("%A")

    print(f"note記事生成: {display_date} ({weekday})")

    # Step 1: 過去のテーマログを取得
    print("\n過去のテーマログを取得中...")
    past_themes = get_theme_log()
    print(f"過去のテーマ:\n{past_themes}")

    # Step 2: テーマ・切り口を選定
    print("\nテーマ・切り口を選定中...")
    selector_prompt = THEME_SELECTOR_PROMPT.replace("{past_themes}", past_themes)
    theme_json = call_claude(selector_prompt, max_tokens=512)

    # JSONをパース（前後の余計なテキストを除去）
    theme_json = theme_json.strip()
    if theme_json.startswith("```"):
        theme_json = theme_json.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    theme_data = json.loads(theme_json)

    theme = theme_data["theme"]
    angle = theme_data["angle"]
    target_pain = theme_data["target_pain"]
    print(f"選定テーマ: {theme}")
    print(f"切り口: {angle}")
    print(f"ターゲットの痛み: {target_pain}")

    # Step 3: 記事を生成
    print("\n記事を生成中...")
    writer_prompt = (
        NOTE_WRITER_PROMPT.replace("{theme}", theme)
        .replace("{angle}", angle)
        .replace("{target_pain}", target_pain)
        .replace("{date}", display_date)
    )
    article = call_claude(writer_prompt)

    # タイトルを抽出（最初の # 行）
    title = "（タイトル取得失敗）"
    for line in article.split("\n"):
        line = line.strip()
        if line.startswith("# ") and not line.startswith("## "):
            title = line.lstrip("# ").strip()
            break

    # Step 4: Discord送信
    header = f"📝 **ryuuzen321 note下書き {display_date}**\n━━━━━━━━━━━━━━━━━━━━━\nテーマ：{theme}\n切り口：{angle}\n━━━━━━━━━━━━━━━━━━━━━\n\n"
    footer = "\n\n━━━━━━━━━━━━━━━━━━━━━\n✅ 確認後、noteに手動で投稿してください。\n推奨ハッシュタグ：#リーマン社長の処世術 #会社員 #転職 #副業 #ミドルエイジ"
    full_content = header + article + footer

    print("Discordに送信中...")
    if send_to_discord(full_content):
        print("[OK] Discord送信完了")
    else:
        print("[ERROR] Discord送信失敗")
        sys.exit(1)

    # Step 5: テーマログを更新
    print("\nテーマログを更新中...")
    update_theme_log(display_date, theme, angle, title)

    print(f"\n完了: note記事をDiscordに送信しました")


if __name__ == "__main__":
    main()
