"""
Random step test controller - sends random step commands
Good for testing control loop response and system identification
"""
import random
import time
from config import settings


class RandomStepController:
    """Generate random step control commands for testing"""
    
    def __init__(self):
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self.update_interval = 1.0 / settings.RANDOM_UPDATE_RATE  # seconds
        self.amplitude = settings.RANDOM_AMPLITUDE
        
        # Current target values
        self.target_roll = settings.RC_CENTER
        self.target_pitch = settings.RC_CENTER
        self.target_yaw = settings.RC_CENTER
        self.target_throttle = settings.RC_THROTTLE_HOVER
        
        # Generate initial random targets
        self._generate_new_targets()
        
        print(f"\n{'='*60}")
        print(f"Random Step Test Controller")
        print(f"{'='*60}")
        print(f"Update Rate: {settings.RANDOM_UPDATE_RATE} Hz")
        print(f"Amplitude: ±{self.amplitude} RC units around center")
        print(f"Center: {settings.RC_CENTER}")
        print(f"Throttle: {settings.RC_THROTTLE_HOVER} (hover)")
        print(f"{'='*60}\n")
    
    def _generate_new_targets(self):
        """Generate new random target values"""
        self.target_roll = settings.RC_CENTER + random.randint(-self.amplitude, self.amplitude)
        self.target_pitch = settings.RC_CENTER + random.randint(-self.amplitude, self.amplitude)
        self.target_yaw = settings.RC_CENTER + random.randint(-self.amplitude//2, self.amplitude//2)
        
        # Throttle: smaller random variation around hover
        throttle_variation = random.randint(-50, 50)
        self.target_throttle = settings.RC_THROTTLE_HOVER + throttle_variation
    
    def get_command(self, loop_count, imu_data, attitude_data):
        """
        Generate control command with random steps
        
        Returns: (roll, pitch, yaw, throttle)
        """
        current_time = time.time()
        
        # Update targets at specified rate
        if (current_time - self.last_update_time) >= self.update_interval:
            self._generate_new_targets()
            self.last_update_time = current_time
            
            # Print new targets
            if loop_count % 10 == 0:  # Don't spam console
                print(f"New targets: R={self.target_roll:4d} P={self.target_pitch:4d} "
                      f"Y={self.target_yaw:4d} T={self.target_throttle:4d}")
        
        return self.target_roll, self.target_pitch, self.target_yaw, self.target_throttle


class RandomSmoothController:
    """
    Generate random commands with smooth transitions
    Better for visualizing control smoothness
    """
    
    def __init__(self):
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self.update_interval = 1.0 / settings.RANDOM_UPDATE_RATE
        self.amplitude = settings.RANDOM_AMPLITUDE
        
        # Current and target values
        self.current_roll = settings.RC_CENTER
        self.current_pitch = settings.RC_CENTER
        self.current_yaw = settings.RC_CENTER
        self.current_throttle = settings.RC_THROTTLE_HOVER
        
        self.target_roll = settings.RC_CENTER
        self.target_pitch = settings.RC_CENTER
        self.target_yaw = settings.RC_CENTER
        self.target_throttle = settings.RC_THROTTLE_HOVER
        
        # Smoothing factor (0-1, higher = faster transitions)
        self.smoothing = 0.1
        
        self._generate_new_targets()
        
        print(f"\n{'='*60}")
        print(f"Random Smooth Test Controller")
        print(f"{'='*60}")
        print(f"Update Rate: {settings.RANDOM_UPDATE_RATE} Hz")
        print(f"Amplitude: ±{self.amplitude} RC units")
        print(f"Smoothing: {self.smoothing}")
        print(f"{'='*60}\n")
    
    def _generate_new_targets(self):
        """Generate new random target values"""
        self.target_roll = settings.RC_CENTER + random.randint(-self.amplitude, self.amplitude)
        self.target_pitch = settings.RC_CENTER + random.randint(-self.amplitude, self.amplitude)
        self.target_yaw = settings.RC_CENTER + random.randint(-self.amplitude//2, self.amplitude//2)
        self.target_throttle = settings.RC_THROTTLE_HOVER + random.randint(-50, 50)
    
    def get_command(self, loop_count, imu_data, attitude_data):
        """
        Generate smoothed control command
        
        Returns: (roll, pitch, yaw, throttle)
        """
        current_time = time.time()
        
        # Update targets at specified rate
        if (current_time - self.last_update_time) >= self.update_interval:
            self._generate_new_targets()
            self.last_update_time = current_time
        
        # Smooth transition to targets (exponential moving average)
        self.current_roll += self.smoothing * (self.target_roll - self.current_roll)
        self.current_pitch += self.smoothing * (self.target_pitch - self.current_pitch)
        self.current_yaw += self.smoothing * (self.target_yaw - self.current_yaw)
        self.current_throttle += self.smoothing * (self.target_throttle - self.current_throttle)
        
        return (int(self.current_roll), int(self.current_pitch),
                int(self.current_yaw), int(self.current_throttle))


def create_controller(smooth=False):
    """
    Factory function to create controller instance
    
    Args:
        smooth: If True, create smooth controller, else step controller
    """
    if smooth:
        return RandomSmoothController()
    else:
        return RandomStepController()


if __name__ == "__main__":
    # Test both controllers
    print("Testing step controller...")
    controller = RandomStepController()
    for i in range(20):
        roll, pitch, yaw, throttle = controller.get_command(i, None, None)
        print(f"Loop {i:3d}: R={roll:4d} P={pitch:4d} Y={yaw:4d} T={throttle:4d}")
        time.sleep(0.1)
    
    print("\n\nTesting smooth controller...")
    controller = RandomSmoothController()
    for i in range(20):
        roll, pitch, yaw, throttle = controller.get_command(i, None, None)
        print(f"Loop {i:3d}: R={roll:4d} P={pitch:4d} Y={yaw:4d} T={throttle:4d}")
        time.sleep(0.1)