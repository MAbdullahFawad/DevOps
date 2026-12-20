<?php
// Only the local development server or the dedicated TLS reverse proxy serves accounts.
function workspace(string $method, string $route): void {
    $origin = getenv('UI_ORIGIN') ?: 'http://localhost:4200';
    $secure = str_starts_with($origin, 'https://');
    if (!$secure && $origin !== 'http://localhost:4200') fail(403,'Use HTTPS');
    if ($secure && ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? '') !== 'https') fail(403,'Use HTTPS');
    header('Cache-Control: no-store');
    if ($method === 'POST' && (($_SERVER['HTTP_ORIGIN'] ?? '') !== $origin ||
        !str_starts_with($_SERVER['CONTENT_TYPE'] ?? '', 'application/json'))) fail(403,'Invalid origin');
    session_start(['use_strict_mode'=>1,'cookie_httponly'=>1,'cookie_secure'=>$secure,'cookie_samesite'=>'Strict']);
    if (time()-($_SESSION['seen'] ?? time()) > 1800) $_SESSION=[];
    $_SESSION['seen']=time();
    $db=new PDO('sqlite:/data/signal.db');
    $db->exec('PRAGMA busy_timeout=5000');
    $db->exec('CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, digest TEXT, failures INTEGER DEFAULT 0, until_time INTEGER DEFAULT 0)');
    $db->exec('CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, owner TEXT, label TEXT, score REAL, created TEXT DEFAULT CURRENT_TIMESTAMP, result TEXT)');
    $action="$method $route";
    $name=$_SESSION['user'] ?? null;
    if ($action==='GET session') { echo json_encode(['user'=>$name]); return; }
    if ($action==='POST logout') { $_SESSION=[]; session_destroy(); echo '{}'; return; }
    if ($action==='POST register' || $action==='POST login') {
        $input=json_decode(file_get_contents('php://input'),true);
        $name=$input['username'] ?? '';
        $password=$input['password'] ?? '';
        if (!is_string($name) || !preg_match('/^[a-zA-Z0-9_]{3,32}$/D',$name) ||
            !is_string($password) || strlen($password)<12 || strlen($password)>72 || str_contains($password,chr(0)))
            fail(422,'Use 3–32 letters, digits or underscores and a 12–72 byte password.');
        $name=strtolower($name);
        if ($route==='register') {
            $q=$db->prepare('INSERT OR IGNORE INTO users(name,digest) VALUES(?,?)');
            $q->execute([$name,password_hash($password,PASSWORD_DEFAULT)]);
            if (!$q->rowCount()) fail(409,'Choose another username.');
        } else {
            $q=$db->prepare('SELECT * FROM users WHERE name=?');
            $q->execute([$name]);
            $row=$q->fetch();
            if (!$row || $row['until_time']>time() || !password_verify($password,$row['digest'])) {
                if ($row && $row['until_time']<=time())
                    $db->prepare('UPDATE users SET failures=(failures+1)%5, until_time=CASE WHEN failures>=4 THEN ? ELSE 0 END WHERE name=?')->execute([time()+60,$name]);
                fail(401,'Sign-in failed. After five attempts, wait one minute.');
            }
            $db->prepare('UPDATE users SET failures=0,until_time=0 WHERE name=?')->execute([$name]);
        }
        session_regenerate_id(true);
        $_SESSION=['user'=>$name,'seen'=>time()];
        echo json_encode(['user'=>$name]); return;
    }
    if (!$name) fail(401,'Sign in again.');
    if ($action==='GET records') {
        $q=$db->prepare('SELECT id,label,score,created FROM runs WHERE owner=? ORDER BY id DESC LIMIT 30');
        $q->execute([$name]);
        echo json_encode($q->fetchAll(PDO::FETCH_ASSOC)); return;
    }
    if ($method==='GET' && preg_match('#^records/([0-9]+)$#D',$route,$m)) {
        $q=$db->prepare('SELECT result FROM runs WHERE owner=? AND id=?');
        $q->execute([$name,$m[1]]);
        echo $q->fetchColumn() ?: fail(404,'Record unavailable'); return;
    }
    if ($action==='POST records') {
        $prediction=$_SESSION['prediction'] ?? null;
        $token=json_decode(file_get_contents('php://input'))->token ?? null;
        if (!$prediction || !$token || $token !== ($_SESSION['token'] ?? null)) fail(409,'Analyze a flow first.');
        $r=json_decode($prediction);
        $db->prepare('INSERT INTO runs(owner,label,score,result) VALUES(?,?,?,?)')->execute([$name,$r->predicted_attack_type,$r->confidence,$prediction]);
        unset($_SESSION['prediction']);
        echo json_encode(['id'=>$db->lastInsertId()]); return;
    }
    fail(404,'Unknown operation');
}

