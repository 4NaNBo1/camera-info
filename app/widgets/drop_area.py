"""
拖放文件区域组件。
支持拖放照片文件和点击浏览选择文件。
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from ..engines.exif_engine import SUPPORTED_EXTENSIONS


class DropArea(QFrame):
    """拖放文件区域，支持拖入照片文件或点击选择。"""

    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dropArea")
        self.setAcceptDrops(True)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        self._icon_label = QLabel("📷")
        self._icon_label.setObjectName("dropIconLabel")
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon_label.setStyleSheet("font-size: 48px;")
        layout.addWidget(self._icon_label)

        self._hint_label = QLabel("将照片拖放到此处")
        self._hint_label.setObjectName("dropHintLabel")
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._hint_label)

        self._sub_hint = QLabel("支持 JPG、RAW (NEF/CR2/CR3/ARW/RAF) 等格式")
        self._sub_hint.setObjectName("infoLabel")
        self._sub_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._sub_hint)

        self._browse_btn = QPushButton("选择文件")
        self._browse_btn.setObjectName("secondaryButton")
        self._browse_btn.setFixedWidth(120)
        self._browse_btn.clicked.connect(self._open_file_dialog)
        layout.addWidget(self._browse_btn, alignment=Qt.AlignmentFlag.AlignCenter)

    def _open_file_dialog(self):
        extensions = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择照片文件",
            "",
            f"图片文件 ({extensions});;所有文件 (*.*)",
        )
        if file_path:
            self.file_dropped.emit(file_path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile():
                event.acceptProposedAction()
                self.setObjectName("dropAreaActive")
                self.style().unpolish(self)
                self.style().polish(self)
                return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.setObjectName("dropArea")
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.setObjectName("dropArea")
        self.style().unpolish(self)
        self.style().polish(self)

        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            file_path = url.toLocalFile()
            if file_path:
                self.file_dropped.emit(file_path)
                event.acceptProposedAction()
                return
        event.ignore()
