<?php /** DB 接続失敗時の案内画面 */ ?>
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <title>データベースに接続できません | KemoGuard</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-100 min-h-screen flex items-center justify-center p-6">
  <div class="bg-white rounded-xl shadow p-8 max-w-xl">
    <h1 class="text-xl font-bold text-red-600 mb-3">データベースに接続できません</h1>
    <p class="text-slate-700 mb-4">以下を確認してください。</p>
    <ul class="list-disc pl-6 text-sm text-slate-600 space-y-1">
      <li>MySQL が起動しているか（Docker の場合は <code>docker compose ps</code>）</li>
      <li><code>database/init.sql</code> を読み込んで <code>kemoguard</code> データベースを作成済みか</li>
      <li><code>config/database.php</code> のホスト・ユーザー名・パスワードが正しいか</li>
    </ul>
  </div>
</body>
</html>
