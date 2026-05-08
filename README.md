Project Structure Outline:

```
dino_ai/
├── config/                 # 配置文件
│   ├── settings.yaml       # 游戏区域坐标、阈值、按键映射等
│   └── obstacles/          # 障碍物模板图片（可选）
├── core/                   # 核心模块
│   ├── capture.py          # 屏幕捕获
│   ├── detector.py         # 障碍物/恐龙检测器
│   ├── game_state.py       # 游戏状态识别（速度、昼夜、结束）
│   ├── decision.py         # 决策引擎（跳跃/蹲下/无动作）
│   └── controller.py       # 键盘模拟控制
├── models/                 # 深度学习模型（如果使用）
│   └── detector.onnx       # 训练好的ONNX模型
├── utils/                  # 工具函数
│   ├── image_utils.py      # 图像预处理、二值化、轮廓分析
│   ├── debug_utils.py      # 可视化、日志、调试窗口
│   └── fps.py              # 帧率统计
├── tests/                  # 单元测试
├── main.py                 # 主程序入口
├── requirements.txt
└── README.md
```