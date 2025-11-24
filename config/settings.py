"""
Configuration settings for racing drone bridge
"""
import os

# Serial Connection
SERIAL_PORT = '/dev/ttyACM0'  # Change to COM3 for Windows
BAUD_RATE = 1000000 #115200  # Maximum speed (can try 1000000)
SERIAL_TIMEOUT = 0.01  # Non-blocking with minimal timeout

# Control Loop
TARGET_LOOP_HZ = 100  # Target control frequency (50-200 Hz typical)
MAX_LOOP_TIME = 1.0 / TARGET_LOOP_HZ
WARNING_THRESHOLD_HZ = TARGET_LOOP_HZ * 0.85  # Warn if below 85% target

# RC Command Limits
RC_MIN = 1000
RC_MAX = 2000
RC_CENTER = 1500
RC_THROTTLE_MIN = 1000
RC_THROTTLE_HOVER = 1200  # Adjust based on your drone

# Data Logging
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
LOG_ENABLED = True
LOG_EVERY_N_LOOPS = 1  # Log every loop (set higher to reduce file size)

# Performance Monitoring
PERFORMANCE_WINDOW = 100  # Number of loops to calculate average stats
PRINT_STATS_EVERY_N_LOOPS = 50  # Print stats to console frequency

# Plotting
ENABLE_REALTIME_PLOT = True  # Enable live plotting (may reduce loop rate slightly)
PLOT_UPDATE_HZ = 10  # Update plot at this frequency
PLOT_HISTORY_SECONDS = 10  # Show last N seconds in plot

# Test Controller Settings
SINE_WAVE_FREQUENCY = 0.5  # Hz - frequency of sine wave test
SINE_WAVE_AMPLITUDE = 200  # RC units - amplitude around center
RANDOM_UPDATE_RATE = 2.0  # Hz - how often to generate new random values
RANDOM_AMPLITUDE = 50  # RC units - max deviation from center

# Safety
ENABLE_SAFETY_CHECKS = True
MAX_ROLL_PITCH_DEFLECTION = 300  # Max deviation from center
MAX_YAW_DEFLECTION = 200
EMERGENCY_STOP_KEY = 'q'  # Press this key to emergency stop
