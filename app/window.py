"""
主窗口 - 相机快门次数查询工具。
"""

import os
import sys

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .engines import exif_engine
from .engines.exif_engine import ExifResult
from .widgets.drop_area import DropArea
from .widgets.result_panel import ResultPanel
from .widgets.usb_panel import UsbPanel


class ExifReadThread(QThread):
    """后台 EXIF 读取线程，避免阻塞 UI。"""
    finished = pyqtSignal(object)

    def __init__(self, file_path: str):
        super().__init__()
        self._file_path = file_path

    def run(self):
        result = exif_engine.read_shutter_count(self._file_path)
        self.finished.emit(result)


class MainWindow(QMainWindow):
    """应用程序主窗口。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("相机快门次数查询")
        self.setMinimumSize(600, 700)
        self.resize(700, 800)
        self._load_styles()
        self._setup_ui()

    def _load_styles(self):
        style_path = os.path.join(self._resource_dir(), "styles.qss")
        if os.path.isfile(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    @staticmethod
    def _resource_dir() -> str:
        """获取资源目录路径，兼容 PyInstaller 打包环境。"""
        if getattr(sys, "frozen", False):
            base = sys._MEIPASS
        else:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base, "resources")

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        title = QLabel("相机快门次数查询")
        title.setObjectName("titleLabel")
        main_layout.addWidget(title)

        subtitle = QLabel("鉴别相机新旧程度 — 支持 Nikon / Canon / Sony / Fuji / Pentax 等主流品牌")
        subtitle.setObjectName("subtitleLabel")
        subtitle.setWordWrap(True)
        main_layout.addWidget(subtitle)

        self._tabs = QTabWidget()
        main_layout.addWidget(self._tabs, stretch=1)

        self._setup_exif_tab()
        self._setup_usb_tab()

    def _setup_exif_tab(self):
        """设置照片分析标签页。"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(16)
        layout.setContentsMargins(16, 16, 16, 16)

        self._drop_area = DropArea()
        self._drop_area.file_dropped.connect(self._on_file_dropped)
        layout.addWidget(self._drop_area)

        self._file_label = QLabel("")
        self._file_label.setObjectName("infoLabel")
        self._file_label.setWordWrap(True)
        layout.addWidget(self._file_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(scroll.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        self._result_panel = ResultPanel()
        scroll.setWidget(self._result_panel)
        layout.addWidget(scroll, stretch=1)

        self._tabs.addTab(tab, "📷 照片分析")

    def _setup_usb_tab(self):
        """设置 USB 连接标签页。"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)

        self._usb_panel = UsbPanel()
        self._usb_panel.result_ready.connect(self._on_usb_result)
        layout.addWidget(self._usb_panel)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(scroll.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        self._usb_result_panel = ResultPanel()
        scroll.setWidget(self._usb_result_panel)
        layout.addWidget(scroll, stretch=1)

        self._tabs.addTab(tab, "🔌 USB 连接")

    def _on_file_dropped(self, file_path: str):
        """处理拖放或选择的文件。"""
        filename = os.path.basename(file_path)
        self._file_label.setText(f"正在分析: {filename}")
        self._result_panel.hide_result()

        self._read_thread = ExifReadThread(file_path)
        self._read_thread.finished.connect(self._on_exif_result)
        self._read_thread.start()

    def _on_exif_result(self, result: ExifResult):
        """处理 EXIF 读取结果。"""
        if result.success:
            self._file_label.setText(f"✓ 分析完成")
            self._file_label.setStyleSheet("color: #a6e3a1;")
        else:
            self._file_label.setText(f"✗ {result.error or '分析失败'}")
            self._file_label.setStyleSheet("color: #f38ba8;")

        self._result_panel.show_exif_result(result)

    def _on_usb_result(self, result):
        """处理 USB 读取结果。"""
        self._usb_result_panel.show_usb_result(result)
