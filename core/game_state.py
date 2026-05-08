import cv2
import numpy as np

class GameStateRecognizer:
    """
    识别游戏全局状态：是否结束、白天/夜晚、速度阶段等。
    当前版本仅支持日夜判断和简单的游戏结束检测。
    """
    def __init__(self, config: dict):
        # 可配置游戏结束检测区域（GAME OVER 文字区域）
        self.gameover_roi = config.get('gameover_roi', None)  # [x1, y1, x2, y2]
        self.brightness_threshold = config.get('brightness_threshold', 100)

    def is_game_over(self, frame: np.ndarray) -> bool:
        """
        简易判断：若游戏结束，画面通常会变灰或出现 GAME OVER 文字。
        此处通过检查恐龙区域是否有运动判定（简陋），实际可基于分数停止增长。
        更稳健的方式：在游戏结束瞬间，恐龙消失，障碍物停止。
        这里采用备用方案：返回 False，由使用者根据其他逻辑判断。
        """
        # 留待扩展：可检测特定文字或颜色变化
        return False

    def detect_day_night(self, frame: np.ndarray) -> str:
        """根据全局亮度判断 'day' 或 'night'"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        avg = np.mean(gray)
        return 'night' if avg < self.brightness_threshold else 'day'