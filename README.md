# 腾讯 Marvis · magpie 供应商插件（Linux 版）

> **派生自 [pigman18/magpie-marvis](https://github.com/pigman18/magpie-marvis)**（v0.3.1，MIT）。
> 本仓库（`magpie-marvis-linux`）是它的 **Linux 版**：修掉 Linux 上的浏览器探测 bug，补上 Linux 的
> 外部出票（uskey）部署方式与脚本。原版的功能、协议、模型列表都与上游一致。
>
> 非官方插件。Marvis 是腾讯的产品，本插件只是把它自己的模型网关接到 magpie 上，与腾讯无关。
> 动手前请先读文末「已知边界」。

把 **腾讯 Marvis**（应用宝 AI 助手）背后的模型接进 [magpie](https://usemagpie.ai) —— 不用 API key，
用你的 **QQ / 微信** 登录。

## Linux 版改了什么

1. **修了「找不到 Chromium 内核浏览器」的 bug**：上游在 Linux 上把候选写成了
   `~/.config/google-chrome/chrome`（那是 profile 目录，不是浏览器），所以 `findBrowser()` 永远返回
   null。现在会找 `google-chrome-stable` / `chrome` / `chromium` / `brave-browser` 等真实二进制
   （`/usr/bin`、`/usr/local/bin`、`/snap/bin`、`$PATH`、`/opt/google/chrome/chrome`）。
2. **Linux 的出票走外部服务**：Linux 加载不了 Windows 的 Beacon SDK（`beacon_napi.node` 等 4 个
   Windows 二进制），所以用插件本来就支持的 `MARVIS_USKEY_URL` / `native/uskey-url.txt`
   指向一个出票服务。步骤见下面「关键一步：出票服务」。
3. **附了 Windows 出票端的一键脚本**：`tools/uskey-server-windows.bat`。
4. 重写了这份 Linux 版 README。

## 装

```bash
magpie plugin add John138168/magpie-marvis-linux
```

装不上就手动下 ZIP，解压到 magpie 的
`~/.config/magpie/plugins/node_modules/magpie-marvis-linux/`（或 `~/.config/magpie/plugins/` 下，
按 magpie 的插件目录约定放）。

装完在 magpie 里 **供应商 → 添加 → 腾讯 Marvis**。

> 如果你原来装过原版 `magpie-marvis`，先 `magpie plugin rm magpie-marvis` 再装这个，别两个一起装。

## 登录（QQ / 微信）

- **QQ / 微信登录**：会自动开一个隔离的 Chromium 窗口（Chrome/Chromium 都行）→ 授权完窗口自己关
- **粘贴回调地址**：magpie 跑在没有浏览器/显示的机器（NAS、容器、SSH）时用：授权页在你自己的浏览器
  打开，登录完把地址栏里 `…marvis_oauth?login_type=…&code=…&state=…` 整条贴回 magpie

登录成功后账号显示如：`QQ·大哥哥`，卡片上能看到每日额度（1000 万计费 token）。

## 关键一步：出票服务（uskey）

每次请求插件都要拿当前 `busInfo` 现签一张 **uskey**（设备指纹票），否则上游 `4100404` 风控。
签发它需要腾讯的 Beacon SDK，而那是 **Windows 二进制** —— 所以 Linux 这边要一个「出票」的地方：

### 方式 A（推荐）：Windows 一台机器 / 虚拟机跑出票服务

在那台 Windows 上：

1. 装 Marvis 官方客户端（`https://marvis.qq.com/download/exe`，要带浏览器 UA 下载，否则 567），
   安装时点「一键安装」。
2. 找到安装目录的 `win32-native`，确认这 4 个文件在：
   `beacon_napi.node`、`beacon_sdk.dll`、`beacon_wrapper.dll`、`qimei.dll`
   （一般在 `C:\Program Files\Tencent\Marvis\Application\<版本>\win32-native\`）
3. 在 Windows 的 magpie 插件目录上也装一份这个插件（或用 `node tools\extract-native.mjs`），把 4 个
   文件拷到插件的 `native\` 目录。
4. 起出票服务（保持窗口开着）：
   ```bat
   cd /d "%USERPROFILE%\.config\magpie\plugins\node_modules\magpie-marvis-linux"
   node tools\uskey-server.mjs --host 0.0.0.0 --port 4617
   ```
   也可以直接双击 `tools\uskey-server-windows.bat`。
5. 自检：`http://127.0.0.1:4617/health` 应返回 `"native": true`、`qimei36Length` 为 36 左右。

然后在 Linux（magpie 这边）指向那个服务 —— 两种写法任选：

```bash
# 写法 1：环境变量（给 magpie 的进程）
export MARVIS_USKEY_URL=http://<windows-ip>:4617/uskey

# 写法 2：写进插件目录的 native/uskey-url.txt（magpie 重启后也有效）
echo "http://<windows-ip>:4617/uskey" > ~/.config/magpie/plugins/node_modules/magpie-marvis-linux/native/uskey-url.txt

# 写法 2 的一键版（插件目录里）：
sh tools/set-uskey-url.sh http://<windows-ip>:4617/uskey
```

- **VirtualBox NAT**：Windows 宿主机在 guest 里就是 `10.0.2.2` → `http://10.0.2.2:4617/uskey`
- **局域网**：用 Windows 的局域网 IP，如 `http://192.168.1.10:4617/uskey`
- 改完重启 magpie（或重载插件）。

**Marvis 客户端本身不用一直开着** —— 客户端只是用来提供那 4 个 native 文件。要一直开着的是
`uskey-server`（那个 node 窗口 / 服务）。

### 方式 B：同一台 Linux 上跑一个 Windows 虚拟机

同上，只是出票端跑在本机的 VM 里，Linux 这边用 VM 的地址。本质和 A 一样。

### 方式 C：Android 版 libqimei 出票

插件文档提到的另一条路：从 Android 版 Marvis APP 里提取 `libqimei.so` + `qimei36`，用 bionic 垫片
搭本地出票服务（可参考 [Marvis-proxy-public](https://github.com/yy158358/Marvis-proxy-public) 的
`cap/uskey_local.py`），再让插件通过 `MARVIS_USKEY_URL` 调它。需要自己折腾，适合没有 Windows 的人。

### 不想装插件？

[Marvis-proxy-public](https://github.com/yy158358/Marvis-proxy-public) 是一个独立的
OpenAI 兼容代理（自己用官方 DLL / Android libqimei 出票），可以当普通上游用，不用这个插件。

## 验证

```bash
# 1. 出票服务（在 Linux 上测 Windows 那台）
curl http://10.0.2.2:4617/health
# {"status":"ok","native":true,"qimei36Length":36,"backend":"native","error":""}

# 2. 经 magpie 网关跑一条
curl -s http://127.0.0.1:3425/v1/chat/completions \
  -H "Authorization: Bearer magpie" -H "Content-Type: application/json" \
  -d '{"model":"marvis/deepseek-v4-flash-ga-260731","messages":[{"role":"user","content":"hi"}],"max_tokens":20}'
# → 200，正常出字
```

也可以 `curl http://127.0.0.1:3425/v1/models -H "Authorization: Bearer magpie"` 看 `marvis/*` 是否在列表里。

## 常见问题

| 现象 | 原因 / 解决 |
|---|---|
| `没有找到可用的 Chromium 内核浏览器` | 上游的 Linux bug，本仓库已修。确认装了 chrome / chromium 且在 `$PATH` 或 `/usr/bin` |
| `503 header_unavailable` | 出票失败：uskey 服务没起、地址不对、`native/uskey-url.txt` 没写对 |
| `503` + `4100404 请求被风控拦截` | uskey 是随机/伪造的，或轮换太快。用真出票服务，别用 `MARVIS_ALLOW_RANDOM_USKEY` |
| `/health` 里 `native:false` | Windows 那台缺 `native/` 的 4 个文件（从 Marvis 客户端 `win32-native` 拷） |
| `context deadline exceeded`（额度卡片） | 出票服务慢/不可达时的连带现象，先解决出票 |
| **环境变量** | `MARVIS_USKEY_URL`（外部出票地址）、`MARVIS_NATIVE_DIR`、`MARVIS_QIMEI36`、`MARVIS_ALLOW_RANDOM_USKEY`、`MARVIS_CLIENT_VERSION` 等，详见上游 README / `src/marvis/fingerprint.mjs` |

## 已知边界

- **非官方**：Marvis 随时可能改协议，改了就提 issue。
- **跨平台**：`native/` 的 4 个文件是 Windows 二进制（PE），Linux 不能直接加载；Linux 必须走
  `MARVIS_USKEY_URL` 的外部出票服务（或 Android 的 libqimei 方案）。「从本机 Marvis 导入」登录路
  也只在 Windows 可用。
- **登录态 30 天**：token 刷新是成对轮换的，插件已串行化；在 Marvis 客户端里登同一个号会互踢。
- **额度**：免费账号每天 1000 万计费 token（缓存命中免费，输入输出五折）。
- 3 个 `native` 文件 / 官方客户端属于腾讯资产，**不要把它们打包进本仓库**，让用户从自己的客户端里拷。
- 本仓库代码基于上游（MIT，见 `LICENSE`），协议细节、模型清单、面板等还是看上游文档
  （`GUIDE.md` / `FIX-4100404.md` / `CHANGELOG.md`）。
