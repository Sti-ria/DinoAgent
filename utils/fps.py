import time
from collections import deque

class FPSCounter:
    """计算并显示帧率"""
    def __init__(self, window_size: int = 10):
        self.window = deque(maxlen=window_size)
        self.last_time = time.time()

    def tick(self):
        now = time.time()
        dt = now - self.last_time
        self.window.append(dt)
        self.last_time = now
        return self.fps()

    def fps(self):
        if not self.window:
            return 0.0
        avg_dt = sum(self.window) / len(self.window)
        if avg_dt == 0:
            return float('inf')
        return 1.0 / avg_dt