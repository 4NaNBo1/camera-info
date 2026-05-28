# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 构建配置文件。
macOS: pyinstaller camera-info.spec
Windows: pyinstaller camera-info.spec
"""

import platform

block_cipher = None

# 根据平台选择 ExifTool 版本
if platform.system() == 'Windows':
    exiftool_data = [
        ('vendor/exiftool-win/exiftool.exe', 'vendor/exiftool-win'),
        ('vendor/exiftool-win/exiftool_files', 'vendor/exiftool-win/exiftool_files'),
    ]
else:
    exiftool_data = [
        ('vendor/exiftool/exiftool', 'vendor/exiftool'),
        ('vendor/exiftool/lib', 'vendor/exiftool/lib'),
    ]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('resources/styles.qss', 'resources'),
        ('resources/icons', 'resources/icons'),
    ] + exiftool_data,
    hiddenimports=[
        'exiftool',
        'exiftool.helper',
        'ptpy',
        'usb',
        'usb.core',
        'usb.backend',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Windows: 排除 gphoto2，使用 ptpy 代替
# macOS/Linux: 排除 ptpy/pyusb（使用 gphoto2）
if platform.system() == 'Windows':
    a.excludes.append('gphoto2')

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CameraInfo',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='resources/icons/app.icns' if platform.system() == 'Darwin' else 'resources/icons/app.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CameraInfo',
)

# macOS: 生成 .app 应用包
if platform.system() == 'Darwin':
    app = BUNDLE(
        coll,
        name='CameraInfo.app',
        icon='resources/icons/app.icns',
        bundle_identifier='com.camerainfo.app',
        info_plist={
            'CFBundleName': 'CameraInfo',
            'CFBundleDisplayName': '相机快门次数查询',
            'CFBundleVersion': '1.0.0',
            'CFBundleShortVersionString': '1.0.0',
            'NSHighResolutionCapable': True,
            'LSMinimumSystemVersion': '10.15',
        },
    )
