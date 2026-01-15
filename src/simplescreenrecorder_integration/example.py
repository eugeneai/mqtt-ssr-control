#!/usr/bin/env python3
"""
Example usage of SimpleScreenRecorderIntegration class.

This file demonstrates all the capabilities of the SimpleScreenRecorderIntegration
class based on the man page documentation.
"""

import logging
import time

from simplescreenrecorder_integration import SimpleScreenRecorderIntegration

# Configure logging to see detailed output
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def demonstrate_all_capabilities():
    """Demonstrate all capabilities of SimpleScreenRecorderIntegration."""

    print("=" * 70)
    print("SIMPLE SCREEN RECORDER INTEGRATION - COMPLETE DEMONSTRATION")
    print("=" * 70)

    # 1. INITIALIZATION
    print("\n1. INITIALIZATION")
    print("-" * 40)

    config = {
        "output_dir": "./demo_recordings",
        "use_stdin_commands": True,  # Use STDIN commands for control
        "quality": "medium",  # Recording quality: high/medium/low
        "fps": 30,  # Frames per second
        "scale": 1.0,  # Scale factor
        # Optional custom commands:
        # "recording_command": "simplescreenrecorder --start-recording --output-file {output_file}",
        # "stop_command": "simplescreenrecorder --stop-recording",
    }

    ssr = SimpleScreenRecorderIntegration(config)
    print(f"✓ Integration initialized")
    print(f"  Output directory: {ssr.output_dir}")
    print(f"  Using STDIN commands: {ssr.use_stdin_commands}")

    # 2. GET AVAILABLE COMMANDS (from man page)
    print("\n2. AVAILABLE COMMANDS (from 'man simplescreenrecorder')")
    print("-" * 40)

    commands = ssr.get_available_commands()

    print("STDIN Commands:")
    for cmd in commands["stdin_commands"]:
        print(f"  - {cmd}")

    print("\nCommand-line Options:")
    for opt in commands["cli_options"][:5]:  # Show first 5
        print(f"  - {opt}")
    print(f"  - ... and {len(commands['cli_options']) - 5} more")

    print(f"\nRecording Quality Presets: {', '.join(commands['recording_quality'])}")
    print(f"Supported File Formats: {', '.join(commands['file_formats'])}")

    # 3. DISK INFORMATION
    print("\n3. DISK INFORMATION")
    print("-" * 40)

    disk_info = ssr.get_disk_usage()
    print(f"Total Disk Space: {disk_info['total_gb']} GB")
    print(f"Free Space: {disk_info['free_gb']} GB ({disk_info['free_percent']}%)")
    print(
        f"Recordings: {disk_info['recordings_gb']} GB ({disk_info['recordings_count']} files)"
    )

    # 4. LIST EXISTING RECORDINGS
    print("\n4. EXISTING RECORDINGS")
    print("-" * 40)

    recordings = ssr.list_recordings()
    if recordings:
        print(f"Found {len(recordings)} recording(s):")
        for i, rec in enumerate(recordings[:3], 1):  # Show first 3
            print(
                f"  {i}. {rec['filename']} ({rec['size_mb']} MB, ~{rec['duration_estimate']}s)"
            )
        if len(recordings) > 3:
            print(f"  ... and {len(recordings) - 3} more")
    else:
        print("No existing recordings found")

    # 5. DEMONSTRATE RECORDING CONTROL
    print("\n5. RECORDING CONTROL DEMONSTRATION")
    print("-" * 40)

    print("Starting recording session...")

    # Start recording
    session_id = "demo_session"
    topic = "capabilities_demonstration"

    process = ssr.start_recording(session_id, topic)

    if not process:
        print("✗ Failed to start recording. Exiting demonstration.")
        return

    print("✓ Recording started")

    # Get initial recording info
    info = ssr.get_recording_info()
    print(f"  Status: {'Recording' if info['is_recording'] else 'Stopped'}")
    print(f"  Paused: {info['is_paused']}")
    print(f"  File: {info['current_file']}")

    # Record for 3 seconds
    print("\nRecording for 3 seconds...")
    time.sleep(3)

    # 6. PAUSE/RESUME DEMONSTRATION
    print("\n6. PAUSE/RESUME FUNCTIONALITY")
    print("-" * 40)

    print("Pausing recording...")
    if ssr.pause_recording():
        print("✓ Recording paused")

        info = ssr.get_recording_info()
        print(f"  Status: {'Paused' if info['is_paused'] else 'Active'}")
        print(f"  Duration so far: {info['duration_seconds']} seconds")

        print("\nWaiting 2 seconds while paused...")
        time.sleep(2)

        print("\nResuming recording...")
        if ssr.resume_recording():
            print("✓ Recording resumed")
        else:
            print("✗ Failed to resume recording")
    else:
        print("✗ Failed to pause recording")

    # Record for 2 more seconds
    print("\nRecording for 2 more seconds...")
    time.sleep(2)

    # 7. APPLICATION CONTROL DEMONSTRATION
    print("\n7. APPLICATION CONTROL")
    print("-" * 40)

    # Note: These are demonstrated but won't show visible effects in this script
    print("Demonstrating application control commands...")

    # Show window (if SSR is running with GUI)
    if ssr.show_window():
        print("✓ Show window command sent")
    else:
        print("✗ Could not show window (may not be available without GUI)")

    # Hide window
    if ssr.hide_window():
        print("✓ Hide window command sent")
    else:
        print("✗ Could not hide window")

    # Schedule control
    if ssr.activate_schedule():
        print("✓ Schedule activation command sent")

    if ssr.deactivate_schedule():
        print("✓ Schedule deactivation command sent")

    # 8. STOPPING RECORDING
    print("\n8. STOPPING RECORDING")
    print("-" * 40)

    print("Stopping recording...")
    if ssr.stop_recording():
        print("✓ Recording stopped and saved")

        # Verify recording was saved
        recordings = ssr.list_recordings()
        if recordings:
            latest = recordings[0]
            print(f"  Saved as: {latest['filename']}")
            print(f"  File size: {latest['size_mb']} MB")
            print(f"  Estimated duration: {latest['duration_estimate']} seconds")
    else:
        print("✗ Failed to stop recording")

    # 9. CANCEL DEMONSTRATION (start and immediately cancel)
    print("\n9. CANCEL FUNCTIONALITY")
    print("-" * 40)

    print("Starting new recording to demonstrate cancel...")
    process = ssr.start_recording("cancel_demo", "to_be_canceled")

    if process:
        print("✓ Recording started for cancel demonstration")
        time.sleep(1)

        print("Cancelling recording (file will be deleted)...")
        if ssr.cancel_recording():
            print("✓ Recording cancelled and file deleted")
        else:
            print("✗ Failed to cancel recording")
    else:
        print("✗ Failed to start recording for cancel demonstration")

    # 10. SPLIT RECORDING DEMONSTRATION
    print("\n10. SPLIT RECORDING FUNCTIONALITY")
    print("-" * 40)

    print("Starting recording for split demonstration...")
    process = ssr.start_recording("part_one", "first_half")

    if process:
        print("✓ First part recording started")
        time.sleep(2)

        print("Splitting recording into new file...")
        new_process = ssr.split_recording("part_two", "second_half")

        if new_process:
            print("✓ Recording split successfully")
            print("  First part saved, second part recording...")
            time.sleep(2)

            print("Stopping second part...")
            ssr.stop_recording()
            print("✓ Second part saved")
        else:
            print("✗ Failed to split recording")
            ssr.stop_recording()
    else:
        print("✗ Failed to start recording for split demonstration")

    # 11. CLEANUP DEMONSTRATION
    print("\n11. CLEANUP FUNCTIONALITY")
    print("-" * 40)

    # Note: We won't actually delete files in a demo
    print("Cleanup functionality available:")
    print("  ssr.cleanup_old_recordings(max_age_days=7)")
    print("  → Deletes recordings older than specified days")

    # 12. QUIT APPLICATION
    print("\n12. QUIT APPLICATION")
    print("-" * 40)

    print("Quitting SimpleScreenRecorder application...")
    if ssr.quit_application():
        print("✓ Quit command sent successfully")
    else:
        print("✗ Could not send quit command (application may not be running)")

    # 13. FINAL SUMMARY
    print("\n" + "=" * 70)
    print("DEMONSTRATION COMPLETE - SUMMARY")
    print("=" * 70)

    final_recordings = ssr.list_recordings()
    print(f"\nTotal recordings in directory: {len(final_recordings)}")

    if final_recordings:
        print("\nRecordings created during demonstration:")
        for i, rec in enumerate(final_recordings, 1):
            print(f"  {i}. {rec['filename']}")

    disk_final = ssr.get_disk_usage()
    print(f"\nFinal disk usage:")
    print(f"  Recordings: {disk_final['recordings_gb']} GB")
    print(f"  Free space: {disk_final['free_gb']} GB ({disk_final['free_percent']}%)")

    print("\n" + "=" * 70)
    print("ALL CAPABILITIES DEMONSTRATED SUCCESSFULLY!")
    print("=" * 70)


def quick_start_example():
    """Quick start example for basic usage."""

    print("\n" + "=" * 70)
    print("QUICK START EXAMPLE")
    print("=" * 70)

    # Minimal configuration
    config = {
        "output_dir": "./quick_recordings",
        "quality": "medium",
    }

    ssr = SimpleScreenRecorderIntegration(config)

    # Start recording
    print("\n1. Starting recording...")
    ssr.start_recording("quick_demo", "basic_recording")

    # Record for 5 seconds
    print("2. Recording for 5 seconds...")
    time.sleep(5)

    # Stop recording
    print("3. Stopping recording...")
    ssr.stop_recording()

    print("\n✓ Quick start example completed!")
    print(f"  Check '{ssr.output_dir}' directory for your recording")


def advanced_usage_example():
    """Advanced usage example with custom configuration."""

    print("\n" + "=" * 70)
    print("ADVANCED USAGE EXAMPLE")
    print("=" * 70)

    # Advanced configuration
    config = {
        "output_dir": "./advanced_recordings",
        "use_stdin_commands": True,
        "quality": "high",  # High quality recording
        "fps": 60,  # 60 FPS for smooth motion
        "scale": 0.8,  # Scale down to 80% to save space
        "recording_command": (
            "simplescreenrecorder "
            "--start-recording "
            "--start-hidden "
            "--output-file {output_file} "
            "--video-bitrate 15000 "  # Custom bitrate
            "--audio-bitrate 256 "  # Custom audio quality
            "--fps 60 "
            "--scale 0.8"
        ),
    }

    ssr = SimpleScreenRecorderIntegration(config)

    # Monitor recording with real-time info
    print("\nStarting high-quality recording with monitoring...")
    ssr.start_recording("advanced_demo", "high_quality_60fps")

    print("\nRecording in progress...")
    for i in range(1, 6):
        time.sleep(1)
        info = ssr.get_recording_info()
        print(
            f"  {i}s: Duration = {info['duration_seconds']}s, "
            f"File = {info['current_file']}"
        )

    print("\nStopping recording...")
    ssr.stop_recording()

    # Show disk impact
    disk_info = ssr.get_disk_usage()
    print(f"\nDisk impact of high-quality recording:")
    print(f"  Recordings size: {disk_info['recordings_gb']} GB")
    print(f"  Number of files: {disk_info['recordings_count']}")

    print("\n✓ Advanced example completed!")


if __name__ == "__main__":
    print("SimpleScreenRecorder Integration Examples")
    print("Choose an example to run:")
    print("1. Complete capabilities demonstration")
    print("2. Quick start example")
    print("3. Advanced usage example")
    print("4. Run all examples")

    try:
        choice = input("\nEnter choice (1-4): ").strip()

        if choice == "1":
            demonstrate_all_capabilities()
        elif choice == "2":
            quick_start_example()
        elif choice == "3":
            advanced_usage_example()
        elif choice == "4":
            demonstrate_all_capabilities()
            quick_start_example()
            advanced_usage_example()
        else:
            print("Invalid choice. Running complete demonstration...")
            demonstrate_all_capabilities()

    except KeyboardInterrupt:
        print("\n\nDemonstration interrupted by user.")
    except Exception as e:
        print(f"\nError during demonstration: {e}")
        import traceback

        traceback.print_exc()

    print("\n" + "=" * 70)
    print("Thank you for using SimpleScreenRecorder Integration!")
    print("=" * 70)
