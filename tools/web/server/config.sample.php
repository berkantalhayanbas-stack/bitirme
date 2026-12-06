<?php
// Sunucu ayarı. config.php olarak kopyalanır (git dışı); tek ayar API_KEY (gateway.py ile aynı).
// Veritabanı SQLite: tek dosya, PHP ilk istekte kendisi oluşturur (MySQL kurulumu, kullanıcı, parola yok).
// Dosya web kökünün DIŞINDA tutulur (~/bitirmeprj_data/bms.sqlite); yazılamazsa bu klasördeki data/
// alt klasörüne düşer (data/.htaccess dışarıdan erişimi kapatır).
const API_KEY = 'DEGISTIR_uzun_rastgele_anahtar';
// Panelden uzaktan buton basışı (cmd.php) için ayrı anahtar: panel bir kez sorar, tarayıcıda saklar.
// API_KEY tarayıcıya hiç gitmez. Boş bırakılırsa uzaktan komut kapalıdır (cmd.php 403).
const CMD_KEY = '';
const CMD_TTL_MS = 10000;      // bu sürede gateway'e verilmeyen komut atılır (bağlantı dönünce birikmiş basışlar uygulanmasın)

// Gateway'in istediği bekleyen komutlar (api.php): süresi geçenleri expired yap, kalanları sent olarak işaretleyip döndür.
// done: gateway'in Uno'ya yazdığını bildirdiği komut numaraları.
function cmd_exchange(PDO $pdo, array $done, bool $want): array {
    $now = (int)round(microtime(true) * 1000);
    $d = $pdo->prepare("UPDATE commands SET state='done', done_ms=? WHERE id=? AND state='sent'");
    foreach (array_slice($done, 0, 50) as $id) $d->execute([$now, (int)$id]);
    if (!$want) return [];
    $pdo->prepare("UPDATE commands SET state='expired' WHERE state='queued' AND created_ms < ?")->execute([$now - CMD_TTL_MS]);
    $q = $pdo->query("SELECT id, cmd FROM commands WHERE state='queued' ORDER BY id LIMIT 5")->fetchAll();
    $s = $pdo->prepare("UPDATE commands SET state='sent', sent_ms=? WHERE id=?");
    foreach ($q as $c) $s->execute([$now, (int)$c['id']]);
    return array_map(function ($c) { return ['id' => (int)$c['id'], 'cmd' => $c['cmd']]; }, $q);
}

function db_file(): string {
    $outside = dirname(__DIR__, 2) . '/bitirmeprj_data';
    if ((is_dir($outside) || @mkdir($outside, 0700, true)) && is_writable($outside)) return $outside . '/bms.sqlite';
    $local = __DIR__ . '/data';
    if (!is_dir($local)) @mkdir($local, 0700, true);
    if (!file_exists($local . '/.htaccess')) @file_put_contents($local . '/.htaccess', "Require all denied\n");
    return $local . '/bms.sqlite';
}

// geniş satır kolonları: kolon => SQLite tipi (gateway alan adı api.php'de)
const TELEMETRY_X = ['cause' => 'INTEGER', 'ts' => 'REAL', 'i_chg' => 'REAL', 'psi' => 'REAL', 'i_meas' => 'REAL',
                     'v_pack' => 'REAL', 't_meas' => 'REAL', 'v_min' => 'REAL', 'v_max' => 'REAL',
                     'psi_t' => 'REAL', 'psi_c' => 'REAL', 'psi_tdot' => 'REAL', 'psi_h' => 'REAL',
                     'psi_s' => 'REAL', 'psi_dom' => 'INTEGER', 'tdot' => 'REAL', 'k_r' => 'REAL',
                     'soh_c' => 'REAL', 'soh_n' => 'INTEGER', 'efc' => 'REAL', 'soh_anchor' => 'INTEGER',
                     'rest_s' => 'INTEGER', 'soh_ratio' => 'REAL',
                     'psi_a' => 'REAL', 'psi_b' => 'REAL', 'psi_p' => 'REAL', 'r_cyc' => 'REAL', 'r_cal' => 'REAL', 'dmg' => 'REAL',
                     'v_kmh' => 'REAL'];

function db(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $pdo = new PDO('sqlite:' . db_file(), null, null,
                       [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
                        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
        $pdo->exec('PRAGMA journal_mode=WAL; PRAGMA busy_timeout=3000;');
        $pdo->exec(file_get_contents(__DIR__ . '/schema.sql'));     // CREATE TABLE IF NOT EXISTS
        // eski telemetry tablosuna geniş satır (DX) kolonlarını ekle (schema.sql ile aynı liste)
        $have = array_column($pdo->query('PRAGMA table_info(telemetry)')->fetchAll(), 'name');
        foreach (TELEMETRY_X as $c => $t) {
            if (!in_array($c, $have, true)) $pdo->exec("ALTER TABLE telemetry ADD COLUMN $c $t");
        }
    }
    return $pdo;
}

function out($data, int $code = 200): void {
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo json_encode($data);
    exit;
}
