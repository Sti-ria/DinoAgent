import time
import statistics


class SpeedEstimator:
    """
    根据障碍物在连续帧中的 x 坐标变化估计游戏速度。

    单位：
    pixels / second
    """

    def __init__(self, config: dict):
        cfg = config.get("speed", {})

        self.current_speed = cfg.get("initial_speed", 380.0)

        self.ema_alpha = cfg.get("ema_alpha", 0.25)

        self.min_valid_speed = cfg.get("min_valid_speed", 120.0)
        self.max_valid_speed = cfg.get("max_valid_speed", 1400.0)

        self.max_match_dx = cfg.get("max_match_dx", 90)

        self.prev_obstacles = []
        self.prev_time = None

    def reset(self):
        self.prev_obstacles = []
        self.prev_time = None

    def update(self, obstacles: list) -> float:
        now = time.time()

        if self.prev_time is None:
            self._save_state(obstacles, now)
            return self.current_speed

        dt = now - self.prev_time

        if dt <= 0 or dt > 0.5:
            self._save_state(obstacles, now)
            return self.current_speed

        measured_speeds = []
        used_prev_indices = set()

        for curr in obstacles:
            curr_x = curr["bbox"][0]
            curr_type = curr.get("type")

            best_index = None
            best_dx = None

            for i, prev in enumerate(self.prev_obstacles):
                if i in used_prev_indices:
                    continue

                prev_x = prev["bbox"][0]
                prev_type = prev.get("type")

                if curr_type != prev_type:
                    continue

                dx = prev_x - curr_x

                if dx <= 0:
                    continue

                if dx > self.max_match_dx:
                    continue

                speed = dx / dt

                if not (self.min_valid_speed <= speed <= self.max_valid_speed):
                    continue

                if best_dx is None or dx < best_dx:
                    best_dx = dx
                    best_index = i

            if best_index is not None:
                used_prev_indices.add(best_index)
                measured_speeds.append(best_dx / dt)

        if measured_speeds:
            measured = statistics.median(measured_speeds)

            self.current_speed = (
                self.ema_alpha * measured
                + (1 - self.ema_alpha) * self.current_speed
            )

        self._save_state(obstacles, now)
        return self.current_speed

    def _save_state(self, obstacles: list, now: float):
        self.prev_time = now

        self.prev_obstacles = [
            {
                "type": obs.get("type"),
                "bbox": tuple(obs["bbox"]),
            }
            for obs in obstacles
        ]
