import cv2
import mss
import yaml
import numpy as np
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
LOCAL_CONFIG_PATH = ROOT_DIR / "config" / "local_settings.yaml"


def grab_virtual_screen():
    """
    截取整个虚拟桌面。

    sct.monitors[0] 表示所有显示器组成的完整桌面区域。
    如果你只有一个显示器，它就是整个屏幕。
    如果你有多个显示器，它会包含多个显示器的联合区域。
    """
    with mss.mss() as sct:
        monitor = sct.monitors[0]
        img = np.array(sct.grab(monitor))

    # mss 截图格式是 BGRA，OpenCV 通常使用 BGR
    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    return img, monitor


def load_existing_local_config():
    """
    读取已有的 config/local_settings.yaml。
    如果不存在，就返回空字典。
    """
    if not LOCAL_CONFIG_PATH.exists():
        return {}

    with open(LOCAL_CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_capture_region(region):
    """
    把本机截图区域写入 config/local_settings.yaml。
    """
    LOCAL_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)

    config = load_existing_local_config()
    config["capture_region"] = region

    with open(LOCAL_CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(
            config,
            f,
            allow_unicode=True,
            sort_keys=False,
        )

    print("\n==============================")
    print("Calibration saved successfully!")
    print("==============================")
    print(f"Saved to: {LOCAL_CONFIG_PATH}")
    print("\nGenerated config:")
    print(
        yaml.safe_dump(
            {"capture_region": region},
            allow_unicode=True,
            sort_keys=False,
        )
    )


def select_region_from_screenshot(screenshot, monitor):
    """
    显示全屏截图，让用户拖框选择游戏区域。
    返回适合 mss 使用的 capture_region。
    """
    screen_h, screen_w = screenshot.shape[:2]

    # 防止 2K/4K 屏幕太大导致窗口显示不完整
    max_display_w = 1400
    max_display_h = 850

    scale = min(
        max_display_w / screen_w,
        max_display_h / screen_h,
        1.0,
    )

    if scale < 1.0:
        display_img = cv2.resize(
            screenshot,
            (int(screen_w * scale), int(screen_h * scale)),
            interpolation=cv2.INTER_AREA,
        )
    else:
        display_img = screenshot.copy()

    window_name = "Select Dino Game Region"

    print("操作说明：")
    print("1. 在弹出的截图窗口中，用鼠标拖动选择 Dino 游戏区域")
    print("2. 选择完成后，按 ENTER 或 SPACE 确认")
    print("3. 如果想取消，按 ESC")
    print()
    print("建议框选范围：")
    print("- 左边包含恐龙")
    print("- 右边包含较长的前方道路，用于提前检测障碍物")
    print("- 上方包含飞鸟可能出现的高度")
    print("- 下方包含地面线")
    print()

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)

    roi = cv2.selectROI(
        window_name,
        display_img,
        showCrosshair=True,
        fromCenter=False,
    )

    cv2.destroyWindow(window_name)

    x, y, w, h = roi

    if w == 0 or h == 0:
        return None

    # 把缩放后窗口中的坐标，换算回真实屏幕像素坐标
    real_x = int(x / scale)
    real_y = int(y / scale)
    real_w = int(w / scale)
    real_h = int(h / scale)

    # monitor["left"] 和 monitor["top"] 是为了兼容多显示器
    region = {
        "left": int(monitor["left"] + real_x),
        "top": int(monitor["top"] + real_y),
        "width": int(real_w),
        "height": int(real_h),
    }

    return region, real_x, real_y, real_w, real_h


def preview_region(screenshot, real_x, real_y, real_w, real_h):
    """
    预览用户刚才选择的区域。
    """
    preview = screenshot[
        real_y: real_y + real_h,
        real_x: real_x + real_w,
    ]

    if preview.size == 0:
        print("Preview failed: selected area is empty.")
        return False

    cv2.imshow("Preview Selected Region - Press S to save, R to retry, ESC to cancel", preview)

    while True:
        key = cv2.waitKey(0) & 0xFF

        if key in (ord("s"), ord("S")):
            cv2.destroyAllWindows()
            return True

        if key in (ord("r"), ord("R")):
            cv2.destroyAllWindows()
            return False

        if key == 27:
            cv2.destroyAllWindows()
            return None


def main():
    print("Dino region calibration started.")
    print("请先确保 Chrome Dino 游戏画面已经出现在屏幕上。")
    print("建议浏览器缩放比例设置为 100%。")
    print()

    while True:
        screenshot, monitor = grab_virtual_screen()

        result = select_region_from_screenshot(screenshot, monitor)

        if result is None:
            print("Calibration cancelled.")
            return

        region, real_x, real_y, real_w, real_h = result

        print("\nSelected region:")
        print(region)

        preview_result = preview_region(
            screenshot,
            real_x,
            real_y,
            real_w,
            real_h,
        )

        if preview_result is True:
            save_capture_region(region)
            return

        if preview_result is None:
            print("Calibration cancelled.")
            return

        print("\nRetrying calibration...\n")


if __name__ == "__main__":
    main()
