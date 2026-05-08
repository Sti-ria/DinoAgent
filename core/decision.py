import time


class DecisionMaker:
    """
    根据障碍物、恐龙状态、当前速度生成动作。

    动作：
    - SHORT_JUMP
    - JUMP
    - LONG_JUMP
    - DUCK_START
    - DUCK_STOP
    - NOOP
    """

    def __init__(self, config: dict):
        decision_cfg = config.get("decision", {})

        # cactus 基础触发距离
        self.short_jump_threshold = decision_cfg.get("short_jump_threshold", 95)
        self.normal_jump_threshold = decision_cfg.get("normal_jump_threshold", 125)
        self.long_jump_threshold = decision_cfg.get("long_jump_threshold", 145)

        # bird 基础触发距离
        self.duck_threshold = decision_cfg.get("duck_threshold", 135)
        self.bird_jump_threshold = decision_cfg.get("bird_jump_threshold", 150)

        # 速度动态补偿
        # 注意：只有 current_speed 超过 reference_speed 后才会额外提前
        self.short_jump_reaction_time = decision_cfg.get("short_jump_reaction_time", 0.20)
        self.normal_jump_reaction_time = decision_cfg.get("normal_jump_reaction_time", 0.26)
        self.long_jump_reaction_time = decision_cfg.get("long_jump_reaction_time", 0.34)
        self.duck_reaction_time = decision_cfg.get("duck_reaction_time", 0.30)
        self.bird_jump_reaction_time = decision_cfg.get("bird_jump_reaction_time", 0.32)

        # 动态触发距离上限
        self.max_short_jump_threshold = decision_cfg.get("max_short_jump_threshold", 170)
        self.max_normal_jump_threshold = decision_cfg.get("max_normal_jump_threshold", 215)
        self.max_long_jump_threshold = decision_cfg.get("max_long_jump_threshold", 285)
        self.max_duck_threshold = decision_cfg.get("max_duck_threshold", 240)
        self.max_bird_jump_threshold = decision_cfg.get("max_bird_jump_threshold", 250)

        # cactus 大小判断
        self.big_cactus_height = decision_cfg.get("big_cactus_height", 72)
        self.wide_obstacle_width = decision_cfg.get("wide_obstacle_width", 55)

        # 连续仙人掌组合判断
        self.cluster_gap = decision_cfg.get("cluster_gap", 35)
        self.max_cluster_gap = decision_cfg.get("max_cluster_gap", 75)
        self.cluster_gap_speed_factor = decision_cfg.get("cluster_gap_speed_factor", 0.025)
        self.reference_speed = decision_cfg.get("reference_speed", 520)
        self.wide_cluster_width = decision_cfg.get("wide_cluster_width", 95)

        # bird 高度分类，优先使用 ground_gap
        # ground_gap 越小，鸟越低
        self.bird_low_ground_gap = decision_cfg.get("bird_low_ground_gap", 35)
        self.bird_mid_ground_gap = decision_cfg.get("bird_mid_ground_gap", 85)

        # 备用 bird 高度判断参数
        self.bird_ignore_bottom_ratio = decision_cfg.get("bird_ignore_bottom_ratio", 0.12)
        self.bird_duck_bottom_ratio = decision_cfg.get("bird_duck_bottom_ratio", 0.68)

        # 低头保持时间
        self.bird_duck_extra_hold = decision_cfg.get("bird_duck_extra_hold", 0.14)
        self.min_duck_hold_time = decision_cfg.get("min_duck_hold_time", 0.24)
        self.max_duck_hold_time = decision_cfg.get("max_duck_hold_time", 0.55)

        # 动作冷却
        self.jump_cooldown = decision_cfg.get("jump_cooldown", 0.13)
        self.duck_hold_time = decision_cfg.get("duck_hold_time", 0.25)

        self.last_jump_time = 0
        self.last_duck_time = 0
        self.force_duck_until = 0

        self._was_ducking = False

    def _dynamic_threshold(self, base_distance, current_speed, reaction_time, max_distance):
        """
        动态触发距离。

        关键：
        - 前期不额外提前
        - 只有 current_speed 超过 reference_speed 后才增加提前量
        """
        if current_speed <= 0:
            return base_distance

        speed_extra = max(0, current_speed - self.reference_speed)
        dynamic_distance = base_distance + speed_extra * reaction_time

        return min(dynamic_distance, max_distance)

    def _dynamic_cluster_gap(self, current_speed):
        """
        速度越快，越容易把距离稍大的连续障碍物视为一组。
        但这里参数较保守，避免中等间距仙人掌被错误合并成长跳。
        """
        speed_extra = max(0, current_speed - self.reference_speed)
        gap = self.cluster_gap + speed_extra * self.cluster_gap_speed_factor
        return min(gap, self.max_cluster_gap)

    def _build_nearest_cluster(self, obstacles, current_speed):
        """
        合并最近的一组同类型障碍物。
        主要用于处理极近连续仙人掌。
        """
        if not obstacles:
            return None

        first = obstacles[0]
        first_type = first["type"]

        x, y, w, h = first["bbox"]

        cluster_left = x
        cluster_right = x + w
        cluster_top = y
        cluster_bottom = y + h
        cluster_count = 1

        gap_limit = self._dynamic_cluster_gap(current_speed)

        for obs in obstacles[1:]:
            if obs["type"] != first_type:
                break

            ox, oy, ow, oh = obs["bbox"]
            gap = ox - cluster_right

            if gap > gap_limit:
                break

            cluster_right = max(cluster_right, ox + ow)
            cluster_top = min(cluster_top, oy)
            cluster_bottom = max(cluster_bottom, oy + oh)
            cluster_count += 1

        return {
            "type": first_type,
            "left": cluster_left,
            "right": cluster_right,
            "top": cluster_top,
            "bottom": cluster_bottom,
            "width": cluster_right - cluster_left,
            "height": cluster_bottom - cluster_top,
            "count": cluster_count,
            "nearest": first,
            "distance": first["distance"],
        }

    def _choose_jump_type(self, cluster):
        """
        根据 cactus 尺寸和组合情况选择跳跃类型。

        策略：
        - 单个小仙人掌：SHORT_JUMP
        - 单个大仙人掌：LONG_JUMP
        - 极近连续仙人掌：JUMP / LONG_JUMP
        - 中等间距仙人掌不在这里合并，交给后续帧分别处理
        """
        nearest = cluster["nearest"]
        _, _, nw, nh = nearest["bbox"]

        is_single = cluster["count"] == 1
        is_cluster = cluster["count"] >= 2

        is_big_single = nh >= self.big_cactus_height
        is_wide_single = nw >= self.wide_obstacle_width

        is_wide_cluster = cluster["width"] >= self.wide_cluster_width
        is_tall_cluster = cluster["height"] >= self.big_cactus_height

        if is_single:
            if is_big_single or is_wide_single:
                return (
                    "LONG_JUMP",
                    self.long_jump_threshold,
                    self.long_jump_reaction_time,
                    self.max_long_jump_threshold,
                )

            return (
                "SHORT_JUMP",
                self.short_jump_threshold,
                self.short_jump_reaction_time,
                self.max_short_jump_threshold,
            )

        if is_cluster:
            if is_wide_cluster or is_tall_cluster:
                return (
                    "LONG_JUMP",
                    self.long_jump_threshold,
                    self.long_jump_reaction_time,
                    self.max_long_jump_threshold,
                )

            return (
                "JUMP",
                self.normal_jump_threshold,
                self.normal_jump_reaction_time,
                self.max_normal_jump_threshold,
            )

        return (
            "SHORT_JUMP",
            self.short_jump_threshold,
            self.short_jump_reaction_time,
            self.max_short_jump_threshold,
        )

    def _classify_bird_height(self, bird, dino_bbox):
        """
        根据 bird 高度分类。

        优先使用 detector 提供的 ground_gap：
        - ground_gap 越小，鸟越低
        - 低鸟：跳
        - 中鸟：低头
        - 高鸟：不处理

        如果没有 ground_gap，再退回到 dino_bbox 相对高度判断。
        """
        ground_gap = bird.get("ground_gap", None)

        if ground_gap is not None:
            if ground_gap <= self.bird_low_ground_gap:
                return "LOW_JUMP"

            if ground_gap <= self.bird_mid_ground_gap:
                return "MID_DUCK"

            return "HIGH_IGNORE"

        if dino_bbox is None:
            return "MID_DUCK"

        _, bird_y, _, bird_h = bird["bbox"]
        bird_bottom = bird_y + bird_h

        _, dino_y, _, dino_h = dino_bbox

        if dino_h <= 0:
            return "MID_DUCK"

        bottom_ratio = (bird_bottom - dino_y) / dino_h

        if bottom_ratio <= self.bird_ignore_bottom_ratio:
            return "HIGH_IGNORE"

        if bottom_ratio <= self.bird_duck_bottom_ratio:
            return "MID_DUCK"

        return "LOW_JUMP"

    def _estimate_duck_hold_time(self, bird, current_speed, dino_bbox):
        """
        估算低头应该保持多久，避免鸟还没完全过去就抬头。
        """
        if current_speed <= 0:
            current_speed = self.reference_speed

        _, _, bird_w, _ = bird["bbox"]
        distance = max(0, bird["distance"])

        dino_width = 45

        if dino_bbox is not None:
            dino_width = dino_bbox[2]

        pass_distance = distance + bird_w + dino_width + 20
        hold_time = pass_distance / current_speed + self.bird_duck_extra_hold

        hold_time = max(self.min_duck_hold_time, hold_time)
        hold_time = min(self.max_duck_hold_time, hold_time)

        return hold_time

    def _maybe_stop_duck(self, now):
        """
        如果正在低头，并且保持时间已经结束，则释放低头。
        """
        if self._was_ducking:
            if now >= self.force_duck_until and now - self.last_duck_time > self.duck_hold_time:
                self._was_ducking = False
                return "DUCK_STOP"

            return "NOOP"

        return "NOOP"

    def decide(
        self,
        obstacles: list,
        dino_on_ground: bool,
        current_speed: float = 0.0,
        dino_bbox=None,
    ) -> str:
        now = time.time()

        if not obstacles:
            return self._maybe_stop_duck(now)

        nearest = obstacles[0]
        obs_type = nearest["type"]
        distance = nearest["distance"]

        # 空中不重复跳
        if not dino_on_ground:
            if self._was_ducking and now >= self.force_duck_until:
                self._was_ducking = False
                return "DUCK_STOP"

            return "NOOP"

        # =========================
        # bird 处理
        # =========================
        if obs_type == "bird":
            bird_mode = self._classify_bird_height(nearest, dino_bbox)

            # 高鸟：不处理
            if bird_mode == "HIGH_IGNORE":
                return self._maybe_stop_duck(now)

            # 低鸟：直接跳，不要先 DUCK_STOP
            if bird_mode == "LOW_JUMP":
                bird_jump_dist = self._dynamic_threshold(
                    self.bird_jump_threshold,
                    current_speed,
                    self.bird_jump_reaction_time,
                    self.max_bird_jump_threshold,
                )

                if (
                    dino_on_ground
                    and distance <= bird_jump_dist
                    and now - self.last_jump_time >= self.jump_cooldown
                ):
                    self.last_jump_time = now

                    # 关键：
                    # 不先返回 DUCK_STOP。
                    # controller.jump() 内部会自动 stop_duck。
                    self._was_ducking = False
                    self.force_duck_until = 0

                    print(
                        f"DECISION: JUMP_LOW_BIRD | "
                        f"dist={distance:.0f} | "
                        f"trigger={bird_jump_dist:.0f} | "
                        f"bbox={nearest['bbox']} | "
                        f"ground_gap={nearest.get('ground_gap')} | "
                        f"speed={current_speed:.1f}"
                    )

                    return "JUMP"

                # 如果还没到跳跃距离，但之前正在低头，且鸟还比较远，可以先释放低头
                if self._was_ducking and distance > bird_jump_dist + 20:
                    self._was_ducking = False
                    self.force_duck_until = 0
                    return "DUCK_STOP"

                return "NOOP"

            # 中鸟：低头通过，并保持到鸟完全过去
            if bird_mode == "MID_DUCK":
                duck_dist = self._dynamic_threshold(
                    self.duck_threshold,
                    current_speed,
                    self.duck_reaction_time,
                    self.max_duck_threshold,
                )

                if distance <= duck_dist:
                    hold_time = self._estimate_duck_hold_time(
                        nearest,
                        current_speed,
                        dino_bbox,
                    )

                    self.force_duck_until = now + hold_time

                    if not self._was_ducking:
                        self._was_ducking = True
                        self.last_duck_time = now

                        print(
                            f"DECISION: DUCK_MID_BIRD | "
                            f"dist={distance:.0f} | "
                            f"trigger={duck_dist:.0f} | "
                            f"hold={hold_time:.2f}s | "
                            f"bbox={nearest['bbox']} | "
                            f"ground_gap={nearest.get('ground_gap')} | "
                            f"speed={current_speed:.1f}"
                        )

                        return "DUCK_START"

                    return "NOOP"

                return self._maybe_stop_duck(now)

        # =========================
        # cactus 处理
        # =========================
        if obs_type == "cactus":
            if self._was_ducking:
                self._was_ducking = False
                self.force_duck_until = 0
                return "DUCK_STOP"

            cluster = self._build_nearest_cluster(obstacles, current_speed)

            if cluster is None:
                return "NOOP"

            action, base_dist, reaction_time, max_dist = self._choose_jump_type(cluster)

            trigger_distance = self._dynamic_threshold(
                base_dist,
                current_speed,
                reaction_time,
                max_dist,
            )

            if (
                cluster["distance"] <= trigger_distance
                and now - self.last_jump_time >= self.jump_cooldown
            ):
                self.last_jump_time = now

                print(
                    f"DECISION: {action} | "
                    f"dist={cluster['distance']:.0f} | "
                    f"trigger={trigger_distance:.0f} | "
                    f"count={cluster['count']} | "
                    f"w={cluster['width']} | "
                    f"h={cluster['height']} | "
                    f"speed={current_speed:.1f}"
                )

                return action

            return "NOOP"

        return "NOOP"
