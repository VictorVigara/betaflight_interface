#!/usr/bin/env python3
"""
Betaflight Interface Test Suite
Interactive menu to test all read/write functions
"""

import time
from core.betaflight_interface import BetaflightInterface
from config import settings


class BetaflightTester:
    """Interactive tester for BetaflightInterface"""
    
    def __init__(self):
        self.bf = BetaflightInterface(
            port_name=settings.SERIAL_PORT,
            baud_rate=settings.BAUD_RATE
        )
        self.connected = False
    
    def connect(self):
        """Connect to flight controller"""
        print("\n" + "="*60)
        print("Connecting to Flight Controller")
        print("="*60)
        print(f"Port: {self.bf.port_name}")
        print(f"Baud: {self.bf.baud_rate}")

        try:
            self.bf.connect()
            print("✓ Connected successfully!\n")
            self.connected = True
            return True
        except ConnectionError as e:
            print(f"✗ Connection failed: {e}\n")
            return False
    
    def disconnect(self):
        """Disconnect from flight controller"""
        self.bf.disconnect()
        print("✓ Disconnected\n")
        self.connected = False
    
    # ==================== READ FUNCTIONS ====================
    
    def test_read_status(self):
        """Test read_status()"""
        print("\n" + "="*60)
        print("TEST: read_status()")
        print("="*60)
        
        status = self.bf.read_status()
        
        if status:
            print("✓ Status received:")
            print(f"  Cycle Time: {status['cycle_time']}µs ({1000000/status['cycle_time']:.1f} Hz)")
            print(f"  I2C Errors: {status['i2c_errors']}")
            print("\n  Sensors:")
            print(f"    ACC:  {'✓' if status['sensors']['acc'] else '✗'}")
            print(f"    BARO: {'✓' if status['sensors']['baro'] else '✗'}")
            print(f"    MAG:  {'✓' if status['sensors']['mag'] else '✗'}")
            print(f"    GPS:  {'✓' if status['sensors']['gps'] else '✗'}")
            print("\n  Flight Modes:")
            print(f"    ARM:     {'✓' if status['modes']['arm'] else '✗'}")
            print(f"    ANGLE:   {'✓' if status['modes']['angle'] else '✗'}")
            print(f"    HORIZON: {'✓' if status['modes']['horizon'] else '✗'}")
            print(f"    BARO:    {'✓' if status['modes']['baro'] else '✗'}")
        else:
            print("✗ Failed to read status")
    
    def test_read_imu(self):
        """Test read_imu() - single read"""
        print("\n" + "="*60)
        print("TEST: read_imu()")
        print("="*60)

        imu = self.bf.read_imu()

        if imu:
            print("✓ IMU data received:")
            print("\n  Accelerometer (g):")
            print(f"    X: {imu['acc']['x']:7.3f}")
            print(f"    Y: {imu['acc']['y']:7.3f}")
            print(f"    Z: {imu['acc']['z']:7.3f}")
            print("\n  Gyroscope (deg/s):")
            print(f"    X: {imu['gyro']['x']:7.1f}")
            print(f"    Y: {imu['gyro']['y']:7.1f}")
            print(f"    Z: {imu['gyro']['z']:7.1f}")
            print("\n  Magnetometer (raw):")
            print(f"    X: {imu['mag']['x']:7.0f}")
            print(f"    Y: {imu['mag']['y']:7.0f}")
            print(f"    Z: {imu['mag']['z']:7.0f}")
        else:
            print("✗ Failed to read IMU")

    def benchmark_imu(self):
        """Benchmark IMU read frequency"""
        print("\n" + "="*60)
        print("BENCHMARK: IMU Read Frequency")
        print("="*60)
        print("Press Ctrl+C to stop and see statistics...\n")

        cycle = 0
        success = 0
        hz_samples = []
        last_time = time.time()

        try:
            while True:
                cycle += 1
                imu = self.bf.read_imu()

                if imu:
                    success += 1
                    elapsed = (time.time() - last_time) * 1000
                    last_time = time.time()
                    hz = 1000 / elapsed if elapsed > 0 else 0
                    hz_samples.append(hz)
                    success_rate = (success / cycle) * 100

                    print(f"[{cycle:5d}] {elapsed:5.1f}ms ({hz:5.1f}Hz) | "
                          f"Success: {success_rate:5.1f}% | "
                          f"Acc.Z={imu['acc']['z']:5.2f}g",
                          end='\r')

        except KeyboardInterrupt:
            print(f"\n\nStopped after {cycle} cycles")
            print(f"Success rate: {success}/{cycle} ({success/cycle*100:.1f}%)")

            if hz_samples:
                print(f"\nIMU Frequency Statistics:")
                print(f"  Mean:   {sum(hz_samples)/len(hz_samples):5.1f} Hz")
                print(f"  Median: {sorted(hz_samples)[len(hz_samples)//2]:5.1f} Hz")
                print(f"  Min:    {min(hz_samples):5.1f} Hz")
                print(f"  Max:    {max(hz_samples):5.1f} Hz")

    def test_read_attitude(self):
        """Test read_attitude() - single read"""
        print("\n" + "="*60)
        print("TEST: read_attitude()")
        print("="*60)

        att = self.bf.read_attitude()

        if att:
            print("✓ Attitude data received:")
            print(f"  Roll:  {att['roll']:7.1f}°")
            print(f"  Pitch: {att['pitch']:7.1f}°")
            print(f"  Yaw:   {att['yaw']:7.1f}°")
        else:
            print("✗ Failed to read attitude")

    def benchmark_attitude(self):
        """Benchmark Attitude read frequency"""
        print("\n" + "="*60)
        print("BENCHMARK: Attitude Read Frequency")
        print("="*60)
        print("Press Ctrl+C to stop and see statistics...\n")

        cycle = 0
        success = 0
        hz_samples = []
        last_time = time.time()

        try:
            while True:
                cycle += 1
                att = self.bf.read_attitude()

                if att:
                    success += 1
                    elapsed = (time.time() - last_time) * 1000
                    last_time = time.time()
                    hz = 1000 / elapsed if elapsed > 0 else 0
                    hz_samples.append(hz)
                    success_rate = (success / cycle) * 100

                    print(f"[{cycle:5d}] {elapsed:5.1f}ms ({hz:5.1f}Hz) | "
                          f"Success: {success_rate:5.1f}% | "
                          f"Roll={att['roll']:5.1f}° Pitch={att['pitch']:5.1f}°",
                          end='\r')

        except KeyboardInterrupt:
            print(f"\n\nStopped after {cycle} cycles")
            print(f"Success rate: {success}/{cycle} ({success/cycle*100:.1f}%)")

            if hz_samples:
                print(f"\nAttitude Frequency Statistics:")
                print(f"  Mean:   {sum(hz_samples)/len(hz_samples):5.1f} Hz")
                print(f"  Median: {sorted(hz_samples)[len(hz_samples)//2]:5.1f} Hz")
                print(f"  Min:    {min(hz_samples):5.1f} Hz")
                print(f"  Max:    {max(hz_samples):5.1f} Hz")

    def test_read_motors(self):
        """Test read_motors()"""
        print("\n" + "="*60)
        print("TEST: read_motors()")
        print("="*60)
        
        motors = self.bf.read_motors()
        
        if motors:
            print("✓ Motor data received:")
            for motor_id, speed in motors.items():
                bar = '█' * (speed // 40)
                print(f"  Motor {motor_id}: {speed:4d}  {bar}")
        else:
            print("✗ Failed to read motors")
    
    def test_read_rc(self):
        """Test read_rc()"""
        print("\n" + "="*60)
        print("TEST: read_rc()")
        print("="*60)
        
        rc = self.bf.read_rc()
        
        if rc:
            print("✓ RC data received:")
            
            channels = [
                ('Roll', rc['roll']),
                ('Pitch', rc['pitch']),
                ('Yaw', rc['yaw']),
                ('Throttle', rc['throttle']),
                ('AUX1', rc['aux1']),
                ('AUX2', rc['aux2']),
                ('AUX3', rc['aux3']),
                ('AUX4', rc['aux4'])
            ]
            
            for label, value in channels:
                # Visual bar
                center = 1500
                offset = value - center
                if offset >= 0:
                    bar = ' ' * 20 + '|' + '█' * (offset // 10)
                else:
                    bar = '█' * (-offset // 10) + '|' + ' ' * 20
                
                print(f"  {label:9s}: {value:4d}  {bar[:40]}")
        else:
            print("✗ Failed to read RC")
    
    def test_read_altitude(self):
        """Test read_altitude()"""
        print("\n" + "="*60)
        print("TEST: read_altitude()")
        print("="*60)
        
        alt = self.bf.read_altitude()
        
        if alt:
            print("✓ Altitude data received:")
            print(f"  Altitude: {alt['altitude']:7.2f} m")
            print(f"  Vario:    {alt['vario']:7.2f} m/s")
        else:
            print("✗ Failed to read altitude")
    
    def test_read_analog(self):
        """Test read_analog()"""
        print("\n" + "="*60)
        print("TEST: read_analog()")
        print("="*60)
        
        analog = self.bf.read_analog()
        
        if analog:
            print("✓ Analog data received:")
            print(f"  Battery:   {analog['vbat']:.2f} V")
            print(f"  RSSI:      {analog['rssi']:4d} / 1023  ({analog['rssi']/1023*100:.0f}%)")
            print(f"  Current:   {analog['current']:.2f} A")
            print(f"  Power Sum: {analog['power_sum']}")
        else:
            print("✗ Failed to read analog")
    
    def test_read_imu_attitude(self):
        """Test read_imu_attitude() - optimized dual read"""
        print("\n" + "="*60)
        print("TEST: read_imu_attitude() - Optimized Dual Read")
        print("="*60)
        
        start = time.time()
        imu, att = self.bf.read_imu_attitude()
        elapsed = (time.time() - start) * 1000
        
        if imu and att:
            print(f"✓ Both IMU and Attitude received in {elapsed:.1f}ms")
            print("\n  IMU Accelerometer (g):")
            print(f"    Z: {imu['acc']['z']:7.3f}")
            print("\n  Attitude:")
            print(f"    Roll:  {att['roll']:7.1f}°")
            print(f"    Pitch: {att['pitch']:7.1f}°")
        elif imu:
            print(f"⚠ Only IMU received in {elapsed:.1f}ms (Attitude missing)")
        elif att:
            print(f"⚠ Only Attitude received in {elapsed:.1f}ms (IMU missing)")
        else:
            print(f"✗ Failed to read both (took {elapsed:.1f}ms)")
    
    # ==================== WRITE FUNCTIONS ====================
    
    def test_send_rc_center(self):
        """Test send_rc_command() - center position"""
        print("\n" + "="*60)
        print("TEST: send_rc_command() - Center Position")
        print("="*60)
        print("⚠ WARNING: This will send commands to the drone!")
        print("Make sure:")
        print("  - Propellers are REMOVED")
        print("  - MSP Override is enabled")
        print("  - Drone is secured")
        
        response = input("\nContinue? [y/N]: ")
        if response.lower() != 'y':
            print("Cancelled.")
            return
        
        print("\nSending center position (1500, 1500, 1500, 1100)...")
        self.bf.send_rc_command(
            roll=1500,
            pitch=1500,
            yaw=1500,
            throttle=1100
        )
        
        time.sleep(0.5)
        
        # Verify by reading RC
        rc = self.bf.read_rc()
        if rc:
            print("✓ Command sent. FC readings:")
            print(f"  Roll:     {rc['roll']}")
            print(f"  Pitch:    {rc['pitch']}")
            print(f"  Yaw:      {rc['yaw']}")
            print(f"  Throttle: {rc['throttle']}")
        else:
            print("✓ Command sent (verification failed)")
    
    def test_send_rc_custom(self):
        """Test send_rc_command() - custom values"""
        print("\n" + "="*60)
        print("TEST: send_rc_command() - Custom Values")
        print("="*60)
        print("⚠ WARNING: This will send commands to the drone!")
        
        response = input("\nContinue? [y/N]: ")
        if response.lower() != 'y':
            print("Cancelled.")
            return
        
        try:
            roll = int(input("Roll (1000-2000, default 1500): ") or "1500")
            pitch = int(input("Pitch (1000-2000, default 1500): ") or "1500")
            yaw = int(input("Yaw (1000-2000, default 1500): ") or "1500")
            throttle = int(input("Throttle (1000-2000, default 1100): ") or "1100")
            
            print(f"\nSending: R={roll} P={pitch} Y={yaw} T={throttle}")
            self.bf.send_rc_command(roll, pitch, yaw, throttle)
            
            time.sleep(0.5)
            
            # Verify
            rc = self.bf.read_rc()
            if rc:
                print("✓ Command sent. FC readings:")
                print(f"  Roll:     {rc['roll']}")
                print(f"  Pitch:    {rc['pitch']}")
                print(f"  Yaw:      {rc['yaw']}")
                print(f"  Throttle: {rc['throttle']}")
            else:
                print("✓ Command sent (verification failed)")
                
        except ValueError:
            print("✗ Invalid input")
    
    # ==================== CONTINUOUS MONITORING ====================

    def test_continuous_imu_attitude(self):
        """Continuously read IMU and Attitude with per-message frequency tracking"""
        print("\n" + "="*60)
        print("CONTINUOUS: IMU + Attitude Monitoring")
        print("="*60)
        print("Press Ctrl+C to stop and see statistics...\n")

        cycle = 0
        imu_success = 0
        att_success = 0

        # Per-message frequency tracking
        hz_imu_samples = []
        hz_att_samples = []
        last_imu_time = time.time()
        last_att_time = time.time()

        try:
            while True:
                cycle += 1
                imu, att = self.bf.read_imu_attitude()

                # Track IMU frequency
                if imu:
                    imu_success += 1
                    now = time.time()
                    elapsed_imu = (now - last_imu_time) * 1000
                    last_imu_time = now
                    hz_imu = 1000 / elapsed_imu if elapsed_imu > 0 else 0
                    hz_imu_samples.append(hz_imu)

                # Track Attitude frequency
                if att:
                    att_success += 1
                    now = time.time()
                    elapsed_att = (now - last_att_time) * 1000
                    last_att_time = now
                    hz_att = 1000 / elapsed_att if elapsed_att > 0 else 0
                    hz_att_samples.append(hz_att)

                # Display status
                imu_rate = (imu_success / cycle) * 100
                att_rate = (att_success / cycle) * 100

                if imu and att:
                    print(f"[{cycle:5d}] IMU:{hz_imu:5.1f}Hz ATT:{hz_att:5.1f}Hz | "
                          f"OK: {imu_rate:4.1f}%/{att_rate:4.1f}% | "
                          f"Roll={att['roll']:5.1f}° Acc.Z={imu['acc']['z']:5.2f}g",
                          end='\r')
                elif imu:
                    print(f"[{cycle:5d}] IMU:{hz_imu:5.1f}Hz ATT:---.--Hz | "
                          f"OK: {imu_rate:4.1f}%/{att_rate:4.1f}% | "
                          f"Acc.Z={imu['acc']['z']:5.2f}g",
                          end='\r')
                elif att:
                    print(f"[{cycle:5d}] IMU:---.--Hz ATT:{hz_att:5.1f}Hz | "
                          f"OK: {imu_rate:4.1f}%/{att_rate:4.1f}% | "
                          f"Roll={att['roll']:5.1f}°",
                          end='\r')

        except KeyboardInterrupt:
            print(f"\n\nStopped after {cycle} cycles")
            print(f"Success rate: IMU={imu_success}/{cycle} ({imu_success/cycle*100:.1f}%), "
                  f"ATT={att_success}/{cycle} ({att_success/cycle*100:.1f}%)")

            if hz_imu_samples:
                print(f"\nIMU Frequency Statistics:")
                print(f"  Mean:   {sum(hz_imu_samples)/len(hz_imu_samples):5.1f} Hz")
                print(f"  Median: {sorted(hz_imu_samples)[len(hz_imu_samples)//2]:5.1f} Hz")
                print(f"  Min:    {min(hz_imu_samples):5.1f} Hz")
                print(f"  Max:    {max(hz_imu_samples):5.1f} Hz")

            if hz_att_samples:
                print(f"\nAttitude Frequency Statistics:")
                print(f"  Mean:   {sum(hz_att_samples)/len(hz_att_samples):5.1f} Hz")
                print(f"  Median: {sorted(hz_att_samples)[len(hz_att_samples)//2]:5.1f} Hz")
                print(f"  Min:    {min(hz_att_samples):5.1f} Hz")
                print(f"  Max:    {max(hz_att_samples):5.1f} Hz")

    # ==================== MENU ====================
    
    def show_menu(self):
        """Display main menu"""
        print("\n" + "="*60)
        print("Betaflight Interface Test Suite")
        print("="*60)
        
        if not self.connected:
            print("\n⚠ Not connected! Select option 'c' to connect first.")
        
        print("\nCONNECTION:")
        print("  c. Connect to FC")
        print("  d. Disconnect from FC")
        
        print("\nREAD TESTS (Single):")
        print("  1. read_status()")
        print("  2. read_imu()")
        print("  3. read_attitude()")
        print("  4. read_motors()")
        print("  5. read_rc()")
        print("  6. read_altitude()")
        print("  7. read_analog()")
        print("  8. read_imu_attitude() - Dual read")

        print("\nWRITE TESTS:")
        print("  w1. send_rc_command() - Center position")
        print("  w2. send_rc_command() - Custom values")

        print("\nBENCHMARKS (Ctrl+C to stop):")
        print("  b1. Benchmark IMU read frequency")
        print("  b2. Benchmark Attitude read frequency")

        print("\nCONTINUOUS MONITORING (Ctrl+C to stop):")
        print("  m.  Monitor IMU + Attitude (same rate)")
        
        print("\nOTHER:")
        print("  q. Quit")
        
        print("\nChoice: ", end='')
    
    def run(self):
        """Main loop"""
        print("="*60)
        print("Betaflight Interface Test Suite")
        print("="*60)
        
        tests = {
            'c': self.connect,
            'd': self.disconnect,
            '1': self.test_read_status,
            '2': self.test_read_imu,
            '3': self.test_read_attitude,
            '4': self.test_read_motors,
            '5': self.test_read_rc,
            '6': self.test_read_altitude,
            '7': self.test_read_analog,
            '8': self.test_read_imu_attitude,
            'w1': self.test_send_rc_center,
            'w2': self.test_send_rc_custom,
            'b1': self.benchmark_imu,
            'b2': self.benchmark_attitude,
            'm': self.test_continuous_imu_attitude,
        }
        
        try:
            while True:
                self.show_menu()
                choice = input().strip().lower()
                
                if choice == 'q':
                    if self.connected:
                        self.disconnect()
                    print("Goodbye!")
                    break
                
                if choice in tests:
                    if choice not in ['c', 'd', 'q'] and not self.connected:
                        print("\n✗ Please connect first (option 'c')")
                        input("\nPress Enter to continue...")
                        continue
                    
                    tests[choice]()
                    input("\nPress Enter to continue...")
                else:
                    print("\n✗ Invalid choice")
                    input("\nPress Enter to continue...")
        
        except KeyboardInterrupt:
            print("\n\nInterrupted by user")
            if self.connected:
                self.disconnect()
        except Exception as e:
            print(f"\n\n✗ Error: {e}")
            if self.connected:
                self.disconnect()


def main():
    """Entry point"""
    tester = BetaflightTester()
    tester.run()


if __name__ == "__main__":
    main()