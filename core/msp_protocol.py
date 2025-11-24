"""
Optimized MSP protocol implementation for high-speed communication
"""
import logging
import struct
import time

import serial

from config.msp_commands import (
    MSP_HEADER,
    MSP_HEADER_RESPONSE,
    MSP_SET_RAW_RC,
    RC_ROLL,
    RC_PITCH,
    RC_YAW,
    RC_THROTTLE,
)

logger = logging.getLogger(__name__)


class MSPProtocol:
    """Fast MSP protocol handler"""
    
    def __init__(self, serial_port=None, port_name=None, baud_rate=None):
        """
        Initialize MSP protocol
        
        Args:
            serial_port: Existing serial.Serial object (optional)
            port_name: Serial port name (e.g., '/dev/ttyACM0') (optional)
            baud_rate: Baud rate (e.g., 921600) (optional)
        """
        self.serial_port = serial_port
        self.port_name = port_name
        self.baud_rate = baud_rate
        self.packet_count = 0
        self.error_count = 0
        self.is_connected = False
    
    def connect(self, port_name=None, baud_rate=None, timeout=0.001):
        """
        Connect to flight controller

        Args:
            port_name: Serial port (overrides init value)
            baud_rate: Baud rate (overrides init value)
            timeout: Serial timeout

        Returns:
            True if successful, False otherwise

        Raises:
            ValueError: If port name or baud rate not specified
            ConnectionError: If connection fails
        """
        # Use provided values or fall back to init values
        port = port_name or self.port_name
        baud = baud_rate or self.baud_rate

        if not port or not baud:
            raise ValueError("Port name and baud rate must be specified")

        try:
            self.serial_port = serial.Serial(port, baud, timeout=timeout)
            time.sleep(2)  # Wait for connection to stabilize
            self.is_connected = True
            self.port_name = port
            self.baud_rate = baud
            logger.info("Connected to %s at %d baud", port, baud)
            return True
        except serial.SerialException as e:
            self.is_connected = False
            logger.error("Failed to connect to %s: %s", port, e)
            raise ConnectionError(f"Failed to connect to {port}: {e}") from e
    
    def disconnect(self):
        """Disconnect from flight controller"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            self.is_connected = False
    
    def __enter__(self):
        """Context manager entry"""
        if not self.is_connected and self.port_name and self.baud_rate:
            self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
        return False
    
    def _calculate_checksum(self, length, command_id, payload):
        """Calculate MSP checksum (XOR of length, command_id, and payload bytes)"""
        checksum = length ^ command_id
        for byte in payload:
            checksum ^= byte
        return checksum & 0xFF
    
    def send_command_no_response(self, command_id, payload=b''):
        """
        Send MSP command without waiting for response (fire-and-forget)
        Use this for SET commands in high-speed control loops
        """
        length = len(payload)
        checksum = self._calculate_checksum(length, command_id, payload)
        
        packet = MSP_HEADER + bytes([length, command_id]) + payload + bytes([checksum])
        self.serial_port.write(packet)
        self.packet_count += 1
    
    def send_rc_command(self, roll, pitch, yaw, throttle, aux1=0, aux2=0, aux3=0, aux4=0):
        """
        Optimized RC command sender for control loop
        Values: 1000-2000 (1500 = center for roll/pitch/yaw)

        Channel order matches Betaflight's rc_controls.h:
        [0]=Roll, [1]=Pitch, [2]=Yaw, [3]=Throttle, [4-7]=AUX1-4
        """
        # Pack 8 channels as unsigned 16-bit integers
        # Order: Roll, Pitch, Yaw, Throttle, AUX1-4 (per Betaflight rc_alias_e enum)
        payload = struct.pack('<8H', roll, pitch, yaw, throttle, aux1, aux2, aux3, aux4)
        self.send_command_no_response(MSP_SET_RAW_RC, payload)
    
    def send_request(self, command_id):
        """Send request for data (no payload)"""
        checksum = 0 ^ command_id  # length is 0
        packet = MSP_HEADER + bytes([0, command_id, checksum])
        self.serial_port.write(packet)
        self.packet_count += 1
        
        
    def read_response(self, timeout=0.01, expected_command_id=None):
        start_time = time.time()
        buffer = b''
        
        while (time.time() - start_time) < timeout:
            # Read available bytes
            available = self.serial_port.in_waiting
            if available > 0:
                new_data = self.serial_port.read(available)
                buffer += new_data
                # DEBUG 1: Show new data and current buffer size
                #print(f"DEBUG 1: Read {len(new_data)} bytes. Buffer size: {len(buffer)}") 
            
            # Look for response header
            if len(buffer) >= 5:
                # Find header
                header_idx = buffer.find(MSP_HEADER_RESPONSE)
                
                if header_idx == -1:
                    # DEBUG 2: Failed to find header
                    if len(buffer) > 100:
                        #print(f"DEBUG 2 (FAIL): No header in {len(buffer)} bytes. Trimming...")
                        buffer = buffer[-20:]
                    continue
                
                # Header found
                if header_idx > 0:
                    # DEBUG 3: Header found, but not at the start of the buffer
                    #print(f"DEBUG 3 (SYNC): Header found at index {header_idx}. Discarding {header_idx} junk bytes.")
                    buffer = buffer[header_idx:]
                    header_idx = 0 # Reset index to 0 after trimming
                    
                if len(buffer) >= 5:
                    length = buffer[header_idx + 3]
                    command_id = buffer[header_idx + 4]
                    
                    # Check if we have complete packet
                    expected_size = header_idx + 5 + length + 1  # +1 for checksum
                    
                    if len(buffer) >= expected_size:
                        # DEBUG 4: Complete packet seems present
                        #print(f"DEBUG 4 (PKT): Found packet. CMD:{command_id} (len:{length}). Buffer size: {len(buffer)} vs expected: {expected_size}")
                        
                        payload = buffer[header_idx + 5:header_idx + 5 + length]
                        checksum_received = buffer[header_idx + 5 + length]
                        
                        # Verify checksum
                        checksum_calc = self._calculate_checksum(length, command_id, payload)
                        
                        if checksum_calc == checksum_received:
                            
                            # NEW LOGIC: Check for expected Command ID
                            if expected_command_id is not None and command_id != expected_command_id:
                                # Found valid packet, but it's the wrong command ID (stale data)
                                self.error_count += 1
                                #print(f"DEBUG (STALE): Found CMD {command_id}, but expected {expected_command_id}. Discarding.")
                                buffer = buffer[expected_size:] # Consume the stale packet
                                continue # Keep searching
                                
                            # SUCCESS
                            # #print(f"DEBUG 5 (OK): Checksum match for CMD {command_id}. Buffer remains: {len(buffer) - expected_size}")
                            buffer = buffer[expected_size:]
                            return command_id, payload
                        else:
                            # DEBUG 6: Checksum MISMATCH
                            self.error_count += 1
                            #print(f"DEBUG 6 (ERROR): BAD Checksum for CMD {command_id}. Calc: {checksum_calc:02X} vs Rec: {checksum_received:02X}. Discarding {expected_size} bytes.")
                            
                            # Remove bad packet and continue (CRITICAL STEP)
                            buffer = buffer[expected_size:] # Consume the bad packet
                            continue
                    else:
                        # DEBUG 7: Wait for more data
                        #print(f"DEBUG 7 (WAIT): Partial packet. Need {expected_size} bytes, have {len(buffer)}")
                        #time.sleep(0.0001)
                        continue
            # else:
            #     # Need more data
            #     time.sleep(0.0001)
        
        # Timeout occurred
        logger.debug("Read response timed out")
        self.serial_port.reset_input_buffer()
        return None, None
    
    def parse_imu_data(self, payload):
        """Parse MSP_RAW_IMU response (18 bytes) and scale for MPU6000"""
        if len(payload) < 18:
            return None
        
        # Unpack 9 signed 16-bit integers: acc x/y/z, gyro x/y/z, mag x/y/z
        data = struct.unpack('<9h', payload[:18])
        
        # Raw values
        acc_raw = {'x': data[0], 'y': data[1], 'z': data[2]}
        gyro_raw = {'x': data[3], 'y': data[4], 'z': data[5]}
        mag_raw = {'x': data[6], 'y': data[7], 'z': data[8]}
        
        # Scaling constants for MPU6000
        ACC_SCALE = 16384.0   # ±2g → raw / 16384 = g
        GYRO_SCALE = 2000.0 / 32768.0  # ±2000 deg/s → raw * scale = deg/s
        
        # Convert to physical units
        acc_g = {k: v / ACC_SCALE for k, v in acc_raw.items()}  # g
        gyro_dps = {k: v * GYRO_SCALE for k, v in gyro_raw.items()}  # deg/s
        # Magnetometer: leave raw (MPU6000 has no built-in mag)
        mag_uT = mag_raw
        
        return {
            'acc': acc_g,       # g
            'gyro': gyro_dps,   # deg/s
            'mag': mag_uT       # uT 
        }
    
    def parse_attitude_data(self, payload):
        """Parse MSP_ATTITUDE response (6 bytes)"""
        if len(payload) < 6:
            return None
        
        data = struct.unpack('<3h', payload[:6])
        return {
            'roll': data[0] / 10.0,   # degrees
            'pitch': data[1] / 10.0,  # degrees
            'yaw': data[2]            # degrees
        }
    
    def parse_rc_data(self, payload):
        """
        Parse MSP_RC response (16 bytes for 8 channels)

        Channel order matches Betaflight's rc_controls.h:
        [0]=Roll, [1]=Pitch, [2]=Yaw, [3]=Throttle, [4-7]=AUX1-4
        """
        if len(payload) < 16:
            return None

        channels = struct.unpack('<8H', payload[:16])
        return {
            'roll': channels[RC_ROLL],
            'pitch': channels[RC_PITCH],
            'yaw': channels[RC_YAW],
            'throttle': channels[RC_THROTTLE],
            'aux1': channels[4],
            'aux2': channels[5],
            'aux3': channels[6],
            'aux4': channels[7]
        }
    
    def parse_altitude_data(self, payload):
        """Parse MSP_ALTITUDE response"""
        if len(payload) < 6:
            return None
        
        altitude_cm = struct.unpack('<i', payload[0:4])[0]
        vario = struct.unpack('<h', payload[4:6])[0]
        
        return {
            'altitude': altitude_cm / 100.0,  # meters
            'vario': vario / 100.0            # m/s
        }
    
    def get_stats(self):
        """Get communication statistics"""
        return {
            'packets_sent': self.packet_count,
            'errors': self.error_count,
            'error_rate': self.error_count / max(1, self.packet_count)
        }