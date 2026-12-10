# E-Hentai Auto Sign In

[中文版](README.zh-CN.md)

> **Using Qinglong Panel?** See the [legacy Qinglong deployment guide](README.qinglong.md) (Chinese). The legacy script is no longer maintained; standalone deployment is recommended.

Automatically visits the E-Hentai news page to sign in. Supports scheduled sign-ins, Cookie updates, and notifications. The executable does not require Python to be installed.

## Quick start

1. **Download the latest binary archive.** Go to the [latest GitHub release](https://github.com/AkiyaKiko/EhentaiAutoSignIn/releases/latest)
2. **Copy `config.example.toml` to `config.toml`** beside the executable.
3. **Fill in `config.toml`.** Copy the complete Cookie header into `E_COOKIE`, including an `event` field with any numeric value. Leave `E_PROXY` and `E_USER_AGENT` empty to use the defaults. For HTTP, HTTPS or SOCKS proxies, see the examples in [config.example.toml](config.example.toml). See [migration](#migrating-from-env) if you already have a `.env` file.
4. **Run the executable.** Open a terminal in the extracted directory and run:

   ```powershell
   # Windows PowerShell
   .\EhentaiAutoSignIn.exe
   ```

   ```bash
   # Linux / macOS
   ./EhentaiAutoSignIn
   ```

   On Linux / macOS, run `chmod +x EhentaiAutoSignIn` first if you encounter a permission error. Add `--once` to sign in immediately and exit.

The program signs in once at startup, then runs every two hours from **00:30 through 22:30** by default (12 scheduled runs per day, local time). To customize the times, set an array such as `E_SCHEDULE = ["00:30", "6:30", "18:30"]`. List times in ascending order. Duplicate times are skipped and `[]` uses the default. Restart the program after changing the schedule.

Values in `config.toml` take precedence over matching system environment variables. Cookie updates are written back to `config.toml`. Keep the directory writable and the configuration private.

If a configuration or sign-in error prevents further execution, the program reports the error and exits with a nonzero status. When file logging is enabled, startup and runtime errors are recorded there too. If the configured log directory is unavailable, the program attempts to record the error in the default `logs` directory.

## Migrating from `.env`

1. Stop the old process or container, then copy `config.example.toml` to `config.toml` beside the old `.env`. For Docker, use `data/config.toml`.
2. Copy `E_COOKIE`, `E_PROXY`, `E_USER_AGENT` and `LOG_DIR` as quoted strings. For Windows paths, single quotes keep backslashes literal. Convert logging booleans and sizes to unquoted values, such as `LOG_ENABLED = true` and `LOG_MAX_MB = 5`. Apply the same numeric format to `LOG_RETENTION_DAYS`.
3. Convert your comma-separated schedule to an array, for example `E_SCHEDULE = ["00:30", "06:30", "12:30", "18:30"]`. Use `E_SCHEDULE = []` to adopt the new default.
4. Move the fields from the old `Notify` JSON object to the `[Notify]` table at the end of the file, one `KEY = value` per line. Keep strings quoted and leave numbers and booleans unquoted.

Start the new executable or recreate the container from the updated image using the same data directory. For Compose, run `docker compose pull && docker compose up -d`. Keep the old `.env` as a backup.

## Docker deployment

The image supports Linux amd64 and arm64. Prepare the configuration on the host.

```bash
mkdir -p data
cp config.example.toml data/config.toml
# Edit data/config.toml and configure your Cookie and other settings.
```

The image also includes the template. To extract it on a fresh deployment, run `docker run --rm --entrypoint cat ghcr.io/akiyakiko/ehentaiautosignin:latest /app/config.example.toml > data/config.toml` in place of the copy command.

Start it with Docker:

```bash
docker run -d --name ehentai-signin \
  --user "$(id -u):$(id -g)" \
  -e TZ=Asia/Shanghai \
  -v "$(pwd)/data:/data" \
  ghcr.io/akiyakiko/ehentaiautosignin:latest
docker logs -f ehentai-signin
```

Alternatively, create `compose.yaml` in the same directory and use Docker Compose:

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

Set `user` to your host user and group IDs from `id -u` and `id -g`, then run:

```bash
docker compose up -d
docker compose logs -f
```

`restart: unless-stopped` starts the container when Docker starts; make sure the Docker service is enabled at boot. A container stopped manually will remain stopped.

`TZ` sets the time zone used for scheduled sign-ins. The container defaults to UTC. Mount the entire writable `data` directory at `/data` so the program can atomically replace `config.toml` and preserve logs on the host. Inside the container, proxy address `127.0.0.1` refers to the container itself. You can replace `latest` with a version tag, such as `v1.2.3`.

## Notifications

Add channel settings to the `[Notify]` table at the end of `config.toml`. This example enables Gotify and Telegram together.

```toml
[Notify]
GOTIFY_URL = "https://gotify.example.com"
GOTIFY_TOKEN = "YOUR_APP_TOKEN"
GOTIFY_PRIORITY = 5
TG_BOT_TOKEN = "YOUR_BOT_TOKEN"
TG_USER_ID = "YOUR_USER_ID"
```

An empty table disables notifications. The program concurrently attempts every channel whose required fields are filled in. Channel results appear in the console. `E_PROXY` applies to sign-in requests. Notification channels use their own settings or system proxies.

This project directly reuses the unmodified [`notify.py` maintained by the Qinglong repository](https://github.com/whyour/qinglong/blob/develop/sample/notify.py). See `push_config` and `add_notify_function()` in [notify.py](notify.py) for other channels. Set `HITOKOTO = true` in the table to enable Hitokoto. A failed Hitokoto request may prevent that notification from being sent.

## Local logs

File logging is disabled by default. To enable it, edit these settings near the top of `config.toml`.

```toml
LOG_ENABLED = true
LOG_DIR = "logs"
LOG_MAX_MB = 5
LOG_RETENTION_DAYS = 30
```

By default, logs are written to `logs/ehentai.log` next to `config.toml`. Files rotate at 5 MiB or on the first write after midnight, and backups expire after 30 days. Console output from `notify.py` remains separate. Keep the logging settings near the top of the file so they can also take effect if a later TOML line contains a syntax error.

## TLS compatibility

In commit `c00c3d4`, the old Qinglong script added a TLS 1.2 fallback for a reported conflict between system OpenSSL and a Reality proxy with XTLS flow enabled: after three failed attempts with default TLS, it tried up to three more times with TLS forced to 1.2, waiting two seconds between attempts. The standalone version removes this fallback and uses the runtime's default TLS and certificate verification, with up to three attempts on failure. The old `autosignin.py` retains the original behavior.

## Running from source (optional)

Install Python 3.12 or later, then create and activate a virtual environment in the project directory:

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

Install the dependencies, copy `config.example.toml` to `config.toml`, fill it in, and run:

```bash
python -m pip install .
python main.py
```

Source execution also supports `python main.py --once`. The old `autosignin.py` is retained for Qinglong Panel compatibility and is no longer maintained.
