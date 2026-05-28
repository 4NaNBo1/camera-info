"""
USB 读取引擎 - 跨平台 PTP 相机直连。

通过 PTP 协议直接连接相机，读取设备信息和快门次数。
macOS/Windows/Linux 全平台支持。

工作流程：
  1. PyUSB 扫描 USB 总线，找到 PTP 类设备（接口类 = 6）
  2. PTPy 建立 PTP 会话，调用 GetDeviceInfo 获取设备信息
  3. PTP InitiateCapture 拍一张照片，下载后从 EXIF 读取快门次数

macOS 也可用 gphoto2（可直读 shuttercounter，不需拍照）。
Windows 需要用 Zadig 安装 WinUSB 驱动。
"""

import os
import platform
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass

from ..utils.exiftool_path import get_exiftool_path

PTP_USB_CLASS = 6

CAMERA_VENDORS = {
    0x04A9: "Canon",
    0x04B0: "Nikon",
    0x054C: "Sony",
    0x04CB: "Fujifilm",
    0x0A17: "Pentax",
    0x07B4: "Olympus",
    0x04DA: "Panasonic",
    0x040A: "Kodak",
}


@dataclass
class UsbCamera:
    name: str
    port: str
    backend: str = "unknown"
    vendor_id: int = 0
    product_id: int = 0


@dataclass
class CameraDeviceInfo:
    """PTP GetDeviceInfo 返回的设备信息。"""
    manufacturer: str = ""
    model: str = ""
    serial_number: str = ""
    device_version: str = ""


@dataclass
class UsbResult:
    success: bool
    shutter_count: int | None = None
    camera_name: str | None = None
    device_info: CameraDeviceInfo | None = None
    error: str | None = None


# ===================================================================
# 后端检测
# ===================================================================

def _has_gphoto2() -> bool:
    try:
        import gphoto2  # noqa: F401
        return True
    except ImportError:
        return False


def _has_ptpy() -> bool:
    try:
        import ptpy  # noqa: F401
        return True
    except ImportError:
        return False


def _has_pyusb() -> bool:
    try:
        import usb.core  # noqa: F401
        return True
    except ImportError:
        return False


def get_available_backend() -> str:
    if _has_gphoto2() and platform.system() != "Windows":
        return "gphoto2"
    if _has_ptpy():
        return "ptpy"
    if _has_pyusb():
        return "pyusb"
    return "none"


def is_available() -> bool:
    return get_available_backend() != "none"


def get_install_instructions() -> str:
    system = platform.system()
    lines = ["⚠ USB 功能不可用\n"]
    if system == "Windows":
        lines.append("请安装：")
        lines.append("  pip install ptpy pyusb\n")
        lines.append("并用 Zadig 安装 WinUSB 驱动：")
        lines.append("  1. 下载 Zadig: https://zadig.akeo.ie")
        lines.append("  2. 连接相机，开机，设为 PTP 模式")
        lines.append("  3. 运行 Zadig → Options → List All Devices")
        lines.append("  4. 选择相机 → 驱动替换为 WinUSB → Install Driver")
    elif system == "Darwin":
        lines.append("请安装（任选）：\n")
        lines.append("方案一: brew install libgphoto2 && pip install gphoto2")
        lines.append("方案二: brew install libusb && pip install ptpy pyusb")
    else:
        lines.append("请安装（任选）：\n")
        lines.append("方案一: sudo apt install libgphoto2-dev && pip install gphoto2")
        lines.append("方案二: sudo apt install libusb-1.0-0-dev && pip install ptpy pyusb")
    return "\n".join(lines)


# ===================================================================
# 统一接口
# ===================================================================

def detect_cameras() -> list[UsbCamera] | str:
    backend = get_available_backend()
    if backend == "gphoto2":
        return _gphoto2_detect()
    elif backend == "ptpy":
        return _ptpy_detect()
    elif backend == "pyusb":
        return _pyusb_detect()
    return get_install_instructions()


def read_camera_info(camera_info: UsbCamera | None = None) -> UsbResult:
    """
    直接连接相机，读取设备信息 + 快门次数。
    这是主要的读取接口。
    """
    backend = camera_info.backend if camera_info else get_available_backend()
    if backend == "gphoto2":
        return _gphoto2_read(camera_info)
    elif backend == "ptpy":
        return _ptpy_read(camera_info)
    elif backend == "pyusb":
        return UsbResult(
            success=False,
            error="已检测到相机，但需要安装 PTPy 才能读取信息。\n"
                  "  pip install ptpy"
        )
    return UsbResult(success=False, error=get_install_instructions())


# 保留向后兼容
read_shutter_count = read_camera_info


# ===================================================================
# gphoto2 后端（macOS / Linux）
# ===================================================================

def _kill_competing_processes():
    if platform.system() == "Darwin":
        try:
            subprocess.run(["killall", "PTPCamera"], capture_output=True, timeout=5)
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass


def _gphoto2_detect() -> list[UsbCamera] | str:
    try:
        import gphoto2 as gp
        _kill_competing_processes()
        camera_list = gp.Camera.autodetect()
        cameras = [UsbCamera(name=n, port=p, backend="gphoto2") for n, p in camera_list]
        if not cameras:
            return _no_camera_message()
        return cameras
    except Exception as e:
        return f"检测出错: {e}"


def _gphoto2_read(camera_info: UsbCamera | None) -> UsbResult:
    try:
        import gphoto2 as gp
        _kill_competing_processes()

        camera = gp.Camera()
        if camera_info and camera_info.port:
            port_info_list = gp.PortInfoList()
            port_info_list.load()
            idx = port_info_list.lookup_path(camera_info.port)
            camera.set_port_info(port_info_list[idx])

        camera.init()
        try:
            config = camera.get_config()
            name = camera_info.name if camera_info else _gphoto2_get_name(config)

            dev_info = CameraDeviceInfo(model=name)
            for key, attr in [("manufacturer", "manufacturer"), ("serialnumber", "serial_number"),
                              ("deviceversion", "device_version")]:
                try:
                    setattr(dev_info, attr, str(config.get_child_by_name(key).get_value()))
                except Exception:
                    pass

            # 直接读取快门计数器
            for key in ["shuttercounter", "shuttercount"]:
                try:
                    value = config.get_child_by_name(key).get_value()
                    if value is not None:
                        count = int(str(value).strip()) if not isinstance(value, int) else value
                        return UsbResult(success=True, shutter_count=count,
                                         camera_name=name, device_info=dev_info)
                except Exception:
                    continue

            # 回退：拍照读 EXIF
            count = _gphoto2_capture_and_read(camera)
            if count is not None:
                return UsbResult(success=True, shutter_count=count,
                                 camera_name=name, device_info=dev_info)

            return UsbResult(success=True, shutter_count=None, camera_name=name,
                             device_info=dev_info,
                             error="已读取设备信息，但无法获取快门次数。\n请在相机上拍一张照片，用「照片分析」读取。")
        finally:
            camera.exit()
    except Exception as e:
        return _handle_error(e)


def _gphoto2_get_name(config) -> str:
    for key in ["cameramodel", "model"]:
        try:
            return str(config.get_child_by_name(key).get_value())
        except Exception:
            continue
    return "未知相机"


def _gphoto2_capture_and_read(camera) -> int | None:
    try:
        import gphoto2 as gp
        file_path = camera.capture(gp.GP_CAPTURE_IMAGE)
        tmp_dir = tempfile.mkdtemp(prefix="caminfo_")
        local_path = os.path.join(tmp_dir, file_path.name)
        camera_file = camera.file_get(file_path.folder, file_path.name, gp.GP_FILE_TYPE_NORMAL)
        camera_file.save(local_path)
        count = _read_shutter_from_file(local_path)
        _cleanup_temp(tmp_dir)
        return count
    except Exception:
        return None


# ===================================================================
# PTPy 后端（跨平台：Windows / macOS / Linux）
# ===================================================================

def _ptpy_detect() -> list[UsbCamera] | str:
    try:
        from ptpy import PTPy
        camera = PTPy()
        info = camera.get_device_info()
        manufacturer = str(getattr(info, 'Manufacturer', '') or '')
        model = str(getattr(info, 'Model', '') or '')
        name = f"{manufacturer} {model}".strip() or "PTP Camera"
        return [UsbCamera(name=name, port="usb-ptp", backend="ptpy")]
    except Exception as e:
        err = str(e).lower()
        if any(k in err for k in ["no usb", "not found", "backend", "no device"]):
            return _no_camera_message()
        return f"PTP 检测出错: {e}"


def _ptpy_read(camera_info: UsbCamera | None) -> UsbResult:
    try:
        from ptpy import PTPy
        camera = PTPy()
        info = camera.get_device_info()

        dev_info = CameraDeviceInfo(
            manufacturer=str(getattr(info, 'Manufacturer', '') or ''),
            model=str(getattr(info, 'Model', '') or ''),
            serial_number=str(getattr(info, 'SerialNumber', '') or ''),
            device_version=str(getattr(info, 'DeviceVersion', '') or ''),
        )
        name = f"{dev_info.manufacturer} {dev_info.model}".strip() or "PTP Camera"

        with camera.session():
            # 尝试拍照并读取 EXIF 快门次数
            count = _ptpy_capture_and_read(camera)
            if count is not None:
                return UsbResult(success=True, shutter_count=count,
                                 camera_name=name, device_info=dev_info)

        return UsbResult(
            success=True, shutter_count=None, camera_name=name, device_info=dev_info,
            error="已读取设备信息，但无法通过 PTP 拍照获取快门次数。\n"
                  "请在相机上手动拍一张照片，然后用「照片分析」读取。"
        )
    except Exception as e:
        return _handle_error(e)


def _ptpy_capture_and_read(camera) -> int | None:
    try:
        camera.initiate_capture()
        time.sleep(3)
        handles = camera.get_object_handles(0xFFFFFFFF)
        if not handles or not getattr(handles, 'ObjectHandle', None):
            return None

        last_handle = handles.ObjectHandle[-1]
        obj_info = camera.get_object_info(last_handle)
        obj = camera.get_object(last_handle)

        tmp_dir = tempfile.mkdtemp(prefix="caminfo_")
        ext = ".jpg"
        if hasattr(obj_info, 'Filename'):
            _, ext = os.path.splitext(str(obj_info.Filename))
        local_path = os.path.join(tmp_dir, f"capture{ext}")

        data = obj.Data if hasattr(obj, 'Data') else bytes(obj)
        with open(local_path, "wb") as f:
            f.write(data)

        count = _read_shutter_from_file(local_path)
        _cleanup_temp(tmp_dir)
        return count
    except Exception:
        return None


# ===================================================================
# PyUSB 裸检测（仅列出 PTP 设备）
# ===================================================================

def _pyusb_detect() -> list[UsbCamera] | str:
    try:
        import usb.core
        import usb.util

        cameras = []
        for dev in usb.core.find(find_all=True):
            is_ptp = False
            for cfg in dev:
                for intf in cfg:
                    if intf.bInterfaceClass == PTP_USB_CLASS:
                        is_ptp = True
                        break
                if is_ptp:
                    break
            if not is_ptp:
                continue

            vid = dev.idVendor
            vendor_name = CAMERA_VENDORS.get(vid, f"Unknown (0x{vid:04x})")
            try:
                product = usb.util.get_string(dev, dev.iProduct) or ""
            except Exception:
                product = ""

            name = f"{vendor_name} {product}".strip() if product else vendor_name
            cameras.append(UsbCamera(
                name=name, port=f"usb:{dev.bus}:{dev.address}",
                backend="pyusb", vendor_id=vid, product_id=dev.idProduct,
            ))

        if not cameras:
            return _no_camera_message()
        return cameras
    except Exception as e:
        if "no backend" in str(e).lower():
            return "未找到 libusb。\nmacOS: brew install libusb\nWindows: pip install libusb-package\nLinux: sudo apt install libusb-1.0-0-dev"
        return f"USB 检测出错: {e}"


# ===================================================================
# 工具函数
# ===================================================================

def _no_camera_message() -> str:
    msg = "未检测到相机。请确保：\n1. 相机已通过 USB 连接\n2. 相机已开机\n3. 相机设置为 PTP 模式"
    if platform.system() == "Windows":
        msg += "\n4. 已用 Zadig 安装 WinUSB 驱动"
    return msg


def _read_shutter_from_file(file_path: str) -> int | None:
    try:
        from .exif_engine import read_shutter_count as exif_read
        result = exif_read(file_path)
        if result.success:
            return result.shutter_count
    except Exception:
        pass

    exiftool_exe = get_exiftool_path()
    if exiftool_exe:
        try:
            proc = subprocess.run(
                [exiftool_exe, "-s3", "-ShutterCount", "-ImageCount", file_path],
                capture_output=True, text=True, timeout=10,
            )
            for line in proc.stdout.strip().split("\n"):
                line = line.strip()
                if line and line.isdigit():
                    return int(line)
        except Exception:
            pass
    return None


def _cleanup_temp(tmp_dir: str):
    try:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    except Exception:
        pass


def _handle_error(e: Exception) -> UsbResult:
    msg = str(e)
    lower = msg.lower()
    if "busy" in lower or "claim" in lower:
        hint = "设备被占用。请关闭其他使用相机的程序后重试。"
        if platform.system() == "Darwin":
            hint += "\nmacOS 需先终止 PTPCamera 进程。"
        return UsbResult(success=False, error=hint)
    if any(k in lower for k in ["not found", "no camera", "no usb", "no device"]):
        return UsbResult(success=False, error=_no_camera_message())
    if "backend" in lower:
        return UsbResult(success=False, error="缺少 libusb。\nmacOS: brew install libusb\nWindows: pip install libusb-package")
    if "access" in lower or "permission" in lower:
        return UsbResult(success=False, error="USB 访问被拒绝。\nWindows: 请用 Zadig 安装 WinUSB 驱动 (https://zadig.akeo.ie)\nLinux: 检查 udev 规则或 sudo")
    return UsbResult(success=False, error=f"连接失败: {msg}")
