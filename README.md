# OrthoEase: Upper-Limb Assistive Exoskeleton for Surgery (Bench Prototype)

An upper-limb exoskeleton prototype mounted at the edge of the operating table, designed to relieve the shoulder and elbow load on surgeons who keep their arms raised and elbows flexed for long periods. The repository contains all 3D-printed structural parts, the STM32 control firmware, host unit tests and the MuJoCo simulation used for validation.

![Simulation scene: shoulder joint and strap, elbow joint, stand clamp](images/sim_scene.png)

## What We Built

**Mechanical structure**
- Two active degrees of freedom: shoulder flexion (GIM6010-8 joint motor with GDS68 driver, 8:1) and elbow flexion (M3508 brushless motor + C620 ESC); a passive turntable sits below the shoulder.
- The whole device is fixed to the table edge by a stand pole and clamp, so its weight does not rest on the user. The upper arm and forearm both use magnetic quick-release cuffs, and the upper-arm adjustment rail fits different arm lengths.
- All 15 structural parts were designed in Fusion 360 and 3D-printed in ABS, one of each; the STL files are in [`models/stl/`](models/stl).

**Control firmware** (STM32F446, bare-metal main loop)
- Two CAN buses, one per joint: the shoulder GDS68 on CAN1 and the elbow C620 on CAN2; encoder feedback decoding, freshness checks and multi-turn angle conversion.
- **Follow-assist mode (FOLLOW)**, made of three superimposed parts:
  - posture-dependent shoulder gravity compensation;
  - posture-dependent elbow gravity compensation;
  - movement amplification (Amplify): once raising or elbow-flexing speed is detected, a bounded increment is added instantly.
  - Optional: interaction-force assist triggered by an HX711 load cell.
- **Safety supervision**: joint range, soft speed limits (pause assistance) and hard speed limits (latch a fault), feedback timeouts, CAN transmit fault detection; on stop the output is ramped down to zero. All motor output goes through a single output gateway.
- Serial command line (ST-LINK virtual COM port, 115200 8N1) to query status, start/stop assistance and read the force sensor.

**Testing**
- 125 host unit tests: the real firmware sources run on a PC against a mocked HAL (Windows MSVC / macOS clang / Linux gcc, with ASan/UBSan).
- Live monitor window: during hardware runs it shows angle, assist output and interaction-force curves at the same time, records the data and exports paper figures.

**Simulation validation** (MuJoCo 3.16 + MyoSim human arm model)
- The exoskeleton model uses this project's STL files directly; the control output comes from **a shared library compiled from the real firmware code** (software-in-the-loop), not from a re-implementation of the control algorithm.
- Three conditions are compared: bare arm, worn unpowered, and worn with assistance. Scenarios include static holds in three surgical postures, two fast movements, and a workspace scan over shoulder 5–60° × elbow 30–110°.

![Simulation results](images/sim_results.png)

Simulation results (all under model assumptions, not benchmarked against hardware):
- Static holds: compared with worn unpowered, shoulder torque drops by 13–20% and anterior deltoid activation by 12–20%;
- Compared with the bare arm, the benefit is about 3%, mainly offsetting the exoskeleton's own weight;
- Fast movements: elbow peak torque drops by 6.4%; the shoulder shows almost no improvement, because torque in these movements is dominated by inertia.

## Folder Layout

```
├── models/stl/                  STL of all structural parts (for printing)
├── images/                      README figures
└── firmware/Exoskeleton_F446/   STM32CubeMX + CMake project
    ├── Core/                    CubeMX-generated code + board drivers (CAN, UART DMA, HX711, stop input)
    ├── App/
    │   ├── devices/             Motor and sensor protocols (C620, GDS68, HX711)
    │   ├── control/             Joint state, gravity compensation, movement amplification, force assist, safety supervision
    │   └── application/         Main loop, command line, output gateway, follow-assist session and parameters (s5_site.c)
    ├── Drivers/                 ST HAL / CMSIS (third party)
    ├── third_party/             LwRB ring buffer, CLIP command parser (third party)
    ├── tests/host/              Host unit tests
    ├── tests/live_monitor/      Live monitor window and figure scripts for hardware runs
    ├── sim/mujoco_arm/          MuJoCo simulation (model, software-in-the-loop bridge, experiment scripts)
    ├── Exoskeleton_F446.ioc     CubeMX peripheral configuration
    └── CMakeLists.txt           Firmware build and assist parameter options
```

## How to Reproduce

### 1. Bill of Materials

| Part | Model | Qty |
|---|---|---|
| Controller board | ST NUCLEO-F446RE | 1 |
| Shoulder joint motor | GIM6010-8 (with GDS68 driver) | 1 |
| Elbow joint motor / ESC | RoboMaster M3508 (without gearbox) + C620 | 1 set |
| CAN transceiver module | SN65HVD230 (3.3 V) | 2 |
| Force sensor (optional) | 5 kg straight-beam load cell + HX711 module | 1 set |
| Power supply | 24 V / 10 A switching supply (e.g. S-250-24) | 1 |
| Structural parts | All parts in `models/stl/` | 15, see next section |
| Other | 14 mm diameter stand pole, cuff magnets, screws, straps | As needed |

### 2. Printed Parts

`models/stl/` contains every custom part exported from the final Fusion 360 assembly; the simulation model uses the same files. **Print one of each, 15 parts in total.** Material: ABS, 100% infill.

| File | Part | Location | Qty |
|---|---|---|---|
| `01b_stand_clamp.stl` | Stand pole clamp, fixed on the pole | Stand | 1 |
| `01a_passive_rotary_base.stl` | Turntable on top of the stand pole, rotates 180° relative to 01b | Stand | 1 |
| `02e_shoulder_motor_mount.stl` | Shoulder motor mount, attached to 01a | Shoulder | 1 |
| `02c_shoulder_driven_rotor.stl` | Shoulder joint cylinder, driven directly by the shoulder motor | Shoulder | 1 |
| `02d_shoulder_output_link.stl` | Shoulder output link | Shoulder | 1 |
| `02b_upper_arm_beam.stl` | Upper-arm beam, fixed to 02c through the round hole | Upper arm | 1 |
| `04_upper_arm_adjustment_rail.stl` | Upper-arm adjustment rail, for adjusting arm length | Upper arm | 1 |
| `03_upper_arm_magnetic_interface.stl` | Upper-arm magnetic interface, fixed on 04 | Upper arm | 1 |
| `03c_upper_arm_cuff.stl` | Upper-arm magnetic cuff (detachable) | Upper arm | 1 |
| `05d_elbow_motor_mount.stl` | Elbow motor mounting plate, connected to 02b | Elbow | 1 |
| `05c_elbow_fixed_output_disc.stl` | Elbow output disc, fixed to 05d | Elbow | 1 |
| `05a_elbow_driven_fork.stl` | Elbow fork and output rotor plate, driven directly by the elbow motor | Elbow | 1 |
| `06_triple_head_link.stl` | Three-head link, connected to 05a through the round hole | Forearm | 1 |
| `08b_forearm_magnetic_interface.stl` | Forearm magnetic interface | Forearm | 1 |
| `08a_forearm_cuff.stl` | Forearm end cuff | Forearm | 1 |

The motor shape models (GIM6010-8, M3508) are used only in the simulation, live in `sim/mujoco_arm/model/orthoease/assets/`, and do not need to be printed.

### 3. Wiring

| Signal | NUCLEO pin | Goes to |
|---|---|---|
| CAN1 TX / RX | PB9 / PB8 | CAN module 1 → GDS68 (shoulder), separate bus |
| CAN2 TX / RX | PB13 / PB12 | CAN module 2 → C620 (elbow), separate bus |
| HX711 SCK / DOUT | PC3 / PC2 | HX711, 3.3 V supply |
| 3.3 V | CN7-16 | Both CAN modules and the HX711 |
| Serial | USART2 (on-board ST-LINK virtual COM port) | PC USB |

- Do not merge the two CAN buses; each needs a 120 Ω termination resistor at both ends.
- Run 24 V power separately to the GDS68 and the C620; motor return current goes straight back to the supply 0 V, not through the development board.
- Connect power 0 V and logic GND with one dedicated wire as the common ground reference.
- An emergency-stop switch in series with the 24 V circuit is recommended.

### 4. Build and Flash the Firmware

Tools: CMake ≥ 3.22, Ninja, Arm GNU Toolchain (arm-none-eabi-gcc 13); STM32CubeProgrammer or ST-LINK for flashing.

Ninja and arm-none-eabi-gcc must be on PATH. If you prefer not to change the system PATH, copy `CMakeUserPresets.example.json` to `CMakeUserPresets.json`, fill in the local paths, and replace `Debug` below with `WindowsDebug` or `MacDebug`.

```sh
cd firmware/Exoskeleton_F446
cmake --preset Debug -B build/follow \
      -DS5_R5_DUAL_FOLLOW=ON \
      -DS5_R5_ELBOW_SUPPORT_SIGN=1 \
      -DS5_R5_ELBOW_SUPPORT_MA=10000
cmake --build build/follow
```

- Flash the generated `build/follow/Exoskeleton_F446.elf` with CubeProgrammer.
- Whether `ELBOW_SUPPORT_SIGN` is `1` or `-1` depends on how the elbow motor is mounted. Check this before the first power-up: positive current should flex the elbow.
- The other assist parameters (shoulder gain, cap, Amplify increment, force-assist switch, etc.) are CMake options, documented in `CMakeLists.txt`.
- Without `S5_R5_DUAL_FOLLOW` the build is a read-only firmware with no motor output; use it first to check wiring and CAN communication.

### 5. Running on Hardware

1. Connect a serial terminal to the ST-LINK virtual COM port (115200 8N1). First use `status`, `canstatus`, `shoulder` and `elbowfeedback` to confirm that feedback from both joints is normal.
2. Place the arm at the 0° marks of both joints, send `followprepare`, and wait until the status shows ready.
3. `followstart` starts assistance and `followstop` stops it. Support the arm before stopping: the output ramps down to zero.
4. You can also operate through the live window, which needs `pip install pyserial` first:
   ```sh
   python tests/live_monitor/s5_live_window.py --port COM10
   ```

### 6. Host Unit Tests

```sh
cd firmware/Exoskeleton_F446
python tests/run_host_tests.py      # 125 cases
python tests/check_generated.py     # checks the configuration after CubeMX regeneration
```

Windows needs Visual Studio C++ Build Tools; macOS / Linux use the system cc.

### 7. Simulation

```sh
cd firmware/Exoskeleton_F446
python -m venv build/sim-venv
build/sim-venv/bin/pip install -r sim/mujoco_arm/requirements.txt     # Windows: build\sim-venv\Scripts\
build/sim-venv/bin/python sim/mujoco_arm/scripts/build_bridge.py     # compile the firmware control code into a shared library
build/sim-venv/bin/python sim/mujoco_arm/scripts/check_static.py     # scene and mechanics checks
build/sim-venv/bin/python sim/mujoco_arm/scripts/report_muscle_all.py # static + fast-movement experiments
build/sim-venv/bin/python sim/mujoco_arm/scripts/workspace_scan.py    # workspace scan
```

The simulation's physical parameters are collected in `sim/mujoco_arm/model/params.json`; each entry records its source and confidence. Windows and macOS are supported.

## Current Status

- An earlier version of the two-joint follow assist has run on the bench; **the current default parameters (shoulder cap 300 mNm, elbow 10 A, Amplify, 10 ms output period) have been validated only in simulation and not yet tested on hardware.**
- With the shoulder cap raised to 300 mNm, the release ramp on stop takes longer than the 2 s time budget; on timeout the output gateway withdraws the output directly.
- All effort-reduction figures come from simulation and model assumptions, not from human-subject experiments.
- This is a research prototype, not a medical device, and must not be used in real surgery.

## References

- **[ExoKit](https://github.com/HCI-Lab-Saarland/ExoKit) (main reference)**
  - Mechanical structure: part of the framework follows ExoKit, mainly the linkage between the two motors and the basic motor mounting layout. On this basis we redesigned the motor mounts and joint connectors for our own motors (GIM6010-8, M3508), and redesigned the end effectors (cuffs and their interfaces) for magnetic quick release.
  - System architecture: part of the system design follows ExoKit, including the per-joint division of functional objects and the trigger logic of movement amplification (Amplify).
- Firmware: the CAN and motor-driver layering follows [BetaRobot](https://github.com/itgz123/BetaRobot); gravity compensation follows [GALAXEA-A1Z](https://github.com/userguide-galaxea/GALAXEA-A1Z).
- Open-source libraries and tools used: STM32CubeF4 HAL, [LwRB](https://github.com/MaJerle/lwrb), [CLIP](https://github.com/marcinbor85/clip), [MuJoCo](https://github.com/google-deepmind/mujoco), [MyoSim](https://github.com/MyoHub/myo_sim).

## License

This project's own code and models are released under the [MIT](LICENSE) license; third-party code under `Drivers/` and `third_party/` keeps its own license.
