"""
USB 连接面板 - 直连相机读取设备信息和快门次数。
支持 macOS 和 Windows。
"""

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..engines import usb_engine
from ..engines.usb_engine import UsbCamera


class DetectThread(QThread):
    finished = pyqtSignal(object)

    def run(self):
        self.finished.emit(usb_engine.detect_cameras())


class ReadThread(QThread):
    finished = pyqtSignal(object)

    def __init__(self, camera_info: UsbCamera | None = None):
        super().__init__()
        self._camera_info = camera_info

    def run(self):
        self.finished.emit(usb_engine.read_camera_info(self._camera_info))


class PtpHelpDialog(QDialog):
    """PTP 模式设置说明弹窗。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PTP 模式设置说明")
        self.setMinimumSize(480, 400)
        self.resize(520, 480)
        self.setStyleSheet(
            "QDialog { background-color: #1e1e2e; }"
            "QLabel { color: #cdd6f4; font-family: 'PingFang SC', 'Helvetica Neue'; font-size: 14px; }"
            "QScrollArea { background-color: #1e1e2e; border: none; }"
            "QPushButton { background-color: #89b4fa; color: #1e1e2e; border: none; "
            "  border-radius: 6px; padding: 8px 16px; font-size: 14px; font-weight: 600; }"
            "QPushButton:hover { background-color: #74c7ec; }"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        layout.addWidget(scroll)

        content = QWidget()
        content.setStyleSheet("background-color: #1e1e2e;")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(12)

        help_html = (
            '<h3 style="margin-bottom: 8px;">📷 各品牌 PTP 模式设置路径</h3>'
            '<table cellspacing="0" cellpadding="4" style="border-collapse: collapse; width: 100%;">'
            '<tr style="background: rgba(255,255,255,0.05);">'
            '  <td style="padding: 6px 8px;"><b>Nikon</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 设定 → USB → MTP/PTP</td></tr>'
            '<tr>'
            '  <td style="padding: 6px 8px;"><b>Canon</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 通信设置 → USB 连接方式 → 图片传输协议(PTP)</td></tr>'
            '<tr style="background: rgba(255,255,255,0.05);">'
            '  <td style="padding: 6px 8px;"><b>Sony</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 设置 → USB连接 → MTP</td></tr>'
            '<tr>'
            '  <td style="padding: 6px 8px;"><b>Fujifilm</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 连接设置 → USB模式 → USB读卡器/PTP</td></tr>'
            '<tr style="background: rgba(255,255,255,0.05);">'
            '  <td style="padding: 6px 8px;"><b>Olympus/OM</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 设置 → USB连接模式 → MTP</td></tr>'
            '<tr>'
            '  <td style="padding: 6px 8px;"><b>Panasonic</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 设置 → USB模式 → PictBridge(PTP)</td></tr>'
            '<tr style="background: rgba(255,255,255,0.05);">'
            '  <td style="padding: 6px 8px;"><b>Pentax</b></td>'
            '  <td style="padding: 6px 8px;">菜单 → 设置 → USB连接 → PTP</td></tr>'
            '</table>'

            '<h3 style="margin-top: 16px; margin-bottom: 8px;">⚠ Windows 用户额外步骤</h3>'
            "Windows 需要安装 WinUSB 驱动才能使用 USB 直连功能：<br><br>"
            '1. 下载并运行 <a href="https://zadig.akeo.ie" style="color: #89b4fa;">Zadig</a><br>'
            "2. 菜单 Options → List All Devices<br>"
            "3. 在下拉列表中选择你的相机设备<br>"
            "4. 将驱动替换为 WinUSB → 点击 Install Driver<br><br>"
            '<span style="color: #f9e2af;">注意：安装 WinUSB 后，Windows 自带的照片导入功能将无法使用该相机。'
            "如需恢复，可在设备管理器中卸载 WinUSB 驱动。</span>"
        )

        label = QLabel(help_html)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setOpenExternalLinks(True)
        label.setWordWrap(True)
        content_layout.addWidget(label)
        content_layout.addStretch()

        scroll.setWidget(content)

        close_layout = QHBoxLayout()
        close_layout.setContentsMargins(16, 8, 16, 12)
        close_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.setFixedWidth(80)
        close_btn.clicked.connect(self.accept)
        close_layout.addWidget(close_btn)
        layout.addLayout(close_layout)


class UsbPanel(QWidget):
    result_ready = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cameras: list[UsbCamera] = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(16, 16, 16, 16)

        header = QLabel("USB 直连相机")
        header.setObjectName("titleLabel")
        header.setStyleSheet("font-size: 20px;")
        layout.addWidget(header)

        backend = usb_engine.get_available_backend()
        backend_labels = {
            "gphoto2": "gphoto2",
            "ptpy": "PTP 协议（跨平台）",
            "pyusb": "PyUSB（仅检测）",
            "none": "无",
        }

        desc = QLabel(
            "通过 USB 直接连接相机，读取设备信息和快门次数。\n"
            f"当前后端: {backend_labels.get(backend, backend)}"
        )
        desc.setObjectName("infoLabel")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        if not usb_engine.is_available():
            warning = QFrame()
            warning.setObjectName("resultCardError")
            warning_layout = QVBoxLayout(warning)
            warning_label = QLabel(usb_engine.get_install_instructions())
            warning_label.setObjectName("errorLabel")
            warning_label.setWordWrap(True)
            warning_layout.addWidget(warning_label)
            layout.addWidget(warning)
            layout.addStretch()
            return

        # 简要操作说明，PTP 模式做成可点击链接
        steps_html = (
            "1. 连接相机 USB，开机，设为 "
            '<a href="#ptp" style="color: #89b4fa; text-decoration: none;">PTP 模式</a><br>'
            "2. 点击「检测相机」→ 选择相机 → 点击「读取相机信息」"
        )
        steps_label = QLabel(steps_html)
        steps_label.setObjectName("infoLabel")
        steps_label.setTextFormat(Qt.TextFormat.RichText)
        steps_label.setWordWrap(True)
        steps_label.linkActivated.connect(self._show_ptp_help)
        layout.addWidget(steps_label)

        btn_row = QHBoxLayout()
        self._detect_btn = QPushButton("检测相机")
        self._detect_btn.clicked.connect(self._detect_cameras)
        btn_row.addWidget(self._detect_btn)

        self._read_btn = QPushButton("读取相机信息")
        self._read_btn.setEnabled(False)
        self._read_btn.clicked.connect(self._read_info)
        btn_row.addWidget(self._read_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self._status_label = QLabel("")
        self._status_label.setObjectName("infoLabel")
        self._status_label.setWordWrap(True)
        layout.addWidget(self._status_label)

        self._camera_list = QListWidget()
        self._camera_list.setMinimumHeight(80)
        self._camera_list.setMaximumHeight(150)
        self._camera_list.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self._camera_list)

        layout.addStretch()

    def _show_ptp_help(self, link: str):
        dialog = PtpHelpDialog(self)
        dialog.exec()

    def _detect_cameras(self):
        self._detect_btn.setEnabled(False)
        self._detect_btn.setText("检测中...")
        self._status_label.setText("正在扫描 USB 设备...")
        self._status_label.setStyleSheet("")
        self._camera_list.clear()
        self._cameras = []

        self._detect_thread = DetectThread()
        self._detect_thread.finished.connect(self._on_detect_finished)
        self._detect_thread.start()

    def _on_detect_finished(self, result):
        self._detect_btn.setEnabled(True)
        self._detect_btn.setText("检测相机")

        if isinstance(result, str):
            self._status_label.setText(result)
            self._status_label.setStyleSheet("color: #f38ba8;")
            return

        self._cameras = result
        self._status_label.setText(f"找到 {len(result)} 台相机")
        self._status_label.setStyleSheet("color: #a6e3a1;")

        for cam in result:
            self._camera_list.addItem(QListWidgetItem(f"{cam.name}  ({cam.port})"))

        if len(result) == 1:
            self._camera_list.setCurrentRow(0)

    def _on_selection_changed(self):
        self._read_btn.setEnabled(len(self._camera_list.selectedItems()) > 0)

    def _read_info(self):
        idx = self._camera_list.currentRow()
        if idx < 0 or idx >= len(self._cameras):
            return

        camera_info = self._cameras[idx]
        self._read_btn.setEnabled(False)
        self._read_btn.setText("读取中...")
        self._status_label.setText(f"正在连接 {camera_info.name}，读取设备信息...")
        self._status_label.setStyleSheet("")

        self._read_thread = ReadThread(camera_info)
        self._read_thread.finished.connect(self._on_read_finished)
        self._read_thread.start()

    def _on_read_finished(self, result):
        self._read_btn.setEnabled(True)
        self._read_btn.setText("读取相机信息")

        if result.success and result.shutter_count is not None:
            self._status_label.setText(f"✓ 读取成功！快门次数: {result.shutter_count:,}")
            self._status_label.setStyleSheet("color: #a6e3a1;")
        elif result.success and result.device_info:
            self._status_label.setText("✓ 已读取设备信息（快门次数需通过照片分析获取）")
            self._status_label.setStyleSheet("color: #FFC107;")
        else:
            self._status_label.setText(result.error or "读取失败")
            self._status_label.setStyleSheet("color: #f38ba8;")

        self.result_ready.emit(result)
