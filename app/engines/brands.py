"""
品牌专属标签映射和快门寿命数据。
各厂商将快门次数存储在不同的 MakerNote 私有字段中。
"""

BRAND_TAG_MAP = {
    "NIKON": {
        "tags": ["ShutterCount", "ShutterCount1", "ShutterCount2"],
        "type": "dslr",
        "shutter_life": {
            "pro": 400000,      # D6, D5, D4 等旗舰机
            "advanced": 200000,  # D850, D750 等
            "entry": 100000,     # D3500, D5600 等入门机
        },
        "default_life": 150000,
    },
    "CANON": {
        "tags": ["ShutterCount", "ShutterCount1"],
        "type": "dslr",
        "shutter_life": {
            "pro": 500000,      # 1DX 系列
            "advanced": 200000,  # 5D, 6D 系列
            "entry": 100000,     # xxxD, xxxxD 系列
        },
        "default_life": 150000,
    },
    "SONY": {
        "tags": ["ShutterCount", "ShutterCount2", "ImageCount"],
        "type": "mirrorless",
        "shutter_life": {
            "pro": 500000,      # A1, A9 系列
            "advanced": 200000,  # A7 系列
            "entry": 100000,     # A6x00 系列
        },
        "default_life": 200000,
    },
    "FUJIFILM": {
        "tags": ["ImageCount", "ShutterCount"],
        "type": "mirrorless",
        "shutter_life": {
            "pro": 300000,      # X-H2, GFX 系列
            "advanced": 150000,  # X-T5, X-Pro3 等
            "entry": 100000,     # X-S10 等
        },
        "default_life": 150000,
    },
    "PENTAX": {
        "tags": ["ShutterCount"],
        "type": "dslr",
        "shutter_life": {
            "pro": 300000,      # K-1 系列
            "advanced": 200000,  # K-3 系列
            "entry": 100000,     # K-70 等
        },
        "default_life": 150000,
    },
    "OLYMPUS": {
        "tags": ["ShutterCount", "ImageCount"],
        "type": "mirrorless",
        "shutter_life": {
            "pro": 400000,      # E-M1X
            "advanced": 200000,  # E-M1 系列
            "entry": 100000,     # E-M10 系列
        },
        "default_life": 150000,
    },
    "PANASONIC": {
        "tags": ["ShutterCount", "ImageCount"],
        "type": "mirrorless",
        "shutter_life": {
            "pro": 400000,      # S1H
            "advanced": 200000,  # S1, S5 系列
            "entry": 100000,     # G 系列
        },
        "default_life": 150000,
    },
}

ALL_SHUTTER_TAGS = [
    "ShutterCount",
    "ShutterCount1",
    "ShutterCount2",
    "ShutterCount3",
    "ImageCount",
    "ImageCount2",
    "ImageCount3",
]

COMMON_INFO_TAGS = [
    "Make",
    "Model",
    "SerialNumber",
    "InternalSerialNumber",
    "LensModel",
    "DateTimeOriginal",
    "FileType",
]


def normalize_brand(make: str) -> str | None:
    """将 EXIF Make 字段标准化为品牌键名。"""
    if not make:
        return None
    make_upper = make.upper().strip()
    for brand_key in BRAND_TAG_MAP:
        if brand_key in make_upper:
            return brand_key
    if "OM DIGITAL" in make_upper or "OM SYSTEM" in make_upper:
        return "OLYMPUS"
    return None


def get_brand_tags(brand: str) -> list[str]:
    """获取指定品牌的快门次数标签列表。"""
    info = BRAND_TAG_MAP.get(brand)
    if info:
        return info["tags"]
    return ALL_SHUTTER_TAGS


def get_shutter_life(brand: str | None) -> int:
    """获取品牌默认快门寿命预期。"""
    if brand and brand in BRAND_TAG_MAP:
        return BRAND_TAG_MAP[brand]["default_life"]
    return 150000


def get_camera_type(brand: str | None) -> str:
    """获取相机类型（单反/无反）。"""
    if brand and brand in BRAND_TAG_MAP:
        return BRAND_TAG_MAP[brand]["type"]
    return "unknown"
