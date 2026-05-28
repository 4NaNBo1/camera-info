"""
结果展示面板 - 显示快门次数、相机信息和健康评估。
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ..engines.exif_engine import ExifResult
from ..utils.health import HealthAssessment, assess_health, get_shutter_life_info


class ResultPanel(QWidget):
    """结果展示面板。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self.hide()

    def _setup_ui(self):
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 16, 0, 0)
        self._layout.setSpacing(16)

        self._card = QFrame()
        self._card.setObjectName("resultCard")
        self._card_layout = QVBoxLayout(self._card)
        self._card_layout.setSpacing(12)
        self._card_layout.setContentsMargins(24, 24, 24, 24)

        self._status_label = QLabel()
        self._status_label.setObjectName("subtitleLabel")
        self._card_layout.addWidget(self._status_label)

        self._count_label = QLabel()
        self._count_label.setObjectName("shutterCountLabel")
        self._count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._card_layout.addWidget(self._count_label)

        self._count_desc = QLabel("快门次数")
        self._count_desc.setObjectName("infoLabel")
        self._count_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._card_layout.addWidget(self._count_desc)

        self._health_label = QLabel()
        self._health_label.setObjectName("healthLabel")
        self._health_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._card_layout.addWidget(self._health_label)

        self._progress_bar = QProgressBar()
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setMaximum(100)
        self._card_layout.addWidget(self._progress_bar)

        self._health_desc = QLabel()
        self._health_desc.setObjectName("infoLabel")
        self._health_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._card_layout.addWidget(self._health_desc)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #45475a; max-height: 1px;")
        self._card_layout.addWidget(separator)

        self._info_grid = QWidget()
        self._info_layout = QVBoxLayout(self._info_grid)
        self._info_layout.setSpacing(6)
        self._info_layout.setContentsMargins(0, 0, 0, 0)
        self._card_layout.addWidget(self._info_grid)

        self._error_label = QLabel()
        self._error_label.setObjectName("errorLabel")
        self._error_label.setWordWrap(True)
        self._error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._card_layout.addWidget(self._error_label)
        self._error_label.hide()

        self._layout.addWidget(self._card)

    def show_exif_result(self, result: ExifResult):
        """显示 EXIF 读取结果。"""
        self._clear_info()
        self.show()

        if result.success and result.shutter_count is not None:
            self._show_success(result)
        else:
            self._show_error(result)

    def show_usb_result(self, result):
        """显示 USB 直连读取结果。"""
        self._clear_info()
        self.show()

        device_info = result.device_info

        if result.shutter_count is not None:
            self._card.setObjectName("resultCardSuccess")
            self._status_label.setText("✓ USB 直连读取成功")
            self._count_label.setText(f"{result.shutter_count:,}")
            self._count_label.show()
            self._count_desc.show()

            assessment = assess_health(result.shutter_count)
            self._show_health(assessment)
            self._error_label.hide()
        elif result.success and device_info:
            self._card.setObjectName("resultCard")
            self._status_label.setText("✓ 已读取设备信息")
            self._count_label.hide()
            self._count_desc.hide()
            self._health_label.hide()
            self._progress_bar.hide()
            self._health_desc.hide()
            if result.error:
                self._error_label.setText(result.error)
                self._error_label.show()
            else:
                self._error_label.hide()
        else:
            self._card.setObjectName("resultCardError")
            self._status_label.setText("✗ 读取失败")
            self._count_label.hide()
            self._count_desc.hide()
            self._health_label.hide()
            self._progress_bar.hide()
            self._health_desc.hide()
            self._error_label.setText(result.error or "未知错误")
            self._error_label.show()

        if device_info:
            if device_info.model:
                self._add_info_row("型号", device_info.model)
            if device_info.manufacturer:
                self._add_info_row("制造商", device_info.manufacturer)
            if device_info.serial_number:
                self._add_info_row("序列号", device_info.serial_number)
            if device_info.device_version:
                self._add_info_row("固件版本", device_info.device_version)
        elif result.camera_name:
            self._add_info_row("相机", result.camera_name)

        self._card.style().unpolish(self._card)
        self._card.style().polish(self._card)

    def _show_success(self, result: ExifResult):
        self._card.setObjectName("resultCardSuccess")
        self._status_label.setText("✓ 读取成功")

        self._count_label.setText(f"{result.shutter_count:,}")
        self._count_label.show()
        self._count_desc.show()

        assessment = assess_health(result.shutter_count, result.brand)
        self._show_health(assessment)

        if result.model:
            self._add_info_row("相机型号", result.model)
        if result.make:
            self._add_info_row("品牌", result.make)
        if result.serial:
            self._add_info_row("序列号", result.serial)
        if result.lens:
            self._add_info_row("镜头", result.lens)
        if result.date:
            self._add_info_row("拍摄时间", result.date)

        life_info = get_shutter_life_info(result.brand)
        self._add_info_row("相机类型", life_info["camera_type"])
        self._add_info_row("预期快门寿命", f"{life_info['expected_life']:,} 次")

        self._error_label.hide()
        self._card.style().unpolish(self._card)
        self._card.style().polish(self._card)

    def _show_error(self, result: ExifResult):
        self._card.setObjectName("resultCardError")
        self._status_label.setText("✗ 未获取到快门次数")
        self._count_label.hide()
        self._count_desc.hide()
        self._health_label.hide()
        self._progress_bar.hide()
        self._health_desc.hide()

        if result.model:
            self._add_info_row("相机型号", result.model)
        if result.make:
            self._add_info_row("品牌", result.make)

        self._error_label.setText(result.error or "未知错误")
        self._error_label.show()

        self._card.style().unpolish(self._card)
        self._card.style().polish(self._card)

    def _show_health(self, assessment: HealthAssessment):
        self._health_label.setText(assessment.label)
        self._health_label.setStyleSheet(f"color: {assessment.color}; font-size: 18px; font-weight: 600;")
        self._health_label.show()

        percentage = min(int(assessment.percentage), 100)
        self._progress_bar.setValue(percentage)
        self._progress_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {assessment.color}; border-radius: 4px; }}"
        )
        self._progress_bar.show()

        self._health_desc.setText(assessment.description)
        self._health_desc.show()

    def _add_info_row(self, label: str, value: str):
        row = QHBoxLayout()
        key_label = QLabel(f"{label}:")
        key_label.setObjectName("infoLabel")
        key_label.setFixedWidth(100)
        val_label = QLabel(str(value))
        val_label.setStyleSheet("color: #cdd6f4; font-size: 13px;")
        row.addWidget(key_label)
        row.addWidget(val_label)
        row.addStretch()
        self._info_layout.addLayout(row)

    def _clear_info(self):
        while self._info_layout.count():
            item = self._info_layout.takeAt(0)
            if item.layout():
                while item.layout().count():
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
            elif item.widget():
                item.widget().deleteLater()

    def hide_result(self):
        """隐藏结果面板。"""
        self.hide()
