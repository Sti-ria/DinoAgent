import yaml
import time
from pathlib import Path

from core.capture import ScreenCapture
from core.detector import DinoDetector
from core.game_state import GameStateRecognizer
from core.decision import DecisionMaker
from core.controller import Controller
from utils.debug_utils import DebugWindow
from utils.fps import FPSCounter
from utils.speed_estimator import SpeedEstimator


ROOT_DIR = Path(__file__).resolve().parent


def deep_merge(base, override):
    """
    递归合并配置。
    local_settings.yaml 会覆盖 settings.yaml。
    """
    for key, value in override.items():
        if (
            isinstance(value, dict)
            and key in base
            and isinstance(base[key], dict)
        ):
            deep_merge(base[key], value)
        else:
            base[key] = value

    return base


def load_yaml_file(path):
    if not path.exists():
        return {}

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config():
    base_config_path = ROOT_DIR / "config" / "settings.yaml"
    local_config_path = ROOT_DIR / "config" / "local_settings.yaml"

    config = load_yaml_file(base_config_path)
    local_config = load_yaml_file(local_config_path)

    if local_config:
        config = deep_merge(config, local_config)
        print(f"Loaded local config: {local_config_path}")
    else:
        print("No local config found.")
        print("If capture region is wrong, run:")
        print("python .\\calibrate_region.py")

    if "capture_region" not in config:
        raise KeyError(
            "Missing capture_region. Please run: python .\\calibrate_region.py"
        )

    return config


def main():
    config = load_config()

    print("\nCurrent capture region:")
    print(config["capture_region"])
    print()

    capturer = ScreenCapture(config["capture_region"])

    detector = DinoDetector(
        config,
        debug=config.get("show_binary", False),
    )

    state_recognizer = GameStateRecognizer(config)
    decision_maker = DecisionMaker(config)
    controller = Controller(config.get("controller", {}))
    debug = DebugWindow(enabled=config.get("debug", False))
    fps_counter = FPSCounter()
    speed_estimator = SpeedEstimator(config)

    print("Dino AI starting in 3 seconds...")
    print("请在 3 秒内点击 Chrome Dino 游戏页面，确保游戏窗口获得焦点。")
    time.sleep(3)

    if config.get("auto_start", True):
        controller.restart()
        time.sleep(0.25)

    last_fps_log_time = 0
    current_speed = 0.0

    try:
        while True:
            frame = capturer.grab()

            controller.update()

            if debug.check_quit():
                break

            binary = detector.preprocess(frame)

            dino_on_ground, dino_bbox = detector.detect_dino(binary)
            obstacles = detector.detect_obstacles(binary)

            current_speed = speed_estimator.update(obstacles)

            game_over = state_recognizer.is_game_over(frame)

            if game_over:
                speed_estimator.reset()
                controller.restart()
                time.sleep(0.5)
                continue

            action = decision_maker.decide(
                obstacles,
                dino_on_ground,
                current_speed=current_speed,
                dino_bbox=dino_bbox,
            )

            if action == "SHORT_JUMP":
                controller.short_jump()
            elif action == "JUMP":
                controller.normal_jump()
            elif action == "LONG_JUMP":
                controller.long_jump()
            elif action == "DUCK_START":
                controller.start_duck()
            elif action == "DUCK_STOP":
                controller.stop_duck()

            debug.show(frame, dino_bbox, obstacles)

            fps = fps_counter.tick()
            now = time.time()

            if now - last_fps_log_time >= 5:
                nearest_info = "None"

                if obstacles:
                    nearest = obstacles[0]
                    nearest_info = (
                        f"{nearest['type']} "
                        f"dist={nearest['distance']} "
                        f"bbox={nearest['bbox']}"
                    )

                print(
                    f"FPS: {fps:.1f} | "
                    f"speed={current_speed:.1f}px/s | "
                    f"dino_on_ground={dino_on_ground} | "
                    f"obstacles={len(obstacles)} | "
                    f"nearest={nearest_info}"
                )

                last_fps_log_time = now

    except KeyboardInterrupt:
        print("Interrupted by user")
    finally:
        controller.release_all()
        debug.close()
        print("AI stopped.")


if __name__ == "__main__":
    main()
