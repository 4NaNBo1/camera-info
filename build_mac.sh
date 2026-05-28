#!/bin/bash
# macOS 构建脚本 - 生成 CameraInfo.app（自带 ExifTool）
set -e

echo "=== 相机快门次数查询工具 - macOS 构建 ==="

# 检查 Python 依赖
echo "[1/5] 检查 Python 依赖..."
python3 -c "import PyQt6" 2>/dev/null || { echo "错误: 请先安装 PyQt6: pip3 install PyQt6"; exit 1; }
python3 -c "import exiftool" 2>/dev/null || { echo "错误: 请先安装 PyExifTool: pip3 install PyExifTool"; exit 1; }
python3 -c "import PyInstaller" 2>/dev/null || { echo "正在安装 PyInstaller..."; pip3 install pyinstaller; }

# 下载 ExifTool（如果 vendor 目录不存在）
EXIFTOOL_VERSION="13.59"
echo "[2/5] 检查 ExifTool..."
if [ ! -f "vendor/exiftool/exiftool" ]; then
    echo "  下载 ExifTool ${EXIFTOOL_VERSION}..."
    mkdir -p vendor/exiftool
    curl -L -o /tmp/exiftool-perl.tar.gz "https://exiftool.org/Image-ExifTool-${EXIFTOOL_VERSION}.tar.gz"
    tar -xzf /tmp/exiftool-perl.tar.gz -C /tmp/
    cp "/tmp/Image-ExifTool-${EXIFTOOL_VERSION}/exiftool" vendor/exiftool/exiftool
    cp -r "/tmp/Image-ExifTool-${EXIFTOOL_VERSION}/lib" vendor/exiftool/lib
    chmod +x vendor/exiftool/exiftool
    rm -f /tmp/exiftool-perl.tar.gz
    rm -rf "/tmp/Image-ExifTool-${EXIFTOOL_VERSION}"
    echo "  ExifTool ${EXIFTOOL_VERSION} 已下载"
else
    echo "  ExifTool 已存在: $(vendor/exiftool/exiftool -ver)"
fi

# 清理旧构建
echo "[3/5] 清理旧构建..."
rm -rf build/ dist/

# 检查图标
echo "[4/5] 检查图标..."
if [ ! -f resources/icons/app.icns ]; then
    echo "  未找到 app.icns，将使用默认图标构建"
fi

# 构建
echo "[5/5] 开始构建..."
python3 -m PyInstaller camera-info.spec --noconfirm

echo ""
echo "=== 构建完成 ==="
if [ -d "dist/CameraInfo.app" ]; then
    echo "应用包位置: dist/CameraInfo.app"
    APP_SIZE=$(du -sh "dist/CameraInfo.app" | cut -f1)
    echo "应用大小: ${APP_SIZE}"
    echo ""
    echo "运行方式:"
    echo "  open dist/CameraInfo.app"
    echo ""
    echo "ExifTool 已内置，无需额外安装。"
else
    echo "输出目录: dist/CameraInfo/"
    echo "运行方式: dist/CameraInfo/CameraInfo"
fi
