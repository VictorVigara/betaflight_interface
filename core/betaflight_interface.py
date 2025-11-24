import logging
import struct

from config import msp_commands
from config import settings
from .msp_protocol import MSPProtocol

logger = logging.getLogger(__name__)


class BetaflightInterface:
    """MSP interface to Betaflight flight controller"""

    def __init__(self, port_name=None, baud_rate=None):
        """
        Initialize Betaflight Interface

        Args:
            port_name: Serial port name (e.g., '/dev/ttyACM0') (optional)
            baud_rate: Baud rate (e.g., 921600) (optional)
        """
        self.port_name = port_name
        self.baud_rate = baud_rate

        self.msp = MSPProtocol(port_name=self.port_name,
                               baud_rate=self.baud_rate)

    @property
    def is_connected(self):
        """Check if connected to flight controller"""
        return self.msp.is_connected

    def _ensure_connected(self):
        """Raise error if not connected"""
        if not self.is_connected:
            raise RuntimeError("Not connected to flight controller")

    def connect(self):
        """
        Connect to the flight controller

        Returns:
            True if successful

        Raises:
            ConnectionError: If connection fails
        """
        try:
            self.msp.connect()
            return True
        except ConnectionError:
            raise
        except Exception as e:
            logger.error("Connection failed: %s", e)
            raise ConnectionError(f"Failed to connect: {e}") from e

    def disconnect(self):
        """Disconnect from flight controller"""
        self.msp.disconnect()
        
    ######################
    ### WRITE COMMANDS ###
    ######################

    def send_rc_command(self, roll, pitch, yaw, throttle, aux1=0, aux2=0, aux3=0, aux4=0):
        """
        Send RC command to flight controller
        Values: 1000-2000 (1500 = center for roll/pitch/yaw)

        Channel order matches Betaflight's rc_controls.h:
        [0]=Roll, [1]=Pitch, [2]=Yaw, [3]=Throttle, [4-7]=AUX1-4
        """
        self._ensure_connected()
        # Order: Roll, Pitch, Yaw, Throttle, AUX1-4 (per Betaflight rc_alias_e enum)
        payload = struct.pack('<8H', roll, pitch, yaw, throttle, aux1, aux2, aux3, aux4)
        self.msp.send_command_no_response(msp_commands.MSP_SET_RAW_RC, payload)
        
    #######################
    ### READ COMMANDS #####
    #######################

    def read_status(self, timeout=None):
        """
        Read FC status

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'cycle_time': int,  # microseconds
                'i2c_errors': int,
                'sensors': {
                    'acc': bool,
                    'baro': bool,
                    'mag': bool,
                    'gps': bool
                },
                'modes': {
                    'arm': bool,
                    'angle': bool,
                    'horizon': bool,
                    'baro': bool
                }
            } or None on failure
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_STATUS)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_STATUS,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_STATUS and payload and len(payload) >= 11:
            cycle_time = struct.unpack('<H', payload[0:2])[0]
            i2c_errors = struct.unpack('<H', payload[2:4])[0]
            sensor = struct.unpack('<H', payload[4:6])[0]
            flag = struct.unpack('<I', payload[6:10])[0]

            return {
                'cycle_time': cycle_time,
                'i2c_errors': i2c_errors,
                'sensors': {
                    'acc': bool(sensor & 0x01),
                    'baro': bool(sensor & 0x02),
                    'mag': bool(sensor & 0x04),
                    'gps': bool(sensor & 0x08)
                },
                'modes': {
                    'arm': bool(flag & 0x01),
                    'angle': bool(flag & 0x02),
                    'horizon': bool(flag & 0x04),
                    'baro': bool(flag & 0x08)
                }
            }

        return None
            
    def read_imu(self, timeout=None):
        """
        Read raw IMU data

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'acc': {'x': float, 'y': float, 'z': float},  # g
                'gyro': {'x': float, 'y': float, 'z': float},  # deg/s
                'mag': {'x': float, 'y': float, 'z': float}  # raw
            } or None on failure
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_RAW_IMU)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_RAW_IMU,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_RAW_IMU and payload:
            return self.msp.parse_imu_data(payload)

        return None
    
    def read_motors(self, timeout=None):
        """
        Read motor speeds

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {'1': int, '2': int, '3': int, '4': int, ...} or None on failure
            Values range: 1000-2000
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_MOTOR)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_MOTOR,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_MOTOR and payload:
            num_motors = len(payload) // 2
            motors = struct.unpack(f'<{num_motors}H', payload[:num_motors*2])
            return {str(i+1): speed for i, speed in enumerate(motors)}

        return None

    def read_rc(self, timeout=None):
        """
        Read RC channels

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'roll': int, 'pitch': int, 'yaw': int, 'throttle': int,
                'aux1': int, 'aux2': int, 'aux3': int, 'aux4': int
            } or None on failure
            Values range: 1000-2000
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_RC)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_RC,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_RC and payload:
            return self.msp.parse_rc_data(payload)

        return None

    def read_attitude(self, timeout=None):
        """
        Read attitude angles

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'roll': float,   # degrees (-90 to +90)
                'pitch': float,  # degrees (-90 to +90)
                'yaw': float     # degrees (0 to 360)
            } or None on failure
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_ATTITUDE)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_ATTITUDE,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_ATTITUDE and payload:
            return self.msp.parse_attitude_data(payload)

        return None

    def read_altitude(self, timeout=None):
        """
        Read altitude and vertical speed

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'altitude': float,  # meters
                'vario': float      # m/s
            } or None on failure
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_ALTITUDE)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_ALTITUDE,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_ALTITUDE and payload:
            return self.msp.parse_altitude_data(payload)

        return None

    def read_analog(self, timeout=None):
        """
        Read battery and RSSI

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            dict: {
                'vbat': float,      # volts
                'rssi': int,        # 0-1023
                'current': float,   # amps
                'power_sum': int
            } or None on failure
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        self.msp.send_request(msp_commands.MSP_ANALOG)
        cmd_id, payload = self.msp.read_response(
            expected_command_id=msp_commands.MSP_ANALOG,
            timeout=timeout
        )

        if cmd_id == msp_commands.MSP_ANALOG and payload and len(payload) >= 7:
            vbat = payload[0] / 10.0
            power_sum = struct.unpack('<H', payload[1:3])[0]
            rssi = struct.unpack('<H', payload[3:5])[0]
            amperage = struct.unpack('<H', payload[5:7])[0]

            return {
                'vbat': vbat,
                'rssi': rssi,
                'current': amperage / 100.0,
                'power_sum': power_sum
            }

        return None

    def read_imu_attitude(self, timeout=None):
        """
        Read both IMU and Attitude in one call

        Args:
            timeout: Response timeout in seconds (default: settings.SERIAL_TIMEOUT)

        Returns:
            tuple: (imu_data, attitude_data) or (None, None) on failure

        Note:
            This reads both at the same rate. For control loops, consider using
            read_imu_with_attitude() which reads attitude at a lower rate.
        """
        self._ensure_connected()
        if timeout is None:
            timeout = settings.SERIAL_TIMEOUT

        # Send both requests
        self.msp.send_request(msp_commands.MSP_RAW_IMU)
        self.msp.send_request(msp_commands.MSP_ATTITUDE)

        # Read both responses
        imu_data = None
        att_data = None

        # Try to read both packets
        for _ in range(3):
            cmd_id, payload = self.msp.read_response(timeout=timeout)

            if cmd_id == msp_commands.MSP_RAW_IMU and payload:
                imu_data = self.msp.parse_imu_data(payload)
            elif cmd_id == msp_commands.MSP_ATTITUDE and payload:
                att_data = self.msp.parse_attitude_data(payload)

            # Exit early if got both
            if imu_data and att_data:
                break

        return imu_data, att_data