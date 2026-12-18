#!/bin/sh
# 把出票服务的地址写进插件的 native/uskey-url.txt
# 用法:  sh tools/set-uskey-url.sh http://10.0.2.2:4617/uskey
set -e
url="${1:-}"
if [ -z "$url" ]; then
  echo "usage: sh tools/set-uskey-url.sh http://<host>:4617/uskey" >&2
  exit 1
fi
case "$url" in
  http://*|https://*) ;;
  *) echo "url must start with http:// or https://" >&2; exit 1 ;;
esac
here=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$here/native"
printf '%s\n' "$url" > "$here/native/uskey-url.txt"
echo "wrote $here/native/uskey-url.txt -> $url"
echo "now restart magpie (or reload the plugin) so it picks the url up."
