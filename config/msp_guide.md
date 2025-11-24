# MSP Protocol Deep Dive - Betaflight Communication

## What is MSP?

**MSP (MultiWii Serial Protocol)** is a binary protocol for communicating with flight controllers. Originally from MultiWii, now used by Betaflight, iNav, etc.

## Protocol Structure

### Request Format (from computer to FC)
```
┌────────┬────────┬────────┬────────┬─────────┬──────────┐
│ Header │ Header │ Header │ Length │ Command │ Checksum │
│  '$'   │  'M'   │  '<'   │ (byte) │ (byte)  │  (byte)  │
└────────┴────────┴────────┴────────┴─────────┴──────────┘
  0x24     0x4D     0x3C     N bytes   CMD ID    XOR

With payload:
┌────────┬────────┬────────┬────────┬─────────┬─────────┬──────────┐
│   $    │   M    │   <    │ Length │ Command │ Payload │ Checksum │
└────────┴────────┴────────┴────────┴─────────┴─────────┴──────────┘
                            N bytes              N bytes
```

### Response Format (from FC to computer)
```
┌────────┬────────┬────────┬────────┬─────────┬─────────┬──────────┐
│   $    │   M    │   >    │ Length │ Command │ Payload │ Checksum │
└────────┴────────┴────────┴────────┴─────────┴─────────┴──────────┘
  0x24     0x4D     0x3E     N bytes   CMD ID   N bytes    XOR
```

### Checksum Calculation
```python
checksum = length ^ command_id
for byte in payload:
    checksum ^= byte
checksum = checksum & 0xFF
```

---

## READ Commands (Get Data from FC)

### 1. MSP_IDENT (100)
Get flight controller identification

**Request:** No payload
**Response:** 7 bytes
```python
version      = uint8   # MultiWii version
multitype    = uint8   # Type of multicopter
msp_version  = uint8   # MSP protocol version
capability   = uint32  # Capability flags
```

**Example:**
```python
# Send
msp.send_request(100)

# Receive
cmd_id, payload = msp.read_response()
version = payload[0]
multitype = payload[1]  # 3 = Quadcopter X
```

---

### 2. MSP_STATUS (101) 
Get flight controller status

**Response:** 11 bytes
```python
cycle_time   = uint16  # Loop time (microseconds)
i2c_errors   = uint16  # I2C error count
sensor       = uint16  # Sensor flags (bitmask)
flag         = uint32  # Flight mode flags
current_set  = uint8   # Current profile
```

**Sensor flags:**
- Bit 0: ACC (accelerometer)
- Bit 1: BARO (barometer)
- Bit 2: MAG (magnetometer)
- Bit 3: GPS
- Bit 4: SONAR

**Flight mode flags:**
- Bit 0: ARM
- Bit 1: ANGLE
- Bit 2: HORIZON
- Bit 3: BARO (altitude hold)
- Bit 4: MAG (heading hold)

---

### 3. MSP_RAW_IMU (102) ⭐ IMPORTANT
Get raw sensor data - **FASTEST sensor read**

**Response:** 18 bytes
```python
acc_x  = int16   # Accelerometer X (raw)
acc_y  = int16   # Accelerometer Y
acc_z  = int16   # Accelerometer Z
gyro_x = int16   # Gyroscope X (degrees/sec * 10)
gyro_y = int16   # Gyroscope Y
gyro_z = int16   # Gyroscope Z
mag_x  = int16   # Magnetometer X (optional)
mag_y  = int16   # Magnetometer Y
mag_z  = int16   # Magnetometer Z
```

**Units:**
- Gyro: deg/sec (divide by 10 for actual value)
- Acc: 1g ≈ 512 (varies by sensor)
- Mag: raw magnetometer units

**Example:**
```python
msp.send_request(MSP_RAW_IMU)
cmd_id, payload = msp.read_response()
data = struct.unpack('<9h', payload)  # 9 signed 16-bit integers

gyro_x = data[3] / 10.0  # degrees per second
gyro_y = data[4] / 10.0
gyro_z = data[5] / 10.0
```

---

### 4. MSP_MOTOR (104) ⭐ IMPORTANT
Get motor speeds

**Response:** Variable (2 bytes per motor)
```python
motor1 = uint16  # Motor 1 speed (1000-2000)
motor2 = uint16  # Motor 2 speed
motor3 = uint16  # Motor 3 speed
motor4 = uint16  # Motor 4 speed
...
```

**Example:**
```python
msp.send_request(MSP_MOTOR)
cmd_id, payload = msp.read_response()

num_motors = len(payload) // 2
motors = struct.unpack(f'<{num_motors}H', payload)

print(f"Motor 1: {motors[0]}")  # e.g., 1150
print(f"Motor 2: {motors[1]}")  # e.g., 1050
```

---

### 5. MSP_RC (105) ⭐ CRITICAL
Get RC channel values (what FC is receiving)

**Response:** 16 bytes (8 channels)
```python
roll     = uint16  # Channel 1 (1000-2000)
pitch    = uint16  # Channel 2
throttle = uint16  # Channel 3
yaw      = uint16  # Channel 4
aux1     = uint16  # Channel 5
aux2     = uint16  # Channel 6
aux3     = uint16  # Channel 7
aux4     = uint16  # Channel 8
```

**This is how you verify what the FC received!**

**Example:**
```python
msp.send_request(MSP_RC)
cmd_id, payload = msp.read_response()
channels = struct.unpack('<8H', payload)

print(f"Roll: {channels[0]}")      # 1000-2000
print(f"Pitch: {channels[1]}")
print(f"AUX3 (MSP Override): {channels[6]}")  # Check if override active
```

---

### 6. MSP_ATTITUDE (108)
Get calculated attitude (Euler angles)

**Response:** 6 bytes
```python
roll  = int16  # Roll angle (degrees * 10)
pitch = int16  # Pitch angle (degrees * 10)
yaw   = int16  # Yaw heading (degrees)
```

**Example:**
```python
msp.send_request(MSP_ATTITUDE)
cmd_id, payload = msp.read_response()
data = struct.unpack('<3h', payload)

roll_deg = data[0] / 10.0   # degrees
pitch_deg = data[1] / 10.0  # degrees
yaw_deg = data[2]           # degrees (0-359)
```

---

### 7. MSP_ALTITUDE (109)
Get altitude and vertical speed

**Response:** 6 bytes
```python
altitude = int32  # Altitude (cm)
vario    = int16  # Vertical speed (cm/s)
```

**Example:**
```python
msp.send_request(MSP_ALTITUDE)
cmd_id, payload = msp.read_response()

altitude_cm = struct.unpack('<i', payload[0:4])[0]
vario_cms = struct.unpack('<h', payload[4:6])[0]

altitude_m = altitude_cm / 100.0
vario_ms = vario_cms / 100.0
```

---

### 8. MSP_ANALOG (110)
Get battery voltage, current, RSSI

**Response:** 7 bytes
```python
vbat     = uint8   # Battery voltage (0.1V units)
power    = uint16  # Power meter sum
rssi     = uint16  # RSSI (0-1023)
amperage = uint16  # Current (0.01A units)
```

**Example:**
```python
msp.send_request(MSP_ANALOG)
cmd_id, payload = msp.read_response()

vbat = payload[0] / 10.0  # Volts (e.g., 125 = 12.5V)
rssi = struct.unpack('<H', payload[3:5])[0]

print(f"Battery: {vbat}V")
print(f"RSSI: {rssi}")
```

---

### 9. MSP_RC_TUNING (111)
Get PID tuning values

**Response:** 7 bytes
```python
rc_rate       = uint8
rc_expo       = uint8
roll_pitch_rate = uint8
yaw_rate      = uint8
dyn_thr_pid   = uint8
throttle_mid  = uint8
throttle_expo = uint8
```

---

### 10. MSP_PID (112)
Get PID values for all axes

**Response:** 30 bytes (10 PIDs × 3 bytes)
```python
# For each axis (ROLL, PITCH, YAW, ALT, etc.):
P = uint8
I = uint8
D = uint8
```

---

## WRITE Commands (Send Data to FC)

### 1. MSP_SET_RAW_RC (200) ⭐ CRITICAL
Set RC channel values (override RC input)

**Payload:** 16 bytes (8 channels)
```python
roll     = uint16  # 1000-2000
pitch    = uint16
throttle = uint16
yaw      = uint16
aux1     = uint16
aux2     = uint16
aux3     = uint16
aux4     = uint16
```

**IMPORTANT:** 
- MSP Override mode MUST be enabled
- Channels in mask will be overridden
- Other channels pass through from real RC

**Example:**
```python
# Pack 8 channels
payload = struct.pack('<8H', 
    1500,  # Roll (center)
    1500,  # Pitch (center)
    1200,  # Throttle (hover)
    1500,  # Yaw (center)
    1000,  # AUX1
    1000,  # AUX2
    1000,  # AUX3
    1000   # AUX4
)

msp.send_command(MSP_SET_RAW_RC, payload)
```

---

### 2. MSP_SET_PID (202)
Set PID values

**Payload:** 30 bytes (same format as MSP_PID)

---

### 3. MSP_SET_MOTOR (214)
Directly set motor speeds (for testing ONLY)

**Payload:** 16 bytes (8 motors)
```python
motor1 = uint16  # 1000-2000
motor2 = uint16
# ... etc
```

**WARNING:** Bypasses safety! Use only for bench testing.

---

## Special Commands

### MSP_REBOOT (68)
Reboot flight controller

**No payload, no response**

---

### MSP_EEPROM_WRITE (250)
Save settings to EEPROM

**No payload**

---

## Complete Command List

### Read Commands (Most Useful)
| Command | ID | Description | Response Size |
|---------|----|-----------|--------------| 
| MSP_IDENT | 100 | FC identification | 7 bytes |
| MSP_STATUS | 101 | FC status & modes | 11 bytes |
| MSP_RAW_IMU | 102 | ⭐ Raw sensors (fast!) | 18 bytes |
| MSP_SERVO | 103 | Servo positions | Variable |
| MSP_MOTOR | 104 | ⭐ Motor speeds | Variable |
| MSP_RC | 105 | ⭐ RC channels (verify!) | 16 bytes |
| MSP_RAW_GPS | 106 | GPS data | 16 bytes |
| MSP_COMP_GPS | 107 | GPS computed | 5 bytes |
| MSP_ATTITUDE | 108 | ⭐ Attitude angles | 6 bytes |
| MSP_ALTITUDE | 109 | ⭐ Altitude & vario | 6 bytes |
| MSP_ANALOG | 110 | Battery & RSSI | 7 bytes |
| MSP_RC_TUNING | 111 | RC tuning | 7 bytes |
| MSP_PID | 112 | PID values | 30 bytes |
| MSP_BOXIDS | 119 | Active modes | Variable |

### Write Commands (Most Useful)
| Command | ID | Description | Payload Size |
|---------|----|-----------|--------------| 
| MSP_SET_RAW_RC | 200 | ⭐ Override RC | 16 bytes |
| MSP_SET_PID | 202 | Set PID values | 30 bytes |
| MSP_SET_MOTOR | 214 | Direct motor control | 16 bytes |
| MSP_EEPROM_WRITE | 250 | Save to EEPROM | 0 bytes |

---

## Timing & Performance

### Read Speeds (approximate)
| Command | Time | Frequency |
|---------|------|-----------|
| MSP_RAW_IMU | ~2-3ms | Up to 333 Hz |
| MSP_ATTITUDE | ~2-3ms | Up to 333 Hz |
| MSP_RC | ~2-3ms | Up to 333 Hz |
| MSP_MOTOR | ~2-3ms | Up to 333 Hz |
| MSP_ANALOG | ~3-5ms | Up to 200 Hz |

### Write Speeds
| Command | Time |
|---------|------|
| MSP_SET_RAW_RC | ~1-2ms (fire-and-forget) |

**Best practice for high-speed control:**
1. Send commands without waiting for response (fire-and-forget)
2. Read sensors periodically (not every loop)
3. Use MSP_RAW_IMU for fastest sensor access

---

## Example: Reading Everything

```python
import struct
from core.msp_protocol import MSPProtocol

# Connect
serial_port = serial.Serial('/dev/ttyACM0', 921600)
msp = MSPProtocol(serial_port)

# Read IMU
msp.send_request(102)  # MSP_RAW_IMU
cmd_id, payload = msp.read_response()
imu = struct.unpack('<9h', payload)
print(f"Gyro X: {imu[3]/10.0} deg/s")

# Read RC channels
msp.send_request(105)  # MSP_RC
cmd_id, payload = msp.read_response()
rc = struct.unpack('<8H', payload)
print(f"Roll: {rc[0]}, Pitch: {rc[1]}")

# Read motors
msp.send_request(104)  # MSP_MOTOR
cmd_id, payload = msp.read_response()
num_motors = len(payload) // 2
motors = struct.unpack(f'<{num_motors}H', payload)
print(f"Motors: {motors}")

# Read battery
msp.send_request(110)  # MSP_ANALOG
cmd_id, payload = msp.read_response()
vbat = payload[0] / 10.0
print(f"Battery: {vbat}V")
```

---

## Example: High-Speed Control Loop

```python
def control_loop():
    """Optimal structure for racing"""
    
    loop_count = 0
    last_sensor_read = 0
    
    while True:
        # 1. Send command (fire-and-forget, ~1ms)
        msp.send_rc_command(roll, pitch, yaw, throttle)
        
        # 2. Read sensors every 50ms (not every loop!)
        if (time.time() - last_sensor_read) > 0.05:
            msp.send_request(MSP_RAW_IMU)
            cmd_id, payload = msp.read_response(timeout=0.01)
            # Process IMU...
            last_sensor_read = time.time()
        
        # 3. Calculate next command
        roll, pitch, yaw, throttle = your_algorithm()
        
        loop_count += 1
```

---

## MSP Override Mask Explained

When you set `msp_override_channels_mask = 47`:

```
Binary: 00101111
        ||||||||
        |||||||└─ Bit 0: ROLL (1 = override)
        ||||||└── Bit 1: PITCH (1 = override)
        |||||└─── Bit 2: THROTTLE (1 = override)
        ||||└──── Bit 3: YAW (1 = override)
        |||└───── Bit 4: AUX1 (0 = passthrough)
        ||└────── Bit 5: AUX2 (1 = override)
        |└─────── Bit 6: AUX3 (0 = passthrough)
        └──────── Bit 7: AUX4 (0 = passthrough)
```

**Value 47 = 0b00101111** overrides:
- Roll, Pitch, Throttle, Yaw (flight control)
- AUX2 (servo/release mechanism)
- Passthrough AUX1, AUX3, AUX4 (for ARM, MSP Override toggle, etc.)

---

## Debugging MSP Communication

### Check what FC is receiving:
```python
# Send command
msp.send_rc_command(1750, 1500, 1500, 1200)

# Read back immediately
time.sleep(0.01)
msp.send_request(MSP_RC)
cmd_id, payload = msp.read_response()
rc = struct.unpack('<8H', payload)

print(f"Sent Roll: 1750, FC received: {rc[0]}")
# Should match exactly or within 1-5 units
```

### Check latency:
```python
start = time.perf_counter()
msp.send_rc_command(1500, 1500, 1500, 1200)
msp.send_request(MSP_RC)
cmd_id, payload = msp.read_response()
latency = (time.perf_counter() - start) * 1000

print(f"Round-trip latency: {latency:.2f}ms")
# Should be < 5ms for good performance
```

---

## References

- **MSP Protocol Wiki:** http://www.multiwii.com/wiki/index.php?title=Multiwii_Serial_Protocol
- **Betaflight Source:** https://github.com/betaflight/betaflight/tree/master/src/main/msp
- **Your code:** `core/msp_protocol.py` and `config/msp_commands.py`

---

## Summary for Racing

**CRITICAL for control:**
- `MSP_SET_RAW_RC (200)` - Send commands
- `MSP_RC (105)` - Verify what FC received
- `MSP_MOTOR (104)` - Check motor response

**USEFUL for sensors:**
- `MSP_RAW_IMU (102)` - Fastest sensor read
- `MSP_ATTITUDE (108)` - Attitude angles
- `MSP_ALTITUDE (109)` - Height & climb rate

**Your optimal loop:**
1. Send `MSP_SET_RAW_RC` every loop (100+ Hz)
2. Read `MSP_RAW_IMU` every 10-20 loops (5-10 Hz)
3. Verify with `MSP_RC` occasionally for debugging

This is exactly what your `fast_controller.py` does! 🚀