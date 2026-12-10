# E-Hentai Auto Sign In

[English Version](README.md)

> **仍在使用青龙面板？** 请查看[旧版青龙面板部署教程](README.qinglong.md)。旧版脚本不再维护，建议迁移至单机部署。

自动访问 E-Hentai 新闻页面，支持定时签到、Cookie 更新和消息通知。可执行文件无需安装 Python。

## 快速开始

1. **下载最新的二进制压缩包。** 前往 [GitHub Releases 最新版本](https://github.com/AkiyaKiko/EhentaiAutoSignIn/releases/latest)
2. **将 `config.example.toml` 复制为 `config.toml`**，放在可执行文件旁。
3. **填写 `config.toml`。** 将浏览器发送的完整 Cookie 填入 `E_COOKIE`，其中必须包含值为任意数字的 `event` 字段。`E_PROXY` 和 `E_USER_AGENT` 可留空。HTTP、HTTPS 和 SOCKS 代理的写法见 [config.example.toml](config.example.toml)。已有 `.env` 的用户可以参照下方迁移步骤。
4. **执行可执行文件。** 在解压目录打开终端，运行：

   ```powershell
   # Windows PowerShell
   .\EhentaiAutoSignIn.exe
   ```

   ```bash
   # Linux / macOS
   ./EhentaiAutoSignIn
   ```

   Linux / macOS 如遇执行权限问题，可先运行 `chmod +x EhentaiAutoSignIn`。添加 `--once` 可立即签到一次并退出。

程序启动后立即签到一次。默认从 **00:30 到 22:30** 每两小时签到一次，每天定时执行 12 次，使用本地时间。可用 `E_SCHEDULE = ["00:30", "6:30", "18:30"]` 自定义，按从早到晚填写。重复时间自动去重，填 `[]` 使用默认时间。修改定时配置后请重启。

`config.toml` 的配置优先于同名系统环境变量。Cookie 更新会写回 `config.toml`。请确保该目录可写，并妥善保管配置文件。

配置或签到发生无法继续的错误时，程序会输出错误并以非零状态退出；开启文件日志后也会记录启动和运行错误。如果配置的日志目录不可用，程序会尝试将错误写入默认的 `logs` 目录。

## 从 .env 迁移

1. 停止旧进程或容器，再把 `config.example.toml` 复制到旧 `.env` 所在目录，命名为 `config.toml`。Docker 部署使用 `data/config.toml`。
2. 将旧配置的 `E_COOKIE`、`E_PROXY`、`E_USER_AGENT` 和 `LOG_DIR` 复制为带引号的字符串。Windows 路径可用单引号保留反斜杠。布尔值和数字去掉引号，例如 `LOG_ENABLED = true`、`LOG_MAX_MB = 5`，`LOG_RETENTION_DAYS` 也填数字。
3. 将逗号分隔的时间转成数组，例如 `E_SCHEDULE = ["00:30", "06:30", "12:30", "18:30"]`。想用新的默认时间，填写 `E_SCHEDULE = []`。
4. 将旧 `Notify` JSON 对象中的字段填到文件末尾的 `[Notify]` 表，每行写一个 `字段 = 值`。字符串加引号，数字和布尔值直接填写。

启动新版可执行文件，或用新版镜像和原数据目录重新创建容器。Compose 部署执行 `docker compose pull && docker compose up -d`。旧 `.env` 可留作备份。

## Docker 部署

镜像支持 Linux amd64 和 arm64。先在宿主机上准备配置。

```bash
mkdir -p data
cp config.example.toml data/config.toml
# 编辑 data/config.toml，填写 Cookie 等配置
```

镜像也自带模板。首次部署时，可用 `docker run --rm --entrypoint cat ghcr.io/akiyakiko/ehentaiautosignin:latest /app/config.example.toml > data/config.toml` 代替上面的复制命令。

使用 Docker 启动：

```bash
docker run -d --name ehentai-signin \
  --user "$(id -u):$(id -g)" \
  -e TZ=Asia/Shanghai \
  -v "$(pwd)/data:/data" \
  ghcr.io/akiyakiko/ehentaiautosignin:latest
docker logs -f ehentai-signin
```

或者，在同一目录创建 `compose.yaml`，使用 Docker Compose 启动：

```yaml
services:
  ehentai-signin:
    image: ghcr.io/akiyakiko/ehentaiautosignin:latest
    restart: unless-stopped
    user: "1000:1000"
    environment:
      TZ: Asia/Shanghai
    volumes:
      - ./data:/data
```

将 `user` 修改为 `id -u` 和 `id -g` 输出的宿主机用户及组 ID，然后执行：

```bash
docker compose up -d
docker compose logs -f
```

`restart: unless-stopped` 会在 Docker 服务启动时自动启动容器；请确保 Docker 服务已设置为开机启动。手动停止的容器不会自动启动。

`TZ` 决定定时签到使用的时区，容器默认使用 UTC。请将整个可写的 `data` 目录挂载到 `/data`，以便程序原子替换 `config.toml` 并将日志保存在宿主机上。容器内代理地址 `127.0.0.1` 指向容器自身。也可将 `latest` 替换为版本标签，例如 `v1.2.3`。

## 消息通知

在 `config.toml` 末尾的 `[Notify]` 表填写要使用的渠道。下面的配置会同时启用 Gotify 和 Telegram。

```toml
[Notify]
GOTIFY_URL = "https://gotify.example.com"
GOTIFY_TOKEN = "应用 Token"
GOTIFY_PRIORITY = 5
TG_BOT_TOKEN = "机器人 Token"
TG_USER_ID = "用户 ID"
```

表内留空即可关闭通知。程序会并发尝试发送到所有必填字段已填写的渠道，发送结果显示在控制台。`E_PROXY` 用于签到请求，通知渠道使用自身配置或系统代理。

本项目直接复用[青龙面板仓库维护的 `notify.py`](https://github.com/whyour/qinglong/blob/develop/sample/notify.py)，未作修改。其他渠道见 [notify.py](notify.py) 中的 `push_config` 和 `add_notify_function()`。在通知表中设置 `HITOKOTO = true` 可开启一言，一言请求失败时可能影响当次通知。

## 本地日志

文件日志默认关闭。需要时编辑 `config.toml` 顶部的日志配置。

```toml
LOG_ENABLED = true
LOG_DIR = "logs"
LOG_MAX_MB = 5
LOG_RETENTION_DAYS = 30
```

默认输出到 `config.toml` 旁的 `logs/ehentai.log`。文件达到 5 MiB 或跨日后首次写入时轮转，备份保留 30 天。`notify.py` 自己的输出仍显示在控制台。将日志设置放在文件顶部，后续 TOML 配置行出现语法错误时也能读取日志设置。

## TLS 兼容性

旧版青龙脚本在提交 `c00c3d4` 中，为处理 Reality 代理启用 XTLS flow 时与系统 OpenSSL 的冲突，加入了 TLS 1.2 回退：默认 TLS 请求失败 3 次后，再强制 TLS 1.2 尝试 3 次，每次重试间隔 2 秒。单机版已移除回退，使用运行环境的默认 TLS 和证书验证，失败时最多尝试 3 次；旧版 `autosignin.py` 仍保留原逻辑。

## 从源码运行（可选）

安装 Python 3.12 或更高版本，在项目目录创建并激活虚拟环境：

```powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

安装依赖，将 `config.example.toml` 复制为 `config.toml` 并填好配置，然后运行程序。

```bash
python -m pip install .
python main.py
```

源码运行同样支持 `python main.py --once`。旧版 `autosignin.py` 仅保留青龙面板兼容用途，后续不再维护。
