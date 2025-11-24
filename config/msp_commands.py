"""
MSP Command definitions for Betaflight
Reference: http://www.multiwii.com/wiki/index.php?title=Multiwii_Serial_Protocol
Reference: https://github.com/betaflight/betaflight/blob/master/src/main/fc/rc_controls.h
"""

# MSP Message Types
MSP_HEADER = b'$M<'
MSP_HEADER_RESPONSE = b'$M>'

# Fast Read Commands (for control loop)
MSP_IDENT = 100         # Flight controller identification
MSP_STATUS = 101        # Flight controller status
MSP_RAW_IMU = 102       # Accelerometer + Gyroscope (9 int16: acc xyz, gyro xyz, mag xyz)
MSP_MOTOR = 104         # Motor values (array of uint16)
MSP_RC = 105            # RC channels (8 uint16)
MSP_ATTITUDE = 108      # Roll, Pitch, Yaw angles (3 int16)
MSP_ALTITUDE = 109      # Altitude (int32 cm, int16 vario cm/s)

# Slow Read Commands (for telemetry - don't use in control loop)
MSP_ANALOG = 110        # Battery voltage, current, RSSI
MSP_BOXIDS = 119        # Active flight modes

# Write Commands
MSP_SET_RAW_RC = 200    # Set RC channels (8 uint16)

# RC Channel indices (from Betaflight rc_controls.h)
# These match the order expected by MSP_SET_RAW_RC and MSP_RC
RC_ROLL = 0
RC_PITCH = 1
RC_YAW = 2
RC_THROTTLE = 3
RC_AUX1 = 4
RC_AUX2 = 5
RC_AUX3 = 6
RC_AUX4 = 7

# Response sizes (in bytes, excluding header/checksum)
MSP_RESPONSE_SIZES = {
    MSP_RAW_IMU: 18,    # 9 int16
    MSP_ATTITUDE: 6,    # 3 int16
    MSP_ALTITUDE: 6,    # 1 int32 + 1 int16
    MSP_RC: 16,         # 8 uint16
    MSP_MOTOR: None,    # Variable size
    MSP_ANALOG: 7,      # 1 uint8 + 2 uint16 + 1 uint16
    MSP_STATUS: 11,     # Various
}

# Command descriptions for logging
MSP_COMMAND_NAMES = {
    102: 'RAW_IMU',
    108: 'ATTITUDE',
    109: 'ALTITUDE',
    105: 'RC',
    104: 'MOTOR',
    200: 'SET_RAW_RC',
    110: 'ANALOG',
    101: 'STATUS',
}