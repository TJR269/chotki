# chotki.py - Orthodox prayer rope (chotki) counter
# Runs on an ESP32 (MicroPython) OR on a normal computer (Python 3.7+).
#
# Normal Python 3:   python chotki.py
#     then open the printed http://localhost:8000/ (or the phone URL it shows,
#     if your phone is on the same Wi-Fi). Standard library only.
#
# ESP32: upload to the board as main.py (or run it from boot.py / the REPL).
# Default: the ESP32 creates its own Wi-Fi network:
#     SSID:     Chotki
#     Password: jesusprayer
#     Open:     http://192.168.4.1/
#
# Optional: to join your home Wi-Fi instead, fill in STA_SSID / STA_PASS below.
# The IP address is printed to the serial console.
#
# No external libraries. HTML, CSS and JS are embedded below as one ASCII
# bytes constant that is streamed to the client in small chunks, so RAM use
# stays low. The count lives in the browser (saved in localStorage), so the
# ESP32 stores nothing and keeps no state.

import socket
import gc
import time

try:
    import network  # only exists on MicroPython (ESP32)
    ON_ESP32 = True
except ImportError:
    ON_ESP32 = False  # normal Python 3 on a computer

# ---------------- Configuration ----------------
AP_SSID = "Chotki"
AP_PASS = "jesusprayer"      # at least 8 characters (WPA2)
STA_SSID = "ATTxu3EApi"                # set to join an existing network instead
STA_PASS = "4sb=4d89jewz"
PORT = 80                    # ESP32 port
DESKTOP_PORT = 8000          # normal Python 3 port (80 needs admin rights)
CHUNK = 1024
# ------------------------------------------------

PAGE = rb"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#0d0b09">
<title>Chotki</title>
<style>
:root{--gold:#d9b96a;--cream:#f3e6c4;--ink:#0d0b09;--dim:#8c7f68}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%}
body{background:radial-gradient(ellipse at 50% 38%,#1b1611 0,#0d0b09 62%,#070605 100%);
color:var(--cream);font-family:Georgia,"Times New Roman",serif;
display:flex;flex-direction:column;align-items:center;justify-content:center;
min-height:100vh;min-height:100dvh;padding:env(safe-area-inset-top) 12px env(safe-area-inset-bottom);
touch-action:manipulation;user-select:none;-webkit-user-select:none;overflow:hidden}
.cap{font-style:italic;font-size:clamp(13px,3.6vw,16px);color:var(--dim);text-align:center;
margin:0 0 4px;letter-spacing:.02em;line-height:1.4;max-width:30em}
svg{width:min(94vw,58vh,480px);height:auto;display:block}
.k .b{stroke:#000;stroke-width:.6;transition:stroke .35s}
.k .h{fill:var(--gold);opacity:0;transition:opacity .35s}
.k.d .b{stroke:var(--gold);stroke-width:1.5}
.k.d .h{opacity:.32}
.k.n .h{fill:var(--cream);animation:p 1.8s ease-in-out infinite}
.k.n .b{stroke:var(--cream);stroke-width:1.2}
@keyframes p{0%,100%{opacity:.1}50%{opacity:.6}}
.k{cursor:pointer}
#btn{cursor:pointer;transform-box:fill-box;transform-origin:center;transition:transform .08s}
#btn:active{transform:scale(.965)}
#btn .r{stroke:url(#gg);transition:stroke .4s}
#cr{stroke:var(--gold);transition:stroke .4s,opacity .4s}
.fin #cr{stroke:var(--cream)}
.fin #btn{cursor:default}
.cnt{font-size:clamp(34px,10vw,54px);letter-spacing:.06em;margin:2px 0 0;
font-variant-numeric:tabular-nums;color:var(--cream)}
.cnt i{font-style:normal;color:var(--dim);font-size:.55em;margin-left:.1em}
.msg{min-height:1.5em;margin:2px 0 10px;font-size:clamp(14px,4vw,17px);
font-style:italic;color:var(--gold);text-align:center}
#rs{font:inherit;font-size:15px;color:var(--dim);background:none;
border:1px solid #3a3226;border-radius:999px;padding:9px 26px;letter-spacing:.08em;cursor:pointer}
#rs:active{color:var(--cream);border-color:var(--gold)}
.fin #rs{color:var(--cream);border-color:var(--gold)}
@media (prefers-reduced-motion:reduce){.k.n .h{animation:none;opacity:.4}}
</style></head><body>
<p class="cap">Lord Jesus Christ, Son of God, have mercy on me, a sinner.</p>
<svg id="s" viewBox="0 0 400 400" role="img" aria-label="Prayer rope">
<defs>
<radialGradient id="w" cx=".35" cy=".3" r=".85">
<stop offset="0" stop-color="#4d463d"/><stop offset=".45" stop-color="#1a1714"/>
<stop offset="1" stop-color="#050403"/></radialGradient>
<radialGradient id="bg" cx=".5" cy=".4" r=".7">
<stop offset="0" stop-color="#2a2118"/><stop offset="1" stop-color="#110d0a"/></radialGradient>
<linearGradient id="gg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#e8cf8a"/><stop offset=".5" stop-color="#8a6d34"/>
<stop offset="1" stop-color="#d9b96a"/></linearGradient>
</defs>
<circle cx="200" cy="200" r="160" fill="none" stroke="#1d1914" stroke-width="3"/>
<g id="ks"></g>
<g stroke="#6b5a36" stroke-width="2.2" stroke-linecap="round" fill="none" opacity=".85">
<path d="M200 5V27M193 11H207M195 19H205M196 25L204 22"/></g>
<g id="btn"><circle class="r" cx="200" cy="200" r="98" fill="url(#bg)" stroke-width="3"/>
<circle cx="200" cy="200" r="90" fill="none" stroke="#d9b96a" stroke-opacity=".25" stroke-width=".8"/>
<g id="cr" fill="none" stroke-width="5" stroke-linecap="round" opacity=".92">
<path d="M200 140V262M184 158H216M170 180H230M186 246L214 234"/></g></g>
</svg>
<div class="cnt" id="c">0<i>/ 100</i></div>
<div class="msg" id="m">&nbsp;</div>
<button id="rs" type="button">Begin again</button>
<script>
(function(){
var N=100,n=0,NS="http://www.w3.org/2000/svg",ks=[],g=document.getElementById("ks");
function E(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e}
try{n=Math.min(N,Math.max(0,parseInt(localStorage.getItem("ch"))||0))}catch(e){}
for(var i=0;i<N;i++){
var a=(-90+i*3.6)*Math.PI/180,x=200+160*Math.cos(a),y=200+160*Math.sin(a),
big=(i%10==9),s=big?1.35:1,
k=E("g",{"class":"k","transform":"translate("+x.toFixed(1)+" "+y.toFixed(1)+") scale("+s+")"});
k.appendChild(E("circle",{"class":"h","r":11}));
k.appendChild(E("circle",{"class":"b","r":7,"fill":"url(#w)"}));
k.appendChild(E("path",{"d":"M-4 -2Q0 -5 4 -2M-5 1Q0 -2 5 1M-4 4Q0 1 4 4M-1 -6L1 6","fill":"none",
"stroke":"#fff","stroke-opacity":".1","stroke-width":".8","stroke-linecap":"round"}));
k.appendChild(E("circle",{"r":12,"fill":"#000","opacity":"0"}));
(function(j){k.addEventListener("click",function(){
n=(j==n-1)?j:j+1;save();draw()})})(i);
g.appendChild(k);ks.push(k)}
function save(){try{localStorage.setItem("ch",n)}catch(e){}}
function draw(){
for(var i=0;i<N;i++){ks[i].setAttribute("class","k"+(i<n?" d":(i==n?" n":"")))}
document.getElementById("c").innerHTML=n+"<i>/ "+N+"</i>";
var f=n>=N;document.body.className=f?"fin":"";
document.getElementById("m").textContent=f?"Amen. The prayer rope is complete.":"\u00a0"}
document.getElementById("btn").addEventListener("click",function(){
if(n>=N)return;n++;save();draw();
if(navigator.vibrate)navigator.vibrate(n>=N?[40,60,40]:12)});
document.getElementById("rs").addEventListener("click",function(){
if(n>0&&n<N&&!confirm("Start the prayer rope again?"))return;
n=0;save();draw()});
draw()})();
</script></body></html>"""

HEAD = (
    b"HTTP/1.0 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
    b"Cache-Control: no-cache\r\nConnection: close\r\nContent-Length: "
    + str(len(PAGE)).encode()
    + b"\r\n\r\n"
)


def start_network():
    if STA_SSID:
        sta = network.WLAN(network.STA_IF)
        sta.active(True)
        sta.connect(STA_SSID, STA_PASS)
        for _ in range(40):
            if sta.isconnected():
                break
            time.sleep(0.5)
        if sta.isconnected():
            print("Connected. Open http://%s/" % sta.ifconfig()[0])
            return
        print("Wi-Fi join failed; starting access point instead")
        sta.active(False)
    ap = network.WLAN(network.AP_IF)
    ap.active(True)
    ap.config(essid=AP_SSID, password=AP_PASS, authmode=3)  # 3 = WPA2-PSK
    while not ap.active():
        time.sleep(0.1)
    print("Access point '%s' ready. Open http://%s/" % (AP_SSID, ap.ifconfig()[0]))


def send_all(conn, data):
    mv = memoryview(data)
    for i in range(0, len(mv), CHUNK):
        conn.write(mv[i:i + CHUNK])


def serve():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PORT))
    srv.listen(2)
    while True:
        conn = None
        try:
            conn, _ = srv.accept()
            conn.settimeout(5)
            line = conn.readline()
            while True:  # discard the remaining request headers
                h = conn.readline()
                if not h or h == b"\r\n":
                    break
            parts = line.split() if line else []
            path = parts[1] if len(parts) > 1 else b"/"
            if path == b"/" or path.startswith(b"/?") or path == b"/index.html":
                send_all(conn, HEAD)
                send_all(conn, PAGE)
            elif path == b"/favicon.ico":
                conn.write(b"HTTP/1.0 204 No Content\r\nConnection: close\r\n\r\n")
            else:
                conn.write(b"HTTP/1.0 404 Not Found\r\nConnection: close\r\n\r\n")
        except Exception as e:
            print("request error:", e)
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
            gc.collect()


def serve_desktop():
    """Normal Python 3: standard-library server, no extra packages."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(PAGE)))
                self.end_headers()
                self.wfile.write(PAGE)
            elif path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)

        def log_message(self, *args):
            pass  # keep the console quiet

    server = None
    for port in (DESKTOP_PORT, 8080, 0):  # 0 = any free port
        try:
            server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
            break
        except OSError:
            continue
    if server is None:
        raise SystemExit("Could not open a network port.")
    port = server.server_address[1]

    lan = None
    try:  # find this computer's LAN address (nothing is actually sent)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        lan = s.getsockname()[0]
        s.close()
    except OSError:
        pass

    print("Chotki is running. Press Ctrl+C to stop.")
    print("  On this computer:  http://localhost:%d/" % port)
    if lan:
        print("  On your phone (same Wi-Fi):  http://%s:%d/" % (lan, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


def main():
    if ON_ESP32:
        start_network()
        serve()
    else:
        serve_desktop()


main()
