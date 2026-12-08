#!/usr/bin/env python3
"""SubscNote のソースコードを解析し、アプリ仕様書・プレゼン資料・図表・ソースコードZIPを生成する。

    python3 docs/tools/generate_docs.py [--date YYYY-MM-DD] [--preview-dir DIR]

--preview-dir を指定すると、LibreOffice で docx / pptx を PDF に変換し、各ページを PNG にして保存する。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PRGB
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn as pqn
from pptx.util import Emu, Inches
from pptx.util import Pt as PPt

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
IMAGES = DOCS / "images"
SCREENSHOTS = IMAGES / "screenshots"
SRC = REPO / "app/src/main/java/com/subscnote"
TEST_SRC = REPO / "app/src/test/java/com/subscnote"

FONT = "Noto Sans CJK JP"
MONO_FONT = "Noto Sans Mono CJK JP"
REPO_URL = "https://github.com/Take1945/daigaku"
CATCHPHRASE = "サブスクの「いくら」と「いつ」を、ひと目で。"
PRIMARY = (0x39, 0x49, 0xAB)
PRIMARY_LIGHT = (0xE8, 0xEA, 0xF6)
ACCENT = (0xFB, 0x8C, 0x00)
GRAY = (0x61, 0x61, 0x61)


# ---------------------------------------------------------------------------
# 1. ソースコード解析
# ---------------------------------------------------------------------------

KOTLIN_TO_SQLITE = {"Long": "INTEGER", "Int": "INTEGER", "String": "TEXT", "Boolean": "INTEGER", "Double": "REAL"}


@dataclass
class Column:
    name: str
    kotlin_type: str
    primary_key: bool = False
    auto_generate: bool = False
    default: str | None = None

    @property
    def sqlite_type(self) -> str:
        return KOTLIN_TO_SQLITE.get(self.kotlin_type, "TEXT")


@dataclass
class EnumInfo:
    name: str
    entries: list[tuple[str, list[str]]]  # (定数名, コンストラクタ引数)


@dataclass
class AppInfo:
    app_name: str
    version_name: str
    version_code: str
    application_id: str
    namespace: str
    min_sdk: int
    target_sdk: int
    compile_sdk: int
    jvm_target: str
    gradle_version: str
    versions: dict[str, str]
    permissions: list[str]
    table_name: str
    db_name: str
    db_version: str
    columns: list[Column]
    routes: dict[str, str]
    nav_arg: str
    billing_cycles: EnumInfo
    categories: EnumInfo
    sort_orders: EnumInfo
    notify_options: list[int]
    notify_off: int
    notify_default: int
    validator_messages: dict[str, str]
    work_name: str
    work_interval: str
    notification_title: str
    channel_id: str
    dao_methods: list[tuple[str, str]]
    kotlin_files: list[Path]
    tests: list[tuple[str, int]]
    tracked_files: list[str]
    commit: str
    extras: dict[str, str] = field(default_factory=dict)


def read(rel: str | Path) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


def must(pattern: str, text: str, what: str, flags: int = 0) -> re.Match:
    m = re.search(pattern, text, flags)
    if not m:
        raise SystemExit(f"解析に失敗しました: {what}")
    return m


def parse_enum(path: Path) -> EnumInfo:
    text = path.read_text(encoding="utf-8")
    name = must(r"enum class (\w+)", text, f"enum in {path.name}").group(1)
    body = text.split("{", 1)[1].split(";", 1)[0]
    entries = []
    for m in re.finditer(r"(\w+)\(([^)]*)\)", body):
        args = [a.strip().strip('"') for a in m.group(2).split(",")]
        entries.append((m.group(1), args))
    return EnumInfo(name, entries)


def parse_entity(text: str) -> tuple[str, list[Column]]:
    table = must(r'@Entity\(tableName = "(\w+)"\)', text, "Entity tableName").group(1)
    columns = []
    for line in text.splitlines():
        m = re.search(r"val (\w+): (\w+)", line)
        if not m:
            continue
        col = Column(m.group(1), m.group(2))
        if "@PrimaryKey" in line:
            col.primary_key = True
            col.auto_generate = "autoGenerate = true" in line
        d = re.search(r'defaultValue = "([^"]*)"', line)
        if d:
            col.default = d.group(1)
        columns.append(col)
    return table, columns


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, check=True, capture_output=True, text=True).stdout


def analyze() -> AppInfo:
    gradle = read("app/build.gradle.kts")
    toml = read("gradle/libs.versions.toml")
    versions_block = toml.split("[versions]", 1)[1].split("[", 1)[0]
    versions = dict(re.findall(r'^(\w+)\s*=\s*"([^"]+)"', versions_block, re.M))

    def g(key: str) -> str:
        return must(rf"{key}\s*=\s*\"?([\w.]+)\"?", gradle, key).group(1)

    manifest = read("app/src/main/AndroidManifest.xml")
    table, columns = parse_entity(read(SRC / "data/local/SubscriptionEntity.kt"))
    db = read(SRC / "data/local/AppDatabase.kt")
    nav = read(SRC / "ui/navigation/SubscNoteNavHost.kt")
    routes = dict(re.findall(r'const val (HOME|SETTINGS|ADD_EDIT) = "([^"]+)"', nav))
    nav_arg = must(r'ARG_SUBSCRIPTION_ID = "(\w+)"', nav, "nav arg").group(1)
    routes["ADD_EDIT"] = routes["ADD_EDIT"].replace("$ARG_SUBSCRIPTION_ID", nav_arg)
    notify = read(SRC / "domain/model/NotifyTiming.kt")
    validator = read(SRC / "domain/logic/SubscriptionValidator.kt")
    scheduler = read(SRC / "notification/ReminderScheduler.kt")
    reminder = read(SRC / "domain/logic/ReminderLogic.kt")
    helper = read(SRC / "notification/NotificationHelper.kt")
    dao = read(SRC / "data/local/SubscriptionDao.kt")
    dao_methods = re.findall(r"(?:@(Query\(\"[^\"]+\"\)|Insert|Update)\s*\n\s*)(?:suspend )?fun (\w+)", dao)

    tests = []
    for p in sorted(TEST_SRC.rglob("*Test.kt")):
        tests.append((p.stem, p.read_text(encoding="utf-8").count("@Test")))

    strings = read("app/src/main/res/values/strings.xml")
    tracked = [f for f in git("ls-files").splitlines() if not f.startswith("docs/")]
    return AppInfo(
        app_name=must(r'name="app_name">([^<]+)<', strings, "app_name").group(1),
        version_name=g("versionName"),
        version_code=g("versionCode"),
        application_id=g("applicationId"),
        namespace=g("namespace"),
        min_sdk=int(g("minSdk")),
        target_sdk=int(g("targetSdk")),
        compile_sdk=int(g("compileSdk")),
        jvm_target=g("jvmTarget"),
        gradle_version=must(r"gradle-([\d.]+)-bin", read("gradle/wrapper/gradle-wrapper.properties"), "gradle").group(1),
        versions=versions,
        permissions=re.findall(r'uses-permission android:name="android\.permission\.(\w+)"', manifest),
        table_name=table,
        db_name=must(r'"(\w+\.db)"', db, "db name").group(1),
        db_version=must(r"version = (\d+)", db, "db version").group(1),
        columns=columns,
        routes=routes,
        nav_arg=nav_arg,
        billing_cycles=parse_enum(SRC / "domain/model/BillingCycle.kt"),
        categories=parse_enum(SRC / "domain/model/Category.kt"),
        sort_orders=parse_enum(SRC / "domain/model/SortOrder.kt"),
        notify_options=[int(x) for x in must(r"listOf\(([\d, ]+)\)", notify, "notify options").group(1).split(",")],
        notify_off=int(must(r"OFF = (-?\d+)", notify, "OFF").group(1)),
        notify_default=int(must(r"DEFAULT_DAYS_BEFORE = (\d+)", notify, "default").group(1)),
        validator_messages=dict(re.findall(r'const val (\w+) = "([^"]+)"', validator)),
        work_name=must(r'WORK_NAME = "(\w+)"', scheduler, "work name").group(1),
        work_interval=" ".join(must(r"PeriodicWorkRequestBuilder<\w+>\((\d+), TimeUnit\.(\w+)\)", scheduler, "interval").groups()),
        notification_title=must(r'NOTIFICATION_TITLE = "([^"]+)"', reminder, "title").group(1),
        channel_id=must(r'CHANNEL_ID = "(\w+)"', helper, "channel").group(1),
        dao_methods=[(m[1], m[0]) for m in dao_methods],
        kotlin_files=sorted(SRC.rglob("*.kt")),
        tests=tests,
        tracked_files=tracked,
        commit=git("rev-parse", "--short", "HEAD").strip(),
    )


# ---------------------------------------------------------------------------
# 2. 図表（Graphviz）
# ---------------------------------------------------------------------------

def run_dot(name: str, source: str) -> Path:
    IMAGES.mkdir(parents=True, exist_ok=True)
    out = IMAGES / f"{name}.png"
    subprocess.run(["dot", "-Tpng", "-Gdpi=200", "-o", str(out)], input=source.encode("utf-8"), check=True)
    return out


GRAPH_DEFAULTS = f'''
  graph [fontname="{FONT}", bgcolor="white", pad="0.3", nodesep="0.5", ranksep="0.6"];
  node  [fontname="{FONT}", fontsize=12, style="rounded,filled", shape=box, color="#3949AB", fillcolor="#E8EAF6", penwidth=1.4];
  edge  [fontname="{FONT}", fontsize=10, color="#455A64", fontcolor="#263238"];
'''


def screen_transition_dot(info: AppInfo) -> str:
    r = info.routes
    return f'''digraph G {{
  {GRAPH_DEFAULTS}
  rankdir=LR;
  launch [label="アプリ起動\\n(MainActivity)", shape=circle, fillcolor="#263238", fontcolor="white", width=1.2];
  notif  [label="リマインダー通知\\n（タップ）", shape=note, fillcolor="#FFF3E0", color="#FB8C00"];
  home   [label=<<b>SCR-01 ホーム</b><br/><font point-size="10">route: {r["HOME"]}<br/>合計・一覧・絞り込み・並び替え</font>>];
  add    [label=<<b>SCR-02 登録・編集</b><br/><font point-size="10">route: add_edit?{info.nav_arg}=…<br/>ID なし＝新規 / ID あり＝編集</font>>];
  settings [label=<<b>SCR-03 設定</b><br/><font point-size="10">route: {r["SETTINGS"]}<br/>通知権限・テスト通知・バージョン</font>>];
  date   [label="DLG-01\\n日付選択\\n(DatePickerDialog)", fillcolor="#F5F5F5", color="#757575"];
  del    [label="DLG-02\\n削除確認\\n(AlertDialog)", fillcolor="#F5F5F5", color="#757575"];
  perm   [label="SYS-01\\n通知権限ダイアログ\\n(Android 13+)", shape=box3d, fillcolor="#ECEFF1", color="#546E7A", style="filled"];
  sys    [label="SYS-02\\n端末の通知設定", shape=box3d, fillcolor="#ECEFF1", color="#546E7A", style="filled"];

  launch -> home [label="起動（更新日を自動繰り越し）"];
  notif -> home [label="アプリを開く"];
  home -> add [label="＋ボタン（新規）"];
  home -> add [label="一覧の項目をタップ（編集）"];
  add -> home [label="保存する / 削除確定 / 戻る"];
  home -> settings [label="歯車アイコン"];
  settings -> home [label="戻る"];
  add -> date [label="カレンダーアイコン", style=dashed];
  date -> add [label="OK / キャンセル", style=dashed];
  add -> del [label="削除する（編集時のみ）", style=dashed];
  del -> add [label="キャンセル", style=dashed];
  settings -> perm [label="通知を許可する\\n（未許可時）", style=dashed];
  add -> perm [label="通知を許可する\\n（通知ON・未許可時）", style=dashed];
  settings -> sys [label="端末の通知設定を開く", style=dashed];
  {{rank=same; add; settings}}
}}'''


def er_dot(info: AppInfo) -> str:
    rows = []
    for c in info.columns:
        key = "PK" if c.primary_key else ""
        cons = []
        if c.auto_generate:
            cons.append("AUTOINCREMENT")
        cons.append("NOT NULL")
        if c.default is not None:
            cons.append(f"DEFAULT '{c.default}'")
        rows.append(
            f'<tr><td align="center">{f"<b>{key}</b>" if key else " "}</td><td align="left">{c.name}</td>'
            f'<td align="left">{c.sqlite_type}</td><td align="left">{c.kotlin_type}</td>'
            f'<td align="left"><font point-size="9">{" ".join(cons)}</font></td></tr>'
        )
    table = (
        '<<table border="0" cellborder="1" cellspacing="0" cellpadding="6" bgcolor="white">'
        f'<tr><td colspan="5" bgcolor="#3949AB"><font color="white"><b>{info.table_name}</b>（SubscriptionEntity）</font></td></tr>'
        '<tr><td bgcolor="#E8EAF6">キー</td><td bgcolor="#E8EAF6">カラム</td><td bgcolor="#E8EAF6">SQLite型</td>'
        '<td bgcolor="#E8EAF6">Kotlin型</td><td bgcolor="#E8EAF6">制約</td></tr>'
        + "".join(rows) + "</table>>"
    )

    def enum_node(title: str, items: list[str]) -> str:
        body = "".join(f'<tr><td align="left">{i}</td></tr>' for i in items)
        return ('<<table border="0" cellborder="1" cellspacing="0" cellpadding="4" bgcolor="white">'
                f'<tr><td bgcolor="#FFF3E0"><b>{title}</b></td></tr>{body}</table>>')

    cycles = [f"{n}（{a[0]}）" for n, a in info.billing_cycles.entries]
    cats = [f"{n}（{a[0]}）" for n, a in info.categories.entries]
    notify = [f"{info.notify_off}：通知OFF"] + [f"{d}：{'当日' if d == 0 else f'{d}日前'}" for d in info.notify_options]
    return f'''digraph G {{
  {GRAPH_DEFAULTS}
  rankdir=LR;
  subgraph cluster_db {{
    label=<<b>Room データベース  {info.db_name}</b>（version {info.db_version}）>; fontsize=13;
    style="rounded,dashed"; color="#3949AB";
    subs [shape=plain, style="", label={table}];
  }}
  node [shape=plain, style=""];
  cycle [label={enum_node("BillingCycle（billingCycle の値）", cycles)}];
  cat   [label={enum_node("Category（category の値）", cats)}];
  ntf   [label={enum_node("notifyDaysBefore の値", notify)}];
  edge [style=dashed, arrowhead=none, color="#FB8C00"];
  subs -> cycle; subs -> cat; subs -> ntf;
}}'''


def flow_rollover_dot(info: AppInfo) -> str:
    return f'''digraph G {{
  {GRAPH_DEFAULTS}
  rankdir=TB; ranksep="0.4";
  node [width=3.2];
  s1 [label="アプリ起動\\n（HomeViewModel 初期化）", shape=oval, fillcolor="#263238", fontcolor="white"];
  s2 [label="ReminderWorker 実行\\n（WorkManager・{info.work_interval.replace("HOURS", "時間")}ごと）", shape=oval, fillcolor="#263238", fontcolor="white"];
  a  [label="① 今日の日付を取得\\nLocalDate.now(ZoneId.systemDefault())"];
  b  [label="② 全サブスクを DB から取得"];
  c  [label="③ nextBillingDate < 今日 ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=3.6];
  d  [label="④ 周期分を加算して今日以降まで繰り越す\\n月額 +1か月 / 年額 +1年 / 週間 +7日"];
  e  [label="⑤ 条件付き UPDATE で更新日だけを保存\\n（読み取り時の値のままの行のみ）"];
  f  [label="⑥ 次のサブスクへ（全件処理するまで）", shape=box];
  g  [label="起動時：一覧と合計金額を表示", shape=oval, fillcolor="#C5CAE9"];
  h  [label="⑦ notifyDaysBefore ≥ 0 ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=3.6];
  i  [label="⑧ 更新日（次回 / その次の周期）までの日数\\n＝ notifyDaysBefore ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=4.4];
  j  [label="⑨ 通知権限あり ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=3.0];
  k  [label="⑩ 通知を発行\\n「{info.notification_title}」\\n『名前』（¥金額）の更新日があと○日 / 本日です。", fillcolor="#FFE0B2", color="#FB8C00"];
  z  [label="終了（次回は24時間後）", shape=oval, fillcolor="#C5CAE9"];
  s1 -> a; s2 -> a; a -> b; b -> c;
  c -> d [label="はい"]; d -> e; e -> f;
  c -> f [label="いいえ"];
  f -> g [label="起動時"];
  f -> h [label="ワーカー実行時"];
  h -> i [label="はい"]; h -> z [label="いいえ（通知OFF）"];
  i -> j [label="はい"]; i -> z [label="いいえ"];
  j -> k [label="はい"]; j -> z [label="いいえ"];
  k -> z;
}}'''


def flow_save_dot(info: AppInfo) -> str:
    m = info.validator_messages
    return f'''digraph G {{
  {GRAPH_DEFAULTS}
  rankdir=TB; ranksep="0.4";
  node [width=3.2];
  s  [label="「保存する」をタップ", shape=oval, fillcolor="#263238", fontcolor="white"];
  a  [label="① 保存中・保存済み ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00"];
  x  [label="何もしない（連打を無視）", fillcolor="#F5F5F5", color="#757575"];
  b  [label="② 入力チェック\\nサービス名：空欄不可\\n金額：0以上の整数", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=3.8];
  e  [label="③ 項目の下にエラーを表示\\n「{m["NAME_REQUIRED"]}」\\n「{m["PRICE_REQUIRED"]}」/「{m["PRICE_INVALID"]}」", fillcolor="#FFEBEE", color="#E53935"];
  c  [label="④ Subscription を作成\\n通知OFF のとき notifyDaysBefore = {info.notify_off}"];
  d  [label="⑤ 新規 ?", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=2.4];
  ins [label="⑥a INSERT（createdAt = 現在時刻）"];
  upd [label="⑥b UPDATE（createdAt は維持）"];
  f  [label="⑦ 通知設定が変わり、今日が通知日 ?\\n（過去の日付は繰り越してから判定）", shape=diamond, fillcolor="#FFF3E0", color="#FB8C00", width=4.6];
  g  [label="⑧ その場で通知を発行", fillcolor="#FFE0B2", color="#FB8C00"];
  z  [label="⑨ ホーム画面へ戻る\\n（一覧と合計は Flow で自動更新）", shape=oval, fillcolor="#C5CAE9"];
  s -> a; a -> x [label="はい"]; a -> b [label="いいえ"];
  b -> e [label="NG"]; b -> c [label="OK"];
  c -> d; d -> ins [label="はい"]; d -> upd [label="いいえ（編集）"];
  ins -> f; upd -> f;
  f -> g [label="はい"]; f -> z [label="いいえ"]; g -> z;
}}'''


def generate_diagrams(info: AppInfo) -> dict[str, Path]:
    return {
        "screen": run_dot("screen_transition", screen_transition_dot(info)),
        "er": run_dot("er_diagram", er_dot(info)),
        "flow_rollover": run_dot("flow_rollover_reminder", flow_rollover_dot(info)),
        "flow_save": run_dot("flow_save", flow_save_dot(info)),
    }


# ---------------------------------------------------------------------------
# 3. 共通の文章データ（コードから読み取れない企画内容はここに記述）
# ---------------------------------------------------------------------------

FILE_ROLES = {
    "MainActivity.kt": "唯一の Activity。edge-to-edge を有効にし、テーマとナビゲーションを表示する",
    "SubscNoteApplication.kt": "Application クラス。依存コンテナ生成・通知チャンネル作成・定期ワーカー登録",
    "AppContainer.kt": "手動 DI コンテナ。Room とリポジトリを遅延生成する",
    "AppDatabase.kt": "Room データベース定義（シングルトン）",
    "SubscriptionDao.kt": "subscriptions テーブルへの SQL（監視・取得・追加・更新・削除・更新日の条件付き更新）",
    "SubscriptionEntity.kt": "subscriptions テーブルの Entity",
    "OfflineSubscriptionRepository.kt": "Room を使うリポジトリ実装",
    "SubscriptionMapper.kt": "Entity とドメインモデルの相互変換（日付⇔エポックミリ秒）",
    "SubscriptionRepository.kt": "リポジトリのインターフェースと、更新日の自動繰り越し処理",
    "BillingDateRoller.kt": "次回更新日を今日以降まで繰り越す計算",
    "DateUtils.kt": "タイムゾーンを考慮した日付変換・表示形式・残り日数ラベル",
    "PriceCalculator.kt": "月額換算・今月の合計・年間予測・円表記",
    "ReminderLogic.kt": "通知対象の判定と通知本文の作成",
    "SubscriptionSorter.kt": "カテゴリでの絞り込みと3種類の並び替え",
    "SubscriptionValidator.kt": "サービス名・金額の入力チェック",
    "BillingCycle.kt": "支払いサイクル（月額・年額・週間）",
    "Category.kt": "カテゴリ（表示名とアイコン色）",
    "NotifyTiming.kt": "通知タイミングの選択肢と OFF 値",
    "SortOrder.kt": "並び替えの種類",
    "Subscription.kt": "画面とロジックで使うドメインモデル",
    "NotificationHelper.kt": "通知チャンネル・権限確認・通知発行・テスト通知",
    "ReminderScheduler.kt": "24時間ごとの PeriodicWorkRequest を一意に登録",
    "ReminderWorker.kt": "定期実行で更新日の繰り越しとリマインダー通知を行う",
    "AppViewModelProvider.kt": "ViewModel のファクトリ",
    "AddEditScreen.kt": "登録・編集画面の Compose UI",
    "AddEditViewModel.kt": "登録・編集画面の状態管理・入力チェック・保存・削除",
    "Modifiers.kt": "クリック処理の補助 Modifier",
    "CategoryIcon.kt": "カテゴリ色の丸アイコン",
    "HomeScreen.kt": "ホーム画面の Compose UI（合計カード・タブ・並び替え・一覧）",
    "HomeViewModel.kt": "ホーム画面の状態管理（絞り込み・並び替え・合計・起動時の繰り越し）",
    "SubscNoteNavHost.kt": "Navigation Compose のルート定義",
    "Theme.kt": "Material 3 のテーマ",
}


def tech_stack(info: AppInfo) -> list[tuple[str, str]]:
    v = info.versions
    return [
        ("対象OS", f"Android 8.0（API {info.min_sdk}）以上 / targetSdk {info.target_sdk}（Android 15）"),
        ("対象機種", "Android スマートフォン（縦画面）。動作確認：Android 15 エミュレータ"),
        ("開発言語", f"Kotlin {v.get('kotlin', '')}（JVM {info.jvm_target}）"),
        ("UI", f"Jetpack Compose（BOM {v.get('composeBom', '')}）/ Material 3"),
        ("画面遷移", f"Navigation Compose {v.get('navigationCompose', '')}"),
        ("アーキテクチャ", "MVVM（ViewModel + StateFlow + Repository）、手動 DI（AppContainer）"),
        ("データベース", f"Room {v.get('room', '')}（SQLite）"),
        ("バックグラウンド処理", f"WorkManager {v.get('workManager', '')}（PeriodicWorkRequest）"),
        ("通知", "NotificationCompat / POST_NOTIFICATIONS 権限（Android 13 以上）"),
        ("非同期処理", f"Kotlin Coroutines {v.get('coroutines', '')} / Flow"),
        ("ビルド", f"Gradle {info.gradle_version}（Kotlin DSL・Version Catalog）/ AGP {v.get('agp', '')}"),
        ("テスト", f"JUnit {v.get('junit', '')} / kotlinx-coroutines-test（単体テスト {sum(n for _, n in info.tests)} 件）"),
        ("権限", ", ".join(info.permissions) + "（インターネット権限なし・データは端末内のみ）"),
    ]


def main_features(info: AppInfo) -> list[tuple[str, str, str]]:
    cats = "・".join(a[0] for _, a in info.categories.entries)
    sorts = "・".join(a[0] for _, a in info.sort_orders.entries)
    return [
        ("支払合計の自動計算", "月額換算で今月の合計と年間予測を表示（年額は÷12切り捨て、週間は×4）", "PriceCalculator"),
        ("一覧・絞り込み・並び替え", f"カテゴリ（{cats}）で絞り込み、{sorts}で並び替え", "HomeViewModel / SubscriptionSorter"),
        ("残り日数の表示", "次回更新日（YYYY/MM/DD）と「あと3日」「今日更新」のバッジ", "DateUtils"),
        ("登録・編集・削除", "サービス名・金額・サイクル・更新日・カテゴリ・通知・メモを登録。削除は確認ダイアログ付き", "AddEditViewModel"),
        ("更新日の自動繰り越し", "過ぎた更新日を起動時と毎日の定期処理で次の更新日に進める", "BillingDateRoller"),
        ("リマインダー通知", "更新日の当日・1日前・3日前・7日前に通知（1日1回チェック）", "ReminderWorker / ReminderLogic"),
        ("通知権限・テスト通知", "Android 13 以上の通知権限リクエスト、端末設定への誘導、テスト通知", "SettingsScreen / NotificationHelper"),
    ]


def screen_list(info: AppInfo) -> list[tuple[str, str, str, str]]:
    r = info.routes
    return [
        ("SCR-01", "ホーム", f"HomeScreen\n{r['HOME']}", "支払合計（今月・年間予測）、カテゴリタブ、並び替え、サブスク一覧を表示する起動画面"),
        ("SCR-02", "サブスク登録・編集", f"AddEditScreen\n{r['ADD_EDIT']}", f"{info.nav_arg} がなければ新規登録、あれば編集。編集時のみ削除できる"),
        ("SCR-03", "設定", f"SettingsScreen\n{r['SETTINGS']}", "通知権限の確認・リクエスト、端末の通知設定を開く、テスト通知、バージョン表示"),
        ("DLG-01", "日付選択", "DatePickerDialog", "次回更新日をカレンダーから選ぶ"),
        ("DLG-02", "削除確認", "AlertDialog", "「削除」で DB から削除してホームへ戻る。「キャンセル」で閉じる"),
        ("SYS-01", "通知権限ダイアログ", "OS 標準", "Android 13 以上で POST_NOTIFICATIONS を求める"),
        ("SYS-02", "端末の通知設定", "OS 標準", "アプリの通知設定画面（Android 8.0 以上）"),
    ]


def transitions() -> list[tuple[str, str, str, str]]:
    return [
        ("アプリ起動", "ランチャーからタップ", "SCR-01", "起動時に過ぎた更新日を繰り越す"),
        ("通知", "リマインダー通知をタップ", "SCR-01", "MainActivity を開く"),
        ("SCR-01", "右下の＋ボタン", "SCR-02（新規）", "—"),
        ("SCR-01", "一覧の項目をタップ", "SCR-02（編集）", "subscriptionId を渡す"),
        ("SCR-01", "トップバーの歯車アイコン", "SCR-03", "—"),
        ("SCR-02", "保存する", "SCR-01", "入力チェック OK のときのみ"),
        ("SCR-02", "削除する → 削除", "DLG-02 → SCR-01", "編集時のみ表示"),
        ("SCR-02", "カレンダーアイコン", "DLG-01", "OK で日付を反映"),
        ("SCR-02", "通知を許可する", "SYS-01", "通知ON かつ権限なしのとき表示"),
        ("SCR-02 / SCR-03", "戻る（←・端末の戻る）", "SCR-01", "SCR-02 は保存せずに戻る"),
        ("SCR-03", "通知を許可する", "SYS-01", "権限なしのとき表示。Android 12 以下は SYS-02"),
        ("SCR-03", "端末の通知設定を開く", "SYS-02", "—"),
    ]


def screen_designs(info: AppInfo) -> list[dict]:
    m = info.validator_messages
    cats = "・".join(a[0] for _, a in info.categories.entries)
    sorts = "・".join(a[0] for _, a in info.sort_orders.entries)
    cycles = "・".join(f"{a[0]}（{n}）" for n, a in info.billing_cycles.entries)
    notify = "・".join("当日" if d == 0 else f"{d}日前" for d in info.notify_options)
    return [
        {
            "title": "SCR-01 ホーム画面（HomeScreen / HomeViewModel）",
            "shot": "home.png",
            "items": [
                ("トップバー", "TopAppBar", "タイトル「SubscNote」、右端に設定（歯車）アイコン"),
                ("サマリーカード", "Card", "今月の支払合計・年間の支払予測（円、3桁区切り）。全カテゴリの合計"),
                ("カテゴリタブ", "ScrollableTabRow", f"すべて・{cats}"),
                ("並び替え", "FilterChip ×3", f"{sorts}（初期値：更新日が近い順）"),
                ("サブスク一覧", "LazyColumn + Card", "カテゴリ色アイコン（頭文字）、サービス名、「¥1,080 / 月」、次回更新日（YYYY/MM/DD）"),
                ("残り日数バッジ", "Surface", "「今日更新」（赤）、「あと1〜3日」（強調色）、「あとN日」（通常色）"),
                ("空の状態", "Text", "未登録：「まだサブスクが登録されていません。右下の「＋」ボタンから登録しましょう。」／絞り込みで0件：「このカテゴリのサブスクはまだありません」"),
                ("FAB", "FloatingActionButton", "右下の「＋」"),
            ],
            "actions": [
                ("歯車アイコン", "設定画面へ遷移"),
                ("カテゴリタブ", "一覧を選んだカテゴリだけに絞り込む（合計金額は変わらない）"),
                ("並び替えチップ", "更新日が近い順：更新日→登録日時／金額が高い順：月額換算額→金額／登録順：登録日時"),
                ("一覧の項目", "その項目の編集画面へ遷移"),
                ("＋ボタン", "新規登録画面へ遷移"),
                ("画面表示時", "過ぎた更新日を自動で繰り越す。一覧と合計は DB の変更に合わせて自動更新（Flow）"),
            ],
            "validation": [("—", "入力項目がないため入力チェックなし。月額換算：月額＝金額、年額＝金額÷12（切り捨て）、週間＝金額×4。年間予測＝月額換算合計×12")],
        },
        {
            "title": "SCR-02 サブスク登録・編集画面（AddEditScreen / AddEditViewModel）",
            "shot": "add_edit.png",
            "items": [
                ("トップバー", "TopAppBar", "新規：「サブスクを登録」／編集：「サブスクを編集」、左に戻る（←）"),
                ("サービス名 *", "OutlinedTextField", "必須。前後の空白は保存時に除去"),
                ("金額（円） *", "OutlinedTextField（数字キーボード）", "必須。先頭に「¥」。カンマ・¥・空白は入力時に除去"),
                ("支払いサイクル", "SegmentedButton", f"{cycles}。初期値：月額"),
                ("次回更新日", "読み取り専用 TextField + DatePickerDialog", "YYYY/MM/DD。初期値：今日"),
                ("カテゴリ", "ExposedDropdownMenuBox", f"{cats}（色アイコン付き）。初期値：エンタメ"),
                ("リマインダー通知", "Switch + FilterChip", f"初期値：ON・{info.notify_default}日前。ON のとき {notify} を選択"),
                ("通知権限の警告", "Text + Button", "通知ON かつ権限がないときに警告と「通知を許可する」を表示"),
                ("メモ・解約URL", "OutlinedTextField（複数行）", "任意"),
                ("保存する", "Button", "保存中は押せない"),
                ("削除する", "OutlinedButton（赤）", "編集時のみ表示"),
            ],
            "actions": [
                ("保存する", "入力チェック→ DB に追加（新規）または更新（編集）→ 今日が通知日なら即時通知 → 前の画面へ戻る。連打しても1回だけ保存"),
                ("削除する", "確認ダイアログ「「名前」を削除しますか？この操作は取り消せません。」を表示"),
                ("ダイアログ：削除", "DB から削除して前の画面へ戻る"),
                ("ダイアログ：キャンセル", "ダイアログを閉じる"),
                ("カレンダーアイコン", "DatePickerDialog を開き、OK で日付を反映"),
                ("通知を許可する", "Android 13 以上で通知権限ダイアログを表示"),
                ("← / 端末の戻る", "保存せずに前の画面へ戻る"),
            ],
            "validation": [
                ("サービス名", f"空欄・空白のみ → 「{m['NAME_REQUIRED']}」"),
                ("金額", f"空欄 → 「{m['PRICE_REQUIRED']}」"),
                ("金額", f"数字以外を含む（小数点・マイナスなど）、または Int の範囲外 → 「{m['PRICE_INVALID']}」"),
                ("エラーの解除", "その項目を入力し直すとエラー表示を消す"),
                ("通知OFF", f"notifyDaysBefore に {info.notify_off} を保存"),
            ],
        },
        {
            "title": "SCR-03 設定画面（SettingsScreen）",
            "shot": "settings.png",
            "items": [
                ("トップバー", "TopAppBar", "タイトル「設定」、左に戻る（←）"),
                ("通知の状態", "Text", "「通知は許可されています」（青）／「通知が許可されていません」（赤）"),
                ("通知を許可する", "Button", "権限がないときのみ表示"),
                ("端末の通知設定を開く", "OutlinedButton", "常に表示"),
                ("テスト通知を送信", "OutlinedButton", "常に表示"),
                ("アプリ情報", "Card", f"「SubscNote」「バージョン v{info.version_name}」"),
            ],
            "actions": [
                ("通知を許可する", "Android 13 以上：権限ダイアログ。拒否時はトーストで端末設定からの許可を案内。Android 12 以下：端末の通知設定を開く"),
                ("端末の通知設定を開く", "アプリの通知設定画面を開く"),
                ("テスト通知を送信", "「SubscNote テスト通知」を即時発行。権限がないときは送信できない旨をトースト表示"),
                ("画面に戻ったとき", "通知の状態を再確認して表示を更新"),
            ],
            "validation": [("—", "入力項目がないため入力チェックなし")],
        },
    ]


COLUMN_DESCRIPTIONS = {
    "id": "サブスクID（自動採番）",
    "name": "サービス名",
    "price": "支払金額（円）",
    "billingCycle": "支払いサイクル（MONTHLY / YEARLY / WEEKLY）",
    "nextBillingDate": "次回更新日。端末のタイムゾーンでのその日 0:00 のエポックミリ秒",
    "category": "カテゴリ（ENTERTAINMENT などの列挙名）",
    "notifyDaysBefore": "通知日数（-1：OFF、0：当日、1・3・7：○日前）",
    "memo": "メモ・解約URL",
    "createdAt": "登録日時（エポックミリ秒）。登録順の並び替えに使用",
}

FLOW_ROLLOVER_STEPS = [
    ("開始", "アプリ起動時（HomeViewModel の初期化）と、WorkManager による24時間ごとの ReminderWorker 実行時の2か所から始まる"),
    ("①", "端末のタイムゾーン（ZoneId.systemDefault）で今日の日付を求める"),
    ("②", "subscriptions テーブルの全件を取得する"),
    ("③④", "次回更新日が今日より前なら、月額は1か月、年額は1年、週間は7日ずつ、今日以降になるまで進める。元の日付から n 周期分を計算する"),
    ("⑤", "「読み取り時の更新日のままの行だけ」を条件に、更新日の列だけを UPDATE する。同時に編集画面で保存された内容を上書きしない"),
    ("⑥", "全件を処理したら、起動時は一覧と合計を表示して終了。ワーカーは通知判定へ進む"),
    ("⑦⑧", "通知ON（notifyDaysBefore ≥ 0）のサブスクについて、次回更新日またはその次の周期の更新日までの日数が notifyDaysBefore と一致するか判定する（週間の「7日前」に対応）"),
    ("⑨⑩", "通知権限があれば「サブスク更新のお知らせ」を発行する。通知をタップするとアプリが開く"),
]

FLOW_SAVE_STEPS = [
    ("①", "保存中または保存済みなら何もしない（連打で二重登録しない）"),
    ("②③", "サービス名が空、金額が空または0以上の整数でない場合は、該当項目の下にエラーを表示して中断する"),
    ("④", "入力内容から Subscription を作る。通知OFFは notifyDaysBefore = -1"),
    ("⑤⑥", "新規なら INSERT（createdAt に現在時刻）、編集なら UPDATE（createdAt は元の値）"),
    ("⑦⑧", "通知設定（更新日・サイクル・通知日数）が変わり、今日が通知日なら、その日の定期チェックを待たずに通知する"),
    ("⑨", "前の画面へ戻る。ホームの一覧と合計は DB の Flow により自動で更新される"),
]

FUTURE_PLANS = [
    ("月末の更新日を保持", "1/31 契約が 2/28 → 3/28 とずれないよう、元の契約日を保存する列を追加"),
    ("支出の見える化", "カテゴリ別の円グラフ・月ごとの推移グラフ"),
    ("バックアップ・機種変更", "CSV エクスポート／インポート、クラウドバックアップ"),
    ("ホーム画面ウィジェット", "今月の合計と次の更新をウィジェットで表示"),
    ("解約サポート", "メモの解約URLをワンタップで開く、無料トライアル終了日の管理"),
]


# ---------------------------------------------------------------------------
# 4. Word（python-docx）
# ---------------------------------------------------------------------------

def set_style_font(style, size: float | None = None, bold: bool | None = None, color=None, font: str = FONT) -> None:
    style.font.name = font
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color:
        style.font.color.rgb = RGBColor(*color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn(f"w:{attr}"), None)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), font)


def set_run_font(run, font: str = FONT) -> None:
    run.font.name = font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), font)


def shade(cell, hex_color: str) -> None:
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def keep_row_together(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:cantSplit"))


def repeat_header(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def add_field(paragraph, instr: str) -> None:
    run = paragraph.add_run()
    for kind, text in (("begin", None), ("instr", instr), ("separate", None), ("text", "1"), ("end", None)):
        if kind == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        elif kind == "text":
            el = OxmlElement("w:t")
            el.text = text
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        run._r.append(el)


class SpecWriter:
    def __init__(self, info: AppInfo, images: dict[str, Path], date: dt.date):
        self.info = info
        self.images = images
        self.date = date
        self.doc = Document()
        self.figure_no = 0
        self.table_no = 0
        self._setup()

    def _setup(self) -> None:
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.0)
        sec.top_margin = sec.bottom_margin = Cm(2.0)
        styles = self.doc.styles
        set_style_font(styles["Normal"], 10.5)
        styles["Normal"].paragraph_format.space_after = Pt(4)
        styles["Normal"].paragraph_format.line_spacing = 1.25
        set_style_font(styles["Title"], 34, True, PRIMARY)
        set_style_font(styles["Subtitle"], 15, False, GRAY)
        for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
            set_style_font(styles[name], size, True, PRIMARY)
            styles[name].paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
            styles[name].paragraph_format.space_after = Pt(6)
            styles[name].paragraph_format.keep_with_next = True
        set_style_font(styles["Caption"], 9, False, GRAY)
        for name in ("List Bullet", "List Number", "Table Grid"):
            set_style_font(styles[name])

    @property
    def width(self):
        sec = self.doc.sections[0]
        return sec.page_width - sec.left_margin - sec.right_margin

    # --- 部品 ---
    def h1(self, text: str, new_page: bool = True) -> None:
        if new_page:
            self.doc.add_page_break()
        self.doc.add_heading(text, level=1)

    def h2(self, text: str) -> None:
        self.doc.add_heading(text, level=2)

    def h3(self, text: str) -> None:
        self.doc.add_heading(text, level=3)

    def p(self, text: str, bold: bool = False, align=None):
        para = self.doc.add_paragraph()
        run = para.add_run(text)
        run.bold = bold
        if align is not None:
            para.alignment = align
        return para

    def bullets(self, items: list[str]) -> None:
        for item in items:
            self.doc.add_paragraph(item, style="List Bullet")

    def caption(self, kind: str, text: str) -> None:
        if kind == "図":
            self.figure_no += 1
            label = f"図{self.figure_no}　{text}"
        else:
            self.table_no += 1
            label = f"表{self.table_no}　{text}"
        para = self.doc.add_paragraph(label, style="Caption")
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if kind == "表":
            para.paragraph_format.keep_with_next = True

    def image(self, path: Path, caption: str, width_ratio: float = 1.0, max_height_cm: float = 21.0) -> None:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
        width = int(self.width * width_ratio)
        if width * h / w > Cm(max_height_cm):
            width = int(Cm(max_height_cm) * w / h)
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.keep_with_next = True
        para.add_run().add_picture(str(path), width=Emu(width))
        self.caption("図", caption)

    def table(self, headers: list[str], rows: list[tuple], widths_cm: list[float], caption: str | None = None, font_size: float = 9.5) -> None:
        if caption:
            self.caption("表", caption)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for i, h in enumerate(headers):
            cell = t.rows[0].cells[i]
            cell.text = ""
            run = cell.paragraphs[0].add_run(h)
            run.bold = True
            run.font.size = Pt(font_size)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            shade(cell, "3949AB")
        repeat_header(t.rows[0])
        for r_i, row in enumerate(rows):
            cells = t.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = ""
                lines = str(value).split("\n")
                para = cells[i].paragraphs[0]
                for li, line in enumerate(lines):
                    run = para.add_run(line)
                    run.font.size = Pt(font_size)
                    if li < len(lines) - 1:
                        run.add_break()
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.1
                if r_i % 2 == 1:
                    shade(cells[i], "F3F4FB")
        for row in t.rows:
            keep_row_together(row)
            for i, w in enumerate(widths_cm):
                row.cells[i].width = Cm(w)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def code_block(self, text: str, size: float = 8.5) -> None:
        t = self.doc.add_table(rows=1, cols=1)
        t.style = "Table Grid"
        if text.count("\n") < 30:
            keep_row_together(t.rows[0])
        cell = t.rows[0].cells[0]
        shade(cell, "F5F5F5")
        cell.text = ""
        para = cell.paragraphs[0]
        para.paragraph_format.line_spacing = 1.0
        para.paragraph_format.space_after = Pt(0)
        lines = text.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            run = para.add_run(line)
            set_run_font(run, MONO_FONT)
            run.font.size = Pt(size)
            if i < len(lines) - 1:
                run.add_break()
        self.doc.add_paragraph()

    # --- 各章 ---
    def cover(self) -> None:
        info = self.info
        for _ in range(6):
            self.doc.add_paragraph()
        self.p("アプリ仕様書", align=WD_ALIGN_PARAGRAPH.CENTER).runs[0].font.size = Pt(16)
        title = self.doc.add_paragraph(info.app_name, style="Title")
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sub = self.doc.add_paragraph("サブスクリプション管理アプリ（Android）", style="Subtitle")
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp = self.p(CATCHPHRASE, align=WD_ALIGN_PARAGRAPH.CENTER)
        cp.runs[0].font.size = Pt(13)
        cp.runs[0].font.color.rgb = RGBColor(*ACCENT)
        for _ in range(8):
            self.doc.add_paragraph()
        t = self.doc.add_table(rows=0, cols=2)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for k, v in (
            ("アプリ名", info.app_name),
            ("バージョン", f"v{info.version_name}（versionCode {info.version_code}）"),
            ("作成日", self.date.strftime("%Y年%m月%d日")),
            ("対象ソース", f"{REPO_URL}（commit {info.commit}）"),
        ):
            cells = t.add_row().cells
            cells[0].text, cells[1].text = k, v
            shade(cells[0], "E8EAF6")
            cells[0].paragraphs[0].runs[0].bold = True
            cells[0].width, cells[1].width = Cm(3.5), Cm(10.5)

    def toc(self) -> None:
        self.h1("目次")
        chapters = [
            ("第1章　サービス企画", ["1.1 アプリ名・キャッチコピー", "1.2 対象ユーザ", "1.3 解決する課題と提供価値", "1.4 対象機種・動作環境", "1.5 料金プラン・マネタイズ想定"]),
            ("第2章　画面遷移", ["2.1 画面一覧", "2.2 画面遷移図", "2.3 遷移条件一覧"]),
            ("第3章　詳細画面設計", ["3.1 ホーム画面", "3.2 サブスク登録・編集画面", "3.3 設定画面"]),
            ("第4章　データ設計", ["4.1 ER図", "4.2 テーブル定義書", "4.3 値の定義・アクセス処理"]),
            ("第5章　フローチャート", ["5.1 更新日の自動繰り越しとリマインダー通知", "5.2 登録・編集の保存処理"]),
            ("第6章　ソースコード構成・配布方法", ["6.1 ディレクトリ構成", "6.2 主要ファイル・クラスの役割", "6.3 ソースコードの取得方法"]),
        ]
        for chap, secs in chapters:
            self.p(chap, bold=True).paragraph_format.space_before = Pt(8)
            for s in secs:
                para = self.p(s)
                para.paragraph_format.left_indent = Cm(1)
                para.paragraph_format.space_after = Pt(1)

    def chapter1(self) -> None:
        info = self.info
        self.h1("第1章　サービス企画")
        self.h2("1.1 アプリ名・キャッチコピー")
        self.table(["項目", "内容"], [
            ("アプリ名", info.app_name),
            ("キャッチコピー", CATCHPHRASE),
            ("コンセプト", "契約中のサブスクを1か所にまとめ、毎月の支払額と次の更新日を自動で計算・通知する家計管理アプリ"),
            ("パッケージ名", info.application_id),
        ], [4, 13])
        self.h2("1.2 対象ユーザ")
        self.table(["ターゲット層", "利用シーン"], [
            ("動画・音楽・クラウドなど複数のサブスクを契約している大学生・若手社会人", "月初に「今月いくら払うか」を確認する"),
            ("一人暮らしを始め、固定費を把握したい人", "無料体験や年額契約の更新前に通知を受け、続けるか解約するかを判断する"),
            ("家計簿アプリほど細かい管理は不要だが、サブスクだけは整理したい人", "新しいサブスクを契約したその場で登録する"),
        ], [8.5, 8.5])
        self.h2("1.3 解決する課題と提供価値")
        self.table(["課題", "SubscNote が提供する価値"], [
            ("月額・年額・週額が混在し、合計がわからない", "月額に換算して今月の合計と年間予測を自動表示"),
            ("更新日を忘れ、使っていないサービスに課金してしまう", "更新日の当日〜7日前に通知。残り日数をバッジで表示"),
            ("更新日が過ぎるたびに手で直すのが面倒", "過ぎた更新日を次の周期へ自動で繰り越す"),
            ("解約方法やメモが散らばっている", "サービスごとにメモ・解約URLを保存"),
            ("個人の契約情報を外部に送りたくない", "データは端末内（Room）のみに保存。インターネット権限なし"),
        ], [8, 9])
        self.h3("主要機能一覧")
        self.table(["機能", "内容", "主な実装"], main_features(info), [3.8, 9.2, 4])
        self.h2("1.4 対象機種・動作環境")
        self.table(["項目", "内容"], tech_stack(info), [4, 13], caption="動作環境と技術スタック（Gradle 設定から自動取得）")
        self.h2("1.5 料金プラン・マネタイズ想定")
        self.table(["項目", "内容"], [
            ("料金", "無料（アプリ内課金なし）"),
            ("広告", "なし"),
            ("提供形態", "学内向けに無償提供（APK配布、または Google Play の限定公開）"),
            ("運用コスト", "サーバーを持たない端末内完結型のため、運用費はほぼ不要"),
            ("将来の拡張案", "グラフやバックアップなどの追加機能を寄付・買い切りで提供する余地を残す"),
        ], [4, 13])

    def chapter2(self) -> None:
        self.h1("第2章　画面遷移")
        self.h2("2.1 画面一覧")
        self.table(["画面ID", "画面名", "実装 / ルート", "概要"], screen_list(self.info), [1.8, 3.2, 5.2, 6.8], caption="画面一覧")
        self.h2("2.2 画面遷移図")
        self.p("Navigation Compose の NavHost に3つのルートを定義し、ダイアログと OS 標準画面を加えた遷移を示す。実線は画面遷移、破線はダイアログ・OS画面の表示を表す。")
        self.image(self.images["screen"], "画面遷移図")
        self.h2("2.3 遷移条件一覧")
        self.table(["遷移元", "操作", "遷移先", "条件・備考"], transitions(), [3, 5, 3.6, 5.4], caption="遷移条件")

    def chapter3(self) -> None:
        self.h1("第3章　詳細画面設計")
        for i, d in enumerate(screen_designs(self.info), start=1):
            if i > 1:
                self.doc.add_page_break()
            self.h2(f"3.{i} {d['title']}")
            shot = SCREENSHOTS / d["shot"]
            if shot.exists():
                self.image(shot, f"{d['title'].split('（')[0]}（Android 15 エミュレータ）", width_ratio=0.32)
            self.h3("UI構成・表示項目")
            self.table(["項目", "UI部品", "内容"], d["items"], [3.4, 4.6, 9])
            self.h3("ボタン動作")
            self.table(["操作", "動作"], d["actions"], [4, 13])
            self.h3("バリデーション仕様")
            self.table(["対象", "条件・メッセージ"], d["validation"], [4, 13])

    def chapter4(self) -> None:
        info = self.info
        self.h1("第4章　データ設計")
        self.h2("4.1 ER図")
        self.p(f"Room で SQLite データベース「{info.db_name}」（version {info.db_version}）を作成し、テーブル「{info.table_name}」1つで全データを管理する。テーブル間のリレーションはなく、サイクル・カテゴリ・通知日数は Kotlin の列挙型・定数として定義した値を文字列・数値で保存する。")
        self.image(self.images["er"], "データ設計図（ER図）")
        self.h2("4.2 テーブル定義書")
        rows = []
        for c in info.columns:
            cons = ["PRIMARY KEY", "AUTOINCREMENT"] if c.primary_key else []
            cons.append("NOT NULL")
            if c.default is not None:
                cons.append(f"DEFAULT '{c.default}'")
            rows.append((c.name, c.kotlin_type, c.sqlite_type, "\n".join(cons), COLUMN_DESCRIPTIONS.get(c.name, "")))
        self.table(["項目名", "Kotlin型", "SQLite型", "制約", "説明"], rows, [3.2, 1.8, 2, 3.4, 6.6], caption=f"テーブル定義：{info.table_name}（SubscriptionEntity.kt から自動取得）")
        self.h2("4.3 値の定義・アクセス処理")
        self.table(["保存値", "表示名", "単位", "月額換算"],
                   [(n, a[0], a[1], {"MONTHLY": "金額", "YEARLY": "金額 ÷ 12（切り捨て）", "WEEKLY": "金額 × 4"}.get(n, "")) for n, a in info.billing_cycles.entries],
                   [3.5, 3, 2.5, 8], caption="billingCycle の値")
        self.table(["保存値", "表示名", "アイコン色"], [(n, a[0], "#" + a[1][4:]) for n, a in info.categories.entries], [5, 6, 6], caption="category の値")
        self.table(["値", "意味"], [(str(info.notify_off), "通知OFF")] + [(str(d), "当日" if d == 0 else f"{d}日前") for d in info.notify_options], [5, 12], caption="notifyDaysBefore の値")
        dao_desc = {
            "observeAll": "全件を登録順に監視（Flow）。ホーム画面の一覧と合計に使用",
            "getAll": "全件を登録順に取得。繰り越し・通知判定に使用",
            "getById": "ID で1件取得。編集画面の初期表示に使用",
            "insert": "1件追加して ID を返す",
            "update": "1件更新",
            "updateNextBillingDate": "更新日が読み取り時の値のままの行だけ、更新日を書き換える",
            "deleteById": "ID で1件削除",
        }
        rows = []
        for name, kind in info.dao_methods:
            sql = kind
            if kind.startswith("Query"):
                sql = kind[len('Query("'):-2]
            rows.append((name, sql, dao_desc.get(name, "")))
        self.table(["メソッド", "SQL / 種別", "用途"], rows, [3.8, 7.2, 6], caption="DAO（SubscriptionDao）の処理", font_size=8.5)

    def chapter5(self) -> None:
        self.h1("第5章　フローチャート")
        self.p("アプリの中心となる「更新日の自動繰り越し・リマインダー通知」と「登録・編集の保存処理」の流れを示す。")
        self.h2("5.1 更新日の自動繰り越しとリマインダー通知")
        self.image(self.images["flow_rollover"], "更新日の自動繰り越しとリマインダー通知の処理フロー", width_ratio=0.75, max_height_cm=19)
        self.table(["ステップ", "説明"], FLOW_ROLLOVER_STEPS, [2.2, 14.8], caption="処理の補足説明（5.1）")
        self.h2("5.2 登録・編集の保存処理")
        self.image(self.images["flow_save"], "登録・編集の保存処理フロー", width_ratio=0.7, max_height_cm=19)
        self.table(["ステップ", "説明"], FLOW_SAVE_STEPS, [2.2, 14.8], caption="処理の補足説明（5.2）")

    def chapter6(self, zip_path: Path, zip_count: int) -> None:
        info = self.info
        self.h1("第6章　ソースコード構成・配布方法")
        self.h2("6.1 ディレクトリ構成")
        self.p("リポジトリは Android Studio の標準構成（単一モジュール :app）。アプリ本体はレイヤーごとにパッケージを分けている。")
        self.code_block(directory_tree(info))
        self.h3("レイヤー構成（MVVM）")
        self.table(["レイヤー", "パッケージ", "役割"], [
            ("UI", "ui/", "Compose 画面と ViewModel。ViewModel は StateFlow で画面状態を公開"),
            ("ドメイン", "domain/model, domain/logic", "モデルと計算ロジック。Android に依存しないため単体テストしやすい"),
            ("データ", "data/repository, data/local", "Repository が Room の DAO を隠蔽し、Entity とモデルを変換"),
            ("バックグラウンド", "notification/", "WorkManager の定期処理と通知"),
        ], [3, 5, 9])
        self.h2("6.2 主要ファイル・クラスの役割")
        rows = []
        for p in info.kotlin_files:
            rel = p.relative_to(SRC).as_posix()
            rows.append((rel, FILE_ROLES.get(p.name, "—")))
        self.table(["ファイル（com/subscnote/ 配下）", "役割"], rows, [7, 10], caption="ソースファイル一覧（自動取得）", font_size=8.5)
        self.table(["テストクラス", "テスト数"], [(n, str(c)) for n, c in info.tests] + [("合計", str(sum(c for _, c in info.tests)))], [12, 5], caption="単体テスト（app/src/test）")
        self.h2("6.3 ソースコードの取得方法")
        self.h3("方法1：GitHub リポジトリから取得")
        self.code_block(f"git clone {REPO_URL}.git\ncd daigaku", size=9)
        self.h3("方法2：提出用 ZIP（docs/source_code.zip）を使う")
        size_kb = zip_path.stat().st_size / 1024
        self.p(f"git で管理しているソースコード一式（{zip_count} ファイル、約 {size_kb:.0f} KB）を docs/source_code.zip にまとめている。ビルド生成物（build/、.gradle/）、端末固有の local.properties、docs/ 配下の資料は含まない。")
        steps = [
            "docs/source_code.zip を任意のフォルダに展開する（SubscNote/ フォルダができる）",
            "JDK 17 と Android SDK（Platform 35）を用意する。Android Studio（Ladybug 以降推奨）なら同梱の JDK を使える",
            "Android Studio で「Open」から SubscNote/ フォルダを開く（コマンドラインの場合は local.properties に sdk.dir=<Android SDK のパス> を書く）",
            "ビルド：./gradlew assembleDebug（Windows は gradlew.bat assembleDebug）",
            "単体テスト：./gradlew testDebugUnitTest",
            "実機・エミュレータへのインストール：./gradlew installDebug、または app/build/outputs/apk/debug/app-debug.apk をインストール",
        ]
        for s in steps:
            self.doc.add_paragraph(s, style="List Number")
        self.h3("資料の再生成")
        self.p("本書・プレゼン資料・図表・ZIP はすべて次のコマンドで再生成できる（必要な環境は docs/tools/README.md を参照）。")
        self.code_block("pip install -r docs/tools/requirements.txt\npython3 docs/tools/generate_docs.py", size=9)

    def footer(self) -> None:
        sec = self.doc.sections[0]
        sec.different_first_page_header_footer = True
        para = sec.footer.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(f"{self.info.app_name} アプリ仕様書 v{self.info.version_name}　－ ")
        run.font.size = Pt(8)
        add_field(para, "PAGE")
        para.add_run(" －").font.size = Pt(8)

    def build(self, out: Path, zip_path: Path, zip_count: int) -> None:
        self.cover()
        self.toc()
        self.chapter1()
        self.chapter2()
        self.chapter3()
        self.chapter4()
        self.chapter5()
        self.chapter6(zip_path, zip_count)
        self.footer()
        self.doc.core_properties.title = f"{self.info.app_name} アプリ仕様書"
        self.doc.core_properties.author = self.info.app_name
        self.doc.save(out)


def directory_tree(info: AppInfo) -> str:
    """git 管理下のファイルからディレクトリツリーを作る（Kotlin のパッケージは1段にまとめる）。"""
    tree: dict = {}
    for f in info.tracked_files:
        parts = f.split("/")
        if parts[:5] == ["app", "src", "main", "java", "com"] or parts[:5] == ["app", "src", "test", "java", "com"]:
            parts = parts[:4] + ["com/subscnote"] + parts[6:]
        if parts[0] == "gradle" and parts[1] == "wrapper":
            parts = ["gradle", "wrapper/"]
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part + "/", {})
        node.setdefault(parts[-1], None)
    tree.setdefault("docs/", {"app_specification.docx": None, "app_presentation.pptx": None, "source_code.zip": None, "images/": None, "tools/": None})

    lines = ["daigaku/"]

    def walk(node: dict, prefix: str, depth: int) -> None:
        items = sorted(node.items(), key=lambda kv: (kv[1] is None, kv[0]))
        for i, (name, child) in enumerate(items):
            last = i == len(items) - 1
            label = name
            if isinstance(child, dict) and child and all(v is None for v in child.values()) and len(child) > 3 and depth >= 3:
                label = f"{name}  （{len(child)} ファイル）"
                lines.append(prefix + ("└── " if last else "├── ") + label)
                continue
            lines.append(prefix + ("└── " if last else "├── ") + label)
            if isinstance(child, dict):
                walk(child, prefix + ("    " if last else "│   "), depth + 1)

    walk(tree, "", 0)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. PowerPoint（python-pptx）
# ---------------------------------------------------------------------------

SLIDE_W, SLIDE_H = Inches(13.333), Inches(7.5)


def prgb(c) -> PRGB:
    return PRGB(*c)


def style_run(run, size: float, bold: bool = False, color=(0x21, 0x21, 0x21)) -> None:
    run.font.size = PPt(size)
    run.font.bold = bold
    run.font.color.rgb = prgb(color)
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(pqn(tag))
        if el is None:
            el = rpr.makeelement(pqn(tag), {})
            rpr.append(el)
        el.set("typeface", FONT)


class DeckWriter:
    def __init__(self, info: AppInfo, images: dict[str, Path], date: dt.date):
        self.info = info
        self.images = images
        self.date = date
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = SLIDE_W, SLIDE_H
        self.blank = self.prs.slide_layouts[6]
        self.page = 0

    def text(self, slide, x, y, w, h, paragraphs, size=18, color=(0x21, 0x21, 0x21), bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=6):
        box = slide.shapes.add_textbox(x, y, w, h)
        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = tf.margin_right = Inches(0.05)
        if isinstance(paragraphs, str):
            paragraphs = [paragraphs]
        for i, ptext in enumerate(paragraphs):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = align
            para.space_after = PPt(spacing)
            run = para.add_run()
            run.text = ptext
            style_run(run, size, bold, color)
        return box

    def bullet_text(self, slide, x, y, w, h, items, size=18):
        box = slide.shapes.add_textbox(x, y, w, h)
        tf = box.text_frame
        tf.word_wrap = True
        for i, item in enumerate(items):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.space_after = PPt(10)
            r1 = para.add_run()
            r1.text = "■ "
            style_run(r1, size - 4, True, PRIMARY)
            r2 = para.add_run()
            r2.text = item
            style_run(r2, size)
        return box

    def rect(self, slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
        s = slide.shapes.add_shape(shape, x, y, w, h)
        s.fill.solid()
        s.fill.fore_color.rgb = prgb(fill)
        if line:
            s.line.color.rgb = prgb(line)
            s.line.width = PPt(1.5)
        else:
            s.line.fill.background()
        s.shadow.inherit = False
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            s.adjustments[0] = 0.12
        return s

    def shape_text(self, shape, lines, size=16, color=(0x21, 0x21, 0x21), bold_first=True, align=PP_ALIGN.CENTER):
        tf = shape.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.12)
        for i, line in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = align
            para.space_after = PPt(4)
            run = para.add_run()
            run.text = line
            style_run(run, size if i == 0 or not bold_first else size - 3, bold_first and i == 0, color)

    def picture(self, slide, path: Path, x, y, max_w, max_h, border=False):
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
        scale = min(max_w / w, max_h / h)
        pw, ph = int(w * scale), int(h * scale)
        pic = slide.shapes.add_picture(str(path), x + (max_w - pw) // 2, y + (max_h - ph) // 2, pw, ph)
        if border:
            pic.line.color.rgb = prgb((0xBD, 0xBD, 0xBD))
            pic.line.width = PPt(1)
        return pic

    def new_slide(self, title: str | None, message: str | None = None):
        slide = self.prs.slides.add_slide(self.blank)
        self.page += 1
        if title is not None:
            self.rect(slide, 0, 0, SLIDE_W, Inches(0.12), PRIMARY, shape=MSO_SHAPE.RECTANGLE)
            self.text(slide, Inches(0.6), Inches(0.35), Inches(12), Inches(0.5), title, size=14, color=PRIMARY, bold=True)
            if message:
                self.text(slide, Inches(0.6), Inches(0.75), Inches(12.2), Inches(0.9), message, size=28, bold=True)
            self.text(slide, Inches(11.3), Inches(7.0), Inches(1.8), Inches(0.35), f"{self.info.app_name}　{self.page}", size=10, color=GRAY, align=PP_ALIGN.RIGHT)
        return slide

    # --- 各スライド ---
    def s_title(self):
        s = self.new_slide(None)
        self.rect(s, 0, 0, Inches(7.6), SLIDE_H, PRIMARY, shape=MSO_SHAPE.RECTANGLE)
        self.text(s, Inches(0.8), Inches(1.6), Inches(6.5), Inches(0.5), "サブスクリプション管理アプリ", size=20, color=(0xC5, 0xCA, 0xE9))
        self.text(s, Inches(0.8), Inches(2.2), Inches(6.5), Inches(1.3), self.info.app_name, size=66, color=(0xFF, 0xFF, 0xFF), bold=True)
        self.text(s, Inches(0.8), Inches(3.6), Inches(6.5), Inches(0.9), CATCHPHRASE, size=22, color=(0xFF, 0xE0, 0xB2), bold=True)
        self.text(s, Inches(0.8), Inches(5.6), Inches(6.5), Inches(1.0),
                  [f"企画・設計概要　v{self.info.version_name}", self.date.strftime("%Y年%m月%d日")], size=16, color=(0xFF, 0xFF, 0xFF))
        self.picture(s, SCREENSHOTS / "home.png", Inches(8.2), Inches(0.5), Inches(4.5), Inches(6.5), border=True)

    def s_problem(self):
        s = self.new_slide("背景・課題", "サブスクは増えるほど「いくら・いつ」が見えなくなる")
        cards = [
            ("支出が見えない", "月額・年額・週額が混在\n毎月の合計がわからない"),
            ("更新日を忘れる", "使っていないサービスに\n気づかず課金が続く"),
            ("情報が散らばる", "解約方法や契約メモが\nメール・ブラウザに分散"),
        ]
        for i, (head, body) in enumerate(cards):
            x = Inches(0.6 + i * 4.15)
            card = self.rect(s, x, Inches(2.1), Inches(3.85), Inches(3.4), PRIMARY_LIGHT)
            self.shape_text(card, [head, *body.split("\n")], size=24, color=(0x21, 0x21, 0x21))
            badge = self.rect(s, x + Inches(1.55), Inches(1.75), Inches(0.75), Inches(0.75), ACCENT, shape=MSO_SHAPE.OVAL)
            self.shape_text(badge, [str(i + 1)], size=20, color=(0xFF, 0xFF, 0xFF))
        self.text(s, Inches(0.6), Inches(5.9), Inches(12.2), Inches(0.6),
                  "→ 契約を1か所にまとめ、合計と更新日を自動で管理できる仕組みが必要", size=20, color=PRIMARY, bold=True)

    def s_overview(self):
        s = self.new_slide("サービス概要", "登録するだけで、支払いと更新日をひと目で把握")
        self.bullet_text(s, Inches(0.6), Inches(1.9), Inches(6.2), Inches(4.5), [
            "対象：サブスクを複数契約する大学生・若手社会人",
            "端末内だけで完結（ログイン・通信なし）",
            "無料・広告なし（学内向け無償提供）",
            f"Android 8.0 以上で動作（API {self.info.min_sdk}〜{self.info.target_sdk}）",
        ], size=19)
        steps = [("登録", "サービス名・金額\nサイクル・更新日"), ("自動計算", "今月の合計\n年間予測・残り日数"), ("通知", "更新日の当日〜\n7日前にお知らせ")]
        for i, (h, b) in enumerate(steps):
            y = Inches(1.9 + i * 1.65)
            box = self.rect(s, Inches(7.0), y, Inches(5.6), Inches(1.3), PRIMARY if i == 1 else PRIMARY_LIGHT)
            self.shape_text(box, [h, *b.split("\n")], size=20, color=(0xFF, 0xFF, 0xFF) if i == 1 else (0x21, 0x21, 0x21))
            if i < 2:
                arr = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(9.55), y + Inches(1.32), Inches(0.5), Inches(0.3))
                arr.fill.solid()
                arr.fill.fore_color.rgb = prgb(ACCENT)
                arr.line.fill.background()

    def s_features(self):
        s = self.new_slide("主要機能", "毎月の管理に必要な機能を3画面に集約")
        feats = main_features(self.info)[:6]
        short = {
            "支払合計の自動計算": "月額換算で今月合計と年間予測",
            "一覧・絞り込み・並び替え": "6カテゴリ × 3種類の並び替え",
            "残り日数の表示": "「あと3日」をバッジ表示",
            "登録・編集・削除": "1画面で登録・編集・削除",
            "更新日の自動繰り越し": "過ぎた更新日を毎日更新",
            "リマインダー通知": "当日・1・3・7日前に通知",
        }
        for i, (name, _, impl) in enumerate(feats):
            col, row = i % 3, i // 3
            x, y = Inches(0.6 + col * 4.15), Inches(1.95 + row * 2.45)
            box = self.rect(s, x, y, Inches(3.85), Inches(2.15), PRIMARY_LIGHT)
            self.shape_text(box, [name, short.get(name, ""), impl], size=20)

    def s_screens(self):
        s = self.new_slide("画面遷移", "ホームを起点に、2タップ以内で全機能へ")
        self.picture(s, self.images["screen"], Inches(0.5), Inches(1.75), Inches(12.3), Inches(5.1))

    def s_ui(self):
        s = self.new_slide("UI", "Material 3 で、一覧・入力・設定をシンプルに")
        shots = [("home.png", "SCR-01 ホーム", "合計カード・タブ・並び替え・一覧"),
                 ("add_edit.png", "SCR-02 登録・編集", "7項目の入力・通知設定"),
                 ("settings.png", "SCR-03 設定", "通知権限・テスト通知")]
        for i, (f, cap, sub) in enumerate(shots):
            x = Inches(0.9 + i * 4.1)
            self.picture(s, SCREENSHOTS / f, x, Inches(1.75), Inches(3.4), Inches(4.4), border=True)
            self.text(s, x, Inches(6.2), Inches(3.4), Inches(0.8), [cap, sub], size=14, align=PP_ALIGN.CENTER, spacing=0)

    def s_system(self):
        s = self.new_slide("システム構成", "MVVM で画面・ロジック・データを分離")
        layers = [
            ("UI（Jetpack Compose）", "HomeScreen / AddEditScreen / SettingsScreen"),
            ("ViewModel（StateFlow）", "HomeViewModel / AddEditViewModel"),
            ("Repository", "SubscriptionRepository（繰り越し処理）"),
            ("Room（SQLite）", f"{self.info.db_name} / subscriptions"),
        ]
        for i, (h, b) in enumerate(layers):
            y = Inches(1.85 + i * 1.25)
            box = self.rect(s, Inches(0.6), y, Inches(6.4), Inches(0.95), PRIMARY if i in (0, 3) else PRIMARY_LIGHT)
            self.shape_text(box, [h, b], size=17, color=(0xFF, 0xFF, 0xFF) if i in (0, 3) else (0x21, 0x21, 0x21))
        side = self.rect(s, Inches(7.4), Inches(4.35), Inches(2.4), Inches(1.7), (0xFF, 0xF3, 0xE0), line=ACCENT)
        self.shape_text(side, ["WorkManager", "ReminderWorker", "24時間ごと"], size=16)
        side2 = self.rect(s, Inches(7.4), Inches(1.85), Inches(2.4), Inches(1.7), (0xFF, 0xF3, 0xE0), line=ACCENT)
        self.shape_text(side2, ["domain/logic", "合計計算・繰り越し", "通知判定"], size=16)
        for y in (Inches(2.7), Inches(5.2)):
            c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(7.4), y, Inches(7.0), y)
            c.line.color.rgb = prgb(ACCENT)
            c.line.width = PPt(2)
        self.bullet_text(s, Inches(10.1), Inches(1.85), Inches(3.0), Inches(4.8), [
            f"Kotlin {self.info.versions.get('kotlin', '')}",
            "Compose Material 3",
            "Navigation Compose",
            f"Room {self.info.versions.get('room', '')}",
            f"WorkManager {self.info.versions.get('workManager', '')}",
            "Coroutines / Flow",
            f"単体テスト {sum(n for _, n in self.info.tests)} 件",
        ], size=15)

    def s_data(self):
        s = self.new_slide("データ設計", "1テーブル・9項目のシンプルな構造")
        self.picture(s, self.images["er"], Inches(0.5), Inches(1.8), Inches(8.6), Inches(5.0))
        self.bullet_text(s, Inches(9.4), Inches(2.0), Inches(3.6), Inches(4.8), [
            "端末内の Room DB のみ",
            "日付は端末のタイムゾーンの0時（エポックミリ秒）",
            "通知OFFは -1",
            "繰り越しは更新日の列だけを条件付き更新",
        ], size=16)

    def s_flow(self):
        s = self.new_slide("中心となる処理", "更新日の繰り越しと通知を毎日自動で実行")
        self.picture(s, self.images["flow_rollover"], Inches(0.5), Inches(1.7), Inches(6.6), Inches(5.3))
        self.bullet_text(s, Inches(7.5), Inches(2.0), Inches(5.4), Inches(4.8), [
            "起動時とワーカー実行時に、過ぎた更新日を次の周期へ",
            "月額 +1か月 / 年額 +1年 / 週間 +7日",
            "残り日数が通知設定と一致したら通知",
            "保存した日が通知日でも、その場で通知",
        ], size=17)

    def s_future(self):
        s = self.new_slide("今後の展望", "「把握する」から「見直す」アプリへ")
        for i, (h, b) in enumerate(FUTURE_PLANS):
            y = Inches(1.85 + i * 1.0)
            num = self.rect(s, Inches(0.6), y, Inches(0.8), Inches(0.8), PRIMARY, shape=MSO_SHAPE.OVAL)
            self.shape_text(num, [str(i + 1)], size=20, color=(0xFF, 0xFF, 0xFF))
            self.text(s, Inches(1.65), y + Inches(0.05), Inches(4.2), Inches(0.7), h, size=20, bold=True, anchor=MSO_ANCHOR.MIDDLE)
            self.text(s, Inches(5.9), y + Inches(0.05), Inches(7.0), Inches(0.7), b, size=17, color=GRAY, anchor=MSO_ANCHOR.MIDDLE)

    def build(self, out: Path) -> None:
        for fn in (self.s_title, self.s_problem, self.s_overview, self.s_features, self.s_screens,
                   self.s_ui, self.s_system, self.s_data, self.s_flow, self.s_future):
            fn()
        self.prs.core_properties.title = f"{self.info.app_name} 企画・設計概要"
        self.prs.save(out)


# ---------------------------------------------------------------------------
# 6. ソースコード ZIP
# ---------------------------------------------------------------------------

def build_zip(info: AppInfo, out: Path) -> int:
    stamp = dt.datetime.fromtimestamp(int(git("log", "-1", "--format=%ct").strip())).timetuple()[:6]
    files = [f for f in info.tracked_files if (REPO / f).is_file()]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zi = zipfile.ZipInfo(f"SubscNote/{f}", date_time=stamp)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3  # Unix：Windows で生成しても gradlew の実行権限を保持
            mode = 0o755 if f == "gradlew" else 0o644
            zi.external_attr = (0o100000 | mode) << 16
            zf.writestr(zi, (REPO / f).read_bytes())
    return len(files)


# ---------------------------------------------------------------------------
# 7. レンダリング確認（任意）
# ---------------------------------------------------------------------------

def render_preview(paths: list[Path], preview_dir: Path) -> None:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice or not shutil.which("pdftoppm"):
        print("LibreOffice または pdftoppm が見つからないため、プレビューを省略しました。")
        return
    preview_dir.mkdir(parents=True, exist_ok=True)
    for path in paths:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(preview_dir), str(path)], check=True, capture_output=True)
        pdf = preview_dir / (path.stem + ".pdf")
        subprocess.run(["pdftoppm", "-r", "70", "-png", str(pdf), str(preview_dir / path.stem)], check=True)
        print(f"プレビュー: {pdf}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", type=dt.date.fromisoformat, default=dt.date.today(), help="作成日（既定：今日）")
    parser.add_argument("--preview-dir", type=Path, help="PDF・PNG プレビューの出力先（リポジトリ外を推奨）")
    args = parser.parse_args()

    if not shutil.which("dot"):
        raise SystemExit("Graphviz（dot コマンド）が必要です。docs/tools/README.md を参照してください。")
    info = analyze()
    images = generate_diagrams(info)
    zip_path = DOCS / "source_code.zip"
    zip_count = build_zip(info, zip_path)
    docx_path = DOCS / "app_specification.docx"
    SpecWriter(info, images, args.date).build(docx_path, zip_path, zip_count)
    pptx_path = DOCS / "app_presentation.pptx"
    DeckWriter(info, images, args.date).build(pptx_path)
    for p in [*images.values(), docx_path, pptx_path, zip_path]:
        print(f"生成: {p.relative_to(REPO)}  ({p.stat().st_size / 1024:.0f} KB)")
    if args.preview_dir:
        render_preview([docx_path, pptx_path], args.preview_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
