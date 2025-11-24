"""
Post-flight log analysis and visualization
"""
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
from config import settings


def load_log_file(log_path):
    """Load log file into pandas DataFrame"""
    try:
        df = pd.read_csv(log_path)
        print(f"✓ Loaded {len(df)} samples from {log_path}")
        return df
    except Exception as e:
        print(f"✗ Error loading log: {e}")
        return None


def analyze_performance(df):
    """Analyze control loop performance"""
    print(f"\n{'='*60}")
    print("Performance Analysis")
    print(f"{'='*60}")
    
    # Time statistics
    duration = df['timestamp'].max() - df['timestamp'].min()
    total_loops = df['loop_count'].max()
    avg_hz = total_loops / duration if duration > 0 else 0
    
    print(f"Duration:          {duration:.2f} seconds")
    print(f"Total Loops:       {total_loops}")
    print(f"Average Loop Rate: {avg_hz:.2f} Hz")
    
    # Loop rate statistics
    hz_data = df['loop_hz'].values
    print(f"\nLoop Rate Statistics:")
    print(f"  Mean:   {np.mean(hz_data):.2f} Hz")
    print(f"  Median: {np.median(hz_data):.2f} Hz")
    print(f"  Std:    {np.std(hz_data):.2f} Hz")
    print(f"  Min:    {np.min(hz_data):.2f} Hz")
    print(f"  Max:    {np.max(hz_data):.2f} Hz")
    
    # Calculate jitter (std of loop times)
    loop_times = 1.0 / hz_data[hz_data > 0]
    jitter_ms = np.std(loop_times) * 1000
    print(f"  Jitter: {jitter_ms:.2f} ms")
    
    # Check target achievement
    target_achievement = (np.sum(hz_data >= settings.TARGET_LOOP_HZ * 0.9) / len(hz_data)) * 100
    print(f"\nTarget Achievement: {target_achievement:.1f}% of loops >= 90% target")
    print(f"{'='*60}\n")


def plot_control_commands(df, save_path=None):
    """Plot control commands over time"""
    fig, axes = plt.subplots(4, 1, figsize=(14, 10), sharex=True)
    fig.suptitle('Control Commands Over Time', fontsize=14, fontweight='bold')
    
    time_rel = (df['timestamp'] - df['timestamp'].min()).values
    
    # Roll
    axes[0].plot(time_rel, df['cmd_roll'].values, 'r-', linewidth=1.5, label='Roll')
    axes[0].axhline(y=settings.RC_CENTER, color='gray', linestyle='--', alpha=0.5)
    axes[0].set_ylabel('Roll (RC)')
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()
    axes[0].set_ylim(1000, 2000)
    
    # Pitch
    axes[1].plot(time_rel, df['cmd_pitch'].values, 'b-', linewidth=1.5, label='Pitch')
    axes[1].axhline(y=settings.RC_CENTER, color='gray', linestyle='--', alpha=0.5)
    axes[1].set_ylabel('Pitch (RC)')
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()
    axes[1].set_ylim(1000, 2000)
    
    # Yaw
    axes[2].plot(time_rel, df['cmd_yaw'].values, 'g-', linewidth=1.5, label='Yaw')
    axes[2].axhline(y=settings.RC_CENTER, color='gray', linestyle='--', alpha=0.5)
    axes[2].set_ylabel('Yaw (RC)')
    axes[2].grid(True, alpha=0.3)
    axes[2].legend()
    axes[2].set_ylim(1000, 2000)
    
    # Throttle
    axes[3].plot(time_rel, df['cmd_throttle'].values, 'm-', linewidth=1.5, label='Throttle')
    axes[3].axhline(y=settings.RC_THROTTLE_HOVER, color='gray', linestyle='--', alpha=0.5)
    axes[3].set_ylabel('Throttle (RC)')
    axes[3].set_xlabel('Time (seconds)')
    axes[3].grid(True, alpha=0.3)
    axes[3].legend()
    axes[3].set_ylim(1000, 2000)
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"✓ Saved plot to {save_path}")
    
    return fig


def plot_performance_metrics(df, save_path=None):
    """Plot performance metrics over time"""
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    fig.suptitle('Control Loop Performance', fontsize=14, fontweight='bold')
    
    time_rel = (df['timestamp'] - df['timestamp'].min()).values
    
    # Loop rate
    axes[0].plot(time_rel, df['loop_hz'].values, 'k-', linewidth=1, label='Actual Hz')
    axes[0].axhline(y=settings.TARGET_LOOP_HZ, color='g', linestyle='--',
                   label=f'Target ({settings.TARGET_LOOP_HZ} Hz)', linewidth=2)
    axes[0].axhline(y=settings.WARNING_THRESHOLD_HZ, color='r', linestyle='--',
                   label=f'Warning ({settings.WARNING_THRESHOLD_HZ} Hz)', linewidth=2)
    axes[0].set_ylabel('Loop Rate (Hz)')
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()
    
    # Calculate rolling average
    window = 50
    if len(df) > window:
        rolling_avg = df['loop_hz'].rolling(window=window, center=True).mean().values
        axes[0].plot(time_rel, rolling_avg, 'b-', linewidth=2,
                    alpha=0.7, label=f'{window}-sample avg')
        axes[0].legend()
    
    # Loop rate histogram
    axes[1].hist(df['loop_hz'].values, bins=50, color='steelblue', edgecolor='black', alpha=0.7)
    axes[1].axvline(x=settings.TARGET_LOOP_HZ, color='g', linestyle='--',
                   label=f'Target ({settings.TARGET_LOOP_HZ} Hz)', linewidth=2)
    axes[1].axvline(x=df['loop_hz'].mean(), color='orange', linestyle='-',
                   label=f'Mean ({df["loop_hz"].mean():.1f} Hz)', linewidth=2)
    axes[1].set_xlabel('Loop Rate (Hz)')
    axes[1].set_ylabel('Count')
    axes[1].set_title('Loop Rate Distribution')
    axes[1].grid(True, alpha=0.3, axis='y')
    axes[1].legend()
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"✓ Saved plot to {save_path}")
    
    return fig


def plot_sensor_data(df, save_path=None):
    """Plot sensor data if available"""
    # Check if sensor data exists
    if 'imu_gyro_x' not in df.columns:
        print("No sensor data in log file")
        return None
    
    fig, axes = plt.subplots(2, 1, figsize=(14, 8), sharex=True)
    fig.suptitle('Sensor Data', fontsize=14, fontweight='bold')
    
    time_rel = (df['timestamp'] - df['timestamp'].min()).values
    
    # Gyroscope data
    axes[0].plot(time_rel, df['imu_gyro_x'].values, 'r-', linewidth=1, label='Gyro X', alpha=0.7)
    axes[0].plot(time_rel, df['imu_gyro_y'].values, 'g-', linewidth=1, label='Gyro Y', alpha=0.7)
    axes[0].plot(time_rel, df['imu_gyro_z'].values, 'b-', linewidth=1, label='Gyro Z', alpha=0.7)
    axes[0].set_ylabel('Gyroscope (raw)')
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()
    
    # Accelerometer data
    axes[1].plot(time_rel, df['imu_acc_x'].values, 'r-', linewidth=1, label='Acc X', alpha=0.7)
    axes[1].plot(time_rel, df['imu_acc_y'].values, 'g-', linewidth=1, label='Acc Y', alpha=0.7)
    axes[1].plot(time_rel, df['imu_acc_z'].values, 'b-', linewidth=1, label='Acc Z', alpha=0.7)
    axes[1].set_xlabel('Time (seconds)')
    axes[1].set_ylabel('Accelerometer (raw)')
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()
    
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"✓ Saved plot to {save_path}")
    
    return fig


def analyze_log(log_path, show_plots=True, save_plots=True):
    """
    Complete log analysis
    
    Args:
        log_path: Path to log file
        show_plots: Whether to display plots
        save_plots: Whether to save plots to file
    """
    # Load data
    df = load_log_file(log_path)
    if df is None:
        return
    
    # Analyze performance
    analyze_performance(df)
    
    # Generate plots
    plot_dir = os.path.join(os.path.dirname(log_path), 'plots')
    os.makedirs(plot_dir, exist_ok=True)
    
    base_name = os.path.splitext(os.path.basename(log_path))[0]
    
    # Control commands plot
    save_path = os.path.join(plot_dir, f'{base_name}_commands.png') if save_plots else None
    fig1 = plot_control_commands(df, save_path)
    
    # Performance metrics plot
    save_path = os.path.join(plot_dir, f'{base_name}_performance.png') if save_plots else None
    fig2 = plot_performance_metrics(df, save_path)
    
    # Sensor data plot
    save_path = os.path.join(plot_dir, f'{base_name}_sensors.png') if save_plots else None
    fig3 = plot_sensor_data(df, save_path)
    
    if show_plots:
        plt.show()
    else:
        plt.close('all')


def analyze_latest_log(show_plots=True, save_plots=True):
    """Analyze the most recent log file"""
    log_files = [f for f in os.listdir(settings.LOG_DIR) if f.endswith('.csv')]
    if not log_files:
        print("No log files found")
        return
    
    # Get most recent
    log_files.sort()
    latest_log = os.path.join(settings.LOG_DIR, log_files[-1])
    
    print(f"Analyzing: {latest_log}")
    analyze_log(latest_log, show_plots, save_plots)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Analyze specific log file
        log_path = sys.argv[1]
        analyze_log(log_path, show_plots=True, save_plots=True)
    else:
        # Analyze latest log
        analyze_latest_log(show_plots=True, save_plots=True)