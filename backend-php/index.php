<?php
require __DIR__.'/vendor/autoload.php';
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: '.(getenv('UI_ORIGIN') ?: 'http://localhost:4200'));
header('Access-Control-Allow-Headers: Content-Type');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
function fail(int $code,string $error): never {
    http_response_code($code);
    exit(json_encode(compact('error')));
}
$method = $_SERVER['REQUEST_METHOD'];
if ($method === 'OPTIONS') { http_response_code(204); exit; }
$route = substr(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH), 5);
require __DIR__.'/workspace.php';
if (preg_match('#^(register|login|logout|session|records(?:/[0-9]+)?)$#D',$route)) {
    workspace($method,$route); exit;
}
if (!allowed($method,$route)) fail(404,'Unknown operation');
$body = file_get_contents('php://input', false, null, 0, 32769);
if (strlen($body)>32768) fail(413,'Flow too large');
if ($method==='POST') {
    $flow=json_decode($body);
    if (!is_object($flow) || !isset($flow->proto)) fail(422,'Provide one flow with protocol');
    foreach ($flow as $value) if (is_array($value)||is_object($value)) fail(422,'Expected scalar fields');
}
$context=stream_context_create(['http'=>['method'=>$method,'content'=>$body,
    'header'=>'Content-Type: application/json','ignore_errors'=>true,'timeout'=>15,'follow_location'=>0]]);
$result=@file_get_contents(getenv('ENGINE_URL').'/'.$route,false,$context);
if ($result===false || !json_validate($result)) fail(502,'Inference service unavailable');
http_response_code((int)explode(' ',$http_response_header[0])[1]);
if ($route==='predict' && http_response_code()===200 && isset($_COOKIE[session_name()]) &&
    ($_SERVER['HTTP_ORIGIN'] ?? '')===getenv('UI_ORIGIN')) {
    session_start(['use_strict_mode'=>1]);
    if (isset($_SESSION['user'])) {
        $_SESSION['prediction']=$result;
        $output=json_decode($result);
        $output->token=$_SESSION['token']=bin2hex(random_bytes(16));
        $result=json_encode($output);
    }
}
echo $result;
