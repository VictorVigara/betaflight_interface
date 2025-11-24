#!/usr/bin/env python3
"""
Main entry point for racing drone bridge testing
"""
import sys
import argparse
from core.fast_controller import FastController
from tests.test_sine_controller import SineWaveController
from tests.test_random_controller import RandomStepController, RandomSmoothController
from config import settings
from plotting.realtime_plotter import RealtimePlotter
import threading


def main():
    parser = argparse.ArgumentParser(description='Racing Drone Bridge - High-Speed Control Testing')
    parser.add_argument('--controller', type=str, default='sine',
                       choices=['sine', 'random', 'random_smooth'],
                       help='Test controller type (default: sine)')
    parser.add_argument('--duration', type=int, default=30,
                       help='Test duration in seconds (default: 30)')
    parser.add_argument('--target-hz', type=int, default=settings.TARGET_LOOP_HZ,
                       help=f'Target loop frequency in Hz (default: {settings.TARGET_LOOP_HZ})')
    parser.add_argument('--no-log', action='store_true',
                       help='Disable logging to file')
    parser.add_argument('--analyze', action='store_true',
                       help='Analyze latest log after test completes')
    
    args = parser.parse_args()
    
    # Update settings from args
    settings.TARGET_LOOP_HZ = args.target_hz
    settings.MAX_LOOP_TIME = 1.0 / args.target_hz
    settings.LOG_ENABLED = not args.no_log
    
    # Print banner
    print("\n" + "="*70)
    print(" "*20 + "RACING DRONE BRIDGE")
    print(" "*15 + "Control Testing")
    print("="*70)
    print(f"\nConfiguration:")
    print(f"  Controller:     {args.controller}")
    print(f"  Target Rate:    {args.target_hz} Hz")
    print(f"  Duration:       {args.duration} seconds")
    print(f"  Logging:        {'Enabled' if settings.LOG_ENABLED else 'Disabled'}")
    print(f"  Serial Port:    {settings.SERIAL_PORT}")
    print(f"  Baud Rate:      {settings.BAUD_RATE}")
    print("="*70 + "\n")
    
    # Create controller
    fast_controller = FastController()

    # Connect to drone
    if not fast_controller.connect():
        print("\n✗ Failed to connect to flight controller")
        print("  Check that:")
        print(f"  - Flight controller is connected to {settings.SERIAL_PORT}")
        print(f"  - Baud rate is set to {settings.BAUD_RATE} in Betaflight")
        print("  - No other programs are using the serial port")
        return 1
    
    try:
        # Create test controller
        print(f"\nInitializing {args.controller} controller...")
        if args.controller == 'sine':
            test_controller = SineWaveController()
        elif args.controller == 'random':
            test_controller = RandomStepController()
        elif args.controller == 'random_smooth':
            test_controller = RandomSmoothController()
       
        
        # Define control function wrapper
        def control_function(loop_count, imu_data, attitude_data):
            return test_controller.get_command(loop_count, imu_data, attitude_data)
        
        # Run control loop
        print("\n" + "="*70)
        print("STARTING CONTROL LOOP")
        print("="*70)
        print("\n⚠ WARNING: Make sure drone is in a safe state!")
        print("  - Remove propellers for bench testing")
        print("  - Or ensure drone is secured/has space to move")
        print("\nPress Ctrl+C at any time to stop\n")
        
        input("Press ENTER to start control loop...")
        
        fast_controller.control_loop(
            control_function,
            duration_seconds=args.duration
        )
        
    except KeyboardInterrupt:
        print("\n\nStopped by user")
    
    except Exception as e:
        print(f"\n✗ Error during operation: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        # Cleanup
        fast_controller.disconnect()
        print("\n" + "="*70)
        print("Test completed successfully!")
        print("="*70 + "\n")
        
        # Analyze log if requested
        if args.analyze and settings.LOG_ENABLED:
            print("\nAnalyzing log file...")
            try:
                from plotting.analyze_logs import analyze_latest_log
                analyze_latest_log(show_plots=True, save_plots=True)
            except ImportError:
                print("⚠ Plotting libraries not available. Install matplotlib and pandas.")
            except Exception as e:
                print(f"⚠ Error during analysis: {e}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())