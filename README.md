# DinoAgent - Chrome Dino CV Auto Player

DinoAgent 是一个基于计算机视觉的 Chrome Dino 自动游玩项目。项目通过实时截取游戏画面，使用 OpenCV 识别恐龙、仙人掌、飞鸟等目标，并根据障碍物距离、类型和游戏速度自动执行跳跃、长跳、短跳和低头操作。

本项目主要作为计算机视觉课程项目中的前置任务，用于验证：

- 实时屏幕捕获
- 图像二值化与轮廓检测
- 游戏目标识别
- 速度估计
- 动作决策
- 键盘自动控制

后续该视觉感知与自动控制框架可迁移到更复杂的游戏场景，例如 Plants vs. Zombies。

---

## 1. 项目功能

当前项目支持：

- 自动校准 Chrome Dino 游戏截图区域
- 自动识别恐龙位置
- 自动识别仙人掌障碍物
- 自动识别飞鸟障碍物
- 根据障碍物类型执行不同动作
  - 小仙人掌：短跳
  - 大仙人掌：长跳
  - 连续仙人掌：根据间距判断跳跃策略
  - 中高度飞鸟：低头
  - 低飞鸟：跳跃
- 根据障碍物移动速度动态调整触发距离
- Debug 窗口实时显示检测框
- 支持每台电脑独立配置截图区域

---

## 2. 项目结构

```text
DinoAgent/
├── config/
│   ├── settings.yaml          # 项目默认配置
│   └── local_settings.yaml    # 本机截图区域配置，由 calibrate_region.py 自动生成，不提交 Git
│
├── core/
│   ├── capture.py             # 屏幕截图模块
│   ├── detector.py            # 恐龙、仙人掌、飞鸟检测模块
│   ├── decision.py            # 动作决策模块
│   ├── controller.py          # 键盘控制模块
│   └── game_state.py          # 游戏状态识别模块
│
├── utils/
│   ├── debug_utils.py         # Debug 可视化窗口
│   ├── fps.py                 # FPS 统计工具
│   └── speed_estimator.py     # 游戏速度估计模块
│
├── calibrate_region.py        # 截图区域校准脚本
├── main.py                    # 主程序入口
├── requirements.txt           # Python 依赖
└── README.md
```

---

## 3. 环境要求

推荐环境：

```text
Python >= 3.9
Windows 10 / Windows 11
Chrome 浏览器
Chrome Dino 页面
```

主要依赖：

```text
opencv-python
numpy
mss
pyautogui
PyYAML
```

安装依赖：

```powershell
pip install -r requirements.txt
```

如果没有 `requirements.txt`，可以手动安装：

```powershell
pip install opencv-python numpy mss pyautogui PyYAML
```

---

## 4. 使用方法

### 4.1 打开 Chrome Dino

可以在 Chrome 地址栏输入：

```text
chrome://dino
```

或者断网后打开任意网页进入 Dino 游戏。

建议：

- 浏览器缩放比例设置为 100%
- 游戏窗口不要被其他窗口遮挡
- 尽量使用窗口化而不是频繁改变窗口大小

---

### 4.2 校准截图区域

由于每个人电脑分辨率、浏览器位置、缩放比例都不同，因此不能使用固定截图坐标。

首次运行前，需要执行：

```powershell
python .\calibrate_region.py
```

操作步骤：

1. 确保 Dino 游戏区域在屏幕上可见
2. 运行校准脚本
3. 在弹出的截图窗口中拖动鼠标框选 Dino 游戏区域
4. 按 `Enter` 或 `Space` 确认
5. 预览无误后按 `S` 保存
6. 如果框选错误，按 `R` 重新选择
7. 按 `ESC` 取消

校准完成后，会自动生成：

```text
config/local_settings.yaml
```

示例内容：

```yaml
capture_region:
  left: 743
  top: 227
  width: 1078
  height: 254
```

该文件是每台电脑自己的本地配置，不应该提交到 Git。

建议在 `.gitignore` 中加入：

```gitignore
config/local_settings.yaml
```

---

### 4.3 运行主程序

校准完成后，运行：

```powershell
python .\main.py
```

程序启动后会倒计时 3 秒：

```text
Dino AI starting in 3 seconds...
请在 3 秒内点击 Chrome Dino 游戏页面，确保游戏窗口获得焦点。
```

需要在这 3 秒内点击 Chrome Dino 游戏页面，使游戏窗口获得焦点。否则自动按键可能会发送到终端或 VS Code 中。

程序运行后会自动：

1. 按空格开始游戏
2. 截取游戏画面
3. 检测恐龙和障碍物
4. 根据障碍物状态执行动作
5. 在 Debug 窗口中显示检测结果

按 `q` 可以退出 Debug 窗口和程序。

---

## 5. 核心实现原理

### 5.1 屏幕捕获

`core/capture.py` 使用 `mss` 对指定屏幕区域进行高速截图。

截图区域由配置文件提供：

```yaml
capture_region:
  left: 743
  top: 227
  width: 1078
  height: 254
```

截图结果会被转换为 OpenCV 常用的 BGR 格式：

```python
frame = cv2.cvtColor(np.array(img), cv2.COLOR_BGRA2BGR)
```

相比 `pyautogui.screenshot()`，`mss` 的截图速度更快，更适合实时游戏控制。

---

### 5.2 图像预处理

`core/detector.py` 中的 `preprocess()` 会将游戏画面转换为二值图。

Chrome Dino 有白天和黑夜两种画面：

- 白天：背景白，恐龙和障碍物黑
- 黑夜：背景黑，恐龙和障碍物白

程序会根据画面平均亮度自动选择二值化方式：

```python
if mean_val > 127:
    cv2.THRESH_BINARY_INV
else:
    cv2.THRESH_BINARY
```

这样可以同时适配白天和黑夜模式。

---

### 5.3 恐龙检测

恐龙通常位于截图区域左侧，因此程序只在画面左侧一定比例内搜索有效轮廓。

检测步骤：

1. 在二值图中查找轮廓
2. 过滤面积过小的噪声
3. 过滤地面线和横线
4. 在左侧区域内选择最大有效轮廓作为恐龙
5. 记录恐龙的 bounding box

返回结果：

```python
dino_on_ground, dino_bbox = detector.detect_dino(binary)
```

其中：

```text
dino_on_ground：恐龙是否在地面
dino_bbox：恐龙检测框，格式为 (x, y, w, h)
```

程序通过恐龙底部坐标判断是否在地面：

```text
恐龙在地面时 bottom 最大
恐龙跳起后 bottom 会变小
```

---

### 5.4 障碍物检测

障碍物检测同样基于轮廓分析。

检测结果格式：

```python
{
    "type": "cactus" / "bird",
    "bbox": (x, y, w, h),
    "distance": distance,
    "ground_gap": ground_gap
}
```

字段含义：

```text
type：障碍物类型
bbox：障碍物检测框
distance：障碍物到恐龙右边界的距离
ground_gap：障碍物底部到地面的距离，用于判断飞鸟高度
```

障碍物类型判断逻辑：

- 靠近地面的障碍物通常是仙人掌
- 离地面有一定高度且横向较宽的障碍物通常是飞鸟

对于飞鸟，程序还会计算 `ground_gap`：

```text
ground_gap 越小，飞鸟越低
ground_gap 越大，飞鸟越高
```

该值会传递给决策模块，用于判断应该跳跃、低头还是忽略。

---

### 5.5 游戏速度估计

`utils/speed_estimator.py` 通过连续帧中障碍物 x 坐标的变化估计游戏速度。

例如：

```text
上一帧障碍物 x = 500
当前帧障碍物 x = 480
两帧时间间隔 = 0.04 秒
速度 = (500 - 480) / 0.04 = 500 px/s
```

速度估计结果会使用 EMA 进行平滑：

```python
current_speed = alpha * measured_speed + (1 - alpha) * previous_speed
```

速度用于动态调整跳跃触发距离。

游戏越快，程序越需要提前跳跃。

---

### 5.6 动作决策

`core/decision.py` 是项目的核心决策模块。

输入：

```python
obstacles
dino_on_ground
current_speed
dino_bbox
```

输出：

```text
SHORT_JUMP
JUMP
LONG_JUMP
DUCK_START
DUCK_STOP
NOOP
```

### 仙人掌策略

程序根据仙人掌大小和间距决定跳跃类型：

```text
小仙人掌：SHORT_JUMP
普通障碍：JUMP
大仙人掌：LONG_JUMP
极近连续仙人掌：JUMP 或 LONG_JUMP
```

判断标准包括：

```yaml
big_cactus_height: 72
wide_obstacle_width: 55
cluster_gap: 35
wide_cluster_width: 95
```

其中：

- `big_cactus_height` 用于判断大仙人掌
- `cluster_gap` 用于判断连续仙人掌是否应该视为一组
- `wide_cluster_width` 用于判断连续障碍物是否需要长跳

### 飞鸟策略

飞鸟分为三类：

```text
高鸟：HIGH_IGNORE，不处理
中鸟：MID_DUCK，低头
低鸟：LOW_JUMP，跳跃
```

优先使用 `ground_gap` 判断：

```yaml
bird_low_ground_gap: 35
bird_mid_ground_gap: 85
```

含义：

```text
ground_gap <= 35：低鸟，跳跃
ground_gap <= 85：中鸟，低头
ground_gap > 85：高鸟，忽略
```

为了避免低鸟先低头再跳的问题，程序在检测到低鸟时会直接返回 `JUMP`，而不是先返回 `DUCK_STOP`。

---

### 5.7 键盘控制

`core/controller.py` 使用 `pyautogui` 控制键盘。

支持三种跳跃：

```text
short_jump：短跳
normal_jump：普通跳
long_jump：长跳
```

跳跃高度和滞空时间由按住空格键的时间决定：

```yaml
controller:
  short_jump_duration: 0.048
  normal_jump_duration: 0.075
  long_jump_duration: 0.23
```

长跳示例：

```python
def long_jump(self):
    self.jump(self.long_jump_duration, "LONG_JUMP")
```

程序采用非阻塞释放按键的方式：

1. 按下空格
2. 记录应该释放的时间
3. 每帧调用 `controller.update()`
4. 时间到后自动释放空格

这样可以避免 `time.sleep()` 阻塞画面检测。

---

## 6. 配置说明

主要配置在：

```text
config/settings.yaml
```

本机截图区域在：

```text
config/local_settings.yaml
```

### 6.1 控制参数

```yaml
controller:
  jump_key: space
  duck_key: down

  short_jump_duration: 0.048
  normal_jump_duration: 0.075
  long_jump_duration: 0.23

  min_jump_interval: 0.12
```

说明：

```text
short_jump_duration：小跳按键持续时间
normal_jump_duration：普通跳按键持续时间
long_jump_duration：长跳按键持续时间
min_jump_interval：两次跳跃之间的最小间隔
```

如果大仙人掌跳不过，可以适当增大：

```yaml
long_jump_duration
```

如果小仙人掌跳太高导致后续来不及二跳，可以适当减小：

```yaml
short_jump_duration
```

---

### 6.2 检测参数

```yaml
detector:
  thresh: 128
  min_contour_area: 30

  ignore_top_ratio: 0.16
  dino_search_ratio: 0.32
  obstacle_margin: 12
  ground_tolerance: 14

  bird_above_ground: 25
  bird_aspect_ratio: 1.20
  bird_min_ground_gap: 8
```

说明：

```text
ignore_top_ratio：忽略画面顶部，避免识别分数
dino_search_ratio：恐龙检测区域比例
obstacle_margin：障碍物必须在恐龙右侧一定距离之后
ground_tolerance：判断恐龙是否落地的容差
bird_aspect_ratio：判断飞鸟横向形状的比例
bird_min_ground_gap：飞鸟离地最小距离
```

---

### 6.3 速度估计参数

```yaml
speed:
  initial_speed: 380.0
  ema_alpha: 0.25
  min_valid_speed: 120.0
  max_valid_speed: 1400.0
  max_match_dx: 90
```

说明：

```text
initial_speed：初始速度估计
ema_alpha：速度平滑系数
min_valid_speed：最小合法速度
max_valid_speed：最大合法速度
max_match_dx：两帧障碍物最大匹配位移
```

---

### 6.4 决策参数

```yaml
decision:
  short_jump_threshold: 95
  normal_jump_threshold: 125
  long_jump_threshold: 145

  duck_threshold: 135
  bird_jump_threshold: 150

  short_jump_reaction_time: 0.20
  normal_jump_reaction_time: 0.26
  long_jump_reaction_time: 0.34
  duck_reaction_time: 0.30
  bird_jump_reaction_time: 0.32

  max_short_jump_threshold: 170
  max_normal_jump_threshold: 215
  max_long_jump_threshold: 285
  max_duck_threshold: 240
  max_bird_jump_threshold: 250

  big_cactus_height: 72
  wide_obstacle_width: 55

  cluster_gap: 35
  max_cluster_gap: 75
  cluster_gap_speed_factor: 0.025
  reference_speed: 520
  wide_cluster_width: 95

  bird_low_ground_gap: 35
  bird_mid_ground_gap: 85
  bird_ignore_bottom_ratio: 0.12
  bird_duck_bottom_ratio: 0.68

  bird_duck_extra_hold: 0.14
  min_duck_hold_time: 0.24
  max_duck_hold_time: 0.55

  jump_cooldown: 0.13
  duck_hold_time: 0.25
```

---

## 7. Debug 输出说明

程序运行时会输出类似日志：

```text
FPS: 40.3 | speed=751.1px/s | dino_on_ground=True | obstacles=3 | nearest=cactus dist=181 bbox=(268, 187, 26, 57)
```

含义：

```text
FPS：当前处理帧率
speed：估计游戏速度，单位 px/s
dino_on_ground：恐龙是否在地面
obstacles：当前检测到的障碍物数量
nearest：最近障碍物的信息
```

动作日志示例：

```text
DECISION: SHORT_JUMP | dist=95 | trigger=100 | count=1 | w=26 | h=57 | speed=650.0
ACTION: SHORT_JUMP, hold=0.048s
```

表示程序判断当前应该执行短跳。

飞鸟日志示例：

```text
DECISION: JUMP_LOW_BIRD | dist=145 | trigger=150 | bbox=(600, 170, 40, 35) | ground_gap=28 | speed=720.0
ACTION: JUMP, hold=0.075s
```

表示程序检测到低飞鸟并执行跳跃。

---

## 8. 常见问题与调参建议

### 8.1 游戏没有开始或没有反应

原因通常是 Chrome Dino 页面没有获得焦点。

解决方法：

1. 运行 `python .\main.py`
2. 在 3 秒倒计时内点击游戏页面
3. 确认终端输出了：

```text
ACTION: RESTART
```

---

### 8.2 调试窗口里没有检测框

可能原因：

- 截图区域不对
- 浏览器窗口位置变了
- `local_settings.yaml` 里的区域已经失效

解决方法：

```powershell
python .\calibrate_region.py
```

重新校准截图区域。

---

### 8.3 大仙人掌跳不过

优先调大：

```yaml
controller:
  long_jump_duration: 0.25
```

如果是起跳太晚，再调大：

```yaml
decision:
  long_jump_threshold: 155
```

如果是起跳太早，落下来撞上仙人掌，则调小：

```yaml
decision:
  long_jump_threshold: 135
```

---

### 8.4 小仙人掌跳得太高，导致后续连续仙人掌来不及跳

调小：

```yaml
controller:
  short_jump_duration: 0.045
```

并确保小仙人掌不会被识别成大仙人掌：

```yaml
decision:
  big_cactus_height: 72
  wide_obstacle_width: 55
```

---

### 8.5 连续小仙人掌处理不好

如果两个仙人掌靠得特别近，应该合并处理，可以适当调大：

```yaml
decision:
  cluster_gap: 40
```

如果中等间距仙人掌被错误合并，导致大跳太久，应调小：

```yaml
decision:
  cluster_gap: 28
```

---

### 8.6 低飞鸟先低头再跳

当前版本已经针对该问题进行处理：

```text
低鸟出现时，直接跳跃，不先返回 DUCK_STOP
```

如果仍然出现低鸟被低头，可以调大：

```yaml
decision:
  bird_low_ground_gap: 40
```

或者：

```yaml
decision:
  bird_low_ground_gap: 45
```

---

### 8.7 中高度飞鸟低头太晚

调大：

```yaml
decision:
  duck_threshold: 150
```

或者：

```yaml
decision:
  duck_reaction_time: 0.34
```

---

## 9. 当前局限性

当前系统仍然是基于传统 CV 和规则决策的方案，因此存在一些局限：

1. 对截图区域较敏感，需要校准
2. 对浏览器缩放比例较敏感
3. 低分阶段连续小仙人掌仍可能出现边界情况
4. 障碍物检测依赖轮廓特征，复杂情况下可能误判
5. 没有使用深度学习模型进行目标检测
6. 游戏结束检测较简单，主要用于演示自动控制闭环

在课程项目中，本项目主要用于展示实时 CV 感知与自动控制流程，而不是追求完全鲁棒的通关机器人。

---

## 10. 项目展示建议

建议展示时录制两段视频：

### 10.1 普通游戏画面

展示 Dino 从开始自动运行，包括：

- 自动开始游戏
- 自动跳过仙人掌
- 自动低头躲避飞鸟
- 进入中后期后持续稳定运行

### 10.2 Debug 画面

展示带检测框的画面，包括：

- 恐龙检测框
- 仙人掌检测框
- 飞鸟检测框
- 终端中的速度和动作日志

这样可以证明程序并不是简单脚本，而是基于实时计算机视觉完成识别和决策。

---

## 11. 技术路线总结

本项目的完整流程如下：

```text
屏幕截图
    ↓
OpenCV 图像预处理
    ↓
轮廓检测
    ↓
恐龙检测
    ↓
障碍物检测
    ↓
速度估计
    ↓
规则决策
    ↓
键盘控制
    ↓
游戏反馈
```

该流程构成了一个完整的视觉感知与自动控制闭环。

---

## 12. 后续扩展方向

可以进一步扩展：

- 使用 YOLO 等目标检测模型识别恐龙、仙人掌、飞鸟
- 加入更稳定的游戏结束检测
- 使用录制数据自动调参
- 引入强化学习替代规则决策
- 将相同架构迁移到 Plants vs. Zombies 等更复杂游戏

---