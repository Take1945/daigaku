<?php
/**
 * 統計 API（ダッシュボードのサマリー・分析画面のグラフ用）
 *   GET /api/stats.php
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();

$summary = $pdo->query(
    "SELECT
        COUNT(*)                                                         AS total,
        COALESCE(SUM(sighted_at >= NOW() - INTERVAL 24 HOUR), 0)        AS last24h,
        COALESCE(SUM(risk_level = 'HIGH'), 0)                            AS high,
        COALESCE(SUM(risk_level = 'HIGH' AND status <> 'RESOLVED'), 0)   AS high_open,
        COALESCE(SUM(status = 'UNVERIFIED'), 0)                          AS unverified,
        COALESCE(SUM(status = 'VERIFYING'), 0)                           AS verifying,
        COALESCE(SUM(status = 'RESOLVED'), 0)                            AS resolved
     FROM sightings"
)->fetch();
$summary = array_map('intval', $summary);
$summary['open'] = $summary['unverified'] + $summary['verifying'];

$recentHigh = $pdo->query(
    "SELECT s.*, NULL AS user_name FROM sightings s
     WHERE risk_level = 'HIGH' AND status <> 'RESOLVED' AND sighted_at >= NOW() - INTERVAL 24 HOUR
     ORDER BY sighted_at DESC"
)->fetchAll();

$byAnimal = array_fill_keys(array_keys(ANIMAL_TYPES), 0);
foreach ($pdo->query('SELECT animal_type, COUNT(*) AS c FROM sightings GROUP BY animal_type') as $r) {
    $byAnimal[$r['animal_type']] = (int) $r['c'];
}

$byRisk = array_fill_keys(array_keys(RISK_LEVELS), 0);
foreach ($pdo->query('SELECT risk_level, COUNT(*) AS c FROM sightings GROUP BY risk_level') as $r) {
    $byRisk[$r['risk_level']] = (int) $r['c'];
}

$byTimeBand = [];
foreach (array_keys(TIME_BANDS) as $band) {
    $byTimeBand[$band] = array_fill_keys(array_keys(ANIMAL_TYPES), 0);
}
foreach ($pdo->query('SELECT animal_type, HOUR(sighted_at) AS h, COUNT(*) AS c FROM sightings GROUP BY animal_type, HOUR(sighted_at)') as $r) {
    $byTimeBand[time_band((int) $r['h'])][$r['animal_type']] += (int) $r['c'];
}

$daily = [];
for ($i = 6; $i >= 0; $i--) {
    $daily[(new DateTimeImmutable("-{$i} days"))->format('Y-m-d')] = array_fill_keys(array_keys(ANIMAL_TYPES), 0);
}
$stmt = $pdo->query(
    'SELECT DATE(sighted_at) AS d, animal_type, COUNT(*) AS c FROM sightings
     WHERE sighted_at >= CURDATE() - INTERVAL 6 DAY GROUP BY DATE(sighted_at), animal_type'
);
foreach ($stmt as $r) {
    if (isset($daily[$r['d']])) {
        $daily[$r['d']][$r['animal_type']] = (int) $r['c'];
    }
}

json_response([
    'summary'      => $summary,
    'recent_high'  => array_map('format_sighting', $recentHigh),
    'by_animal'    => $byAnimal,
    'by_risk'      => $byRisk,
    'by_time_band' => $byTimeBand,
    'daily'        => $daily,
]);
