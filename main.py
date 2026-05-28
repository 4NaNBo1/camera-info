"""
相机快门次数查询工具 - 程序入口。
用于鉴别相机新旧程度，支持 EXIF 照片分析和 USB 直连读取。
"""

import sys

from PyQt6.QtWidgets import QApplication

from app.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("相机快门次数查询")
    app.setApplicationVersion("1.0.0")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
