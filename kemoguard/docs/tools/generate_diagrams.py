"""KemoGuard 設計図（ER図・フローチャート・シーケンス図）を PNG で生成する。

ER図は稼働中の MySQL（docker compose の kemoguard-db）の information_schema から
テーブル・カラム・PK/FK を読み取って描画するため、実装と常に一致する。

    python3 docs/tools/generate_diagrams.py
"""
import subprocess
from pathlib import Path

import graphviz
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent.parent / "images"
FONT = "Noto Sans CJK JP"
DPI = 220

TABLE_DESC = {
    "users": "利用者",
    "sightings": "目撃情報",
    "sighting_updates": "対応履歴",
    "zones": "監視エリア",
    "alerts": "アラート",
    "traps": "わな",
    "trap_logs": "見回りログ",
}
TABLE_COLOR = {
    "users": "#DBEAFE", "sightings": "#FEE2E2", "sighting_updates": "#FEF3C7",
    "zones": "#DCFCE7", "alerts": "#FCE7F3", "traps": "#E0E7FF", "trap_logs": "#EDE9FE",
}


def mysql(sql: str) -> list[list[str]]:
    res = subprocess.run(
        ["docker", "exec", "kemoguard-db", "mysql", "-uroot", "-prootpass", "-N", "-B", "-e", sql],
        check=True, capture_output=True, text=True,
    )
    return [line.split("\t") for line in res.stdout.strip().splitlines()]


def er_diagram() -> None:
    cols = mysql(
        "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, COLUMN_KEY, IS_NULLABLE "
        "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='kemoguard' "
        "ORDER BY TABLE_NAME, ORDINAL_POSITION"
    )
    fks = mysql(
        "SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME "
        "FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA='kemoguard' "
        "AND REFERENCED_TABLE_NAME IS NOT NULL"
    )
    fk_cols = {(t, c) for t, c, _, _ in fks}
    tables: dict[str, list] = {}
    for t, c, typ, key, nullable in cols:
        tables.setdefault(t, []).append((c, typ, key, nullable))

    g = graphviz.Digraph("er", format="png")
    g.attr(rankdir="LR", splines="spline", nodesep="0.35", ranksep="0.9", dpi=str(DPI),
           fontname=FONT, label="KemoGuard ER図（MySQL 8.0 / 7テーブル）\n凡例：PK=主キー  FK=外部キー  UQ=一意  ┤┤=1（参照先）  ○<=0..多（参照元）", labelloc="t", fontsize="22")
    g.attr("node", shape="plaintext", fontname=FONT)
    g.attr("edge", fontname=FONT, fontsize="10", color="#475569")
    for t, rows in tables.items():
        html = [f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="5" COLOR="#334155">'
                f'<TR><TD COLSPAN="3" BGCOLOR="{TABLE_COLOR.get(t, "#F1F5F9")}"><B>{t}</B>'
                f'<FONT POINT-SIZE="11">（{TABLE_DESC.get(t, "")}）</FONT></TD></TR>']
        for c, typ, key, nullable in rows:
            badges = []
            if key == "PRI":
                badges.append('<FONT COLOR="#B91C1C"><B>PK</B></FONT>')
            if (t, c) in fk_cols:
                badges.append('<FONT COLOR="#1D4ED8"><B>FK</B></FONT>')
            if key == "UNI":
                badges.append('<FONT COLOR="#047857">UQ</FONT>')
            typ = typ.replace("'", "").replace(",", ", ")
            null = "" if nullable == "NO" else " NULL"
            name = f"<B>{c}</B>" if key == "PRI" else c
            html.append(f'<TR><TD ALIGN="LEFT" PORT="{c}">{name}</TD>'
                        f'<TD ALIGN="LEFT"><FONT COLOR="#475569" POINT-SIZE="10">{typ}{null}</FONT></TD>'
                        f'<TD ALIGN="RIGHT">{" ".join(badges)}</TD></TR>')
        html.append("</TABLE>>")
        g.node(t, "".join(html))
    for t, c, rt, rc in fks:
        g.edge(f"{t}:{c}", f"{rt}:{rc}", arrowhead="teetee", arrowtail="crowodot", dir="both")
    g.render(OUT / "er_diagram", cleanup=True)


def flowchart() -> None:
    g = graphviz.Digraph("flow", format="png")
    g.attr(rankdir="TB", dpi=str(DPI), fontname=FONT, nodesep="0.3", ranksep="0.4", newrank="true",
           label="KemoGuard 業務・システムフロー（通報投稿 → アラート配信 → 自治体対応完了）",
           labelloc="t", fontsize="20", compound="true")
    g.attr("node", fontname=FONT, fontsize="12", style="filled,rounded", shape="box", fillcolor="#F8FAFC")
    g.attr("edge", fontname=FONT, fontsize="11")

    def lane(name, label, color, nodes):
        with g.subgraph(name=f"cluster_{name}") as s:
            s.attr(label=label, style="rounded,filled", fillcolor=color, color="#94A3B8", fontsize="14")
            for n in nodes:
                s.node(*n[:2], **(n[2] if len(n) > 2 else {}))

    lane("res", "住民・農家（投稿者）", "#EFF6FF", [
        ("start", "獣害・出没を目撃", {"shape": "ellipse", "fillcolor": "#BFDBFE"}),
        ("input", "地図クリック／プリセットで位置指定\n獣種・危険度・日時・頭数・メモ・写真を入力"),
        ("bear", "獣種＝クマ？", {"shape": "diamond", "style": "filled", "fillcolor": "#FEF9C3"}),
        ("autohigh", "危険度を「高：警戒」に自動選択"),
        ("upload", "写真ファイル選択時\nPOST /api/upload.php で保存"),
    ])
    lane("sys", "KemoGuard（PHP API / MySQL）", "#F0FDF4", [
        ("post", "POST /api/sightings.php\n入力バリデーション"),
        ("valid", "入力OK？", {"shape": "diamond", "style": "filled", "fillcolor": "#FEF9C3"}),
        ("err", "HTTP 422 でエラー表示", {"fillcolor": "#FECACA"}),
        ("tx", "トランザクション開始\nsightings INSERT（status = UNVERIFIED）"),
        ("hav", "有効な zones ごとに\nハバーサイン距離を計算"),
        ("judge", "risk_level = HIGH\nまたは 半径内？", {"shape": "diamond", "style": "filled", "fillcolor": "#FEF9C3"}),
        ("alert", "alerts INSERT（エリア別メッセージ）", {"fillcolor": "#FBCFE8"}),
        ("commit", "COMMIT → JSON 応答"),
        ("ui", "画面更新：ピン追加・未読バッジ\n緊急バナー・アラートトースト", {"fillcolor": "#BBF7D0"}),
    ])
    lane("gov", "自治体・猟友会（対応者）", "#FFF7ED", [
        ("notice", "通知ドロワー／緊急バナーで確認"),
        ("verify", "ステータス「確認中」＋対応メモ\nPOST /api/update_status.php"),
        ("action", "現地確認・パトロール・わな設置\n電気柵点検 など"),
        ("trap", "わな見回りログ記録\nPOST /api/traps.php（action=log）"),
        ("cap", "捕獲あり？", {"shape": "diamond", "style": "filled", "fillcolor": "#FEF9C3"}),
        ("capst", "traps.status = CAPTURED\n（捕獲あり・要対応）"),
        ("resolved", "ステータス「対応済」＋完了メモ\nsighting_updates に履歴保存"),
        ("end", "タイムラインで対応完了を共有", {"shape": "ellipse", "fillcolor": "#FED7AA"}),
    ])
    edges = [
        ("start", "input"), ("input", "bear"), ("bear", "autohigh", "はい"), ("bear", "upload", "いいえ"),
        ("autohigh", "upload"), ("upload", "post", "投稿する"), ("post", "valid"),
        ("valid", "err", "NG"), ("valid", "tx", "OK"), ("tx", "hav"), ("hav", "judge"),
        ("judge", "alert", "該当"), ("judge", "commit", "非該当"), ("alert", "commit"), ("commit", "ui"),
        ("ui", "notice"), ("notice", "verify"), ("verify", "action"), ("action", "trap"),
        ("trap", "cap"), ("cap", "capst", "はい"), ("cap", "resolved", "いいえ"), ("capst", "resolved"),
        ("resolved", "end"),
    ]
    lane_jumps = {("upload", "post"), ("ui", "notice")}
    for e in edges:
        g.edge(e[0], e[1], label=e[2] if len(e) > 2 else "",
               **({"constraint": "false", "color": "#0F766E", "penwidth": "2"} if e[:2] in lane_jumps else {}))
    g.edge("err", "input", label="修正して再送", style="dashed", constraint="false")
    g.render(OUT / "flowchart", cleanup=True)


def sequence() -> None:
    font_manager.fontManager.addfont("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    plt.rcParams["font.family"] = FONT
    actors = ["利用者", "ブラウザ\n(common.js)", "upload.php", "sightings.php", "functions.php\ngenerate_alerts()", "MySQL 8.0", "alerts.php"]
    xs = [i * 2.2 for i in range(len(actors))]
    msgs = [
        # (from, to, label, kind)  kind: call/ret/self/note
        (0, 1, "地図クリック → 「この地点の目撃情報を投稿する」", "call"),
        (1, 1, "緯度・経度を自動入力／クマ選択で危険度=高", "self"),
        (0, 1, "写真を選択（任意）", "call"),
        (1, 2, "POST multipart (photo)", "call"),
        (2, 2, "サイズ・MIME・画像内容を検証し uploads/ に保存", "self"),
        (2, 1, "201 {url}", "ret"),
        (0, 1, "「投稿する」", "call"),
        (1, 3, "POST JSON {animal_type, risk_level, lat, lng, sighted_at(ISO), image_url …}", "call"),
        (3, 3, "入力バリデーション（不正なら 422 + 項目別エラー）", "self"),
        (3, 5, "BEGIN / INSERT sightings", "call"),
        (3, 4, "generate_alerts(pdo, id, sighting)", "call"),
        (4, 5, "SELECT zones WHERE alert_enabled = 1", "call"),
        (5, 4, "有効な監視エリア一覧", "ret"),
        (4, 4, "haversine_distance() ≤ radius_meters ？ / HIGH ？", "self"),
        (4, 5, "INSERT alerts（該当エリア毎・HIGH）", "call"),
        (4, 3, "生成したアラート配列", "ret"),
        (3, 5, "COMMIT", "call"),
        (3, 5, "SELECT COUNT(*) 未読アラート", "call"),
        (3, 1, "201 {sighting, alerts[], unread_count}", "ret"),
        (1, 1, "ピン追加・一覧更新・トースト表示", "self"),
        (1, 6, "GET /api/alerts.php（30秒ポーリング／投稿直後）", "call"),
        (6, 5, "SELECT 未読件数・最新アラート", "call"),
        (6, 1, "{unread_count, alerts[]}", "ret"),
        (1, 0, "未読バッジ・緊急アラートバナーを即時反映", "ret"),
    ]
    step = 0.72
    H = len(msgs) * step + 2.2
    fig, ax = plt.subplots(figsize=(17, H * 0.82))
    ax.set_xlim(-1.2, xs[-1] + 1.2)
    ax.set_ylim(-H, 1.1)
    ax.axis("off")
    ax.set_title("KemoGuard シーケンス図（目撃投稿 → API → DB保存 → アラート生成 → 画面反映）", fontsize=17, pad=14, weight="bold")
    colors = ["#DBEAFE", "#E0F2FE", "#FEF3C7", "#DCFCE7", "#FCE7F3", "#EDE9FE", "#FFEDD5"]
    for x, a, c in zip(xs, actors, colors):
        ax.add_patch(FancyBboxPatch((x - 0.95, -0.35), 1.9, 1.0, boxstyle="round,pad=0.05", fc=c, ec="#334155"))
        ax.text(x, 0.15, a, ha="center", va="center", fontsize=11, weight="bold")
        ax.plot([x, x], [-0.45, -H + 0.3], color="#94A3B8", ls="--", lw=1)
    y = -1.0
    for f, t, label, kind in msgs:
        if f == t:
            ax.annotate("", xy=(xs[f] + 0.05, y - 0.22), xytext=(xs[f] + 0.05, y),
                        arrowprops=dict(arrowstyle="-|>", connectionstyle="bar,fraction=-0.6", color="#0F766E", lw=1.3))
            ax.text(xs[f] + 0.45, y - 0.1, label, fontsize=9.5, va="center", color="#0F766E",
                    bbox=dict(fc="white", ec="none", pad=0.5))
        else:
            ret = kind == "ret"
            ax.annotate("", xy=(xs[t], y), xytext=(xs[f], y),
                        arrowprops=dict(arrowstyle="-|>", color="#64748B" if ret else "#1E293B",
                                        lw=1.3, ls="--" if ret else "-"))
            ax.text((xs[f] + xs[t]) / 2, y + 0.08, label, ha="center", va="bottom", fontsize=9.5,
                    color="#334155" if ret else "#0F172A", bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))
        y -= step
    fig.savefig(OUT / "sequence_diagram.png", dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def architecture() -> None:
    g = graphviz.Digraph("arch", format="png")
    g.attr(rankdir="TB", dpi=str(DPI), fontname=FONT, label="KemoGuard システム構成（Docker Compose）",
           labelloc="t", fontsize="20", nodesep="0.5", ranksep="0.9")
    g.attr("node", fontname=FONT, fontsize="12", shape="box", style="filled,rounded", fillcolor="#F8FAFC")
    g.attr("edge", fontname=FONT, fontsize="10")
    with g.subgraph(name="cluster_client") as c:
        c.attr(label="クライアント（PC・スマートフォンのブラウザ）", style="rounded,filled", fillcolor="#EFF6FF")
        c.node("ui", "画面（Tailwind CSS）\nindex / sighting_detail\nanalytics / traps")
        c.node("js", "Vanilla JS（Fetch API）\nLeaflet 1.9 / Chart.js 4")
    with g.subgraph(name="cluster_web") as c:
        c.attr(label="web コンテナ（PHP 8.2 + Apache） :8080", style="rounded,filled", fillcolor="#F0FDF4")
        c.node("pages", "画面レンダリング PHP\nincludes/header・footer")
        c.node("api", "REST JSON API\nsightings / update_status / alerts\nstats / zones / traps / upload")
        c.node("lib", "includes/functions.php\nバリデーション・ハバーサイン\nアラート生成")
        c.node("up", "uploads/（写真）\n.htaccess で実行禁止", shape="folder")
    with g.subgraph(name="cluster_db") as c:
        c.attr(label="db コンテナ（MySQL 8.0 / utf8mb4） 127.0.0.1:3307", style="rounded,filled", fillcolor="#FFF7ED")
        c.node("db", "kemoguard DB\n7テーブル\ninit.sql で自動初期化", shape="cylinder", fillcolor="#FED7AA")
    g.node("osm", "OpenStreetMap\nタイルサーバ", shape="component", fillcolor="#E2E8F0")
    g.node("pma", "phpMyAdmin\n127.0.0.1:8081", fillcolor="#E2E8F0")
    g.edge("ui", "pages", "HTTP GET")
    g.edge("js", "api", "Fetch（JSON / multipart）")
    g.edge("api", "lib")
    g.edge("pages", "lib")
    g.edge("api", "up")
    g.edge("lib", "db", "PDO プリペアドステートメント")
    g.edge("js", "osm", "地図タイル", style="dashed")
    g.edge("pma", "db", style="dashed")
    g.render(OUT / "architecture", cleanup=True)


def screen_flow() -> None:
    g = graphviz.Digraph("screens", format="png")
    g.attr(rankdir="LR", dpi=str(DPI), fontname=FONT, label="KemoGuard 画面遷移図", labelloc="t", fontsize="20")
    g.attr("node", fontname=FONT, fontsize="12", shape="box", style="filled,rounded", fillcolor="#F0FDF4")
    g.attr("edge", fontname=FONT, fontsize="10")
    g.node("hdr", "共通ヘッダー\n通知ドロワー（未読バッジ）\n新規投稿ボタン", fillcolor="#E0F2FE")
    g.node("index", "① ダッシュボード・目撃マップ\nindex.php")
    g.node("modal", "② 目撃情報投稿モーダル\n（写真アップロード）", fillcolor="#FEF3C7")
    g.node("detail", "③ 目撃詳細・対応ステータス\nsighting_detail.php")
    g.node("ana", "④ 出没傾向分析・監視エリア\nanalytics.php")
    g.node("trap", "⑤ わな監視・捕獲ログ\ntraps.php")
    g.edge("hdr", "index"); g.edge("hdr", "ana"); g.edge("hdr", "trap")
    g.edge("hdr", "modal", "投稿ボタン")
    g.edge("index", "modal", "地図クリック")
    g.edge("index", "detail", "ピン・一覧の「詳細」")
    g.edge("modal", "detail", "投稿完了トースト")
    g.edge("hdr", "detail", "通知をクリック")
    g.render(OUT / "screen_flow", cleanup=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    er_diagram()
    flowchart()
    sequence()
    architecture()
    screen_flow()
    print("generated:", sorted(p.name for p in OUT.glob("*.png")))
