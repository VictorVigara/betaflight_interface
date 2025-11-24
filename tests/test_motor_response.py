#!/usr/bin/env python3
"""
Motor Response Test Suite
Test motor response to various command patterns
"""
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time
import math
import matplotlib.pyplot as plt
from collections import deque
from core import BetaflightInterface
from config import settings
from core.performance_monitor import PerformanceMonitor

class MotorResponseTester:
    """Test motor response to throttle commands"""
    
    def __init__(self):
        self.bf = BetaflightInterface(
            port_name=settings.SERIAL_PORT,
            baud_rate=settings.BAUD_RATE
        )
        self.connected = False
        self.perf = PerformanceMonitor()
    
    def connect(self):
        """Connect to flight controller"""
        print("\n" + "="*60)
        print("Connecting to Flight Controller")
        print("="*60)
        
        if self.bf.connect():
            print("✓ Connected successfully!\n")
            self.connected = True
            return True
        else:
            print("✗ Connection failed!\n")
            return False
    
    def disconnect(self):
        """Disconnect from flight controller"""
        self.bf.disconnect()
        print("✓ Disconnected\n")
        self.connected = False
    
    def safety_check(self):
        """Safety check before motor tests"""
        print("\n" + "="*60)
        print("⚠️  MOTOR RESPONSE TEST - SAFETY CHECK")
        print("="*60)
        print("\n⚠️  WARNING: This will spin the motors!")
        print("\nBefore continuing, ensure:")
        print("  1. ✓ Propellers are REMOVED")
        print("  2. ✓ Drone is secured to a stable surface")
        print("  3. ✓ Battery is connected")
        print("  4. ✓ MSP Override mode is enabled in Betaflight")
        print("  5. ✓ You are ready to disconnect power quickly if needed")
        print("  6. ✓ No people or objects near the drone")
        
        print("\n" + "="*60)
        response = input("\nType 'YES' in capital letters to continue: ")
        
        return response == "YES"
    
    def arm_check(self):
        """Check if FC is armed"""
        status = self.bf.read_status()
        if status:
            return status['modes']['arm']
        return False
    
    # ==================== SINE WAVE TEST ====================
    
    def test_sine_wave(self, duration=10, frequency=0.5, min_throttle=1100, max_throttle=1300, 
                       sample_rate=50):
        """
        Sine wave throttle test
        
        Args:
            duration: Test duration in seconds
            frequency: Sine wave frequency in Hz (default 0.5Hz = 2 second period)
            min_throttle: Minimum throttle value (1000-2000)
            max_throttle: Maximum throttle value (1000-2000)
            sample_rate: Commands per second (default 50Hz)
        """
        print("\n" + "="*60)
        print("SINE WAVE THROTTLE TEST")
        print("="*60)
        print(f"Duration: {duration}s")
        print(f"Frequency: {frequency}Hz (Period: {1/frequency:.1f}s)")
        print(f"Throttle range: {min_throttle} - {max_throttle}")
        print(f"Sample rate: {sample_rate}Hz")
        
        if not self.safety_check():
            print("\nTest cancelled.")
            return
        
        # Data storage
        timestamps = []
        throttle_commands = []
        motor_speeds = [[], [], [], []]  # 4 motors
        
        print("\n⚠️  Starting in 3 seconds...")
        for i in range(3, 0, -1):
            print(f"   {i}...")
            time.sleep(1)
        
        print("\n✓ Test running - Press Ctrl+C to stop early\n")
        
        start_time = time.time()
        cycle = 0
        
        try:
            while (time.time() - start_time) < duration:
                cycle_start = time.time()
                elapsed = time.time() - start_time
                
                # Calculate sine wave throttle
                amplitude = (max_throttle - min_throttle) / 2
                offset = (max_throttle + min_throttle) / 2
                throttle = int(offset + amplitude * math.sin(2 * math.pi * frequency * elapsed))
                
                # Send command (center stick, varying throttle)
                self.bf.send_rc_command(
                    roll=1500,
                    pitch=1500,
                    yaw=1500,
                    throttle=throttle
                )
                
                # Read motor response
                motors = self.bf.read_motors()
                
                # Store data
                timestamps.append(elapsed)
                throttle_commands.append(throttle)
                
                if motors:
                    for i in range(4):
                        motor_id = str(i + 1)
                        motor_speeds[i].append(motors.get(motor_id, 0))
                else:
                    # If read fails, append last values
                    for i in range(4):
                        motor_speeds[i].append(motor_speeds[i][-1] if motor_speeds[i] else 0)
                
                cycle += 1
                
                # Print status
                if motors:
                    print(f"[{elapsed:5.1f}s] Throttle: {throttle:4d} | "
                          f"M1={motors.get('1', 0):4d} M2={motors.get('2', 0):4d} "
                          f"M3={motors.get('3', 0):4d} M4={motors.get('4', 0):4d}",
                          end='\r')
                
                # Maintain sample rate
                cycle_time = time.time() - cycle_start
                sleep_time = (1.0 / sample_rate) - cycle_time
                if sleep_time > 0:
                    time.sleep(sleep_time)
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted by user")
        
        finally:
            # Send safe throttle
            print("\n\n✓ Sending safe throttle (1000)...")
            for _ in range(5):
                self.bf.send_rc_command(1500, 1500, 1500, 1000)
                time.sleep(0.02)
            
            print("✓ Test complete\n")
        
        # Plot results
        if timestamps:
            self._plot_results(timestamps, throttle_commands, motor_speeds, "Sine Wave Test")
    
    # ==================== STEP RESPONSE TEST ====================
    
    def test_step_response(self, step_duration=3, levels=[1100, 1150, 1200, 1250, 1100],
                          sample_rate=50):
        """
        Step response test
        
        Args:
            step_duration: Duration of each step in seconds
            levels: List of throttle levels to test
            sample_rate: Commands per second (default 50Hz)
        """
        print("\n" + "="*60)
        print("STEP RESPONSE TEST")
        print("="*60)
        print(f"Steps: {levels}")
        print(f"Duration per step: {step_duration}s")
        print(f"Total duration: {len(levels) * step_duration}s")
        print(f"Sample rate: {sample_rate}Hz")
        
        if not self.safety_check():
            print("\nTest cancelled.")
            return
        
        # Data storage
        timestamps = []
        throttle_commands = []
        motor_speeds = [[], [], [], []]
        
        print("\n⚠️  Starting in 3 seconds...")
        for i in range(3, 0, -1):
            print(f"   {i}...")
            time.sleep(1)
        
        print("\n✓ Test running - Press Ctrl+C to stop early\n")
        
        start_time = time.time()
        cycle = 0
        current_step = 0
        
        try:
            while current_step < len(levels):
                cycle_start = time.time()
                elapsed = time.time() - start_time
                
                # Determine current throttle level
                step_index = int(elapsed / step_duration)
                if step_index >= len(levels):
                    break
                
                throttle = levels[step_index]
                
                # Send command
                self.bf.send_rc_command(
                    roll=1500,
                    pitch=1500,
                    yaw=1500,
                    throttle=throttle
                )
                
                # Read motor response
                motors = self.bf.read_motors()
                
                # Store data
                timestamps.append(elapsed)
                throttle_commands.append(throttle)
                
                if motors:
                    for i in range(4):
                        motor_id = str(i + 1)
                        motor_speeds[i].append(motors.get(motor_id, 0))
                else:
                    for i in range(4):
                        motor_speeds[i].append(motor_speeds[i][-1] if motor_speeds[i] else 0)
                
                cycle += 1
                current_step = step_index
                
                # Print status
                step_time = elapsed - (step_index * step_duration)
                if motors:
                    print(f"[{elapsed:5.1f}s] Step {step_index+1}/{len(levels)} "
                          f"({step_time:.1f}/{step_duration}s) | "
                          f"Throttle: {throttle:4d} | "
                          f"M1={motors.get('1', 0):4d} M2={motors.get('2', 0):4d} "
                          f"M3={motors.get('3', 0):4d} M4={motors.get('4', 0):4d}",
                          end='\r')
                
                # Maintain sample rate
                # cycle_time = time.time() - cycle_start
                # sleep_time = (1.0 / sample_rate) - cycle_time
                # if sleep_time > 0:
                #     time.sleep(sleep_time)
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted by user")
        
        finally:
            # Send safe throttle
            print("\n\n✓ Sending safe throttle (1000)...")
            for _ in range(5):
                self.bf.send_rc_command(1500, 1500, 1500, 1000)
                time.sleep(0.02)
            
            print("✓ Test complete\n")
        
        # Plot results
        if timestamps:
            self._plot_results(timestamps, throttle_commands, motor_speeds, "Step Response Test")
    
    # ==================== RAMP TEST ====================
    
    def test_ramp(self, duration=10, min_throttle=1100, max_throttle=1300, sample_rate=50):
        """
        Linear ramp throttle test
        
        Args:
            duration: Test duration in seconds
            min_throttle: Starting throttle
            max_throttle: Ending throttle
            sample_rate: Commands per second
        """
        print("\n" + "="*60)
        print("RAMP THROTTLE TEST")
        print("="*60)
        print(f"Duration: {duration}s")
        print(f"Throttle: {min_throttle} → {max_throttle}")
        print(f"Sample rate: {sample_rate}Hz")
        
        if not self.safety_check():
            print("\nTest cancelled.")
            return
        
        # Data storage
        timestamps = []
        throttle_commands = []
        motor_speeds = [[], [], [], []]
        
        print("\n⚠️  Starting in 3 seconds...")
        for i in range(3, 0, -1):
            print(f"   {i}...")
            time.sleep(1)
        
        print("\n✓ Test running - Press Ctrl+C to stop early\n")
        
        start_time = time.time()
        
        try:
            while (time.time() - start_time) < duration:
                self.perf.start_loop()
                cycle_start = time.time()
                elapsed = time.time() - start_time
                
                # Calculate linear ramp
                progress = elapsed / duration
                throttle = int(min_throttle + (max_throttle - min_throttle) * progress)
                
                # Send command
                # self.bf.send_rc_command(1500, 1500, 1500, throttle)
                
                # Read motors
                motors = self.bf.read_motors()
                
                # Store data
                timestamps.append(elapsed)
                throttle_commands.append(throttle)
                
                if motors:
                    for i in range(4):
                        motor_speeds[i].append(motors.get(str(i + 1), 0))
                else:
                    for i in range(4):
                        motor_speeds[i].append(motor_speeds[i][-1] if motor_speeds[i] else 0)
                
                # Print status
                if motors:
                    print(f"[{elapsed:5.1f}s] Throttle: {throttle:4d} ({progress*100:.0f}%) | "
                          f"M1={motors.get('1', 0):4d} M2={motors.get('2', 0):4d} "
                          f"M3={motors.get('3', 0):4d} M4={motors.get('4', 0):4d}",
                          end='\r')
                self.perf.end_loop()
                
                # Maintain rate
                # sleep_time = (1.0 / sample_rate) - (time.time() - cycle_start)
                # if sleep_time > 0:
                #     time.sleep(sleep_time)
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Test interrupted")
            print("\n")
            self.perf.print_stats()
        
        finally:
            print("\n\n✓ Sending safe throttle...")
            for _ in range(5):
                self.bf.send_rc_command(1500, 1500, 1500, 1000)
                time.sleep(0.02)
            print("✓ Test complete\n")
            print("\n")
            self.perf.print_stats()
        
        if timestamps:
            self._plot_results(timestamps, throttle_commands, motor_speeds, "Ramp Test")
    
    # ==================== PLOTTING ====================
    
    def _plot_results(self, timestamps, throttle_commands, motor_speeds, title):
        """Plot test results"""
        print("\n📊 Generating plots...")
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        fig.suptitle(title, fontsize=16)
        
        # Plot 1: Throttle command
        ax1.plot(timestamps, throttle_commands, 'k-', linewidth=2, label='Throttle Command')
        ax1.set_ylabel('Throttle Command', fontsize=12)
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='upper right')
        
        # Plot 2: Motor responses
        colors = ['red', 'blue', 'green', 'orange']
        for i, (speeds, color) in enumerate(zip(motor_speeds, colors)):
            if speeds:
                ax2.plot(timestamps, speeds, color=color, label=f'Motor {i+1}', linewidth=1.5)
        
        ax2.set_xlabel('Time (seconds)', fontsize=12)
        ax2.set_ylabel('Motor Speed', fontsize=12)
        ax2.grid(True, alpha=0.3)
        ax2.legend(loc='upper right')
        
        plt.tight_layout()
        
        # Save plot
        filename = f"motor_test_{int(time.time())}.png"
        plt.savefig(filename, dpi=150)
        print(f"✓ Plot saved as: {filename}")
        
        plt.show()
        print("✓ Plot window closed\n")
    
    # ==================== MENU ====================
    
    def show_menu(self):
        """Display menu"""
        print("\n" + "="*60)
        print("Motor Response Test Suite")
        print("="*60)
        
        if not self.connected:
            print("\n⚠️  Not connected! Select 'c' to connect first.")
        
        print("\nCONNECTION:")
        print("  c. Connect to FC")
        print("  d. Disconnect")
        
        print("\nTESTS:")
        print("  1. Sine Wave Test (smooth oscillation)")
        print("  2. Step Response Test (discrete levels)")
        print("  3. Ramp Test (linear increase)")
        print("  4. Custom Sine Wave Test")
        print("  5. Custom Step Test")
        
        print("\nOTHER:")
        print("  q. Quit")
        
        print("\nChoice: ", end='')
    
    def run(self):
        """Main loop"""
        print("="*60)
        print("Motor Response Test Suite")
        print("="*60)
        
        try:
            while True:
                self.show_menu()
                choice = input().strip().lower()
                
                if choice == 'q':
                    if self.connected:
                        self.disconnect()
                    print("Goodbye!")
                    break
                
                elif choice == 'c':
                    self.connect()
                
                elif choice == 'd':
                    if self.connected:
                        self.disconnect()
                
                elif choice == '1':
                    if not self.connected:
                        print("\n✗ Connect first!")
                        continue
                    self.test_sine_wave(
                        duration=10,
                        frequency=0.5,
                        min_throttle=1100,
                        max_throttle=1300
                    )
                
                elif choice == '2':
                    if not self.connected:
                        print("\n✗ Connect first!")
                        continue
                    self.test_step_response(
                        step_duration=3,
                        levels=[1100, 1150, 1200, 1250, 1200, 1150, 1100]
                    )
                
                elif choice == '3':
                    if not self.connected:
                        print("\n✗ Connect first!")
                        continue
                    self.test_ramp(
                        duration=10,
                        min_throttle=1100,
                        max_throttle=1300
                    )
                
                elif choice == '4':
                    if not self.connected:
                        print("\n✗ Connect first!")
                        continue
                    try:
                        duration = float(input("Duration (seconds, default 10): ") or "10")
                        freq = float(input("Frequency (Hz, default 0.5): ") or "0.5")
                        min_t = int(input("Min throttle (default 1100): ") or "1100")
                        max_t = int(input("Max throttle (default 1300): ") or "1300")
                        self.test_sine_wave(duration, freq, min_t, max_t)
                    except ValueError:
                        print("✗ Invalid input")
                
                elif choice == '5':
                    if not self.connected:
                        print("\n✗ Connect first!")
                        continue
                    try:
                        levels_input = input("Throttle levels (comma-separated, e.g., 1100,1200,1300): ")
                        levels = [int(x.strip()) for x in levels_input.split(',')]
                        duration = float(input("Duration per step (seconds, default 3): ") or "3")
                        self.test_step_response(duration, levels)
                    except ValueError:
                        print("✗ Invalid input")
                        
                
                
                else:
                    print("\n✗ Invalid choice")
        
        except KeyboardInterrupt:
            print("\n\nInterrupted")
            if self.connected:
                # Emergency safe throttle
                print("\n⚠️  Sending emergency safe throttle...")
                for _ in range(10):
                    self.bf.send_rc_command(1500, 1500, 1500, 1000)
                    time.sleep(0.01)
                self.disconnect()
        
        except Exception as e:
            print(f"\n✗ Error: {e}")
            if self.connected:
                # Emergency safe throttle
                print("\n⚠️  Sending emergency safe throttle...")
                for _ in range(10):
                    self.bf.send_rc_command(1500, 1500, 1500, 1000)
                    time.sleep(0.01)
                self.disconnect()


def main():
    """Entry point"""
    tester = MotorResponseTester()
    tester.run()


if __name__ == "__main__":
    main()