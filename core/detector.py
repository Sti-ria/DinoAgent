import cv2
import numpy as np


class DinoDetector:
    """
    基于传统 OpenCV 的 Chrome Dino 检测器。

    坐标说明：
    - 所有 bbox 坐标都是基于截图区域内部的局部坐标
    - 不是屏幕绝对坐标

    输出 obstacle 格式：
    {
        "type": "cactus" / "bird",
        "bbox": (x, y, w, h),
        "distance": distance,
        "ground_gap": ground_gap
    }
    """

    def __init__(self, config: dict, debug: bool = False):
        detector_cfg = config.get("detector", {})

        self.thresh = detector_cfg.get("thresh", config.get("thresh", 128))
        self.min_contour_area = detector_cfg.get(
            "min_contour_area",
            config.get("min_contour_area", 30),
        )

        # 忽略顶部区域，避免把分数、HI、云等误判成障碍物
        self.ignore_top_ratio = detector_cfg.get("ignore_top_ratio", 0.16)

        # 恐龙一般在画面左侧
        self.dino_search_ratio = detector_cfg.get("dino_search_ratio", 0.32)

        # 障碍物必须在恐龙右侧一定距离之后
        self.obstacle_margin = detector_cfg.get("obstacle_margin", 12)

        # 判断恐龙是否落地的容差
        self.ground_tolerance = detector_cfg.get("ground_tolerance", 14)

        # bird 判断参数
        self.bird_above_ground = detector_cfg.get("bird_above_ground", 25)
        self.bird_aspect_ratio = detector_cfg.get("bird_aspect_ratio", 1.20)
        self.bird_min_ground_gap = detector_cfg.get("bird_min_ground_gap", 8)

        self.debug = debug

        self.last_dino_bbox = None
        self.last_ground_y = None

    def preprocess(self, frame: np.ndarray) -> np.ndarray:
        """
        将游戏画面转为二值图。

        白天：
        - 背景白，恐龙和障碍物黑
        - 使用 THRESH_BINARY_INV，让黑色物体变白

        夜晚：
        - 背景黑，恐龙和障碍物白
        - 使用 THRESH_BINARY
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mean_val = np.mean(gray)

        if mean_val > 127:
            _, binary = cv2.threshold(
                gray,
                self.thresh,
                255,
                cv2.THRESH_BINARY_INV,
            )
        else:
            _, binary = cv2.threshold(
                gray,
                self.thresh,
                255,
                cv2.THRESH_BINARY,
            )

        # 去噪
        binary = cv2.medianBlur(binary, 3)

        # 让轮廓稍微完整一点
        kernel = np.ones((2, 2), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        if self.debug:
            cv2.imshow("Binary View", binary)
            cv2.moveWindow("Binary View", 800, 500)

        return binary

    def _find_boxes(self, binary: np.ndarray):
        contours, _ = cv2.findContours(
            binary,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        boxes = []

        for cnt in contours:
            area = cv2.contourArea(cnt)

            if area < self.min_contour_area:
                continue

            x, y, w, h = cv2.boundingRect(cnt)

            # 过滤地面线
            if h <= 4 and w >= 30:
                continue

            # 过滤极长横线
            if h > 0 and w / h > 10:
                continue

            # 过滤小噪点
            if w < 4 or h < 6:
                continue

            boxes.append((x, y, w, h, area))

        return boxes

    def detect_dino(self, binary: np.ndarray) -> tuple:
        """
        检测恐龙。

        返回：
        dino_on_ground: bool
        dino_bbox: (x, y, w, h) or None
        """
        frame_h, frame_w = binary.shape[:2]

        ignore_top = int(frame_h * self.ignore_top_ratio)
        dino_search_w = int(frame_w * self.dino_search_ratio)

        boxes = self._find_boxes(binary)

        candidates = []

        for x, y, w, h, area in boxes:
            if y < ignore_top:
                continue

            if x > dino_search_w:
                continue

            # 恐龙不会特别矮
            if h < 18:
                continue

            candidates.append((x, y, w, h, area))

        if not candidates:
            return False, self.last_dino_bbox

        # 恐龙通常是左侧最大有效轮廓
        x, y, w, h, area = max(candidates, key=lambda b: b[4])
        dino_bbox = (x, y, w, h)

        self.last_dino_bbox = dino_bbox

        dino_bottom = y + h

        if self.last_ground_y is None:
            self.last_ground_y = dino_bottom
        else:
            # 恐龙站地面时 bottom 最大，跳起来时 bottom 会变小
            self.last_ground_y = max(self.last_ground_y, dino_bottom)

        dino_on_ground = abs(dino_bottom - self.last_ground_y) <= self.ground_tolerance

        return dino_on_ground, dino_bbox

    def detect_obstacles(self, binary: np.ndarray) -> list:
        """
        检测障碍物。

        返回：
        [
            {
                "type": "cactus" / "bird",
                "bbox": (x, y, w, h),
                "distance": distance,
                "ground_gap": ground_gap
            }
        ]
        """
        frame_h, frame_w = binary.shape[:2]
        ignore_top = int(frame_h * self.ignore_top_ratio)

        boxes = self._find_boxes(binary)

        if self.last_dino_bbox is not None:
            dino_x, dino_y, dino_w, dino_h = self.last_dino_bbox
            dino_right = dino_x + dino_w
        else:
            dino_right = int(frame_w * 0.15)

        ground_y = self.last_ground_y

        if ground_y is None:
            ground_y = int(frame_h * 0.82)

        obstacles = []

        for x, y, w, h, area in boxes:
            if y < ignore_top:
                continue

            # 跳过恐龙本体及其附近
            if x <= dino_right + self.obstacle_margin:
                continue

            if h < 8:
                continue

            distance = x - dino_right

            if distance < 0:
                continue

            obs_bottom = y + h
            ground_gap = ground_y - obs_bottom

            aspect_ratio = w / max(h, 1)

            is_wide_short = aspect_ratio >= self.bird_aspect_ratio
            is_above_ground = obs_bottom <= ground_y - self.bird_min_ground_gap
            is_clearly_above_ground = obs_bottom <= ground_y - self.bird_above_ground

            # bird 判断：
            # 1. 横向较宽、离地有一定距离
            # 2. 或者明显高于地面
            if (is_wide_short and is_above_ground) or is_clearly_above_ground:
                obs_type = "bird"
            else:
                obs_type = "cactus"

            obstacles.append(
                {
                    "type": obs_type,
                    "bbox": (x, y, w, h),
                    "distance": distance,
                    "ground_gap": ground_gap,
                }
            )

        obstacles.sort(key=lambda o: o["distance"])
        return obstacles
