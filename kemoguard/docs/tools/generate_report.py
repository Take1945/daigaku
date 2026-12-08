"""提出用レポート docs/report.docx を python-docx で生成する。

    python3 docs/tools/generate_report.py
"""
import datetime as dt
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DOCS = Path(__file__).resolve().parent.parent
IMG = DOCS / "images"
FONT = "Noto Sans CJK JP"
MONO = "Noto Sans Mono CJK JP"
GREEN = RGBColor(0x06, 0x4E, 0x3B)

doc = Document()
fig_no = 0
tbl_no = 0


def set_font(run_or_style, name=FONT):
    run_or_style.font.name = name
    el = run_or_style.element if hasattr(run_or_style, "element") else run_or_style._element
    rpr = el.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def setup_styles():
    st = doc.styles
    normal = st["Normal"]
    set_font(normal)
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.45
    normal.paragraph_format.space_after = Pt(4)
    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5), ("Title", 26)):
        s = st[name]
        set_font(s)
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = GREEN
        s.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        s.paragraph_format.space_after = Pt(6)
    for name in ("Caption", "List Bullet", "List Number", "Table Grid"):
        try:
            set_font(st[name])
        except KeyError:
            pass
    st["Caption"].font.size = Pt(9)
    st["Caption"].font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.3)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    set_font(run)
    run.font.size = Pt(9)
    for t, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if t:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), t)
            run._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = text
            run._r.append(it)


def H1(t):
    doc.add_heading(t, level=1)


def H2(t):
    doc.add_heading(t, level=2)


def P(text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(10.5)
    p.add_run(text)
    return p


def BUL(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if "：" in it:
            head, body = it.split("：", 1)
            r = p.add_run(head + "：")
            r.bold = True
            p.add_run(body)
        else:
            p.add_run(it)


def FIG(name, caption, width=16.0):
    global fig_no
    fig_no += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(IMG / name), width=Cm(width))
    c = doc.add_paragraph(f"図{fig_no}　{caption}", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def shade(cell, color):
    tcpr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), color)
    tcpr.append(sh)


def TABLE(caption, header, rows, widths=None):
    global tbl_no
    tbl_no += 1
    c = doc.add_paragraph(f"表{tbl_no}　{caption}", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        shade(cell, "D1FAE5")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(v)
            r.font.size = Pt(9.5)
    if widths:
        t.autofit = False
        for i, w in enumerate(widths):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()


def CODE(code):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade(cell, "F1F5F9")
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.1
    for i, line in enumerate(code.strip("\n").split("\n")):
        r = p.add_run(line)
        set_font(r, MONO)
        r.font.size = Pt(8.5)
        if i < len(code.strip("\n").split("\n")) - 1:
            r.add_break()
    doc.add_paragraph()


# ---------------------------------------------------------------- 表紙
def cover():
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("ICTによる害獣対策Webサービスの\n企画と構築")
    r.bold = True
    r.font.size = Pt(22)
    r.font.color.rgb = GREEN
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("― 地域連携型 害獣出没情報共有サービス「KemoGuard（ケモガード）」―")
    r.font.size = Pt(12)
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(IMG / "screen_dashboard.png"), width=Cm(13))
    doc.add_paragraph()
    t = doc.add_table(rows=3, cols=2)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    today = dt.date.today()
    info = [
        ("テーマ", "クマ、イノシシなどの害獣対策をテーマに、ICTによる課題解決と、それを実現するWebサービスの構築"),
        ("成果物", "Webサービス（PHP 8.2 + MySQL 8.0 + Docker）、設計書、本レポート、プレゼンテーション資料"),
        ("作成日", f"{today.year}年{today.month}月{today.day}日"),
    ]
    for row, (k, v) in zip(t.rows, info):
        row.cells[0].text = k
        row.cells[1].text = v
        row.cells[0].paragraphs[0].runs[0].bold = True
        shade(row.cells[0], "D1FAE5")
        row.cells[0].width = Cm(3)
        row.cells[1].width = Cm(12)
    t.autofit = False
    t.columns[0].width = Cm(3)
    t.columns[1].width = Cm(12)


def toc():
    H1("目次")
    for line in [
        "第1章　背景と社会課題",
        "第2章　ICTによる解決アプローチとサービス企画",
        "第3章　Webサービス概要・機能要件",
        "第4章　システム設計書",
        "第5章　実装内容とソースコード解説",
        "第6章　今後の展望と課題",
        "参考資料",
    ]:
        doc.add_paragraph(line)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- 本文
def chapter1():
    H1("第1章　背景と社会課題")
    H2("1.1　日本の鳥獣被害の現状")
    P("日本では、シカ・イノシシ・サル・クマなどの野生鳥獣による農林業被害と人身被害が、中山間地域を中心に深刻な社会問題となっている。"
      "農林水産省の公表資料によれば、野生鳥獣による農作物被害額は近年おおむね年間150億円から160億円台で推移しており、"
      "そのうち約7割をシカとイノシシによる被害が占めている。被害額として統計に表れるのは氷山の一角であり、"
      "収穫直前の作物を失うことによる営農意欲の低下や、耕作放棄地の増加、さらに耕作放棄地が新たな獣の隠れ場所となる悪循環も指摘されている。")
    P("加えて、近年はクマ類の出没が全国的に増加している。ブナなど堅果類の豊凶に左右される年変動はあるものの、"
      "市街地や住宅地、通学路の近くにまでクマが出没する事例が相次ぎ、環境省の集計では人身被害の件数が過去最多を更新する年も現れた。"
      "イノシシについても、住宅地への侵入や車両との衝突、豚熱（CSF）の感染拡大など、農業被害にとどまらない影響が広がっている。"
      "本課題で想定地域とした神奈川県相模原市緑区（津久井・相模湖周辺）も、丹沢・道志の山林と住宅地・観光農園・通学路が近接しており、"
      "クマ・イノシシ・シカの目撃情報が日常的に寄せられる典型的な「人と野生動物の境界」にあたる地域である。")
    H2("1.2　従来の対策とその限界")
    P("鳥獣被害への対策は、一般に「個体数管理（捕獲）」「被害防除（電気柵・防護柵など）」「生息環境管理（緩衝帯の整備や放任果樹の除去）」の三本柱で進められてきた。"
      "市町村は鳥獣被害防止計画を策定し、猟友会や鳥獣被害対策実施隊に捕獲を依頼するとともに、住民へは防災無線や回覧板、メールで注意喚起を行っている。"
      "しかし、これらの取り組みを支える情報の流れには、次のような構造的な限界がある。")
    BUL([
        "目撃情報の共有遅れ：住民が役所へ電話で通報し、職員が内容を聞き取って関係者へ転送するため、周知までに数時間から半日かかることがある。夜間・休日は対応がさらに遅れる。",
        "情報の散在と位置の曖昧さ：通報は電話メモや紙、表計算ファイルなどに散在し、「〇〇さんの畑の裏」といった曖昧な位置表現も多いため、地図上で傾向を把握しにくい。",
        "被害予測の難しさ：出没の時間帯・場所・獣種の傾向を集計する仕組みがなく、パトロールや柵の重点配置が担当者の経験や勘に依存している。",
        "罠の監視負担：くくりわなや箱わなは法令や許可条件により定期的な見回りが求められるが、設置場所が山間に点在し、高齢化した狩猟者にとって見回りと記録は大きな負担である。紙の日誌では、どの罠が長く見回られていないかも分かりにくい。",
        "関係者間の連携不足：住民・農家・自治体・猟友会がそれぞれ別の手段で情報を持ち、「誰がいつ確認し、どこまで対応したか」が共有されない。その結果、同じ地点に二重に出動したり、逆に誰も対応しないまま放置されたりする。",
    ])
    P("狩猟免許の所持者は全国で約22万人規模にとどまり、その過半数を60歳以上が占めるなど担い手の高齢化も進んでいる。"
      "限られた人員で広い地域を守るためには、人手を増やすことよりも、情報を素早く正確に集め、優先度の高い現場へ人を振り向ける仕組みが不可欠である。"
      "すなわち、害獣対策は「捕獲や防除の技術」だけでなく「情報の流通と連携」の問題として捉え直す必要がある。本課題では、この情報面の課題をICTで解決することを目標とした。")


def chapter2():
    H1("第2章　ICTによる解決アプローチとサービス企画")
    H2("2.1　課題の整理とICTによる解決方針")
    P("第1章で整理した課題を、ICTで解決可能な機能要件へと対応づけた結果を表1に示す。"
      "ポイントは、通報から対応完了までの一連の流れを一つのデータベース上で管理し、位置情報を軸に「見える化」「自動通知」「記録」を同時に実現することである。")
    TABLE("課題とICTによる解決策の対応", ["現状の課題", "ICTによる解決策", "実装した機能"], [
        ["目撃情報の共有遅れ", "スマートフォン・PCから地図上で即時投稿し、全員が同じ地図を閲覧", "地図クリック投稿、ダッシュボード、30秒ごとの通知更新"],
        ["危険の周知が届かない", "通学路・農地・住宅地を監視エリアとして登録し、距離計算で自動判定", "ハバーサイン距離によるアラート自動生成、緊急バナー、未読バッジ"],
        ["被害予測の難しさ", "蓄積データを獣種・時間帯・日別に集計して傾向を可視化", "Chart.js による統計グラフ、エリア別出没件数"],
        ["罠の監視負担", "罠の位置と最終見回り時刻を一元管理し、見回り漏れを自動で強調", "わな監視マップ、要見回り（24時間超）表示、見回り・捕獲ログ"],
        ["関係者の連携不足", "通報ごとに対応ステータスと対応メモを履歴として共有", "未確認→確認中→対応済のステータス管理、対応履歴タイムライン"],
    ], [4.2, 6.4, 5.6])
    H2("2.2　サービス定義")
    P("以上の方針に基づき、地域連携型の害獣出没情報共有Webサービス「KemoGuard（ケモガード）」を企画した。"
      "名称は「けもの（獣）」と「ガード（守る）」を組み合わせたもので、地域全体で獣害から暮らしを守るという意味を込めている。サービスの定義を表2にまとめる。")
    TABLE("KemoGuard のサービス定義", ["項目", "内容"], [
        ["サービス名", "KemoGuard（ケモガード）― 地域連携 害獣出没共有サービス"],
        ["コンセプト", "「見つけたら、すぐ地図に。近づいたら、すぐ届く。対応したら、みんなに見える。」"],
        ["ターゲットユーザー", "①地域住民（通学児童の保護者を含む）②農家・観光農園経営者 ③自治体の鳥獣対策担当職員 ④猟友会・鳥獣被害対策実施隊"],
        ["解決する課題", "目撃情報の共有遅れ、危険エリアへの接近の見落とし、出没傾向の把握不足、罠の見回り管理の負担、関係者間の対応状況の不透明さ"],
        ["主要機能", "①出没・被害マップと写真付きリアルタイム投稿 ②監視エリア内・高危険度の自動アラート ③出没傾向の統計ダッシュボード ④通報確認から対応完了までのステータス管理 ⑤罠の監視・捕獲ログ"],
        ["独自性", "位置情報を軸に「住民の通報」「自治体の対応」「猟友会の罠管理」を一つの画面とデータベースで連携させ、監視エリアとの距離計算による自動通知と、見回り漏れの自動検知を組み合わせた点"],
    ], [3.5, 12.7])
    H2("2.3　ターゲット別の提供価値")
    P("同じデータを使いながら、利用者の立場ごとに異なる価値を提供できるよう設計した。")
    BUL([
        "地域住民：自宅周辺や子どもの通学路の最新の出没状況を地図で確認でき、危険が近い場合は画面上部の緊急バナーで即座に気付ける。投稿もスマートフォンで地図をタップするだけで完了する。",
        "農家：畑や観光農園を監視エリアとして登録しておけば、エリア内での出没が自動で通知される。被害時は写真を添えて投稿でき、電気柵の点検や収穫時期の判断に役立つ。",
        "自治体職員：通報が地図と一覧に集約され、未確認・確認中の案件数がサマリーカードで分かる。対応メモを残すことで、住民への説明責任を果たし、担当交代時の引き継ぎも容易になる。",
        "猟友会：罠の設置位置・最終見回り時刻・捕獲実績が一覧で分かり、24時間以上見回っていない罠は自動で「要見回り」と強調される。捕獲時は記録と同時に罠の状態が「捕獲あり」に変わり、止め刺しや回収の手配につながる。",
    ])
    H2("2.4　設計上の方針")
    P("学校や自治体の小規模な環境でも確実に動作させることを重視し、特別なクラウド契約やAPIキーを必要としない構成とした。"
      "地図にはOpenStreetMapとLeafletを用い、サーバはPHPとMySQLという普及した技術で構成して、Docker Composeならコマンド一つで、XAMPPなどの既存環境でもSQLファイルを読み込むだけで起動できるようにした。"
      "また、利用者の多くは高齢者や農作業中の人であることを想定し、入力項目を最小限にして、地図をクリックすれば緯度・経度が自動入力される、獣種でクマを選ぶと危険度が自動で「高」になる、といった入力補助を積極的に取り入れた。")


def chapter3():
    H1("第3章　Webサービス概要・機能要件")
    H2("3.1　ユースケース")
    P("主なアクターと、各アクターが行うユースケースを表3に示す。本サービスは提出課題用のデモとして、ログイン機能を設けず、投稿者や対応者をプルダウンで選択する方式とした（本番運用時の認証については第6章で述べる）。")
    TABLE("主なユースケース", ["アクター", "ユースケース"], [
        ["住民・農家", "出没地図の閲覧、条件での絞り込み、目撃情報の投稿（獣種・危険度・日時・位置・頭数・メモ・写真）、アラート通知の確認"],
        ["自治体職員", "通知の確認、目撃詳細の確認、対応ステータスの更新と対応メモの記録、監視エリアの追加・アラートON/OFF、出没傾向の分析"],
        ["猟友会", "罠の新規設置登録、見回り結果（異常なし・捕獲あり・空はじき・整備）の記録、罠の停止・再稼働、目撃情報への対応記録"],
        ["システム", "投稿時の監視エリア距離判定とアラート自動生成、未読件数・緊急バナーの更新、要見回り罠の自動判定"],
    ], [3.2, 13.0])
    H2("3.2　画面構成と画面遷移")
    P("画面は、全画面共通のヘッダー（サービス名、ナビゲーション、未読件数付き通知ベル、目撃情報投稿ボタン）と、4つの主要画面および投稿モーダルで構成した。画面遷移を図1に、各画面の機能を表4に示す。")
    FIG("screen_flow.png", "画面遷移図", 16)
    TABLE("画面一覧と主な機能", ["画面", "主な機能"], [
        ["ダッシュボード・目撃マップ（index.php）", "サマリーカード4枚（総目撃件数・直近24時間・高危険度・未確認/対応中）、緊急アラートバナー、獣種別に色分けしたピン（クマ=赤、イノシシ=橙、シカ=黄、その他=灰）、監視エリアの半透明円、地図クリックからの投稿、絞り込み付き一覧"],
        ["目撃情報投稿モーダル（全画面共通）", "獣種・危険度の選択（クマ選択時は危険度「高：警戒」を自動選択）、地図クリックまたはプリセット地点による位置指定、日時（初期値は現在時刻）、頭数1〜10、メモ、写真アップロードまたは画像URL"],
        ["目撃詳細（sighting_detail.php）", "詳細情報と写真、ミニ地図と周辺監視エリアまでの距離、対応ステータス更新フォーム（定型メモの挿入ボタン付き）、発信されたアラート、対応履歴タイムライン"],
        ["出没傾向分析・監視エリア（analytics.php）", "獣種別の棒・円グラフ、時間帯別（早朝・日中・夕方・夜間）グラフ、直近7日間の推移、監視エリアの一覧・追加・アラートON/OFF・削除"],
        ["わな監視・捕獲ログ（traps.php）", "罠のサマリー（稼働中・捕獲あり・要見回り・30日捕獲数）、罠設置マップと一覧、見回りログの記録とタイムライン、罠の新規設置、停止・再稼働"],
    ], [5.0, 11.2])
    H2("3.3　機能要件")
    BUL([
        "出没・被害マップ：OpenStreetMap上に目撃地点を獣種別のアイコンで表示し、ポップアップで獣種・危険度・日時・場所・頭数・対応状況を確認できること。",
        "リアルタイム投稿：獣種・日時・位置情報・写真・危険度を入力して投稿でき、投稿直後に地図と一覧へ反映されること。写真はJPEG・PNG・WebP・GIFの5MB以下とする。",
        "危険エリアアラート：危険度が「高」の場合、または有効な監視エリアの半径内で目撃された場合に、アラートを自動生成して未読バッジと緊急バナーへ即時反映すること。",
        "統計ダッシュボード：獣種別・時間帯別・日別の件数をグラフで可視化し、監視エリアごとの出没件数を表示すること。",
        "対応ステータス管理：通報確認（未確認→確認中）と対策完了（対応済）をメモ付きで記録し、履歴をタイムラインで表示すること。対応済になった通報のアラートは既読にすること。",
        "罠監視ログ：罠ごとに見回り結果と捕獲獣種・頭数を記録し、最終見回りから24時間を超えた稼働中の罠を「要見回り」として強調すること。",
    ])
    H2("3.4　非機能要件")
    TABLE("非機能要件", ["区分", "要件と対応"], [
        ["可搬性・導入容易性", "Docker Compose のコマンド1つで Web・DB・phpMyAdmin が起動し、init.sql でサンプルデータ投入まで自動化。XAMPP 等でも動作"],
        ["性能", "地図・統計は JSON API から非同期取得し画面遷移を最小化。検索条件や未読判定にインデックスを設定"],
        ["セキュリティ", "全SQLをPDOプリペアドステートメントで実行、出力エスケープによるXSS対策、列挙値のホワイトリスト検証、アップロード画像のMIME・内容検証と実行禁止、DB・管理画面ポートはローカルのみに公開"],
        ["信頼性", "目撃登録とアラート生成、ステータス更新、見回りログ記録をトランザクションで一括実行し、更新時は行ロックで競合を防止"],
        ["ユーザビリティ", "日本語UI、スマートフォン対応のレスポンシブレイアウト、地図クリックによる座標入力、定型メモボタン、色と記号による状態表示"],
        ["時刻の一貫性", "サーバ・DBは日本時間で統一し、ブラウザからはタイムゾーン付きISO形式で送信。海外のPCからでも日本時間で正しく表示"],
    ], [3.6, 12.6])


def chapter4():
    H1("第4章　システム設計書")
    H2("4.1　アーキテクチャ構成")
    P("システム構成を図2に示す。ブラウザ側はHTMLとTailwind CSSで画面を構成し、Vanilla JavaScriptのFetch APIでPHPのJSON APIを呼び出す。"
      "地図はLeaflet、グラフはChart.jsで描画する。サーバ側はPHP 8.2とApacheのコンテナで、画面のレンダリングとREST形式のJSON APIを提供し、"
      "共通処理（入力検証、ハバーサイン距離計算、アラート生成）はincludes/functions.phpに集約した。データはMySQL 8.0のコンテナに保存し、投稿写真はuploadsディレクトリに保存する。")
    FIG("architecture.png", "システム構成図（Docker Compose）", 13.5)
    H2("4.2　ER図とDBスキーマ")
    P("データベースは7つのテーブルで構成した。図3は稼働中のMySQLのinformation_schemaから自動生成したER図であり、全テーブル・全カラム・主キー・外部キーが実装と一致している。"
      "DDLはdocs/schema.sqlに単体で出力し、database/init.sqlにはDDLとサンプルデータをまとめて収録した。")
    FIG("er_diagram.png", "ER図（全7テーブル・全カラム・主キー/外部キー）", 16)
    TABLE("テーブル一覧", ["テーブル", "役割", "主な外部キー"], [
        ["users", "利用者。role で住民（RESIDENT）・農家（FARMER）・自治体管理者（ADMIN）を区別", "―"],
        ["sightings", "目撃情報。獣種・危険度・対応ステータス・緯度経度・頭数・メモ・写真URL・目撃日時", "user_id → users（NULL可）"],
        ["sighting_updates", "対応履歴。変更前後のステータスと対応メモ、対応者", "sighting_id → sightings、user_id → users"],
        ["zones", "監視エリア。種別（住宅地・農地・通学路）、中心座標、半径、アラート有効フラグ", "―"],
        ["alerts", "アラート。対象の目撃・監視エリア・メッセージ・既読フラグ", "sighting_id → sightings、zone_id → zones（NULL可）"],
        ["traps", "罠。種類（箱わな・くくりわな・囲いわな）、対象獣種、状態、位置、管理者、最終見回り日時", "manager_user_id → users（NULL可）"],
        ["trap_logs", "見回りログ。結果（異常なし・捕獲あり・空はじき・整備）、捕獲獣種と頭数、メモ", "trap_id → traps、user_id → users"],
    ], [3.0, 8.7, 4.5])
    P("設計上の工夫として、まず獣種・危険度・ステータスなどの区分値はENUM型で定義し、DBレベルで不正な値の混入を防いだ。"
      "次に、利用者が削除されても通報や対応履歴そのものは残るよう、users への外部キーは ON DELETE SET NULL とした。一方、目撃情報を削除した場合は関連する履歴とアラートも不要になるため ON DELETE CASCADE とした。"
      "また、一覧の絞り込み（animal_type, risk_level, status）、未読アラートの取得（is_read, created_at）、要見回り判定（status, last_checked_at）に複合インデックスを設定し、データ量が増えても主要な画面が遅くならないようにした。"
      "traps テーブルには最終見回り日時 last_checked_at を非正規化して保持し、毎回 trap_logs を集計しなくても要見回り判定ができるようにしている。")
    H2("4.3　業務・システムフロー")
    P("図4は、住民による通報投稿から、システムによるアラート配信、自治体・猟友会による対応完了までの業務フローとシステム処理を、3つのレーンに分けて示したものである。"
      "住民レーンでは位置と内容を入力し、クマを選んだ場合は危険度が自動で「高」になる。システムレーンでは入力検証の後、トランザクション内で目撃情報を保存し、"
      "有効な監視エリアごとにハバーサイン距離を計算して、危険度が高い場合または半径内の場合にアラートを生成する。"
      "対応者レーンでは通知を受けてステータスを「確認中」に更新し、現地確認や罠の見回りを経て「対応済」で完了となる。")
    FIG("flowchart.png", "業務・システムフロー（通報投稿 → アラート配信 → 自治体対応完了）", 16)
    H2("4.4　シーケンス図")
    P("図5は、利用者が目撃情報を投稿してから、APIでの保存とアラート生成を経て、画面上の未読バッジと緊急バナーに反映されるまでの処理シーケンスである。"
      "写真を選択した時点でupload.phpへ先行してアップロードし、得られたURLを目撃情報と一緒にsightings.phpへ送信する。"
      "sightings.phpは目撃情報のINSERTとgenerate_alerts()によるアラートのINSERTを同一トランザクションで実行し、生成したアラートと最新の未読件数をレスポンスで返す。"
      "ブラウザはその結果でピンと一覧を即時更新し、続けてalerts.phpから通知一覧を再取得してバッジとバナーを更新する。他の利用者の画面にも30秒ごとのポーリングで反映される。")
    FIG("sequence_diagram.png", "シーケンス図（ユーザー投稿 → API → DB保存 → 通知・画面反映）", 16)
    H2("4.5　API設計")
    TABLE("主なAPI", ["メソッド・パス", "内容"], [
        ["GET /api/sightings.php", "目撃一覧（獣種・危険度・ステータスで絞り込み）、?id= で1件"],
        ["POST /api/sightings.php", "目撃登録とアラート自動判定。201で目撃・生成アラート・未読件数を返す"],
        ["POST /api/upload.php", "写真アップロード（multipart）。検証後 uploads/ に保存しURLを返す"],
        ["GET/POST /api/update_status.php", "対応履歴の取得、ステータス更新と履歴保存"],
        ["GET/POST /api/alerts.php", "未読件数とアラート一覧、既読化（read / read_all）"],
        ["GET /api/stats.php", "サマリーと獣種別・時間帯別・日別の統計"],
        ["GET/POST /api/zones.php", "監視エリアの一覧・追加・アラートON/OFF・削除"],
        ["GET/POST /api/traps.php", "罠一覧とサマリー、罠詳細と見回りログ、罠設置、見回りログ記録（action=log）、停止・再稼働（action=set_status）"],
    ], [5.2, 11.0])
    P("APIはすべてJSONで応答し、入力エラー時はHTTP 422と項目別のエラーメッセージを、存在しないデータには404を返す。"
      "画面側はこのエラーメッセージをフォームの下にそのまま表示するため、利用者は何を直せばよいかをすぐに理解できる。")


def chapter5():
    H1("第5章　実装内容とソースコード解説")
    H2("5.1　ディレクトリ構成")
    P("ソースコードはリポジトリの kemoguard ディレクトリにまとめた。主な構成は次のとおりである。")
    CODE("""kemoguard/
├── index.php / sighting_detail.php / analytics.php / traps.php   画面
├── api/        sightings.php, update_status.php, alerts.php, stats.php,
│               zones.php, traps.php, upload.php                    JSON API
├── includes/   bootstrap.php（PDO接続）, functions.php（定数・検証・
│               ハバーサイン・アラート生成）, header.php, footer.php
├── assets/     js/（common, dashboard, detail, analytics, traps）, css/, img/
├── config/database.php        接続設定（環境変数で上書き可能）
├── database/init.sql          DDL + サンプルデータ
├── uploads/                   投稿写真（.htaccess でスクリプト実行禁止）
├── docs/                      design.md, schema.sql, images/, report, presentation
├── docker/Dockerfile, docker-compose.yml""")
    H2("5.2　主要機能の実装ポイント")
    doc.add_heading("(1) ハバーサイン公式による距離判定とアラート生成", level=3)
    P("監視エリアへの接近判定には、地球を球とみなして2地点間の大円距離を求めるハバーサイン公式を用いた。"
      "緯度・経度の差を三角関数で変換し、地球半径6,371kmを掛けてメートル単位の距離を求める。"
      "数百メートル程度の判定であれば十分な精度があり、MySQLの空間拡張に依存しないためXAMPPなどの環境でもそのまま動作する。")
    CODE("""function haversine_distance(float $lat1, float $lng1, float $lat2, float $lng2): float
{
    $earthRadius = 6371000.0;
    $dLat = deg2rad($lat2 - $lat1);
    $dLng = deg2rad($lng2 - $lng1);
    $a = sin($dLat / 2) ** 2
        + cos(deg2rad($lat1)) * cos(deg2rad($lat2)) * sin($dLng / 2) ** 2;
    return $earthRadius * 2 * atan2(sqrt($a), sqrt(1 - $a));
}""")
    P("generate_alerts() はアラートが有効な監視エリアを取得し、各エリアについて上記の距離を計算して、半径以内であれば「【通学路】津久井中央小学校 通学路エリア内（中心から約260m）でクマの目撃情報（危険度：高）」のような具体的なメッセージを生成する。"
      "どのエリアにも該当しないが危険度が高い場合は「高危険度」アラートを1件生成する。この処理は目撃情報のINSERTと同じトランザクション内で実行され、途中でエラーが起きた場合は目撃情報もアラートもロールバックされる。")
    doc.add_heading("(2) 写真付きリアルタイム投稿", level=3)
    P("投稿フォームでは、地図のクリックイベントで取得した緯度・経度を入力欄へ自動設定し、獣種の選択イベントでクマが選ばれた場合に危険度を「高：警戒」へ切り替える。"
      "写真を選ぶと、FormDataでupload.phpへ送信する。サーバ側ではファイルサイズ、finfoによるMIMEタイプ、getimagesizeによる画像としての妥当性を検証し、推測されにくいランダムなファイル名で保存する。"
      "保存先のuploadsディレクトリには.htaccessを置き、PHPの実行を無効化して画像以外の配信を拒否することで、悪意あるファイルのアップロードによる攻撃を防いでいる。")
    doc.add_heading("(3) 対応ステータス管理", level=3)
    P("update_status.phpは、対象の目撃情報をSELECT ... FOR UPDATEで行ロックしてから現在のステータスを確認し、ステータスの更新とsighting_updatesへの履歴INSERTを一括で行う。"
      "複数の担当者が同時に操作しても、変更前ステータスの記録が食い違わない。「対応済」に更新した場合は、その目撃に関連するアラートを既読にして、解決済みの案件が緊急バナーに残り続けないようにした。")
    doc.add_heading("(4) 罠監視ログ", level=3)
    P("traps.phpは、罠一覧の取得時に最終見回りからの経過時間を計算し、稼働中で24時間以上見回られていない罠に needs_check フラグを付けて返す。"
      "画面ではこのフラグを持つ罠を地図上でオレンジの枠付きアイコン、一覧では「要見回り」バッジで強調する。"
      "見回りログの記録時には罠の行をロックし、trap_logsへのINSERT、last_checked_atの更新、捕獲があった場合の状態変更（CAPTURED）を一つのトランザクションで行う。"
      "捕獲獣種と頭数は結果が「捕獲あり」の場合のみ必須とし、それ以外の結果では保存しないよう検証している。")
    doc.add_heading("(5) セキュリティと時刻の扱い", level=3)
    P("SQLはすべてPDOのプリペアドステートメント（エミュレーション無効）で実行し、画面出力はPHPではhtmlspecialchars、JavaScriptでは独自のesc関数でエスケープした。"
      "日時については、ブラウザのローカル時刻をタイムゾーン付きのISO形式に変換して送信し、サーバ側で日本時間に変換して保存する。"
      "表示時もサーバの日時を日本時間として解釈するため、海外のタイムゾーンに設定されたPCで閲覧しても「35分前」などの相対時刻が正しく表示される。この不具合はブラウザテストの過程で発見し、修正したものである。")
    H2("5.3　動作確認結果と画面紹介")
    P("Docker Composeで環境を起動し、相模原市緑区の津久井・相模湖周辺を想定したサンプルデータ（利用者3名、監視エリア3件、目撃情報10件、対応履歴9件、アラート6件、罠5基、見回りログ7件）を投入した状態で、ブラウザによる動作確認を行った。"
      "確認項目と結果を表9に、主要画面を図6〜図11に示す。すべての項目で期待どおりに動作し、ブラウザのコンソールにもアプリケーション由来のエラーは発生しなかった。")
    TABLE("動作確認項目と結果", ["確認項目", "結果"], [
        ["ダッシュボードのサマリーカード・緊急バナー・地図・一覧の表示", "合格"],
        ["獣種別色分けピン、監視エリア円、ポップアップ、絞り込み、一覧から地図へのフォーカス", "合格"],
        ["地図クリックによる緯度経度の自動入力、クマ選択時の危険度自動選択", "合格"],
        ["写真アップロード（画像は保存、PHPファイルは拒否）", "合格"],
        ["通学路エリア内の投稿でアラート生成、未読バッジ3→4、緊急バナー更新", "合格"],
        ["エリア外・危険度低の投稿ではアラートが生成されないこと", "合格"],
        ["ステータス更新（確認中→対応済）と履歴タイムライン、メモ未入力時のエラー表示", "合格"],
        ["統計グラフの表示、監視エリアの追加とアラートON/OFF", "合格"],
        ["罠の要見回り表示、見回りログ記録、捕獲時の状態変更、罠の新規設置", "合格"],
        ["UTC・ニューヨーク・東京のタイムゾーンでの日時表示", "合格（不具合を修正後）"],
    ], [12.2, 4.0])
    FIG("screen_dashboard.png", "ダッシュボード・目撃マップ画面", 15.5)
    P("ダッシュボードでは、上部に直近の高危険度目撃を知らせる赤い緊急バナーと4枚のサマリーカードが並び、その下に地図と目撃一覧が表示される。"
      "地図上の円は監視エリアで、通学路は青、農地は緑、住宅地は紫で区別している。")
    FIG("screen_post_modal.png", "目撃情報の投稿モーダル（地図クリックで座標入力、写真アップロード）", 15.5)
    FIG("screen_post_result.png", "投稿直後の画面（アラート発信トースト、未読バッジ更新）", 15.5)
    P("図8は通学路エリア内でクマの目撃を投稿した直後の画面である。右下にアラート発信のトーストが表示され、通知ベルの未読件数が3から4に増え、新しいピンへ地図が自動でフォーカスしている。")
    FIG("screen_detail.png", "目撃詳細・対応ステータス更新画面", 14)
    FIG("screen_analytics.png", "出没傾向分析・監視エリア管理画面", 13)
    FIG("screen_traps.png", "わな監視・捕獲ログ画面", 14)
    P("わな監視画面では、捕獲があった罠が赤、稼働中の罠が緑、停止中の罠が灰色のアイコンで表示され、最終見回りから24時間を超えた罠はオレンジの枠と「要見回り」バッジで強調される。"
      "右側のパネルで見回り結果を記録すると、一覧とサマリーカードが即座に更新される。")


def chapter6():
    H1("第6章　今後の展望と課題")
    H2("6.1　運用面の課題")
    BUL([
        "認証と権限管理：今回のデモでは操作者をプルダウンで選択しているため、本番運用では自治体職員・猟友会・住民のアカウントを分け、ステータス更新や罠の管理を権限のある利用者に限定する必要がある。自治体の既存アカウント基盤やLINEログインとの連携が考えられる。",
        "情報の信頼性：誤報やいたずら投稿、同一個体の重複投稿への対策が必要である。投稿者の信頼度や写真の有無による重み付け、近接時間・近接地点の投稿をまとめて表示する機能を検討したい。",
        "プライバシーへの配慮：自宅付近の目撃情報は投稿者の住所を推測させる可能性があるため、公開範囲によって位置をぼかす、投稿者名を非表示にするなどの配慮が求められる。",
        "利用の定着：高齢者が多い地域ではWebサービスだけでは情報が届かない。防災無線や回覧板など既存の手段と併用し、自治体職員が電話で受けた通報を代理入力する運用も想定する必要がある。",
        "運用体制とコスト：サーバの保守、データのバックアップ、障害時の連絡体制を誰が担うかを事前に決めておく必要がある。小規模自治体では、複数の自治体による共同利用も現実的な選択肢である。",
    ])
    H2("6.2　機能拡張案")
    BUL([
        "AI画像認識による獣種判定：投稿された写真やセンサーカメラの画像を画像認識モデルで解析し、獣種や頭数を自動推定する。投稿の手間を減らすとともに、誤った獣種選択を補正でき、クマの可能性が高い画像は即座に高危険度アラートとして扱える。",
        "IoT罠センサー連携：箱わなの扉やくくりわなにLPWA（LoRaWANなど）対応の作動センサーを取り付け、作動時に traps.php へ自動で見回りログを登録する。人が毎日見回らなくても捕獲を即座に把握でき、見回り負担を大幅に削減できる。今回設計した trap_logs テーブルと状態遷移は、そのままセンサーからの入力にも利用できる。",
        "プッシュ通知・メール配信：現在はWeb画面上の通知とポーリングによる更新であるため、Web Push、メール、LINE公式アカウントなどで、監視エリアを登録した利用者のスマートフォンへ直接通知する。",
        "出没予測と重点パトロール：蓄積した目撃データに、季節、時間帯、天候、堅果類の豊凶、土地利用などのデータを組み合わせ、機械学習で出没リスクの高いエリアと時間帯を予測し、ヒートマップとして表示する。",
        "オープンデータ連携：自治体の公開する鳥獣出没情報や、国の統計データと連携し、広域での傾向分析や近隣自治体との情報共有を可能にする。",
        "スマートフォンアプリ化：位置情報の自動取得や、オフライン時に投稿を一時保存して電波の届く場所で送信する機能を備えたPWA化により、山間部でも使いやすくする。",
    ])
    H2("6.3　まとめ")
    P("本課題では、クマ・イノシシなどの害獣対策における「情報の共有遅れ」「被害予測の難しさ」「罠の監視負担」「関係者間の連携不足」という課題を整理し、"
      "それらを位置情報を軸に一つのデータベースと画面で解決するWebサービス「KemoGuard」を企画・実装した。"
      "監視エリアとの距離計算による自動アラート、出没傾向の可視化、通報から対応完了までのステータス管理、罠の見回り漏れの自動検知を組み合わせることで、"
      "住民・農家・自治体・猟友会がそれぞれの立場で同じ情報を活用し、限られた人手を優先度の高い現場へ振り向けられることを示した。"
      "実装はDocker Composeでコマンド一つで起動でき、サンプルデータを投入した状態で全画面・全機能の動作をブラウザで確認した。"
      "今後は認証や通知手段の整備に加えて、AI画像認識やIoT罠センサーとの連携によって、人の手による作業をさらに減らし、地域全体で獣害に強い仕組みづくりに貢献していきたい。")
    H1("参考資料")
    for ref in [
        "農林水産省「全国の野生鳥獣による農作物被害状況について」（各年度版）",
        "環境省「クマ類による人身被害について［速報値］」「クマ類の出没対応マニュアル」",
        "環境省「狩猟免許所持者数等の推移」",
        "神奈川県「神奈川県ツキノワグマ管理計画」「神奈川県イノシシ管理計画」",
        "Leaflet ドキュメント https://leafletjs.com/ ／ OpenStreetMap https://www.openstreetmap.org/",
        "Chart.js ドキュメント https://www.chartjs.org/ ／ PHP マニュアル https://www.php.net/manual/ja/",
    ]:
        doc.add_paragraph(ref, style="List Bullet")


def main():
    setup_styles()
    cover()
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    add_page_number(sec)
    sec.footer.is_linked_to_previous = False
    toc()
    chapter1()
    chapter2()
    chapter3()
    chapter4()
    chapter5()
    chapter6()
    out = DOCS / "report.docx"
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
