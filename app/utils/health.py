"""
健康状况评估计算器。
根据快门次数和相机类型评估相机使用状况。
"""

from dataclasses import dataclass

from ..engines.brands import get_camera_type, get_shutter_life


@dataclass
class HealthAssessment:
    level: str          # 评估等级键名
    label: str          # 中文显示标签
    description: str    # 详细描述
    color: str          # 显示颜色 (hex)
    percentage: float   # 快门寿命使用百分比 (0-100)


LEVELS = [
    {
        "key": "new",
        "label": "全新",
        "description": "快门次数极低，相机几乎未使用",
        "color": "#4CAF50",
        "max_ratio": 0.003,
    },
    {
        "key": "like_new",
        "label": "几乎全新",
        "description": "快门次数很低，使用极少",
        "color": "#8BC34A",
        "max_ratio": 0.05,
    },
    {
        "key": "light",
        "label": "轻度使用",
        "description": "正常轻度使用，状况良好",
        "color": "#CDDC39",
        "max_ratio": 0.15,
    },
    {
        "key": "moderate",
        "label": "中度使用",
        "description": "正常使用，快门仍在安全范围内",
        "color": "#FFC107",
        "max_ratio": 0.40,
    },
    {
        "key": "heavy",
        "label": "重度使用",
        "description": "使用较多，建议关注快门寿命",
        "color": "#FF9800",
        "max_ratio": 0.70,
    },
    {
        "key": "very_heavy",
        "label": "极重度使用",
        "description": "快门次数很高，可能接近或超过预期寿命",
        "color": "#F44336",
        "max_ratio": 1.0,
    },
]


def assess_health(shutter_count: int, brand: str | None = None) -> HealthAssessment:
    """
    评估相机健康状况。

    Args:
        shutter_count: 快门次数
        brand: 标准化品牌名（可选）

    Returns:
        HealthAssessment 对象
    """
    expected_life = get_shutter_life(brand)
    ratio = shutter_count / expected_life
    percentage = min(ratio * 100, 100.0)

    for level_info in LEVELS:
        if ratio <= level_info["max_ratio"]:
            return HealthAssessment(
                level=level_info["key"],
                label=level_info["label"],
                description=level_info["description"],
                color=level_info["color"],
                percentage=percentage,
            )

    last_level = LEVELS[-1]
    return HealthAssessment(
        level=last_level["key"],
        label=last_level["label"],
        description=last_level["description"],
        color=last_level["color"],
        percentage=percentage,
    )


def get_shutter_life_info(brand: str | None) -> dict:
    """获取快门寿命相关信息用于显示。"""
    expected_life = get_shutter_life(brand)
    camera_type = get_camera_type(brand)

    type_labels = {
        "dslr": "单反相机",
        "mirrorless": "无反相机",
        "unknown": "相机",
    }

    return {
        "expected_life": expected_life,
        "camera_type": type_labels.get(camera_type, "相机"),
        "brand": brand or "未知品牌",
    }
