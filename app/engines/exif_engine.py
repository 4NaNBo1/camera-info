"""
EXIF 读取引擎 - 通过 PyExifTool 从照片文件中提取快门次数。
"""

import os
from dataclasses import dataclass

from ..utils.exiftool_path import get_exiftool_path
from .brands import (
    ALL_SHUTTER_TAGS,
    COMMON_INFO_TAGS,
    get_brand_tags,
    normalize_brand,
)

SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".tif", ".tiff", ".png",
    ".nef", ".cr2", ".cr3", ".arw", ".raf",
    ".orf", ".rw2", ".dng", ".pef", ".srw",
}


@dataclass
class ExifResult:
    success: bool
    shutter_count: int | None = None
    make: str | None = None
    model: str | None = None
    serial: str | None = None
    lens: str | None = None
    date: str | None = None
    file_type: str | None = None
    brand: str | None = None
    error: str | None = None
    raw_tags: dict | None = None


def is_supported_file(file_path: str) -> bool:
    """检查文件扩展名是否受支持。"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in SUPPORTED_EXTENSIONS


def read_shutter_count(file_path: str) -> ExifResult:
    """从照片文件读取快门次数和相机信息。"""
    if not os.path.isfile(file_path):
        return ExifResult(success=False, error="文件不存在")

    if not is_supported_file(file_path):
        return ExifResult(success=False, error="不支持的文件格式")

    try:
        from exiftool import ExifToolHelper
    except ImportError:
        return ExifResult(
            success=False,
            error="未安装 PyExifTool，请运行: pip install PyExifTool"
        )

    exiftool_exe = get_exiftool_path()
    if exiftool_exe is None:
        return ExifResult(
            success=False,
            error="未找到 ExifTool 命令行工具。请安装：\nmacOS: brew install exiftool\nWindows: 从 exiftool.org 下载"
        )

    tags_to_query = ALL_SHUTTER_TAGS + COMMON_INFO_TAGS

    try:
        with ExifToolHelper(executable=exiftool_exe) as et:
            metadata_list = et.get_tags(file_path, tags=tags_to_query)

        if not metadata_list:
            return ExifResult(success=False, error="无法读取文件元数据")

        metadata = metadata_list[0]
        raw_tags = {k: v for k, v in metadata.items() if k != "SourceFile"}

        make = _extract_value(metadata, "Make")
        model = _extract_value(metadata, "Model")
        serial = _extract_value(metadata, "SerialNumber") or _extract_value(metadata, "InternalSerialNumber")
        lens = _extract_value(metadata, "LensModel")
        date = _extract_value(metadata, "DateTimeOriginal")
        file_type = _extract_value(metadata, "FileType")

        brand = normalize_brand(make)
        shutter_count = _find_shutter_count(metadata, brand)

        if shutter_count is None:
            return ExifResult(
                success=False,
                make=make,
                model=model,
                serial=serial,
                lens=lens,
                date=date,
                file_type=file_type,
                brand=brand,
                raw_tags=raw_tags,
                error="未找到快门次数信息。该相机型号可能不在 EXIF 中记录快门次数，或照片已被编辑。",
            )

        return ExifResult(
            success=True,
            shutter_count=shutter_count,
            make=make,
            model=model,
            serial=serial,
            lens=lens,
            date=date,
            file_type=file_type,
            brand=brand,
            raw_tags=raw_tags,
        )

    except Exception as e:
        return ExifResult(success=False, error=f"读取 EXIF 数据时出错: {e}")


def _find_shutter_count(metadata: dict, brand: str | None) -> int | None:
    """从元数据中查找快门次数值。"""
    priority_tags = get_brand_tags(brand) if brand else ALL_SHUTTER_TAGS

    for tag in priority_tags:
        value = _extract_value(metadata, tag)
        if value is not None:
            count = _parse_count(value)
            if count is not None and count >= 0:
                return count

    for tag in ALL_SHUTTER_TAGS:
        if tag not in priority_tags:
            value = _extract_value(metadata, tag)
            if value is not None:
                count = _parse_count(value)
                if count is not None and count >= 0:
                    return count

    return None


def _extract_value(metadata: dict, tag_name: str):
    """从元数据字典中提取标签值，支持带/不带前缀的键名。"""
    for key, value in metadata.items():
        if key.endswith(f":{tag_name}") or key == tag_name:
            return value
    return None


def _parse_count(value) -> int | None:
    """将标签值解析为整数快门次数。"""
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "")
        try:
            return int(cleaned)
        except ValueError:
            return None
    return None
