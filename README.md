<p align="center"><img src="pictures/banner.svg" alt="CAI, Collision Awareness Indicator. CAI can see it before it happens." width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Award-Best%20Idea%20%2F%20Technical%20Product-FAD60A?labelColor=0E1B2B" alt="Award: Best Idea %2F Technical Product">
  <img src="https://img.shields.io/badge/Hardware-ESP32--S3%20%7C%20LiDAR-FAD60A?labelColor=0E1B2B" alt="Hardware: ESP32--S3 %7C LiDAR">
  <img src="https://img.shields.io/badge/Vision-YOLOv8%20%7C%20ByteTrack-FAD60A?labelColor=0E1B2B" alt="Vision: YOLOv8 %7C ByteTrack">
  <img src="https://img.shields.io/badge/Simulator-JavaScript%20%7C%20Pygame-FAD60A?labelColor=0E1B2B" alt="Simulator: JavaScript and Pygame">
</p>

**CAI is a roadside warning device. It spots a cyclist or scooter heading for a collision with a turning car and lights up the crossing before it happens.**

A driver turning right often misses a cyclist coming up beside them. Both can have a green light. This is called a right hook, and it is the situation CAI was designed for.

> **A student demo project.** Four of us built CAI in spring 2026 for the *Startup!* course of Turku University of Applied Sciences and the University of Turku. The goal was to learn by doing, both how a startup works and how to turn an idea into a working prototype. It is not a product and must not be used for real road safety.
>
> CAI won the jury's award for **best idea / technical product** at the final pitch on 25 March 2026.

| The prototype | The browser simulator |
|---|---|
| <img src="pictures/demo.gif" alt="The prototype box is opened and its warning lights switch on" width="260"> | <img src="pictures/simulator.gif" alt="CAI detects a scooter, lights up the crossing and the car brakes" width="480"> |

## Contributors

<table>
  <tr>
    <td align="center" width="220"><a href="https://github.com/Sairanyx"><img src="https://github.com/Sairanyx.png?size=200" width="100" alt="Eduard Rednic"><br><b>Eduard Rednic</b></a><br>Camera detection, simulators, landing page</td>
    <td align="center" width="220"><a href="https://github.com/jamartinot"><img src="https://github.com/jamartinot.png?size=200" width="100" alt="Jair Marttila"><br><b>Jair Marttila</b></a><br>Prototype lead, electronics, firmware</td>
  </tr>
</table>

With **Ruwan Fernando** (research and interviews) and **Aziz Ullah** (3D and concept design). See [Team](#team) for who did what.

## How it works

![Three steps from our pitch: detects with a camera feed, predicts collision risk, warns by lighting the crossing and making a sound](pictures/how_it_works.png)

That is the idea we pitched, and everything in this repository is part of it. We were learning as we went: how to find a real problem, talk to customers, build a prototype, test the technology and present it all as a startup. Each part answered a different question along the way:

| Part | What it let us test | Made with |
|---|---|---|
| [**LiDAR pole**](main) | Can a small device sense danger and warn people with real lights? | ESP32-S3, TF-Mini Plus, ESP-IDF, C |
| [**Camera detection**](camera) | Can AI follow cyclists and predict where they are heading? | Python, YOLOv8, ByteTrack, OpenCV |
| [**Browser simulator**](https://sairanyx.github.io/cai-collision-warning/) | Can we show anyone the problem and our solution in a few seconds? | HTML, CSS, JavaScript |
| [**Pygame simulator**](simulator) | Can an AI driver learn when to brake in the same situation? | Pygame, Gymnasium, PPO |

Together they make up the CAI prototype. The next step would have been to join the camera and the warning lights in one device. There are also [3D concept models](concept) of the device on a traffic light pole, for [OpenSCAD](https://openscad.org/), and the [pitch presentation](https://prezi.com/view/KKK2Usd1erZSGRLbJ95g/) on Prezi.

## The simulator

A car and a cyclist approach the same crossing, both with a green light. The speeds are the same in both runs: first with CAI off, then with CAI on.

![With CAI off the turning car hits the cyclist. With CAI on the crossing lights up, the car brakes and the collision is prevented](pictures/simulator_off_on.gif)

**[Try it in your browser](https://sairanyx.github.io/cai-collision-warning/)**, with nothing to install. Choose the speeds, pick a bike or a scooter and switch CAI on or off.

<details>
<summary><b>The Pygame version, for reinforcement learning</b></summary>

Before the browser simulator there was a Python one. You drive the car and decide when to brake. It is also a Gymnasium environment, so an agent can learn to do the same. The details are in the [simulator notes](simulator/README.md).

```bash
cd simulator
pip install -r requirements.txt
python sim.py --car-speed 32 --bike-speed 34   # play it yourself
python train_agent.py                          # train an agent
python train_agent.py --eval                   # watch the agent
```

Space brakes, Enter keeps going, R restarts and Q quits. No trained model is included.

</details>

## Camera detection with YOLO

The pole only measures distance, so we also tested what a camera could do. YOLOv8 finds the people and bikes, ByteTrack follows each one, and the script draws a line to where they will be two seconds later.

<p align="center"><img src="pictures/yolo_test.gif" alt="Cyclists on a crossing with a box, an ID and a predicted path drawn on each one" width="480"></p>

This is a real test run on a video of a crossing, from 21 February 2026. It worked well enough to follow several cyclists at once and show where each one was heading. The warning zones were not set up for this video, so it shows tracking and prediction but no warning. Speeds (`v`) are in pixels per second.

<sub>Test footage: St. Petersburg Police Department, Florida.</sub>

## The LiDAR pole

Jair Marttila led the hardware and firmware. Eduard Rednic helped with the prototype and wrote some of the C code. The [full build notes](main/README.md) are in Jair's own words.

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#0E1B2B','primaryTextColor':'#FAD60A','primaryBorderColor':'#FAD60A','lineColor':'#C9A800','edgeLabelBackground':'#183055','tertiaryTextColor':'#F4F0E8'}}}%%
flowchart LR
  L["TF-Mini Plus<br/>LiDAR"] --> E["ESP32-S3<br/>10 checks a second"]
  E --> N["Within 50 cm"]
  E --> T["Collision in<br/>under 2 seconds"]
  N --> W["Warning on"]
  T --> W
  W --> F["Floodlight"]
  W --> S["Blinking LED strip"]
```

- **Time to collision:** distance divided by approach speed. Under 2 seconds is danger.
- **Very close:** anything within 50 cm also triggers it, for up to 3 seconds, so a parked object doesn't keep the light on.
- **Range:** it ignores everything beyond 6 m.
- **Bad readings:** jumps faster than 30 km/h are treated as sensor errors.
- **No flicker:** the warning stays on until 4 seconds after the danger has passed.

This is what it looks like over USB:

```
Distance: 55 cm
TTC DANGER! Dist: 49 cm, Speed: 39 cm/s
TTC DANGER! Dist: 130 cm, Speed: 156 cm/s
TTC DANGER! Dist: 107 cm, Speed: 224 cm/s
```

### Hardware

| Part | Job |
|---|---|
| ESP32-S3 board | Reads the sensor and makes the decision |
| TF-Mini Plus LiDAR | Measures the distance |
| 100 W COB LED with step-up driver, heatsink and fan | Floodlight, run at about 60% |
| 5 V LED strip | Blinking warning |
| Two 5 V relays | Switch the two lights |
| Four 21700 cells in series with a BMS | Power |
| USB-C step-down module | 5 V for the electronics |

| Signal | ESP32 pin |
|---|---|
| LiDAR UART TX / RX | GPIO 12 / 13 |
| Blinking LED strip relay | GPIO 5 |
| Floodlight relay | GPIO 6 |

### The build

| Inside the box | LiDAR and LED strip |
|---|---|
| ![Battery, relays, breadboard and ESP32 inside the box](pictures/inside.jpg) | ![LiDAR sensor and LED strip on the side of the box](pictures/lidar.jpg) |
| An old filament box holds everything. Cardboard is easy to work with, and hot glue keeps the connections in place for field tests. | The LiDAR needs a clear line of sight, so it looks out through an opening in the side. |

| ESP32-S3 | 100 W floodlight | Power switch |
|---|---|---|
| ![ESP32-S3 on the breadboard](pictures/esp32.jpg) | ![LED set into the box](pictures/floodlight.jpg) | ![Power switch on the box](pictures/switch.jpg) |
| Reads the sensor and controls both lights. | The heatsink, fan and step-up driver sit inside. | Rated for 6 A, one reason the LED runs at about 60%. |

**Heat test.** Under continuous load the LED reached **126 °C**. That is fine for short demos at 60%, but a permanent version needs a larger heatsink or better active cooling.

| | |
|---|---|
| ![Thermal image with a maximum of 81.9 °C](pictures/thermal_fan.jpg) | ![Thermal image with a maximum of 125.8 °C](pictures/thermal_led.jpg) |

<details>
<summary><b>Wiring diagram</b></summary>

![Hand-drawn wiring of the ESP32, LiDAR, relays, lights and battery](pictures/wiring_diagram.jpg)

</details>

## Run it

### LiDAR pole

You need [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/get-started/). From the main folder:

```bash
idf.py set-target esp32s3
idf.py build
idf.py -p <PORT> flash monitor
```

The firmware is one file, [main/blink_example_main.c](main/blink_example_main.c). It started from Espressif's blink example, hence the name.

To see the distance as a live graph, close the monitor, set `COM_PORT` in [main/serial_plotter.py](main/serial_plotter.py), then:

```bash
pip install pyqtgraph pyserial pyqt5
python main/serial_plotter.py
```

### Camera detection

```bash
cd camera
pip install -r requirements.txt
python cai_collision_predictions.py
```

It uses your webcam and downloads the YOLO model on the first run. Press `q` to quit.

- [cai_collision_predictions.py](camera/cai_collision_predictions.py) predicts two seconds ahead and warns if the path enters the conflict zone within 1.5 seconds.
- [cai_detect_track_warn.py](camera/cai_detect_track_warn.py) is the simpler first version. It warns about anything fast inside the approach zone.

The zones are set by hand for a 1280×720 picture, so edit them at the top of each file to match your camera. Speeds are in pixels per second and use the computer's clock, so they are only right for live video.

## What we learned

- **Test the problem before the product.** We interviewed more than 20 cyclists, drivers and pedestrians. Two bus drivers brought up the right-hook blind spot without being asked.
- **The user is not always the customer.** Cyclists and drivers would benefit, but a city or an insurance company would pay.
- **Build on what exists.** An industry expert told us how slow and costly approval is, so the idea changed from a new pole to a device on existing traffic lights.
- **A rough demo beats a polished plan.** A cardboard box with real lights said more than slides could.

## Team

| | |
|---|---|
| **Eduard Rednic** | Camera detection, simulators, landing page, logo and pitch. Also helped with the prototype and some of the C firmware |
| **Jair Marttila** | Prototype lead: electronics, firmware and hardware documentation ([original repository](https://github.com/jamartinot/bicycle-collision-radar-pole)) |
| **Ruwan Fernando** | Research and interviews |
| **Aziz Ullah** | 3D and concept design, interviews |

## Licence

Copyright 2026 the CAI team. **All rights reserved.** You are welcome to look around and try the simulator, but please ask before using our code, designs, name or logo. See [LICENSE](LICENSE).

The exception is the [camera](camera) folder, which is under [AGPL-3.0](camera/LICENSE) because it builds on Ultralytics YOLO.

---

Part of my portfolio. More projects and my studies: [journey-to-ai-robotics](https://github.com/Sairanyx/journey-to-ai-robotics)
