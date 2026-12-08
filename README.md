# SubscNote

サブスクリプション（定期課金）を管理する Android アプリ（フェーズ1：MVP版）。

## 技術スタック
- Kotlin 2.0 / Jetpack Compose (Material 3) / Navigation Compose
- MVVM（ViewModel + StateFlow + Repository）
- Room（SQLite）/ WorkManager / NotificationCompat
- minSdk 26 / targetSdk 35 / Gradle Kotlin DSL（Version Catalog）

## ビルド・テスト
```bash
./gradlew assembleDebug        # デバッグAPKのビルド
./gradlew testDebugUnitTest    # 単体テスト（JUnit）
```
JDK 17 と Android SDK（platforms;android-35）が必要です。

## パッケージ構成
```
app/src/main/java/com/subscnote/
├── MainActivity.kt / SubscNoteApplication.kt / AppContainer.kt
├── data/
│   ├── local/        Room（SubscriptionEntity, SubscriptionDao, AppDatabase）
│   └── repository/   SubscriptionRepository とその実装、Entity⇔ドメイン変換
├── domain/
│   ├── model/        Subscription, BillingCycle, Category, SortOrder, NotifyTiming
│   └── logic/        合計金額計算・更新日繰り越し・リマインダー判定・並び替え・入力検証
├── notification/     NotificationHelper, ReminderWorker, ReminderScheduler
└── ui/               home / addedit / settings / navigation / theme
```

## ドキュメント
- アプリ仕様書：`docs/app_specification.docx`
- プレゼン資料：`docs/app_presentation.pptx`
- 提出用ソースコード一式：`docs/source_code.zip`
- 再生成方法：`docs/tools/README.md`
