"""
High-speed control loop for racing drone
"""
import serial
import time
import csv
import os
from datetime import datetime

from config import settings
from config.msp_commands import *
from core.msp_protocol import MSPProtocol
from core.performance_monitor import PerformanceMonitor


class FastController:
    """High-frequency control loop for drone racing"""
    
    def __init__(self):
        self.serial_port = None
        self.msp = None
        self.perf_monitor = PerformanceMonitor(window_size=settings.PERFORMANCE_WINDOW)
        
        # State
        self.is_running = False
        self.loop_count = 0
        
        # Data storage for logging
        self.log_data = []
        self.log_file = None
        
        # Sensor data
        self.imu_data = None
        self.attitude_data = None
        self.rc_data = None
        self.altitude_data = None
        
    def connect(self):
        """Connect to flight controller"""
        try:
            print(f"Connecting to {settings.SERIAL_PORT} at {settings.BAUD_RATE} baud...")
            
            # Use MSPProtocol's connect method
            self.msp = MSPProtocol(
                port_name=settings.SERIAL_PORT,
                baud_rate=settings.BAUD_RATE
            )
            self.msp.connect(timeout=settings.SERIAL_TIMEOUT)
            
            # Store reference to serial port for compatibility
            self.serial_port = self.msp.serial_port
            
            print(f"✓ Connected successfully!")
            
            # Initialize log file
            if settings.LOG_ENABLED:
                self._init_log_file()
            
            return True
            
        except Exception as e:
            print(f"✗ Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from flight controller"""
        if self.msp:
            self.msp.disconnect()
            print("Disconnected from flight controller")
        
        if self.log_file:
            self.log_file.close()
    
    def _init_log_file(self):
        """Initialize CSV log file"""
        os.makedirs(settings.LOG_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(settings.LOG_DIR, f"flight_log_{timestamp}.csv")
        
        self.log_file = open(log_path, 'w', newline='')
        self.log_writer = csv.writer(self.log_file)
        
        # Write header
        self.log_writer.writerow([
            'timestamp', 'loop_count', 'loop_hz',
            'cmd_roll', 'cmd_pitch', 'cmd_yaw', 'cmd_throttle',
            'imu_acc_x', 'imu_acc_y', 'imu_acc_z',
            'imu_gyro_x', 'imu_gyro_y', 'imu_gyro_z',
            'attitude_roll', 'attitude_pitch', 'attitude_yaw',
            'altitude_m', 'vario_ms'
        ])
        
        print(f"✓ Logging to: {log_path}")
    
    def _log_data(self, cmd_roll, cmd_pitch, cmd_yaw, cmd_throttle):
        """Log data to CSV file"""
        if not settings.LOG_ENABLED or self.loop_count % settings.LOG_EVERY_N_LOOPS != 0:
            return
        
        row = [
            time.time(),
            self.loop_count,
            self.perf_monitor.current_hz,
            cmd_roll, cmd_pitch, cmd_yaw, cmd_throttle,
        ]
        
        # Add IMU data
        if self.imu_data:
            row.extend([
                self.imu_data['acc']['x'], self.imu_data['acc']['y'], self.imu_data['acc']['z'],
                self.imu_data['gyro']['x'], self.imu_data['gyro']['y'], self.imu_data['gyro']['z']
            ])
        else:
            row.extend([0, 0, 0, 0, 0, 0])
        
        # Add attitude data
        if self.attitude_data:
            row.extend([
                self.attitude_data['roll'],
                self.attitude_data['pitch'],
                self.attitude_data['yaw']
            ])
        else:
            row.extend([0, 0, 0])
        
        # Add altitude data
        if self.altitude_data:
            row.extend([
                self.altitude_data['altitude'],
                self.altitude_data['vario']
            ])
        else:
            row.extend([0, 0])
        
        self.log_writer.writerow(row)
    
    def _read_sensors_batch(self):
        """
        Request and read multiple sensors in batch
        This is called less frequently than sending commands
        """
        # Request IMU data
        # self.msp.send_request(MSP_RAW_IMU)
        # cmd_id, payload = self.msp.read_response(timeout=0.005)
        # if cmd_id == MSP_RAW_IMU:
        #     self.imu_data = self.msp.parse_imu_data(payload)
        # # Request attitude (optional, adds ~5ms)
        print(f"Ask att")
        self.msp.send_request(MSP_ATTITUDE)
        cmd_id, payload = self.msp.read_response()
        if cmd_id == MSP_ATTITUDE:
            print(f"Received att")
            self.attitude_data = self.msp.parse_attitude_data(payload)
            print(f"att: {self.attitude_data}")
    
    def send_control_command(self, roll, pitch, yaw, throttle):
        """
        Send control command to drone
        Values: 1000-2000 (1500 = center for roll/pitch/yaw)
        """
        # Safety checks
        if settings.ENABLE_SAFETY_CHECKS:
            roll = max(settings.RC_CENTER - settings.MAX_ROLL_PITCH_DEFLECTION,
                      min(settings.RC_CENTER + settings.MAX_ROLL_PITCH_DEFLECTION, roll))
            pitch = max(settings.RC_CENTER - settings.MAX_ROLL_PITCH_DEFLECTION,
                       min(settings.RC_CENTER + settings.MAX_ROLL_PITCH_DEFLECTION, pitch))
            yaw = max(settings.RC_CENTER - settings.MAX_YAW_DEFLECTION,
                     min(settings.RC_CENTER + settings.MAX_YAW_DEFLECTION, yaw))
            throttle = max(settings.RC_THROTTLE_MIN,
                          min(settings.RC_MAX, throttle))
        
        # Send command (fire-and-forget for maximum speed)
        self.msp.send_rc_command(roll, pitch, yaw, throttle)
        
        # Log data
        self._log_data(roll, pitch, yaw, throttle)
        
        return roll, pitch, yaw, throttle  # Return clamped values
    
    def control_loop(self, get_control_command_func, duration_seconds=None):
        """
        Main control loop
        
        Args:
            get_control_command_func: Callable that returns (roll, pitch, yaw, throttle)
                                     Gets called with (loop_count, imu_data, attitude_data)
            duration_seconds: Run for specified duration, or None for infinite
        """
        self.is_running = True
        self.loop_count = 0
        start_time = time.time()
        last_sensor_read = 0
        sensor_read_interval = 0.05  # Read sensors every 50ms (20 Hz)
        
        print(f"\n{'='*60}")
        print(f"Starting control loop at {settings.TARGET_LOOP_HZ} Hz")
        print(f"Press Ctrl+C to stop")
        print(f"{'='*60}\n")
        
        try:
            while self.is_running:
                # Start timing
                self.perf_monitor.start_loop()
                loop_start = time.perf_counter()
                
                # Read sensors periodically (not every loop to maintain speed)
                if (loop_start - last_sensor_read) > sensor_read_interval:
                    self._read_sensors_batch()
                    last_sensor_read = loop_start
                
                # # Get control command from user's algorithm
                # roll, pitch, yaw, throttle = get_control_command_func(
                #     self.loop_count,
                #     self.imu_data,
                #     self.attitude_data
                # )
                
                # # Send command to drone
                # roll, pitch, yaw, throttle = self.send_control_command(
                #     roll, pitch, yaw, throttle
                # )
                
                # Update counters
                self.loop_count += 1
                
                # End timing
                self.perf_monitor.end_loop()
                
                # Print statistics periodically
                # if self.loop_count % settings.PRINT_STATS_EVERY_N_LOOPS == 0:
                #     stats = self.perf_monitor.get_stats()
                #     print(f"Loop: {self.loop_count:6d} | "
                #           f"Rate: {stats['avg_hz']:6.1f} Hz | "
                #           f"Jitter: {stats['jitter_ms']:5.2f} ms | "
                #           f"CMD: R={roll:4d} P={pitch:4d} Y={yaw:4d} T={throttle:4d}")
                    
                    # Check for warnings
                    # is_ok, warning = self.perf_monitor.check_warnings(
                    #     settings.TARGET_LOOP_HZ,
                    #     settings.WARNING_THRESHOLD_HZ / settings.TARGET_LOOP_HZ
                    # )
                    # if not is_ok:
                    #     print(f"⚠ {warning}")
                
                # Check duration
                if duration_seconds and (time.time() - start_time) >= duration_seconds:
                    print(f"\nReached duration limit: {duration_seconds}s")
                    break
                
                # Sleep to maintain target rate
                elapsed = time.perf_counter() - loop_start
                if elapsed < settings.MAX_LOOP_TIME:
                    time.sleep(settings.MAX_LOOP_TIME - elapsed)
        
        except KeyboardInterrupt:
            print("\n\nControl loop interrupted by user")
        
        finally:
            self.is_running = False
            
            # Print final statistics
            print("\n")
            self.perf_monitor.print_stats()
            
            # MSP statistics
            msp_stats = self.msp.get_stats()
            print(f"MSP Statistics:")
            print(f"  Packets sent: {msp_stats['packets_sent']}")
            print(f"  Errors: {msp_stats['errors']}")
            print(f"  Error rate: {msp_stats['error_rate']*100:.2f}%")
    
    def get_log_data(self):
        """Get logged data for analysis"""
        return self.log_data