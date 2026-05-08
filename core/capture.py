import mss
import numpy as np
import cv2

class ScreenCapture:
    """
    使用 mss 快速截取指定屏幕区域，返回 BGR 格式的 numpy 数组。
    相比 pyautogui 速度更快，适合实时处理。
    """
    def __init__(self, region: dict):
        """
        region 示例: {'left': 100, 'top': 200, 'width': 600, 'height': 200}
        """
        self.region = region
        self.sct = mss.mss()

    def grab(self) -> np.ndarray:
        """截取一帧，返回 BGR 格式 (height, width, 3)"""
        img = self.sct.grab(self.region)
        # mss 返回 BGRA，转为 BGR
        return cv2.cvtColor(np.array(img), cv2.COLOR_BGRA2BGR)

    def show_region(self, window_name="Capture Region"):
        """截取一帧并显示，用于手动调整捕获区域"""
        frame = self.grab()
        cv2.imshow(window_name, frame)
        print("Press any key to close preview...")
        cv2.waitKey(0)
        cv2.destroyWindow(window_name)