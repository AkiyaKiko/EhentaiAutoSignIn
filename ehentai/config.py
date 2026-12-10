"""读取本地配置、保存 Cookie 和解析签到时间。"""
import os
from pathlib import Path
import re
import sys
import tempfile

import tomlkit
from tomlkit.exceptions import ParseError


def application_dir():
    """优先使用指定的数据目录，否则使用源码或可执行文件所在目录。"""
    data_dir = os.getenv('EHENTAI_DATA_DIR', '').strip()
    if data_dir:
        return Path(data_dir).expanduser().resolve()
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


CONFIG_PATH = application_dir() / 'config.toml'
DEFAULT_SCHEDULE = tuple(f'{hour:02d}:30' for hour in range(0, 24, 2))


def read_document(path, *, for_logging=False):
    """读取可编辑的 TOML 文档，保留注释和原有格式。"""
    try:
        with path.open(encoding='utf-8-sig', newline='') as source:
            content = source.read()
    except FileNotFoundError:
        return tomlkit.document()
    try:
        return tomlkit.parse(content)
    except ParseError as exc:
        if not for_logging:
            raise ValueError(f'{path.name} TOML 格式无效（第 {exc.line} 行，第 {exc.col + 1} 列）。') from None
        # 先恢复错误前的完整配置，使程序可以记录 TOML 语法错误。
        lines = content.splitlines(keepends=True)
        end = min(len(lines), exc.line - 1)
        while end > 0:
            try:
                return tomlkit.parse(''.join(lines[:end]))
            except ParseError as prefix_error:
                end = min(end - 1, prefix_error.line - 1)
        return tomlkit.document()


def read_config(path=None, *, for_logging=False):
    """返回程序使用的原生 Python 配置值。"""
    return read_document(path if path is not None else CONFIG_PATH, for_logging=for_logging).unwrap()


def save_cookie(cookie, path=None):
    """原子写回 TOML 中的 E_COOKIE，同时保留其他配置和注释。"""
    path = path if path is not None else CONFIG_PATH
    document = read_document(path)
    document['E_COOKIE'] = cookie
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                         dir=path.parent, delete=False) as output:
            temporary = Path(output.name)
            output.write(document.as_string())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def scheduled_times():
    """读取每天执行的本地时间，缺省时每两小时执行一次。"""
    values = read_config()
    if 'E_SCHEDULE' in values:
        entries = values['E_SCHEDULE']
    else:
        fallback = os.getenv('E_SCHEDULE', '').strip()
        entries = fallback.split(',') if fallback else []

    invalid = 'E_SCHEDULE 必须是 24 小时制时间数组，例如 ["00:30", "2:30"]。'
    if not isinstance(entries, list):
        raise ValueError(invalid)
    if not entries:
        return DEFAULT_SCHEDULE

    times = []
    seen = set()
    for item in entries:
        if not isinstance(item, str):
            raise ValueError(invalid)
        item = item.strip()
        if not re.fullmatch(r'(?:[0-9]|[01][0-9]|2[0-3]):[0-5][0-9]', item):
            raise ValueError(invalid)
        hour, minute = item.split(':')
        normalized = f'{int(hour):02d}:{minute}'
        if normalized in seen:
            continue
        if times and normalized < times[-1]:
            raise ValueError('E_SCHEDULE 时间必须按从早到晚的顺序排列。')
        seen.add(normalized)
        times.append(normalized)
    return tuple(times)
