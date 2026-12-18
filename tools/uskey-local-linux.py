#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本机出票服务（Linux）—— 借用 Marvis-proxy-public 的 Android libqimei 通道。

给 magpie 的 marvis 插件当外部出票服务用（和 tools/uskey-server.mjs 一样的接口）：

    POST /uskey   {"busid":"marvis","businfo":"...","common":{"guid":"...","login_openid":"...","login_type":"6"}}
              -> {"uskey":"..."}
    GET  /health  -> {"status":"ok","uskey":true,"backend":"qemu","qimei36Length":36,"error":""}

依赖（都来自 https://github.com/yy158358/Marvis-proxy-public ：
它自带 qemu-aarch64 / aarch64 glibc / bionic 垫片 / libqimei_patched.so ）：

    git clone https://github.com/yy158358/Marvis-proxy-public
    export MARVIS_PROXY_DIR=~/Marvis-proxy-public
    export MARVIS_QIMEI36=<36位十六进制>      # 或写进它的 config.json: marvis_qimei36
    python3 tools/uskey-local-linux.py --port 4617

然后把这个地址填进 magpie：供应商 → 腾讯 Marvis → 选项（JSON）→ "uskeyUrl": "http://127.0.0.1:4617/uskey"
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PROXY_DIR = os.environ.get("MARVIS_PROXY_DIR") or os.path.expanduser("~/Marvis-proxy-public")
if PROXY_DIR not in sys.path:
    sys.path.insert(0, PROXY_DIR)

_uskey_mod = None
_import_error = ""


def _mod():
    global _uskey_mod, _import_error
    if _uskey_mod is not None:
        return _uskey_mod
    try:
        from cap import uskey as mod  # type: ignore
        _uskey_mod = mod
    except Exception as e:  # noqa: BLE001
        _import_error = f"can't import cap.uskey from {PROXY_DIR}: {e}"
    return _uskey_mod


def _qimei():
    return (os.environ.get("MARVIS_QIMEI36") or "").strip() or None


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # 安静一点
        pass

    def do_GET(self):
        if self.path.split("?")[0] != "/health":
            return self._send(404, {"error": "not found"})
        m = _mod()
        if m is None:
            return self._send(200, {"status": "degraded", "uskey": False, "backend": "",
                                    "qimei36Length": len(_qimei() or ""), "error": _import_error})
        try:
            st = m.status() if hasattr(m, "status") else {}
            bk = st.get("backend", "") if isinstance(st, dict) else ""
        except Exception:  # noqa: BLE001
            bk = ""
        q = _qimei() or ""
        return self._send(200, {"status": "ok", "uskey": True, "backend": bk,
                                "qimei36Length": len(q), "error": ""})

    def do_POST(self):
        if self.path.split("?")[0] != "/uskey":
            return self._send(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception:  # noqa: BLE001
            return self._send(400, {"error": "bad json"})
        businfo = str(data.get("businfo") or "").strip()
        if not businfo:
            return self._send(400, {"error": "businfo required"})
        m = _mod()
        if m is None:
            return self._send(503, {"error": _import_error})
        common = data.get("common") or {}
        try:
            ticket = m.mint(businfo,
                            str(common.get("guid") or ""),
                            str(common.get("login_openid") or ""),
                            str(common.get("login_type") or "6"),
                            qimei=_qimei())
        except Exception as e:  # noqa: BLE001
            return self._send(500, {"error": str(e)[:300]})
        if not ticket:
            return self._send(503, {"error": "uskey mint failed (see Marvis-proxy-public deploy/check.py)"})
        return self._send(200, {"uskey": ticket})


def main():
    port = int(os.environ.get("MARVIS_USKEY_PORT") or 4617)
    host = os.environ.get("MARVIS_USKEY_HOST") or "127.0.0.1"
    argv = sys.argv[1:]
    if "--port" in argv:
        port = int(argv[argv.index("--port") + 1])
    if "--host" in argv:
        host = argv[argv.index("--host") + 1]
    print(f"[uskey-local] proxy dir: {PROXY_DIR}")
    print(f"[uskey-local] http://{host}:{port}/uskey")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
