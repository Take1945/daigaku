"""プレゼン資料 docs/presentation.pptx を python-pptx で生成する（12枚・16:9）。

    python3 docs/tools/generate_presentation.py
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

DOCS = Path(__file__).resolve().parent.parent
IMG = DOCS / "images"
FONT = "Noto Sans CJK JP"
DARK = RGBColor(0x06, 0x4E, 0x3B)
MID = RGBColor(0x04, 0x78, 0x57)
LIGHT = RGBColor(0xEC, 0xFD, 0xF5)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
RED = RGBColor(0xDC, 0x26, 0x26)
SLATE = RGBColor(0x33, 0x41, 0x55)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
TOTAL = 12


def text(slide, x, y, w, h, content, size=16, bold=False, color=SLATE, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, line=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = []
    for ln in (content if isinstance(content, list) else [content]):
        if isinstance(ln, str):
            lines.extend(ln.split("\n"))
        else:
            lines.append(ln)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        if isinstance(ln, tuple):
            ln, opts = ln
        else:
            opts = {}
        r = p.add_run()
        r.text = ln
        f = r.font
        f.name = FONT
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.color.rgb = opts.get("color", color)
        p.space_after = Pt(opts.get("after", 4))
    return tb


def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def picture(slide, name, x, y, max_w, max_h, border=True):
    w, h = Image.open(IMG / name).size
    scale = min(max_w / w, max_h / h)
    pw, ph = w * scale, h * scale
    px, py = x + (max_w - pw) / 2, y + (max_h - ph) / 2
    pic = slide.shapes.add_picture(str(IMG / name), Inches(px), Inches(py), Inches(pw), Inches(ph))
    if border:
        pic.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
        pic.line.width = Pt(1)
    return pic


def base(title, subtitle=None, no=None):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 13.333, 1.05, DARK, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0, 1.05, 13.333, 0.06, AMBER, shape=MSO_SHAPE.RECTANGLE)
    text(s, 0.5, 0.14, 10.5, 0.8, title, size=28, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    if subtitle:
        text(s, 0.5, 1.22, 12.3, 0.5, subtitle, size=15, color=MID, bold=True)
    text(s, 11.0, 0.3, 1.9, 0.5, "KemoGuard", size=14, bold=True, color=RGBColor(0xA7, 0xF3, 0xD0), align=PP_ALIGN.RIGHT)
    text(s, 11.8, 7.0, 1.2, 0.35, f"{no} / {TOTAL}", size=11, color=RGBColor(0x94, 0xA3, 0xB8), align=PP_ALIGN.RIGHT)
    return s


def card(s, x, y, w, h, head, body, accent=MID, head_size=17, body_size=13, body_dy=0.62):
    box(s, x, y, w, h, WHITE, line=RGBColor(0xCB, 0xD5, 0xE1))
    box(s, x, y, 0.12, h, accent, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.25, y + 0.1, w - 0.35, 0.5, head, size=head_size, bold=True, color=accent)
    text(s, x + 0.25, y + body_dy, w - 0.35, h - body_dy - 0.08, body, size=body_size, line=1.2)


# 1 タイトル ---------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, DARK, shape=MSO_SHAPE.RECTANGLE)
box(s, 0, 5.2, 13.333, 0.08, AMBER, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.7, 0.8, 7.2, 0.5, "クマ・イノシシ等の害獣対策 × ICT", size=18, color=RGBColor(0xA7, 0xF3, 0xD0), bold=True)
text(s, 0.7, 1.4, 7.4, 1.6, ["KemoGuard", ("ケモガード", {"size": 24, "bold": False})], size=58, bold=True, color=WHITE, line=1.0)
text(s, 0.7, 3.3, 7.2, 1.6, ["地域連携型 害獣出没情報共有Webサービスの", "企画・設計・実装"], size=22, color=WHITE, bold=True)
picture(s, "screen_dashboard.png", 8.0, 0.8, 4.8, 4.0)
text(s, 0.7, 5.55, 12, 1.4, [
    "テーマ：クマ、イノシシなどの害獣対策をテーマに、ICTによる課題解決と、それを実現するWebサービスの構築",
    "技術：PHP 8.2 / MySQL 8.0 / Leaflet + OpenStreetMap / Chart.js / Docker Compose",
], size=15, color=RGBColor(0xD1, 0xFA, 0xE5))

# 2 社会課題 ---------------------------------------------------------------
s = base("社会課題：深刻化する鳥獣被害", "農作物被害は年間150〜160億円台で推移し、市街地へのクマ出没・人身被害も増加", 2)
stats = [
    ("150億円以上/年", "野生鳥獣による農作物被害額\n（うちシカ・イノシシで約7割）", RED),
    ("過去最多水準", "クマ類の出没と人身被害\n住宅地・通学路付近にも出没", AMBER),
    ("過半数が60歳以上", "狩猟免許所持者は約22万人\n担い手の高齢化と人手不足", MID),
]
for i, (big, small, c) in enumerate(stats):
    x = 0.5 + i * 4.15
    box(s, x, 1.85, 3.9, 1.85, LIGHT)
    text(s, x, 1.95, 3.9, 0.8, big, size=28, bold=True, color=c, align=PP_ALIGN.CENTER)
    text(s, x, 2.75, 3.9, 0.9, small, size=13, align=PP_ALIGN.CENTER)
text(s, 0.5, 3.95, 12, 0.5, "従来の対策を支える「情報の流れ」の限界", size=18, bold=True, color=DARK)
probs = [
    ("共有の遅れ", "電話→聞き取り→転送で\n周知まで数時間〜半日"),
    ("予測の難しさ", "出没データが散在し\n傾向分析は経験と勘頼み"),
    ("罠の監視負担", "山間に点在する罠の見回りと\n紙日誌での記録が負担"),
    ("連携不足", "誰がどこまで対応したか\n関係者間で共有されない"),
]
for i, (h, b) in enumerate(probs):
    card(s, 0.5 + i * 3.1, 4.5, 2.95, 2.2, h, b, accent=RED, body_size=13)
text(s, 0.5, 6.95, 11, 0.4, "出典：農林水産省「全国の野生鳥獣による農作物被害状況」、環境省「クマ類による人身被害について」ほか", size=10, color=RGBColor(0x94, 0xA3, 0xB8))

# 3 解決アプローチ ----------------------------------------------------------
s = base("ICTによる解決アプローチ", "位置情報を軸に「見える化」「自動通知」「記録・共有」を一つのDBで実現する", 3)
rows = [
    ("目撃情報の共有遅れ", "地図クリックで即時投稿・全員が同じ地図を閲覧"),
    ("危険の見落とし", "監視エリアとの距離を自動計算しアラート配信"),
    ("被害予測の難しさ", "獣種・時間帯・日別の統計ダッシュボード"),
    ("罠の監視負担", "最終見回り24時間超の罠を「要見回り」で強調"),
    ("関係者の連携不足", "未確認→確認中→対応済＋対応メモの履歴共有"),
]
for i, (p_, sol) in enumerate(rows):
    y = 1.9 + i * 1.0
    box(s, 0.6, y, 4.3, 0.8, RGBColor(0xFE, 0xE2, 0xE2))
    text(s, 0.6, y, 4.3, 0.8, p_, size=17, bold=True, color=RED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(5.1), Inches(y + 0.18), Inches(0.9), Inches(0.45))
    a.fill.solid(); a.fill.fore_color.rgb = AMBER; a.line.fill.background()
    box(s, 6.2, y, 6.5, 0.8, LIGHT, line=RGBColor(0xA7, 0xF3, 0xD0))
    text(s, 6.35, y, 6.3, 0.8, sol, size=17, bold=True, color=DARK, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 6.95, 12, 0.4, "APIキー不要（OpenStreetMap）・Docker でコマンド1つ起動 ― 小規模自治体でも導入しやすい構成", size=13, bold=True, color=MID)

# 4 サービス概要 ------------------------------------------------------------
s = base("サービス概要：KemoGuard（ケモガード）", "「見つけたら、すぐ地図に。近づいたら、すぐ届く。対応したら、みんなに見える。」", 4)
targets = [
    ("住民", "通学路・自宅周辺の\n危険をすぐ把握"),
    ("農家", "畑への接近を自動通知\n写真付きで被害報告"),
    ("自治体", "通報を一元管理\n対応状況を記録・説明"),
    ("猟友会", "罠の見回り漏れ防止\n捕獲ログを共有"),
]
center = box(s, 4.9, 3.15, 3.5, 1.7, DARK, shape=MSO_SHAPE.OVAL)
text(s, 4.9, 3.25, 3.5, 1.5, ["KemoGuard", ("地図×DBで連携", {"size": 14, "bold": False})], size=24, bold=True,
     color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
pos = [(0.6, 1.9), (9.0, 1.9), (0.6, 4.7), (9.0, 4.7)]
for (x, y), (h, b) in zip(pos, targets):
    card(s, x, y, 3.7, 1.75, h, b, accent=MID, head_size=19, body_size=14)
    con = s.shapes.add_connector(1, Inches(x + (3.7 if x < 5 else 0)), Inches(y + 0.87), Inches(4.9 if x < 5 else 8.4), Inches(4.0))
    con.line.color.rgb = AMBER
    con.line.width = Pt(2.5)
text(s, 4.4, 5.3, 4.5, 1.6, [("独自性", {"bold": True, "color": DARK, "size": 16}),
    "住民の通報・自治体の対応・猟友会の罠管理を一つの画面とDBで連携し、距離計算による自動通知と見回り漏れの自動検知を組み合わせた"],
    size=12.5, align=PP_ALIGN.CENTER)

# 5 主要機能 ---------------------------------------------------------------
s = base("主要機能", "実装した5つのコア機能（ダミーデータ投入済み・全機能ブラウザ検証済み）", 5)
feats = [
    ("①\n出没マップ＆投稿", "獣種別色分けピン・監視エリア円\n地図クリックで座標自動入力\n獣種・日時・位置・頭数・写真・危険度\nクマ選択で危険度「高」を自動選択", RED),
    ("②\n危険エリアアラート", "ハバーサイン公式で監視エリア\n（通学路・農地・住宅地）との距離判定\n半径内 or 危険度高で自動生成\n未読バッジ・緊急バナーに即時反映", AMBER),
    ("③\n統計ダッシュボード", "サマリーカード4枚\n獣種別（棒・円）・時間帯別\n直近7日の推移グラフ\nエリア別の出没件数", RGBColor(0x25, 0x63, 0xEB)),
    ("④\n対応ステータス管理", "未確認→確認中→対応済\n（通報確認・対策完了フラグ）\n定型メモボタン付きの対応記録\n履歴タイムラインで共有", RGBColor(0x7C, 0x3A, 0xED)),
    ("⑤\n罠監視・捕獲ログ", "罠の設置マップと状態管理\n24時間超で「要見回り」強調\n異常なし／捕獲／空はじき／整備\n捕獲時は状態を自動更新", MID),
]
for i, (h, b, c) in enumerate(feats):
    card(s, 0.45 + i * 2.5, 1.9, 2.35, 4.9, h, b, accent=c, head_size=15, body_size=12.5, body_dy=1.15)

# 6 デモ画面1 --------------------------------------------------------------
s = base("デモ画面①：ダッシュボードと投稿", None, 6)
picture(s, "screen_dashboard.png", 0.4, 1.35, 6.2, 4.4)
picture(s, "screen_post_modal.png", 6.75, 1.35, 6.2, 4.4)
text(s, 0.4, 5.75, 6.2, 1.2, ["ダッシュボード・目撃マップ", ("緊急バナー／サマリーカード4枚／獣種別ピン／監視エリア円／絞り込み一覧", {"size": 12, "bold": False})], size=15, bold=True, color=DARK)
text(s, 6.75, 5.75, 6.2, 1.2, ["目撃情報の投稿モーダル", ("地図クリックで緯度経度を自動入力／クマ選択で危険度「高」／写真アップロード", {"size": 12, "bold": False})], size=15, bold=True, color=DARK)

# 7 デモ画面2 --------------------------------------------------------------
s = base("デモ画面②：アラート・対応管理・罠監視", None, 7)
picture(s, "screen_post_result.png", 0.3, 1.35, 4.15, 3.2)
picture(s, "screen_detail.png", 4.6, 1.35, 4.15, 4.4)
picture(s, "screen_traps.png", 8.9, 1.35, 4.15, 4.4)
text(s, 0.3, 4.65, 4.15, 2.2, ["投稿直後", ("アラート発信トースト、未読バッジ 3→4、新しいピンへ自動フォーカス", {"size": 12, "bold": False}),
                               ("分析画面", {"size": 15}), ("獣種別・時間帯別グラフ、監視エリアの追加・ON/OFF", {"size": 12, "bold": False})], size=15, bold=True, color=DARK)
text(s, 4.6, 5.8, 4.15, 1.1, ["目撃詳細・対応ステータス", ("確認中→対応済＋対応メモ、履歴タイムライン", {"size": 12, "bold": False})], size=15, bold=True, color=DARK)
text(s, 8.9, 5.8, 4.15, 1.1, ["わな監視・捕獲ログ", ("捕獲あり・要見回りの強調、見回りログ記録", {"size": 12, "bold": False})], size=15, bold=True, color=DARK)

# 8 システム構成 ------------------------------------------------------------
s = base("システム構成", "PHP 8.2 + Apache / MySQL 8.0 を Docker Compose で一括起動（XAMPP でも動作）", 8)
picture(s, "architecture.png", 0.4, 1.8, 7.0, 5.1, border=False)
stack = [
    ("フロント", "HTML5 / Tailwind CSS / Vanilla JS（Fetch API）"),
    ("地図・グラフ", "Leaflet 1.9 + OpenStreetMap / Chart.js 4"),
    ("バックエンド", "PHP 8.2・PDO プリペアドステートメント・JSON API 7本"),
    ("DB", "MySQL 8.0（utf8mb4）・7テーブル"),
    ("安全性", "XSS対策・入力ホワイトリスト・画像検証・トランザクション"),
]
for i, (k, v) in enumerate(stack):
    y = 1.9 + i * 0.98
    box(s, 7.7, y, 1.7, 0.82, DARK)
    text(s, 7.7, y, 1.7, 0.82, k, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 9.45, y, 3.5, 0.82, LIGHT)
    text(s, 9.55, y, 3.35, 0.82, v, size=12, anchor=MSO_ANCHOR.MIDDLE)

# 9 ER図 -------------------------------------------------------------------
s = base("ER図（7テーブル）", None, 9)
picture(s, "er_diagram.png", 0.3, 1.25, 8.4, 6.1, border=False)
text(s, 8.9, 1.5, 4.1, 5.6, [
    ("目撃・対応", {"bold": True, "color": DARK, "size": 16}),
    "sightings（目撃）", "sighting_updates（対応履歴）", "users（住民・農家・管理者）",
    ("アラート", {"bold": True, "color": DARK, "size": 16}),
    "zones（監視エリア）", "alerts（目撃×エリア）",
    ("罠監視", {"bold": True, "color": DARK, "size": 16}),
    "traps（罠・最終見回り）", "trap_logs（見回り・捕獲ログ）",
    ("設計の工夫", {"bold": True, "color": DARK, "size": 16}),
    "区分値は ENUM で DB レベル検証", "利用者削除時も履歴は残す（SET NULL）", "絞り込み・未読・要見回りに複合INDEX",
], size=13, line=1.1)

# 10 フローチャート ---------------------------------------------------------
s = base("業務・システムフロー", "通報投稿 → 自動アラート配信 → 自治体・猟友会の対応完了まで", 10)
picture(s, "flowchart.png", 0.4, 1.7, 12.5, 5.6, border=False)

# 11 シーケンス図 -----------------------------------------------------------
s = base("シーケンス図：投稿から画面反映まで", None, 11)
picture(s, "sequence_diagram.png", 0.3, 1.25, 8.0, 6.15, border=False)
text(s, 8.5, 1.5, 4.5, 5.6, [
    ("処理のポイント", {"bold": True, "color": DARK, "size": 17}),
    "1. 写真は先に upload.php へ送信し、MIME・画像内容を検証して保存",
    "2. sightings.php が目撃 INSERT と generate_alerts() を同一トランザクションで実行",
    "3. 有効な監視エリアごとにハバーサイン距離 ≤ 半径、または危険度「高」でアラート INSERT",
    "4. レスポンスの未読件数でバッジ・バナーを即時更新",
    "5. 他の利用者にも 30 秒ごとのポーリングで反映",
], size=14, line=1.2)

# 12 今後の展望 -------------------------------------------------------------
s = base("今後の展望とまとめ", None, 12)
ext = [
    ("AI画像認識", "投稿写真・センサーカメラから\n獣種・頭数を自動判定"),
    ("IoT罠センサー", "LPWAで罠の作動を自動通知\ntrap_logs へ自動記録"),
    ("プッシュ通知", "Web Push・LINE・メールで\n監視エリア登録者へ直接配信"),
    ("出没予測", "季節・天候・堅果類の豊凶から\n機械学習でリスクマップ"),
]
for i, (h, b) in enumerate(ext):
    card(s, 0.45 + i * 3.15, 1.4, 3.0, 2.0, h, b, accent=MID, head_size=17, body_size=13)
text(s, 0.5, 3.6, 6.0, 0.5, "運用面の課題", size=18, bold=True, color=RED)
text(s, 0.5, 4.1, 6.0, 2.8, [
    "・認証と権限管理（自治体・猟友会・住民の役割分離）",
    "・誤報・重複投稿への対策と情報の信頼性",
    "・位置情報のプライバシー配慮",
    "・高齢者への周知（防災無線・代理入力との併用）",
    "・保守体制と複数自治体での共同利用",
], size=14, line=1.25)
box(s, 6.8, 3.65, 6.05, 3.2, DARK)
text(s, 7.0, 3.8, 5.7, 2.9, [
    ("まとめ", {"size": 20, "bold": True, "color": AMBER}),
    "位置情報を軸に、通報・自動アラート・統計・対応管理・罠監視を一つのWebサービスで実現",
    "住民・農家・自治体・猟友会が同じ情報で連携し、限られた人手を優先度の高い現場へ",
], size=15, color=WHITE, line=1.3)

out = DOCS / "presentation.pptx"
prs.save(out)
print("saved", out, "slides:", len(prs.slides))
