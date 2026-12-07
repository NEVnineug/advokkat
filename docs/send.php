<?php
/**
 * Contact form handler (PHP hosting). Receives POST from the site forms and
 * e-mails the request to the office. Responds with JSON for the JS client;
 * without JS it redirects to the thank-you page.
 */
declare(strict_types=1);
const TO_EMAIL   = 'info@advokkat.com.ua';
const FROM_EMAIL = 'no-reply@advokkat.com.ua';
const THANK_YOU  = 'storinka-podyaki/';

$wantsJson = isset($_SERVER['HTTP_ACCEPT']) && strpos($_SERVER['HTTP_ACCEPT'], 'application/json') !== false;
function respond(bool $ok, string $msg, bool $json): void {
    if ($json) { header('Content-Type: application/json; charset=utf-8'); http_response_code($ok ? 200 : 422); echo json_encode(['ok' => $ok, 'message' => $msg], JSON_UNESCAPED_UNICODE); }
    elseif ($ok) { header('Location: ' . THANK_YOU, true, 303); }
    else {
        http_response_code(422); header('Content-Type: text/html; charset=utf-8');
        $m = htmlspecialchars($msg, ENT_QUOTES, 'UTF-8');
        echo '<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Запит не надіслано</title>'
           . '<style>body{font:17px/1.6 system-ui,sans-serif;background:#FAF8F4;color:#1C1719;display:grid;place-items:center;min-height:100vh;margin:0;padding:24px}main{max-width:520px}h1{font-weight:600;font-size:1.6rem}a{color:#B0063A}</style></head><body><main>'
           . '<h1>Запит не надіслано</h1><p>' . $m . '.</p><p>Зателефонуйте: <a href="tel:+380962340590">096 234 05 90</a> або напишіть на <a href="mailto:' . TO_EMAIL . '">' . TO_EMAIL . '</a>.</p><p><a href="javascript:history.back()">← Повернутися до форми</a></p></main></body></html>';
    }
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') respond(false, 'Method not allowed', $wantsJson);
if (!empty($_POST['website'])) respond(true, 'ok', $wantsJson); // honeypot: pretend success

$clean = static function (string $key, int $max): string {
    $v = trim((string)($_POST[$key] ?? ''));
    $v = str_replace(["\r", "\0"], '', $v);
    return mb_substr(strip_tags($v), 0, $max);
};
$name = $clean('name', 120); $phone = $clean('phone', 40); $email = $clean('email', 160);
$topic = $clean('topic', 200); $message = $clean('message', 4000); $page = $clean('page', 300);
if ($name === '' || !preg_match('/^[+()\d\s-]{9,20}$/', $phone)) respond(false, 'Перевірте ім’я та телефон', $wantsJson);
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) respond(false, 'Перевірте email', $wantsJson);

$body = "Нова заявка з сайту\n\nІм’я: $name\nТелефон: $phone\n" . ($email ? "Email: $email\n" : '') . ($topic ? "Тема: $topic\n" : '') . ($message ? "\nПовідомлення:\n$message\n" : '') . ($page ? "\nСторінка: $page\n" : '');
$subject = '=?UTF-8?B?' . base64_encode('Заявка з сайту: ' . ($topic ?: 'консультація')) . '?=';
$headers = "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nFrom: " . FROM_EMAIL . ($email ? "\r\nReply-To: $email" : '');
$ok = @mail(TO_EMAIL, $subject, $body, $headers);
respond($ok, $ok ? 'ok' : 'Mail error', $wantsJson);
