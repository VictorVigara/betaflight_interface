"""
Performance monitoring for control loop timing
"""
import time
import numpy as np
from collections import deque


class PerformanceMonitor:
    """Monitor control loop performance and timing"""
    
    def __init__(self, window_size=100):
        self.window_size = window_size
        self.loop_times = deque(maxlen=window_size)
        self.loop_start_time = None
        self.total_loops = 0
        self.start_time = time.time()
        
        # Statistics
        self.current_hz = 0
        self.avg_hz = 0
        self.min_hz = float('inf')
        self.max_hz = 0
        self.jitter_ms = 0
        self.loop_time_ms = 0
        
    def start_loop(self):
        """Call at the start of each control loop"""
        self.loop_start_time = time.perf_counter()
    
    def end_loop(self):
        """Call at the end of each control loop"""
        if self.loop_start_time is None:
            return
        
        loop_end_time = time.perf_counter()
        loop_duration = loop_end_time - self.loop_start_time
        
        self.loop_times.append(loop_duration)
        self.total_loops += 1
        
        # Calculate statistics if we have enough data
        if len(self.loop_times) >= 2:
            # Current frequency (based on last loop)
            self.current_hz = 1.0 / loop_duration if loop_duration > 0 else 0
            
            # Average frequency over window
            times_array = np.array(self.loop_times)
            self.loop_time_ms = np.mean(times_array) * 1000
            self.avg_hz = 1.0 / np.mean(times_array) if np.mean(times_array) > 0 else 0
            
            # Min/Max frequency
            if self.current_hz > 0:
                self.min_hz = min(self.min_hz, self.current_hz)
                self.max_hz = max(self.max_hz, self.current_hz)
            
            # Jitter (standard deviation of loop times)
            self.jitter_ms = np.std(times_array) * 1000
    
    def get_stats(self):
        """Get current performance statistics"""
        elapsed_time = time.time() - self.start_time
        
        return {
            'current_hz': self.current_hz,
            'avg_hz': self.avg_hz,
            'min_hz': self.min_hz if self.min_hz != float('inf') else 0,
            'max_hz': self.max_hz,
            'jitter_ms': self.jitter_ms,
            'loop_time_ms': self.loop_time_ms,
            'total_loops': self.total_loops,
            'elapsed_time': elapsed_time,
            'avg_hz_overall': self.total_loops / elapsed_time if elapsed_time > 0 else 0
        }
    
    def print_stats(self):
        """Print formatted statistics"""
        stats = self.get_stats()
        print(f"\n{'='*60}")
        print(f"Performance Statistics (last {len(self.loop_times)} loops)")
        print(f"{'='*60}")
        print(f"Current Loop Rate:    {stats['current_hz']:>7.1f} Hz")
        print(f"Average Loop Rate:    {stats['avg_hz']:>7.1f} Hz")
        print(f"Min/Max Loop Rate:    {stats['min_hz']:>7.1f} / {stats['max_hz']:.1f} Hz")
        print(f"Loop Time (avg):      {stats['loop_time_ms']:>7.2f} ms")
        print(f"Jitter (std dev):     {stats['jitter_ms']:>7.2f} ms")
        print(f"Total Loops:          {stats['total_loops']:>7d}")
        print(f"Overall Average:      {stats['avg_hz_overall']:>7.1f} Hz")
        print(f"Elapsed Time:         {stats['elapsed_time']:>7.1f} s")
        print(f"{'='*60}\n")
    
    def check_warnings(self, target_hz, threshold_ratio=0.85):
        """
        Check if performance is below target
        Returns: (is_ok, warning_message)
        """
        if self.avg_hz < target_hz * threshold_ratio:
            return False, f"WARNING: Loop rate ({self.avg_hz:.1f} Hz) below target ({target_hz} Hz)"
        return True, None
    
    def get_loop_times_array(self):
        """Get array of recent loop times for plotting"""
        return np.array(self.loop_times)
    
    def get_frequencies_array(self):
        """Get array of instantaneous frequencies for plotting"""
        times = np.array(self.loop_times)
        if len(times) > 0:
            return 1.0 / times
        return np.array([])
    
    def reset(self):
        """Reset all statistics"""
        self.loop_times.clear()
        self.total_loops = 0
        self.start_time = time.time()
        self.current_hz = 0
        self.avg_hz = 0
        self.min_hz = float('inf')
        self.max_hz = 0
        self.jitter_ms = 0
        self.loop_time_ms = 0