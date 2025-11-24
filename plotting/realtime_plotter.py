"""
Real-time plotting during flight test
Note: This adds overhead and may reduce loop rate slightly
"""
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np
from config import settings



class RealtimePlotter:
    """
    Real-time plotting of control commands and performance
    Updates at lower frequency than control loop to minimize overhead
    """
    
    def __init__(self, controller, max_points=None):
        """
        Args:
            controller: FastController instance
            max_points: Maximum number of points to display
        """
        self.controller = controller
        
        if max_points is None:
            # Calculate based on history time and plot update rate
            max_points = int(settings.PLOT_HISTORY_SECONDS * settings.TARGET_LOOP_HZ)
        
        self.max_points = max_points
        
        # Data buffers
        self.time_data = deque(maxlen=max_points)
        self.roll_data = deque(maxlen=max_points)
        self.pitch_data = deque(maxlen=max_points)
        self.yaw_data = deque(maxlen=max_points)
        self.throttle_data = deque(maxlen=max_points)
        self.hz_data = deque(maxlen=max_points)
        
        # Setup plot
        self.fig, self.axes = plt.subplots(3, 1, figsize=(12, 8))
        self.fig.suptitle('Real-time Drone Control Monitor', fontsize=14, fontweight='bold')
        
        # Control commands plot
        self.ax_controls = self.axes[0]
        self.ax_controls.set_ylabel('RC Value')
        self.ax_controls.set_title('Control Commands')
        self.ax_controls.grid(True, alpha=0.3)
        self.ax_controls.set_ylim(900, 2100)
        
        # Performance plot
        self.ax_perf = self.axes[1]
        self.ax_perf.set_xlabel('Time (s)')
        self.ax_perf.set_ylabel('Loop Rate (Hz)')
        self.ax_perf.set_title('Control Loop Performance')
        self.ax_perf.grid(True, alpha=0.3)
        self.ax_perf.axhline(y=settings.TARGET_LOOP_HZ, color='g', linestyle='--',
                            label=f'Target ({settings.TARGET_LOOP_HZ} Hz)', alpha=0.5)
        self.ax_perf.axhline(y=settings.WARNING_THRESHOLD_HZ, color='r', linestyle='--',
                            label=f'Warning ({settings.WARNING_THRESHOLD_HZ} Hz)', alpha=0.5)
        
        # Control commands plot
        self.ax_attitude = self.axes[2]
        self.ax_attitude.set_ylabel('Attitude (deg)')
        self.ax_attitude.set_title('Values from Attitude')
        self.ax_attitude.grid(True, alpha=0.3)
        self.ax_attitude.set_ylim(-360.0, 360.0)
        
        # Initialize lines
        self.line_roll, = self.ax_controls.plot([], [], 'r-', label='Roll', linewidth=2)
        self.line_pitch, = self.ax_controls.plot([], [], 'b-', label='Pitch', linewidth=2)
        self.line_yaw, = self.ax_controls.plot([], [], 'g-', label='Yaw', linewidth=2)
        self.line_throttle, = self.ax_controls.plot([], [], 'm-', label='Throttle', linewidth=2)
        self.line_hz, = self.ax_perf.plot([], [], 'k-', linewidth=2, label='Actual Hz')
        self.line_att_roll, = self.ax_attitude.plot([], [], 'r-', label='Roll', linewidth=2)
        self.line_att_pitch, = self.ax_attitude.plot([], [], 'b-', label='Pitch', linewidth=2)
        self.line_att_yaw, = self.ax_attitude.plot([], [], 'g-', label='Yaw', linewidth=2)
        
        # Add center line for controls
        self.ax_controls.axhline(y=settings.RC_CENTER, color='gray',
                                linestyle=':', alpha=0.5, label='Center')
        
        # Legends
        self.ax_controls.legend(loc='upper right')
        self.ax_perf.legend(loc='upper right')
        self.ax_attitude.legend(loc='upper right')
        
        # Text for stats
        self.stats_text = self.fig.text(0.02, 0.02, '', fontsize=10, family='monospace')
        
        plt.tight_layout(rect=[0, 0.05, 1, 0.96])
        
        self._count = 0
    
    def update(self, frame):
        """Update plot with new data"""
        # Read from log file if available
        if not hasattr(self.controller, 'log_file') or self.controller.log_file is None:
            return self.line_roll, self.line_pitch, self.line_yaw, self.line_throttle, self.line_hz
        
        # Get recent data from controller
        # This is a simplified version - in practice, read from the CSV
        stats = self.controller.perf_monitor.get_stats()
        imu_data  = self.controller.imu_data
        acc_x = imu_data['acc']['x'] if imu_data else 0
        acc_y = imu_data['acc']['y'] if imu_data else 0
        acc_z = imu_data['acc']['z'] if imu_data else 0
        gyro_x = imu_data['gyro']['x'] if imu_data else 0
        gyro_y = imu_data['gyro']['y'] if imu_data else 0   
        gyro_z = imu_data['gyro']['z'] if imu_data else 0
        
        attitude_data = self.controller.attitude_data
        roll = attitude_data['roll'] if attitude_data else 0
        pitch = attitude_data['pitch'] if attitude_data else 0
        yaw = attitude_data['yaw'] if attitude_data else 0
                
        
        # For demo purposes, we'll just show the structure
        # In real implementation, parse the CSV file
        current_time = stats.get('elapsed_time', 0)
        
        # Update data buffers (placeholder - read from actual log)
        self.time_data.append(self._count / settings.PLOT_UPDATE_HZ)
        self._count += 1
        self.roll_data.append(roll)
        
        # Update lines
        if len(self.time_data) > 0:
            self.line_roll.set_data(self.roll_data, self.roll_data)
            self.line_att_roll.set_data(self.time_data, self.roll_data)
            # self.line_pitch.set_data(self.time_data, self.pitch_data)
            # self.line_yaw.set_data(self.time_data, self.yaw_data)
            # self.line_throttle.set_data(self.time_data, self.throttle_data)
            # self.line_hz.set_data(self.time_data, self.hz_data)
            
            # Auto-scale x-axis
            if len(self.time_data) > 1:
                self.ax_controls.set_xlim(self.time_data[0], self.time_data[-1])
                self.ax_perf.set_xlim(self.time_data[0], self.time_data[-1])
                self.ax_attitude.set_xlim(self.time_data[0], self.time_data[-1])
            
            # Auto-scale y-axis for performance
            if len(self.hz_data) > 0:
                hz_array = np.array(self.hz_data)
                min_hz = np.min(hz_array)
                max_hz = np.max(hz_array)
                margin = (max_hz - min_hz) * 0.1
                self.ax_perf.set_ylim(max(0, min_hz - margin), max_hz + margin)
        
        # Update stats text
        self.stats_text.set_text(
            f"Loops: {stats['total_loops']:6d} | "
            f"Avg Hz: {stats['avg_hz']:6.1f} | "
            f"Jitter: {stats['jitter_ms']:5.2f} ms | "
            f"Time: {stats['elapsed_time']:6.1f} s"
        )
        
        return self.line_roll   # , self.line_pitch, self.line_yaw, self.line_throttle, self.line_hz
    
    def start(self):
        """Start animated plot"""
        update_interval = int(1000 / settings.PLOT_UPDATE_HZ)  # milliseconds
        ani = animation.FuncAnimation(
            self.fig, self.update,
            interval=update_interval,
            blit=False,
            cache_frame_data=False
        )
        plt.show()
        return ani


def plot_during_flight(controller):
    """
    Start real-time plotting during flight
    Note: Call this in a separate thread to avoid blocking control loop
    """
    plotter = RealtimePlotter(controller)
    return plotter.start()


if __name__ == "__main__":
    print("Real-time plotter - use with main.py")
    print("This module should be imported, not run directly")