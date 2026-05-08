import time
import pyautogui


pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


class Controller:
    """
    模拟键盘输入控制 Chrome Dino。

    支持：
    - 短跳：小仙人掌
    - 普通跳：低鸟 / 一般障碍
    - 长跳：大仙人掌 / 连续仙人掌
    - 低头：中等高度的鸟
    """

    def __init__(self, config=None):
        config = config or {}

        self.jump_key = config.get("jump_key", "space")
        self.duck_key = config.get("duck_key", "down")

        self.short_jump_duration = config.get("short_jump_duration", 0.055)
        self.normal_jump_duration = config.get("normal_jump_duration", 0.085)
        self.long_jump_duration = config.get("long_jump_duration", 0.185)

        self.min_jump_interval = config.get("min_jump_interval", 0.14)

        self._is_ducking = False
        self._is_jumping = False
        self._jump_release_time = 0
        self._last_jump_time = 0

    def update(self):
        """
        每一帧调用一次。
        如果跳跃按键已经按够时间，则自动释放。
        """
        now = time.time()

        if self._is_jumping and now >= self._jump_release_time:
            pyautogui.keyUp(self.jump_key)
            self._is_jumping = False

    def jump(self, hold_time=None, label="JUMP"):
        """
        按住跳跃键一段时间。
        hold_time 越长，跳得越高、滞空越久。
        """
        now = time.time()

        if now - self._last_jump_time < self.min_jump_interval:
            return

        if self._is_jumping:
            return

        if hold_time is None:
            hold_time = self.normal_jump_duration

        if self._is_ducking:
            self.stop_duck()

        pyautogui.keyDown(self.jump_key)

        self._is_jumping = True
        self._jump_release_time = now + hold_time
        self._last_jump_time = now

        print(f"ACTION: {label}, hold={hold_time:.3f}s")

    def short_jump(self):
        self.jump(self.short_jump_duration, "SHORT_JUMP")

    def normal_jump(self):
        self.jump(self.normal_jump_duration, "JUMP")

    def long_jump(self):
        self.jump(self.long_jump_duration, "LONG_JUMP")

    def start_duck(self):
        if not self._is_ducking:
            if self._is_jumping:
                pyautogui.keyUp(self.jump_key)
                self._is_jumping = False

            pyautogui.keyDown(self.duck_key)
            self._is_ducking = True
            print("ACTION: DUCK_START")

    def stop_duck(self):
        if self._is_ducking:
            pyautogui.keyUp(self.duck_key)
            self._is_ducking = False
            print("ACTION: DUCK_STOP")

    def restart(self):
        self.release_all()
        pyautogui.press(self.jump_key)
        print("ACTION: RESTART")

    def release_all(self):
        pyautogui.keyUp(self.jump_key)
        pyautogui.keyUp(self.duck_key)

        self._is_jumping = False
        self._is_ducking = False
