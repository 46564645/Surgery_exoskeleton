# OrthoEase：手术用上肢助力外骨骼（台架原型）

一套固定在手术台边的上肢外骨骼原型，用来减轻外科医生长时间抬臂、屈肘时的肩肘负担。包括全部 3D 打印结构件、STM32 控制固件、主机单元测试和 MuJoCo 仿真验证。

![仿真场景：肩关节与绑带、肘关节、台架夹持座](images/sim_scene.png)

## 我们做了什么

**机械结构**
- 两个主动自由度：肩前屈（GIM6010-8 关节电机，GDS68 驱动，8:1）、屈肘（M3508 无刷电机 + C620 电调）；肩部下方有一个被动转台。
- 整机通过竖杆和夹持座固定在桌边，不压在人身上；上臂、前臂都用磁吸快拆臂箍，上臂调节轨可以匹配不同的臂长。
- 15 个结构件全部用 Fusion 360 设计，ABS 3D 打印，每件打印 1 个；STL 在 [`models/stl/`](models/stl)。

**控制固件**（STM32F446，裸机主循环）
- 双 CAN 总线，每个关节一条：肩部 GDS68 走 CAN1，肘部 C620 走 CAN2；编码器反馈解析、新鲜度检查、多圈角度换算。
- **跟随助力模式（FOLLOW）**，三部分叠加：
  - 随姿态变化的肩部重力补偿；
  - 随姿态变化的肘部重力补偿；
  - 动作放大（Amplify）：检测到抬臂或屈肘的速度后，瞬时加一个有上限的增量。
  - 可选：HX711 测力传感器触发的交互力助力。
- **安全监督**：关节角度范围、速度软限位（暂停助力）和硬限位（锁定故障）、反馈超时、CAN 发送故障检测；停止时按斜率释放到零。全部电机输出只经过一个输出网关。
- 串口命令行（ST-LINK 虚拟串口，115200 8N1），可查询状态、启停助力、读力传感器。

**测试**
- 125 个主机单元测试：真实固件源码配合模拟的 HAL，在电脑上运行（Windows MSVC / macOS clang / Linux gcc，带 ASan/UBSan）。
- 实时监视窗口：上机时同时显示角度、助力输出和交互力曲线，记录数据并导出论文图。

**仿真验证**（MuJoCo 3.16 + MyoSim 人体手臂模型）
- 外骨骼模型直接用本项目的 STL；控制量来自**真实固件代码编译成的动态库**（软件在环），不是重新实现一遍控制算法。
- 比较三种条件：裸臂、穿戴不通电、穿戴助力。场景包括三个手术姿势的静态保持、两个快速动作，以及肩 5–60° × 肘 30–110° 的工作空间扫描。

![仿真结果](images/sim_results.png)

仿真结果（均为模型假设下，未与实物对标）：
- 静态保持：相对穿戴不通电，肩部力矩降低 13–20%，前三角肌激活降低 12–20%；
- 相对裸臂，收益约 3%，主要是抵消了外骨骼自重；
- 快速动作：肘部峰值力矩降低 6.4%，肩部基本没有改善，因为这类动作的力矩以惯性为主。

## 文件夹说明

```
├── models/stl/                  全部结构件 STL（打印用）
├── images/                      README 配图
└── firmware/Exoskeleton_F446/   STM32CubeMX + CMake 工程
    ├── Core/                    CubeMX 生成代码 + 板级驱动（CAN、串口 DMA、HX711、停止输入）
    ├── App/
    │   ├── devices/             电机与传感器协议（C620、GDS68、HX711）
    │   ├── control/             关节状态、重力补偿、动作放大、力助力、安全监督
    │   └── application/         主循环、命令行、输出网关、跟随助力会话与参数（s5_site.c）
    ├── Drivers/                 ST HAL / CMSIS（第三方）
    ├── third_party/             LwRB 环形缓冲、CLIP 命令解析（第三方）
    ├── tests/host/              主机单元测试
    ├── tests/live_monitor/      上机实时监视窗口与出图脚本
    ├── sim/mujoco_arm/          MuJoCo 仿真（模型、软件在环桥接、实验脚本）
    ├── Exoskeleton_F446.ioc     CubeMX 外设配置
    └── CMakeLists.txt           固件构建与助力参数选项
```

## 复刻步骤

### 1. 硬件清单

| 部件 | 型号 | 数量 |
|---|---|---|
| 主控板 | ST NUCLEO-F446RE | 1 |
| 肩关节电机 | GIM6010-8（带 GDS68 驱动） | 1 |
| 肘关节电机 / 电调 | RoboMaster M3508（不带减速箱）+ C620 | 1 套 |
| CAN 收发模块 | SN65HVD230（3.3 V） | 2 |
| 力传感器（可选） | 5 kg 直梁称重传感器 + HX711 模块 | 1 套 |
| 动力电源 | 24 V / 10 A 开关电源（如 S-250-24） | 1 |
| 结构件 | `models/stl/` 全部零件 | 15 件，见下节 |
| 其他 | 直径 14 mm 竖杆、臂箍磁铁、螺丝、绑带 | 按实物配 |

### 2. 打印结构件

`models/stl/` 是 Fusion 360 最终装配导出的全部自制零件，与仿真模型使用的是同一套文件。每个零件**打印 1 件，共 15 件**。材料 ABS，100% 填充。

| 文件 | 零件 | 位置 | 数量 |
|---|---|---|---|
| `01b_stand_clamp.stl` | 台架杆夹持座，固定在竖杆上 | 台架 | 1 |
| `01a_passive_rotary_base.stl` | 台架杆上端转盘，相对 01b 可转 180° | 台架 | 1 |
| `02e_shoulder_motor_mount.stl` | 肩电机固定座，装在 01a 上 | 肩 | 1 |
| `02c_shoulder_driven_rotor.stl` | 肩关节圆柱件，由肩电机直接驱动 | 肩 | 1 |
| `02d_shoulder_output_link.stl` | 肩输出连杆 | 肩 | 1 |
| `02b_upper_arm_beam.stl` | 上臂杆，与 02c 圆孔固定连接 | 上臂 | 1 |
| `04_upper_arm_adjustment_rail.stl` | 上臂调节轨，用于调节臂长 | 上臂 | 1 |
| `03_upper_arm_magnetic_interface.stl` | 上臂磁吸接口，固定在 04 上 | 上臂 | 1 |
| `03c_upper_arm_cuff.stl` | 上臂磁吸臂箍（可拆） | 上臂 | 1 |
| `05d_elbow_motor_mount.stl` | 肘电机固定盘，连接 02b | 肘 | 1 |
| `05c_elbow_fixed_output_disc.stl` | 肘输出转盘，与 05d 固定 | 肘 | 1 |
| `05a_elbow_driven_fork.stl` | 肘关节叉形座与输出转子盘，由肘电机直接驱动 | 肘 | 1 |
| `06_triple_head_link.stl` | 三头链节，与 05a 圆孔连接 | 前臂 | 1 |
| `08b_forearm_magnetic_interface.stl` | 前臂磁吸接口 | 前臂 | 1 |
| `08a_forearm_cuff.stl` | 前臂末端臂箍 | 前臂 | 1 |

电机外形模型（GIM6010-8、M3508）只在仿真里使用，在 `sim/mujoco_arm/model/orthoease/assets/`，不需要打印。

### 3. 接线

| 信号 | NUCLEO 引脚 | 去向 |
|---|---|---|
| CAN1 TX / RX | PB9 / PB8 | CAN 模块 1 → GDS68（肩），独立总线 |
| CAN2 TX / RX | PB13 / PB12 | CAN 模块 2 → C620（肘），独立总线 |
| HX711 SCK / DOUT | PC3 / PC2 | HX711，3.3 V 供电 |
| 3.3 V | CN7-16 | 两个 CAN 模块与 HX711 |
| 串口 | USART2（板载 ST-LINK 虚拟串口） | 电脑 USB |

- 两条 CAN 总线不要合并，每条两端都要有 120 Ω 终端电阻。
- 24 V 动力分别接到 GDS68 和 C620；电机回流直接回电源 0 V，不经过开发板。
- 动力 0 V 和逻辑 GND 用一根专门的线连接，作为共地参考。
- 建议在 24 V 回路串一个急停开关。

### 4. 编译与烧录固件

工具：CMake ≥ 3.22、Ninja、Arm GNU Toolchain（arm-none-eabi-gcc 13）；STM32CubeProgrammer 或 ST-LINK 用于烧录。

Ninja 和 arm-none-eabi-gcc 需要在 PATH 里。如果不想改系统 PATH，可以把 `CMakeUserPresets.example.json` 复制成 `CMakeUserPresets.json`，填入本机路径，然后把下面的 `Debug` 换成 `WindowsDebug` 或 `MacDebug`。

```sh
cd firmware/Exoskeleton_F446
cmake --preset Debug -B build/follow \
      -DS5_R5_DUAL_FOLLOW=ON \
      -DS5_R5_ELBOW_SUPPORT_SIGN=1 \
      -DS5_R5_ELBOW_SUPPORT_MA=10000
cmake --build build/follow
```

- 生成的 `build/follow/Exoskeleton_F446.elf` 用 CubeProgrammer 烧录。
- `ELBOW_SUPPORT_SIGN` 取 `1` 还是 `-1` 取决于肘部电机的安装方向。第一次上电前要先确认：正向电流应该让肘部屈曲。
- 其余助力参数（肩部增益、上限、Amplify 增量、力助力开关等）都是 CMake 选项，说明见 `CMakeLists.txt`。
- 不加 `S5_R5_DUAL_FOLLOW` 时，编译出的是只读不输出的固件，可以先用它检查接线和 CAN 通信。

### 5. 上机运行

1. 串口终端连接 ST-LINK 虚拟串口（115200 8N1），先用 `status`、`canstatus`、`shoulder`、`elbowfeedback` 确认两个关节的反馈都正常。
2. 把手臂放在两个关节的 0° 标记处，发送 `followprepare`，等状态变为就绪。
3. `followstart` 开始助力，`followstop` 停止。停止前要先托住手臂：输出会按斜率释放到零。
4. 也可以用实时窗口操作，需要先 `pip install pyserial`：
   ```sh
   python tests/live_monitor/s5_live_window.py --port COM10
   ```

### 6. 主机单元测试

```sh
cd firmware/Exoskeleton_F446
python tests/run_host_tests.py      # 125 个用例
python tests/check_generated.py     # 检查 CubeMX 重新生成后的配置
```

Windows 需要 Visual Studio C++ Build Tools；macOS / Linux 使用系统自带的 cc。

### 7. 仿真

```sh
cd firmware/Exoskeleton_F446
python -m venv build/sim-venv
build/sim-venv/bin/pip install -r sim/mujoco_arm/requirements.txt     # Windows: build\sim-venv\Scripts\
build/sim-venv/bin/python sim/mujoco_arm/scripts/build_bridge.py     # 把固件控制代码编成动态库
build/sim-venv/bin/python sim/mujoco_arm/scripts/check_static.py     # 场景与力学检查
build/sim-venv/bin/python sim/mujoco_arm/scripts/report_muscle_all.py # 静态 + 快速动作实验
build/sim-venv/bin/python sim/mujoco_arm/scripts/workspace_scan.py    # 工作空间扫描
```

仿真物理参数集中在 `sim/mujoco_arm/model/params.json`，每一项都标注了来源和可信度。支持 Windows 和 macOS。

## 当前状态

- 早期版本的双关节跟随助力已在台架上运行过；**当前默认参数（肩上限 300 mNm、肘 10 A、Amplify、10 ms 输出周期）只在仿真中验证过，还没有上机实测。**
- 肩部上限调到 300 mNm 以后，停止释放用的时间会超过 2 s 的时间预算；超时后由输出网关直接撤掉输出。
- 所有省力数字都来自仿真和模型假设，不是人体实验结果。
- 本项目是研究原型，不是医疗器械，不能用于真实手术。

## 参考

- **[ExoKit](https://github.com/HCI-Lab-Saarland/ExoKit)（主要参考）**
  - 机械结构：部分框架参考 ExoKit，主要是两个电机之间的连接杆件，以及电机的基本安装布置。在此基础上，我们按自己选用的电机（GIM6010-8、M3508）重新设计了电机座和关节连接件，末端（臂箍及其接口）按磁吸快拆功能重新设计。
  - 系统架构：部分系统设计参考 ExoKit，包括按关节划分功能对象，以及动作放大（Amplify）的触发逻辑。
- 程序：CAN 与电机驱动分层参考 [BetaRobot](https://github.com/itgz123/BetaRobot)；重力补偿参考 [GALAXEA-A1Z](https://github.com/userguide-galaxea/GALAXEA-A1Z)。
- 使用的开源库与工具：STM32CubeF4 HAL、[LwRB](https://github.com/MaJerle/lwrb)、[CLIP](https://github.com/marcinbor85/clip)、[MuJoCo](https://github.com/google-deepmind/mujoco)、[MyoSim](https://github.com/MyoHub/myo_sim)。

## 许可证

本项目自有代码和模型采用 [MIT](LICENSE) 许可证；`Drivers/` 和 `third_party/` 下的第三方代码保留各自的许可证。
