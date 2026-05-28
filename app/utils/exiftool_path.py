"""
定位 ExifTool 可执行文件。

优先级：
  1. PyInstaller 打包内的 vendor/exiftool
  2. 项目目录下的 vendor/exiftool
  3. 系统 PATH 中的 exiftool
"""

import os
import platform
import shutil
import sys

_cached_path: str | None = None


def _is_frozen() -> bool:
    return getattr(sys, 'frozen', False)


def _base_dir() -> str:
    if _is_frozen():
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def get_exiftool_path() -> str | None:
    """返回 exiftool 可执行文件的完整路径，找不到则返回 None。"""
    global _cached_path
    if _cached_path is not None:
        return _cached_path

    base = _base_dir()
    is_win = platform.system() == "Windows"

    candidates = []
    if is_win:
        candidates.append(os.path.join(base, "vendor", "exiftool-win", "exiftool.exe"))
        candidates.append(os.path.join(base, "exiftool-win", "exiftool.exe"))
    else:
        candidates.append(os.path.join(base, "vendor", "exiftool", "exiftool"))
        candidates.append(os.path.join(base, "exiftool", "exiftool"))

    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            _cached_path = path
            return _cached_path

    system_path = shutil.which("exiftool")
    if system_path:
        _cached_path = system_path
        return _cached_path

    return None
