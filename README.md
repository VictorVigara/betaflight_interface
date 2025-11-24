# Betaflight MSP Interface for Drones

A Python interface for communicating with Betaflight flight controllers via the MultiWii Serial Protocol (MSP). Designed for real-time control loops and sensor data acquisition on drones.

## Table of Contents

- [Hardware Requirements](#hardware-requirements)
- [Betaflight Configuration](#betaflight-configuration)
- [Raspberry Pi Setup](#raspberry-pi-setup)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Usage Guide](#usage-guide)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Performance Tuning](#performance-tuning)
- [Troubleshooting](#troubleshooting)
- [Safety Notes](#safety-notes)

## Hardware Requirements

### Required Components
- Betaflight flight controller (tested with Betaflight 4.5.2 on Kakute H7 / Kakute H7 Mini)
- Computer (tested on Pi Zero, and msi laptop)
- FC to computer connection: USB-A (computer) to USB-C (FC) / or / UART direct connection (raspberry)

### Installation
The picture below shows the wiring diagram for connecting a Raspberry Pi Zero 2W (onboard computer), and a RXS-R receiver (with ACCESS protocol) to a Kakute H7 Mini. 

![Ports](data/wiring.png)

## Betaflight Configuration

### 0. RC Receiver binding
To bind the RXS-R receiver with an RC you need to follow the following steps: 
1. Create a new model in your flight controller. 
2. Go to Model Setup page, and set Internal RF configuration to ACCESS (Check that the RXS-R receiver has the ACCESS firmware and not the ACCST, otherwise these steps will not work).
3. Set 16 channels. ACCESS supports up to 24 channels, but lower number of channel has less latency. 
4. Receiver number. If you have several models defined in your RC, be sure that each model has a different receiver number. 
5. In the module section, select Register. 
6. Now hold down the F/S button (bind button) on your receiver, then power it on. Your receiver name should appear in “RX Name” on the screen. Press the “Enter” key on the radio to complete the registration process, followed by a message “Registration OK”. You can now power down the receiver.
7. Next to “Receiver 1”,  select “Bind”. Now power your receiver, the name should appear on the screen. Select this receiver to complete the process and the system will confirm with message “Bind successful”. You do no need to press the “F/S” button to bind in ACCESS mode.
8. Finally, set Failsafe to No pulse: receiver produces no pulses on all channels on loss of signal

### 1. Enable MSP on communication port

Connect to Betaflight Configurator and configure the communication port:

1. Go to **Ports** tab
2. Find the **USB VCP / UART** desired port (In the Figure below UART4)
3. Enable **MSP** in the configuration column
4. Set baud rate to **115200**
5. Save and reboot

![Ports](data/ports.png)


### 2. Enable MSP Override (Critical for Control)

To allow external control via MSP:

1. Go to **CLI** tab
2. Execute the following commands: 
```bash
set msp_override_channels_mask = 47
save
get msp_override_channels_mask
```
![CLI](data/cli.png)

The MSP OVERRIDE mode in Betaflight enables the autopilot (Raspberry Pi) to override specific AUX values, granting it direct control of the drone. When activated, this mode allows the autopilot to adjust parameters such as ROLL, PITCH, YAW, THROTTLE, and AUX values. In this setup, we are using MSP OVERRIDE to manage the drone’s direction, speed, overall flight, and to trigger the servo module linked to SERVO1 (AUX2).

The msp_override_channels_mask variable in Betaflight determines which transmitter (radio controller) channels will be overridden by the autopilot. In our scenario, channels are reserved for ROLL, PITCH, YAW, and THROTTLE for flight control, and AUX2 for activating SERVO1 to be able to release the bomb when necessary.

It’s important to note that the mask logic follows a reversed bit-order. For clarity, refer to the diagram below, which explains how the mask value was calculated as 47 (0x00101111) and why these channels were selected.

![msp override](data/msp_override.png)


**⚠️ WARNING**: MSP Override allows external control of your drone. Only enable this when you're ready to test control commands.

### 3. Set up MSP Override mode
Before setting up the MSP mode (which enables autonomy), we have to set up manual control modes from the RC. The following picture shows the configuration of Arm (AUX1), and Angle flight mode (AUX2).

![flight modes](data/modes.png)


To decide with the remote controller wether the drone should be in manual or autonomous (MSP) mode, we have to define the MSP Override mode in the modes tab and assign it to an RC Aux channel. Open the modes tabs, and set up the MSP Override mode to be controlled with the AUX3. 

![msp mode](data/modes_msp.png)

By following this configuration, the drone will be able to fly once it is armed. Keep MSP AUX channel off when you want to fly manual. If you want to control the drone in autonomous mode, switch on the MSP AUX switch. 

## Raspberry Pi Setup

### 1. Install Raspberry Pi OS

1. Use Raspberry Pi Imager to flash Ubuntu 22 Server
2. Enable SSH during setup (for remote access)
3. Set up a known wifi connection toaccess ssh when turning on
4. Boot the Pi and connect via SSH or directly

To set up eduroam wifi follow the next steps: 

Here's the netplan configuration for eduroam:
```bash
sudo nano /etc/netplan/50-cloud-init.yaml
```

Replace the contents with:
```
yamlnetwork:
    version: 2
    renderer: networkd
    wifis:
        wlan0:
            access-points:
                eduroam:
                    auth:
                        key-management: eap
                        method: peap
                        anonymous-identity: "anonymous@dtu.dk"
                        identity: "username@dtu.dk"
                        password: "password"
                        ca-certificate: /home/rp1/cert.pem
                        phase2-auth: MSCHAPV2
            dhcp4: true
            dhcp4-overrides:
                use-dns: false
            nameservers:
                addresses: [8.8.8.8, 8.8.4.4]
            optional: true
```

Save and exit (Ctrl+X, Y, Enter).
Apply the Configuration
```bash
sudo netplan apply
```

### 2. Connect Flight Controller

**Physical Connection:**
1. Connect FC to Raspberry Pi via USB cable / UART connection (ground-rx-tx)
2. Power on the drone
3. The FC should appear as `/dev/ttyACM0` (or `/dev/ttyUSB0`) / for UART /dev/serial0
4. To enable uart communication in Raspberry Pi Zero 2W, check in: 
```bash
sudo nano /boot/firmware/config.txt
```

and add if not there: 
```bash
# Enable UART
enable_uart=1
dtoverlay=disable-bt
```

then, go to: 
```bash
sudo nano /boot/firmware/cmdline.txt
```
and remove the following line: `console=serial0,115200`.
Finally: 
```bash
sudo reboot
```

### 3. System Configuration

**Update system:**
```bash
sudo apt update
sudo apt upgrade -y
```

**Install Python 3.10+ (if not already installed):**
```bash
sudo apt install python3 python3-pip python3-venv -y
```

**Install system dependencies:**
```bash
# Required for matplotlib and serial communication
sudo apt install python3-dev python3-matplotlib libatlas-base-dev -y
```

## Installation

### 1. Clone or Download Repository

```bash
# If using git
git clone git@gitlab.gbar.dtu.dk:mars-lab/platforms/uav-course/betaflight-interface.git
cd betaflight-interface

```

### 2. Create Virtual Environment (Recommended)

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**requirements.txt contains:**
```
pyserial>=3.5
numpy>=1.21.0
matplotlib>=3.5.0
pandas>=1.3.0
```

### 4. Configure Settings

Edit `config/settings.py` to match your setup:

```python
# Serial Connection
SERIAL_PORT = '/dev/ttyACM0'  # Change to serial0 in raspberry pi
BAUD_RATE = 115200  # Match Betaflight configuration

```

## Quick Start

### 1. Test Connection

Run the interactive test suite to verify everything works:

```bash
python test_betaflight_interface.py
```

**Menu options:**
- `c` - Connect to FC
- `1` through `8` - Test individual read functions
- `w1`, `w2` - Test write functions (⚠️ remove propellers!)
- `m` - Monitor IMU and attitude continuously

**Expected output when connected:**
```
✓ Connected successfully!

TEST: read_status()
✓ Status received:
  Cycle Time: 125µs (8000.0 Hz)
  I2C Errors: 0
  Sensors:
    ACC:  ✓
    BARO: ✗
    MAG:  ✗
    GPS:  ✗
```

### 2. Run a Simple Controller

Test with the sine wave controller (moves stick inputs in smooth patterns):

```bash
python main.py --controller sine --duration 10
```

This sends smooth sinusoidal RC commands for 10 seconds without actually moving the drone (if motors are disarmed).

### 3. View Logged Data

After running a test, analyze the logged data:

```bash
python -m plotting.analyze_logs
```

This will analyze the most recent log file and generate performance plots.

## Project Structure

```
betaflight-msp-interface/
├── config/
│   ├── settings.py              # Configuration parameters
│   ├── msp_commands.py          # MSP command definitions
│   └── msp_guide.md             # MSP protocol reference
├── core/
│   ├── msp_protocol.py          # Low-level MSP implementation
│   ├── betaflight_interface.py # High-level API wrapper
│   ├── fast_controller.py       # Control loop implementation
│   └── performance_monitor.py   # Performance tracking
├── plotting/
│   ├── realtime_plotter.py      # Live plotting during flight
│   └── analyze_logs.py          # Post-flight analysis
├── tests/
│   ├── test_sine_controller.py  # Sine wave test controller
│   ├── test_random_controller.py # Random step test controller
│   └── test_motor_response.py   # Motor response testing
├── logs/                         # Flight logs (auto-created)
├── test_betaflight_interface.py # Interactive test suite
├── main.py                       # Main entry point
├── requirements.txt              # Python dependencies
└── README.md                     # This file
```

## Usage Guide

### Reading Sensor Data

```python
from core import BetaflightInterface
from config import settings

# Initialize interface
bf = BetaflightInterface(
    port_name=settings.SERIAL_PORT,
    baud_rate=settings.BAUD_RATE
)

# Connect
bf.connect()

# Read IMU data
imu = bf.read_imu()
if imu:
    print(f"Acceleration: {imu['acc']}")  # In g
    print(f"Gyroscope: {imu['gyro']}")    # In deg/s

# Read attitude (orientation)
attitude = bf.read_attitude()
if attitude:
    print(f"Roll: {attitude['roll']}°")
    print(f"Pitch: {attitude['pitch']}°")
    print(f"Yaw: {attitude['yaw']}°")

# Read motor speeds
motors = bf.read_motors()
if motors:
    print(f"Motor 1: {motors['1']}")  # 1000-2000 range

# Read RC channels
rc = bf.read_rc()
if rc:
    print(f"Throttle: {rc['throttle']}")

# Disconnect
bf.disconnect()
```

### Sending Control Commands

**⚠️ SAFETY WARNING**: Remove propellers and secure the drone before testing!

```python
from core import BetaflightInterface
from config import settings
import time

bf = BetaflightInterface(
    port_name=settings.SERIAL_PORT,
    baud_rate=settings.BAUD_RATE
)

bf.connect()

# Send centered controls (no movement)
# Roll, Pitch, Yaw: 1500 = center
# Throttle: 1000 = minimum (motors won't spin if disarmed)
bf.send_rc_command(
    roll=1500,
    pitch=1500,
    yaw=1500,
    throttle=1000
)

# Wait for command to be processed
time.sleep(0.5)

# Verify command was received
rc = bf.read_rc()
print(f"FC received - Roll: {rc['roll']}, Pitch: {rc['pitch']}")

bf.disconnect()
```

### High-Speed Control Loop

```python
from core import FastController
from config import settings

# Create controller instance
controller = FastController()

# Connect to FC
controller.connect()

# Define control function
def my_control_algorithm(loop_count, imu_data, attitude_data):
    """
    This function is called every loop iteration.
    Return: (roll, pitch, yaw, throttle) - values from 1000-2000
    """
    # Simple example: maintain center position
    roll = 1500
    pitch = 1500
    yaw = 1500
    throttle = 1100  # Low throttle for safety
    
    return roll, pitch, yaw, throttle

# Run control loop at TARGET_LOOP_HZ (configured in settings.py)
controller.control_loop(
    get_control_command_func=my_control_algorithm,
    duration_seconds=10  # Run for 10 seconds
)

# Disconnect and display statistics
controller.disconnect()
```

### Using Pre-Built Test Controllers

**Sine Wave Controller** (smooth oscillations):
```python
from tests.test_sine_controller import create_controller
from core import FastController

controller = FastController()
controller.connect()

sine_controller = create_controller()
controller.control_loop(
    sine_controller.get_command,
    duration_seconds=10
)

controller.disconnect()
```

**Random Step Controller** (system identification):
```python
from tests.test_random_controller import create_controller
from core import FastController

controller = FastController()
controller.connect()

# Create smooth random controller
random_controller = create_controller(smooth=True)
controller.control_loop(
    random_controller.get_command,
    duration_seconds=15
)

controller.disconnect()
```

## API Reference

### BetaflightInterface Class

High-level interface for MSP communication.

#### Connection Methods

```python
bf.connect() -> bool
# Connect to flight controller. Returns True on success.

bf.disconnect()
# Disconnect from flight controller.
```

#### Read Methods

```python
bf.read_status(timeout=0.01) -> dict or None
# Returns: {
#     'cycle_time': int,      # FC loop time in µs
#     'i2c_errors': int,
#     'sensors': {...},       # Sensor availability
#     'modes': {...}          # Active flight modes
# }

bf.read_imu(timeout=0.01) -> dict or None
# Returns: {
#     'acc': {'x': float, 'y': float, 'z': float},   # Acceleration in g
#     'gyro': {'x': float, 'y': float, 'z': float},  # Rotation in deg/s
#     'mag': {'x': int, 'y': int, 'z': int}          # Magnetometer (raw)
# }

bf.read_attitude(timeout=0.01) -> dict or None
# Returns: {
#     'roll': float,   # -90 to +90 degrees
#     'pitch': float,  # -90 to +90 degrees
#     'yaw': float     # 0 to 360 degrees
# }

bf.read_motors(timeout=0.01) -> dict or None
# Returns: {'1': int, '2': int, '3': int, '4': int, ...}
# Values: 1000-2000 (motor speed)

bf.read_rc(timeout=0.01) -> dict or None
# Returns: {
#     'roll': int, 'pitch': int, 'yaw': int, 'throttle': int,
#     'aux1': int, 'aux2': int, 'aux3': int, 'aux4': int
# }
# Values: 1000-2000 (1500 = center for roll/pitch/yaw)

bf.read_altitude(timeout=0.01) -> dict or None
# Returns: {
#     'altitude': float,  # meters
#     'vario': float      # vertical speed in m/s
# }

bf.read_analog(timeout=0.01) -> dict or None
# Returns: {
#     'vbat': float,      # battery voltage in volts
#     'rssi': int,        # signal strength (0-1023)
#     'current': float,   # current draw in amps
#     'power_sum': int
# }

bf.read_imu_attitude(timeout=0.01) -> tuple(dict, dict) or (None, None)
# Optimized method to read both IMU and attitude in one call
# Returns: (imu_data, attitude_data)
```

#### Write Methods

```python
bf.send_rc_command(roll, pitch, yaw, throttle, aux1=0, aux2=0, aux3=0, aux4=0)
# Send RC command to flight controller
# Parameters:
#   roll, pitch, yaw, throttle: 1000-2000 (1500 = center for roll/pitch/yaw)
#   aux1-aux4: Auxiliary channels (1000-2000)
```

### FastController Class

High-performance control loop implementation with logging and performance monitoring.

```python
controller = FastController()
controller.connect() -> bool
controller.disconnect()

controller.control_loop(
    get_control_command_func,  # Function: (loop_count, imu, attitude) -> (r, p, y, t)
    duration_seconds=None      # Run duration (None = infinite)
)
```

## Testing

### Interactive Test Suite

The `test_betaflight_interface.py` script provides a comprehensive CLI for testing all MSP functions:

```bash
python test_betaflight_interface.py
```

**Key features:**
- Test all read functions individually
- Test write functions with safety prompts
- Continuous monitoring mode (50Hz IMU+Attitude)
- Success rate tracking
- Timing analysis

### Motor Response Testing

Test motor response patterns (⚠️ **remove propellers first!**):

```bash
python -m tests.test_motor_response
```

**Available tests:**
1. **Sine Wave Test**: Smooth throttle oscillations
2. **Step Response Test**: Discrete throttle levels
3. **Ramp Test**: Linear throttle increase

All tests generate plots showing throttle commands vs. actual motor speeds.

## Performance Tuning

### Optimizing Loop Rate

**Target loop rates:**
- **50 Hz**: Adequate for slow control/telemetry
- **100 Hz**: Good for real-time control (recommended)
- **200 Hz**: High-performance control (requires powerful hardware)

**Configuration:**
```python
# In config/settings.py
TARGET_LOOP_HZ = 100  # Adjust based on performance
```

**Tips for achieving higher rates:**
1. Use higher baud rate (921600 instead of 115200)
2. Reduce `SERIAL_TIMEOUT` (but not below 0.001)
3. Read sensors less frequently (every N loops)
4. Disable real-time plotting
5. Use Raspberry Pi 3/4 instead of Pi Zero
6. Reduce logging frequency

### Monitoring Performance

Performance statistics are automatically printed:

```
Performance Statistics (last 100 loops)
============================================================
Current Loop Rate:       99.5 Hz
Average Loop Rate:      100.2 Hz
Min/Max Loop Rate:       95.1 / 105.3 Hz
Loop Time (avg):         9.98 ms
Jitter (std dev):        0.45 ms
Total Loops:            1523
Overall Average:        100.1 Hz
Elapsed Time:           15.2 s
============================================================
```

### Data Logging

Logs are saved to `logs/flight_log_YYYYMMDD_HHMMSS.csv` and include:
- Timestamps
- Loop rates
- Control commands
- Sensor data (IMU, attitude, altitude)

**Analyze logs:**
```bash
python -m plotting.analyze_logs
```

## Troubleshooting

### Connection Issues

**Problem**: "Failed to connect" or device not found

**Solutions:**
1. Check USB connection
2. Verify device name: `ls /dev/tty*`
3. Check permissions: `sudo usermod -a -G dialout $USER` (then log out/in)
4. Try different USB port
5. Verify baud rate matches Betaflight configuration
6. Restart FC and Raspberry Pi

### Low Loop Rate

**Problem**: Achieving only 20-30 Hz instead of 100 Hz

**Solutions:**
1. Increase baud rate to 921600 in both Betaflight and `settings.py`
2. Disable real-time plotting: `ENABLE_REALTIME_PLOT = False`
3. Reduce sensor read frequency
4. Check CPU usage: `top` (should be < 80%)
5. Close other programs
6. Use faster Raspberry Pi model

### Checksum Errors

**Problem**: High error rate reported in MSP statistics

**Solutions:**
1. Check cable quality (replace if necessary)
2. Reduce baud rate to 115200 for stability
3. Add ferrite bead to USB cable (reduces electrical noise)
4. Keep cable away from ESCs and motors
5. Use shielded USB cable

### Commands Not Working

**Problem**: send_rc_command() doesn't control the drone

**Solutions:**
1. Enable **MSP_OVERRIDE** in Betaflight Configuration
2. Ensure drone is armed (if testing motor movement)
3. Check RC channel values with `bf.read_rc()`
4. Verify command range (1000-2000)
5. Check for failsafe activation

### Sensor Data Missing

**Problem**: read_imu() or read_attitude() returns None

**Solutions:**
1. Enable sensors in Betaflight Configuration
2. Calibrate accelerometer/gyroscope
3. Increase timeout: `bf.read_imu(timeout=0.05)`
4. Check I2C errors in `bf.read_status()`
5. Verify MSP is enabled on the correct port

## Safety Notes

### ⚠️ CRITICAL SAFETY WARNINGS

1. **ALWAYS remove propellers** when testing motor commands or control loops
2. **Secure the drone** to a stable surface during testing
3. **Enable failsafe** in Betaflight configuration
4. **Keep MSP_OVERRIDE disabled** when not actively testing control
5. **Have kill switch ready**: Be prepared to disconnect power immediately
6. **Test incrementally**: Start with reading data, then progress to sending commands
7. **Monitor battery voltage**: Don't over-discharge LiPo batteries
8. **Respect RC limits**: Don't exceed maximum deflection angles

### Before Flight Testing

1. ✓ Propellers removed for ground testing
2. ✓ MSP Override enabled in Betaflight
3. ✓ Failsafe configured and tested
4. ✓ Control commands verified with read_rc()
5. ✓ Emergency stop procedure established
6. ✓ Battery fully charged and secured
7. ✓ All code tested and working correctly
8. ✓ Clear area with no people or obstacles nearby

### Emergency Procedures

**If drone becomes unresponsive:**
1. Press Ctrl+C to stop Python script
2. Disconnect USB cable
3. Disconnect battery immediately
4. Do NOT reconnect until you've identified the problem

**If code crashes during control:**
- The drone will activate failsafe (if configured properly)
- Motors should disarm after failsafe delay
- Always have physical access to disconnect power

## Contributing

Contributions are welcome! Areas for improvement:
- Support for more MSP commands
- Additional test controllers
- Better error handling and recovery
- GUI interface
- ROS integration
- Support for other flight controller firmware

## License

[Specify your license here]

## Acknowledgments

- Built on the MultiWii Serial Protocol (MSP) specification
- Designed for Betaflight flight controllers
- Tested with racing drone hardware

## Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check Betaflight documentation
- Review MSP protocol specification in `config/msp_guide.md`

---

**Happy Flying! 🚁**

Remember: Safety first, always test with propellers removed!
