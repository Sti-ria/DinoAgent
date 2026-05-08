import cv2
import numpy as np

class DebugWindow:
    """实时显示检测结果的可视化窗口"""
    def __init__(self, enabled: bool = True, window_name: str = "Dino AI - Debug"):
        self.enabled = enabled
        self.window_name = window_name
        self._window_positioned = False  # 标记窗口是否已移动

    def show(self, frame: np.ndarray, dino_bbox: tuple = None, obstacles: list = None):
        if not self.enabled:
            return

        # 复制避免污染原帧
        vis = frame.copy()

        # 绘制恐龙边界
        if dino_bbox:
            x, y, w, h = dino_bbox
            cv2.rectangle(vis, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(vis, "Dino", (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # 绘制障碍物
        if obstacles:
            for obs in obstacles:
                x, y, w, h = obs['bbox']
                color = (0, 0, 255) if obs['type'] == 'cactus' else (0, 255, 255)
                cv2.rectangle(vis, (x, y), (x + w, y + h), color, 2)
                cv2.putText(vis, f"{obs['type']} {obs['distance']}px",
                            (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

        cv2.imshow(self.window_name, vis)

        # 首次显示时，将窗口移动到屏幕右侧，避免遮挡游戏画面
        if not self._window_positioned:
            # 坐标可自定义：x=800, y=100 为示例，请根据你的屏幕调整
            cv2.moveWindow(self.window_name, 800, 620)
            self._window_positioned = True

    def check_quit(self) -> bool:
        """检查是否按下 'q' 键退出"""
        if self.enabled:
            key = cv2.waitKey(1) & 0xFF
            return key == ord('q')
        return False

    def close(self):
        cv2.destroyAllWindows()