<?php
// Panelden uzaktan buton basışı. POST JSON {"cmd":"l 4"}  Header: X-Cmd-Key (config.php CMD_KEY)
// Yalnız beyaz listedeki komut kabul edilir: "k <1-5>" kısa, "l <1-5>" uzun basış (twin_emu seri komutu).
// Komut kuyruğa girer; gateway.py bir sonraki api.php isteğinde alır ve Uno'ya yazar (gecikme ~1-2 s).
// Basış ECU'ya gitmez: test düzeneğindeki ikiz arızayı uygular, ECU onu CAN ölçümlerinden kendisi bulur.
// Yanıt: {"ok":true,"id":N} | 400 bad cmd | 401 bad key | 403 kapalı | 429 kuyruk dolu / çok sık
require __DIR__ . '/config.php';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') out(['error' => 'POST only'], 405);
if (!defined('CMD_KEY') || CMD_KEY === '') out(['error' => 'remote commands disabled'], 403);
if (!hash_equals(CMD_KEY, $_SERVER['HTTP_X_CMD_KEY'] ?? '')) out(['error' => 'unauthorized'], 401);

$in = json_decode(file_get_contents('php://input'), true);
$cmd = is_array($in) ? (string)($in['cmd'] ?? '') : '';
if (!preg_match('/^[kl] [1-5]$/', $cmd)) out(['error' => 'bad cmd'], 400);

$pdo = db();
$now = (int)round(microtime(true) * 1000);
$pdo->prepare("UPDATE commands SET state='expired' WHERE state='queued' AND created_ms < ?")->execute([$now - CMD_TTL_MS]);
// kötüye kullanım sınırı: en fazla 3 bekleyen, son 2 s içinde en fazla 1 komut
$queued = (int)$pdo->query("SELECT COUNT(*) FROM commands WHERE state='queued'")->fetchColumn();
$st = $pdo->prepare('SELECT COUNT(*) FROM commands WHERE created_ms > ?');
$st->execute([$now - 2000]);
if ($queued >= 3 || (int)$st->fetchColumn() > 0) out(['error' => 'busy'], 429);

$pdo->prepare('INSERT INTO commands (cmd, created_ms) VALUES (?, ?)')->execute([$cmd, $now]);
out(['ok' => true, 'id' => (int)$pdo->lastInsertId()]);
