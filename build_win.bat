@echo off
chcp 65001 >nul
REM Windows 构建脚本 - 生成 CameraInfo.exe（自带 ExifTool）

echo === 相机快门次数查询工具 - Windows 构建 ===

echo [1/5] 检查 Python 依赖...
python -c "import PyQt6" 2>nul || (echo 错误: 请先安装 PyQt6: pip install PyQt6 && exit /b 1)
python -c "import exiftool" 2>nul || (echo 错误: 请先安装 PyExifTool: pip install PyExifTool && exit /b 1)
python -c "import PyInstaller" 2>nul || (echo 正在安装 PyInstaller... && pip install pyinstaller)

REM 下载 ExifTool（如果 vendor 目录不存在）
set EXIFTOOL_VERSION=13.59
echo [2/5] 检查 ExifTool...
if not exist vendor\exiftool-win\exiftool.exe (
    echo   下载 ExifTool %EXIFTOOL_VERSION%...
    mkdir vendor\exiftool-win 2>nul
    curl -L -o "%TEMP%\exiftool-win64.zip" "https://exiftool.org/exiftool-%EXIFTOOL_VERSION%_64.zip"
    powershell -Command "Expand-Archive -Force '%TEMP%\exiftool-win64.zip' '%TEMP%\exiftool-tmp'"
    copy "%TEMP%\exiftool-tmp\exiftool-%EXIFTOOL_VERSION%_64\exiftool(-k).exe" "vendor\exiftool-win\exiftool.exe"
    xcopy /E /I /Y "%TEMP%\exiftool-tmp\exiftool-%EXIFTOOL_VERSION%_64\exiftool_files" "vendor\exiftool-win\exiftool_files"
    del "%TEMP%\exiftool-win64.zip"
    rmdir /s /q "%TEMP%\exiftool-tmp"
    echo   ExifTool %EXIFTOOL_VERSION% 已下载
) else (
    echo   ExifTool 已存在
)

echo [3/5] 清理旧构建...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [4/5] 检查图标...
if not exist resources\icons\app.ico (
    echo   未找到 app.ico，将使用默认图标构建
)

echo [5/5] 开始构建...
python -m PyInstaller camera-info.spec --noconfirm

echo.
echo === 构建完成 ===
if exist dist\CameraInfo\CameraInfo.exe (
    echo 可执行文件位置: dist\CameraInfo\CameraInfo.exe
    echo.
    echo ExifTool 已内置，无需额外安装。
) else (
    echo 构建可能失败，请检查上方日志
)
pause
