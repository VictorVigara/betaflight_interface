"""
Sine wave test controller - sends smooth sinusoidal commands
Good for testing smooth control and visualizing loop timing
"""
import math
import time
from config import settings


class SineWaveController:
    """Generate sine wave control commands for testing"""
    
    def __init__(self):
        self.start_time = time.time()
        self.frequency = settings.SINE_WAVE_FREQUENCY  # Hz
        self.amplitude = settings.SINE_WAVE_AMPLITUDE  # RC units
        
        print(f"\n{'='*60}")
        print(f"Sine Wave Test Controller")
        print(f"{'='*60}")
        print(f"Frequency: {self.frequency} Hz")
        print(f"Amplitude: ±{self.amplitude} RC units around center")
        print(f"Center: {settings.RC_CENTER}")
        print(f"Throttle: {settings.RC_THROTTLE_HOVER} (hover)")
        print(f"{'='*60}\n")
    
    def get_command(self, loop_count, imu_data, attitude_data):
        """
        Generate control command based on sine wave
        
        Returns: (roll, pitch, yaw, throttle)
        """
        # Calculate time elapsed
        elapsed_time = time.time() - self.start_time
        
        # Generate sine waves with different phases for each axis
        # Roll: sine wave
        # roll_angle = 2 * math.pi * self.frequency * elapsed_time
        # roll = int(settings.RC_CENTER + self.amplitude * math.sin(roll_angle))
        roll = settings.RC_CENTER
        
        # Pitch: sine wave with 90° phase shift (cosine)
        # pitch_angle = roll_angle + math.pi / 2
        # pitch = int(settings.RC_CENTER + self.amplitude * math.sin(pitch_angle))
        pitch = settings.RC_CENTER
        
        # Yaw: slower sine wave (half frequency)
        # yaw_angle = math.pi * self.frequency * elapsed_time
        # yaw = int(settings.RC_CENTER + (self.amplitude / 2) * math.sin(yaw_angle))
        yaw = settings.RC_CENTER
        
        # Throttle: constant hover + small oscillation
        throttle_angle = 4 * math.pi * self.frequency * elapsed_time
        throttle = int(1300 + 100 * math.sin(throttle_angle))
        
        return roll, pitch, yaw, throttle


def create_controller():
    """Factory function to create controller instance"""
    return SineWaveController()


if __name__ == "__main__":
    # Test the controller without drone
    controller = SineWaveController()
    
    print("Testing sine wave generation for 5 seconds...")
    for i in range(50):
        roll, pitch, yaw, throttle = controller.get_command(i, None, None)
        print(f"Loop {i:3d}: R={roll:4d} P={pitch:4d} Y={yaw:4d} T={throttle:4d}")
        time.sleep(0.1)