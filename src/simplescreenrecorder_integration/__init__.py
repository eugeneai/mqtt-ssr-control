import logging
import os
import signal
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Configure logging
logger = logging.getLogger(__name__)


class SimpleScreenRecorderIntegration:
    """
    Integration with SimpleScreenRecorder for screen recording management.

    This class provides methods to control SimpleScreenRecorder through both
    command-line arguments and STDIN commands. It supports all features
    documented in the man page including:

    - Starting, pausing, resuming, stopping, and canceling recordings
    - Managing the application window (show/hide)
    - Managing recording schedule (activate/deactivate)
    - Quitting the application
    - Getting recording information and disk usage
    - Listing and cleaning up old recordings

    Based on man simplescreenrecorder, available STDIN commands:
    - record-start: Start the recording
    - record-pause: Pause the recording
    - record-cancel: Cancel the recording and delete the output file
    - record-save: Finish the recording and save the output file
    - schedule-activate: Activate the recording schedule
    - schedule-deactivate: Deactivate the recording schedule
    - window-show: Show the application window
    - window-hide: Hide the application window
    - quit: Quit the application

    Available command-line options:
    - --start-recording: Start the recording immediately
    - --start-hidden: Start the application in hidden form
    - --activate-schedule: Activate the recording schedule immediately
    - --settingsfile=FILE: Load and save program settings to FILE
    - --logfile[=FILE]: Write log messages to FILE
    - --statsfile[=FILE]: Write recording statistics to FILE
    - --no-systray: Don't show the system tray icon
    - --syncdiagram: Show synchronization diagram (for debugging)
    - --benchmark: Run the internal benchmark
    - --help: Show help message
    - --version: Show version information

    Args:
        config: Configuration dictionary containing:
            - output_dir: Directory to save recordings (default: "./recordings")
            - use_stdin_commands: Use STDIN commands for control (default: True)
            - quality: Recording quality: "high", "medium", or "low"
            - fps: Frames per second for recording
            - scale: Scale factor for recording
            - recording_command: Custom recording command template
            - stop_command: Custom stop command
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize SimpleScreenRecorder integration"""
        self.config = config
        self.recording_process = None
        self.is_recording = False
        self.is_paused = False
        self.current_output_file = None
        self.recording_start_time = None
        self.output_dir = Path(config.get("output_dir", "./recordings"))
        self.ssr_config_dir = Path.home() / ".config" / "simplescreenrecorder"
        self.use_stdin_commands = config.get("use_stdin_commands", True)
        self.stdin_pipe = None

        # Create directories
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ssr_config_dir.mkdir(parents=True, exist_ok=True)

        # Check SimpleScreenRecorder installation
        self._check_ssr_installation()

        logger.info("SimpleScreenRecorder integration initialized")

    def _check_ssr_installation(self) -> bool:
        """Check SimpleScreenRecorder installation"""
        try:
            result = subprocess.run(
                ["which", "simplescreenrecorder"],
                capture_output=True,
                text=True,
                check=False,
            )

            if result.returncode != 0:
                logger.warning("SimpleScreenRecorder not found in PATH")
                logger.warning(
                    "Install with: sudo apt-get install simplescreenrecorder"
                )
                return False

            # Check version
            version_result = subprocess.run(
                ["simplescreenrecorder", "--version"],
                capture_output=True,
                text=True,
                check=False,
            )

            if version_result.returncode == 0:
                logger.info(
                    f"SimpleScreenRecorder found: {version_result.stdout.strip()}"
                )
            else:
                logger.info("SimpleScreenRecorder found (version unknown)")

            return True

        except Exception as e:
            logger.error(f"Error checking SimpleScreenRecorder installation: {e}")
            return False

    def start_recording(
        self, session_id: str, topic: str
    ) -> Optional[subprocess.Popen]:
        """
        Start screen recording

        Args:
            session_id: Recording session ID
            topic: Recording topic/description

        Returns:
            Recording process object or None on error
        """
        if self.is_recording:
            logger.warning("Recording already in progress")
            return self.recording_process

        try:
            # Create filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_topic = self._sanitize_filename(topic)
            filename = f"{session_id}_{timestamp}_{safe_topic}.mkv"
            self.current_output_file = self.output_dir / filename

            # Build recording command
            command = self._build_recording_command(str(self.current_output_file))

            logger.info(f"Starting recording: {command}")

            # Start recording process
            if self.use_stdin_commands:
                # For STDIN commands, open stdin for writing
                self.recording_process = subprocess.Popen(
                    command,
                    shell=True,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    preexec_fn=os.setsid,  # Create new process group
                )
                self.stdin_pipe = self.recording_process.stdin
            else:
                self.recording_process = subprocess.Popen(
                    command,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    preexec_fn=os.setsid,  # Create new process group
                )

            self.is_recording = True
            self.is_paused = False
            self.recording_start_time = time.time()

            # Start process monitoring
            monitor_thread = threading.Thread(
                target=self._monitor_recording_process, daemon=True
            )
            monitor_thread.start()

            logger.info(f"Recording started. File: {self.current_output_file}")
            return self.recording_process

        except Exception as e:
            logger.error(f"Error starting recording: {e}")
            self.is_recording = False
            self.current_output_file = None
            self.stdin_pipe = None
            return None

    def _build_recording_command(self, output_file: str) -> str:
        """
        Build recording command for SimpleScreenRecorder

        Args:
            output_file: Path to output file

        Returns:
            Command string for recording
        """
        # Base recording parameters
        base_command = "simplescreenrecorder"

        # Recording parameters from config
        params = []

        # Output file
        params.append(f"--output-file {output_file}")

        # Recording quality (if specified in config)
        if "quality" in self.config:
            quality = self.config["quality"]
            if quality == "high":
                params.append("--video-bitrate 10000")
                params.append("--audio-bitrate 192")
            elif quality == "medium":
                params.append("--video-bitrate 5000")
                params.append("--audio-bitrate 128")
            elif quality == "low":
                params.append("--video-bitrate 2000")
                params.append("--audio-bitrate 64")

        # Other parameters from config
        if "fps" in self.config:
            params.append(f"--fps {self.config['fps']}")

        if "scale" in self.config:
            params.append(f"--scale {self.config['scale']}")

        # Start in hidden mode for STDIN control
        if self.use_stdin_commands:
            params.append("--start-hidden")

        # Start recording flag
        params.append("--start-recording")

        # Build full command
        command = f"{base_command} {' '.join(params)}"

        # If custom command is provided in config, use it
        custom_command = self.config.get("recording_command")
        if custom_command:
            # Replace placeholders
            if "{output_file}" in custom_command:
                command = custom_command.replace("{output_file}", output_file)
            else:
                command = custom_command

        return command

    def _send_stdin_command(self, command: str) -> bool:
        """
        Send command to SimpleScreenRecorder via STDIN

        Args:
            command: Command to send (e.g., "record-start", "record-pause", etc.)

        Returns:
            True if command sent successfully, False on error
        """
        if not self.recording_process or self.recording_process.poll() is not None:
            logger.warning(f"Cannot send command {command}: process not active")
            return False

        try:
            # Get process stdin
            if self.stdin_pipe is None:
                self.stdin_pipe = self.recording_process.stdin

            if self.stdin_pipe and not self.stdin_pipe.closed:
                self.stdin_pipe.write(f"{command}\n")
                self.stdin_pipe.flush()
                logger.debug(f"Command sent via STDIN: {command}")
                return True
            else:
                logger.warning(f"Cannot send command {command}: stdin unavailable")
                return False

        except Exception as e:
            logger.error(f"Error sending command {command} via STDIN: {e}")
            return False

    def pause_recording(self) -> bool:
        """
        Pause recording

        Returns:
            True if successful, False on error
        """
        if not self.is_recording or self.is_paused:
            logger.warning("Cannot pause: recording not active or already paused")
            return False

        try:
            if self.use_stdin_commands and self.recording_process:
                # Send command via STDIN
                self._send_stdin_command("record-pause")
                self.is_paused = True
                logger.info("Recording paused via STDIN command")
                return True
            else:
                # Send SIGSTOP signal to recording process
                if self.recording_process and self.recording_process.poll() is None:
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGSTOP)
                    self.is_paused = True
                    logger.info("Recording paused via signal")
                    return True
                else:
                    logger.warning("Recording process not found or terminated")
                    return False

        except Exception as e:
            logger.error(f"Error pausing recording: {e}")
            return False

    def resume_recording(self) -> bool:
        """
        Resume recording after pause

        Returns:
            True if successful, False on error
        """
        if not self.is_recording or not self.is_paused:
            logger.warning("Cannot resume: recording not paused")
            return False

        try:
            if self.use_stdin_commands and self.recording_process:
                # Send command via STDIN
                self._send_stdin_command("record-start")
                self.is_paused = False
                logger.info("Recording resumed via STDIN command")
                return True
            else:
                # Send SIGCONT signal to recording process
                if self.recording_process and self.recording_process.poll() is None:
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGCONT)
                    self.is_paused = False
                    logger.info("Recording resumed via signal")
                    return True
                else:
                    logger.warning("Recording process not found or terminated")
                    return False

        except Exception as e:
            logger.error(f"Error resuming recording: {e}")
            return False

    def stop_recording(self) -> bool:
        """
        Stop recording

        Returns:
            True if successful, False on error
        """
        if not self.is_recording:
            logger.warning("Cannot stop: recording not active")
            return False

        try:
            if self.use_stdin_commands and self.recording_process:
                # Send save command via STDIN
                self._send_stdin_command("record-save")
                logger.info("Save command sent via STDIN")

                # Wait for process termination
                try:
                    self.recording_process.wait(timeout=10)
                    logger.debug("Recording process terminated after save command")
                except subprocess.TimeoutExpired:
                    logger.warning(
                        "Process didn't terminate after save command, sending SIGTERM"
                    )
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGTERM)
            else:
                # First try to stop via command
                stop_command = self.config.get(
                    "stop_command", "simplescreenrecorder --stop-recording"
                )

                result = subprocess.run(
                    stop_command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )

                if result.returncode == 0:
                    logger.debug("Recording stopped via command")
                else:
                    logger.warning(f"Stop command returned code {result.returncode}")

                # If process is still running, terminate it
                if self.recording_process and self.recording_process.poll() is None:
                    # Send SIGTERM for graceful termination
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGTERM)

                    # Wait for termination
                    try:
                        self.recording_process.wait(timeout=10)
                        logger.debug("Recording process terminated gracefully")
                    except subprocess.TimeoutExpired:
                        # Force termination
                        os.killpg(
                            os.getpgid(self.recording_process.pid), signal.SIGKILL
                        )
                        logger.warning("Recording process force terminated")

            self.is_recording = False
            self.is_paused = False
            self.current_output_file = None
            self.recording_start_time = None
            self.stdin_pipe = None

            logger.info("Recording stopped")
            return True

        except Exception as e:
            logger.error(f"Error stopping recording: {e}")

            # Emergency process termination
            if self.recording_process:
                try:
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGKILL)
                except Exception:
                    pass

            self.is_recording = False
            self.is_paused = False
            self.current_output_file = None
            self.recording_start_time = None
            self.stdin_pipe = None

            return False

    def cancel_recording(self) -> bool:
        """
        Cancel recording and delete output file

        Returns:
            True if successful, False on error
        """
        if not self.is_recording:
            logger.warning("Cannot cancel: recording not active")
            return False

        try:
            output_file_path = self.current_output_file

            if self.use_stdin_commands and self.recording_process:
                # Send cancel command via STDIN
                self._send_stdin_command("record-cancel")
                logger.info("Cancel command sent via STDIN")

                # Wait for process termination
                try:
                    self.recording_process.wait(timeout=10)
                    logger.debug("Recording process terminated after cancel command")
                except subprocess.TimeoutExpired:
                    logger.warning(
                        "Process didn't terminate after cancel command, sending SIGTERM"
                    )
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGTERM)
            else:
                # Stop recording normally
                self.stop_recording()

                # Delete recording file
                if output_file_path and output_file_path.exists():
                    output_file_path.unlink()
                    logger.info(f"Recording file deleted: {output_file_path}")

            self.is_recording = False
            self.is_paused = False
            self.current_output_file = None
            self.recording_start_time = None
            self.stdin_pipe = None

            logger.info("Recording canceled")
            return True

        except Exception as e:
            logger.error(f"Error canceling recording: {e}")
            return False

    def split_recording(
        self, new_session_id: str, new_topic: str
    ) -> Optional[subprocess.Popen]:
        """
        Split recording (stop current and start new)

        Args:
            new_session_id: New session ID
            new_topic: New topic/description

        Returns:
            New recording process object or None on error
        """
        if not self.is_recording:
            logger.warning("Cannot split recording: recording not active")
            return None

        try:
            # Stop current recording
            self.stop_recording()

            # Small pause for recording to finish
            time.sleep(1)

            # Start new recording
            return self.start_recording(new_session_id, new_topic)

        except Exception as e:
            logger.error(f"Error splitting recording: {e}")
            return None

    def show_window(self) -> bool:
        """
        Show SimpleScreenRecorder window

        Returns:
            True if successful, False on error
        """
        try:
            if self.use_stdin_commands and self.recording_process:
                return self._send_stdin_command("window-show")
            else:
                # Alternative method via subprocess
                subprocess.run(
                    ["simplescreenrecorder"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                logger.info("Show window command sent")
                return True
        except Exception as e:
            logger.error(f"Error showing window: {e}")
            return False

    def hide_window(self) -> bool:
        """
        Hide SimpleScreenRecorder window

        Returns:
            True if successful, False on error
        """
        try:
            if self.use_stdin_commands and self.recording_process:
                return self._send_stdin_command("window-hide")
            else:
                logger.warning("Window hiding only available via STDIN commands")
                return False
        except Exception as e:
            logger.error(f"Error hiding window: {e}")
            return False

    def activate_schedule(self) -> bool:
        """
        Activate recording schedule

        Returns:
            True if successful, False on error
        """
        try:
            if self.use_stdin_commands and self.recording_process:
                return self._send_stdin_command("schedule-activate")
            else:
                # Start with schedule activation flag
                subprocess.run(
                    ["simplescreenrecorder", "--activate-schedule"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                logger.info("Recording schedule activated")
                return True
        except Exception as e:
            logger.error(f"Error activating schedule: {e}")
            return False

    def deactivate_schedule(self) -> bool:
        """
        Deactivate recording schedule

        Returns:
            True if successful, False on error
        """
        try:
            if self.use_stdin_commands and self.recording_process:
                return self._send_stdin_command("schedule-deactivate")
            else:
                logger.warning(
                    "Schedule deactivation only available via STDIN commands"
                )
                return False
        except Exception as e:
            logger.error(f"Error deactivating schedule: {e}")
            return False

    def quit_application(self) -> bool:
        """
        Quit SimpleScreenRecorder application

        Returns:
            True if successful, False on error
        """
        try:
            if self.use_stdin_commands and self.recording_process:
                success = self._send_stdin_command("quit")
                if success:
                    # Wait for process termination
                    try:
                        self.recording_process.wait(timeout=5)
                        logger.info("SimpleScreenRecorder application terminated")
                    except subprocess.TimeoutExpired:
                        logger.warning(
                            "Application didn't terminate after quit command"
                        )
                return success
            else:
                # Terminate recording process
                if self.recording_process and self.recording_process.poll() is None:
                    os.killpg(os.getpgid(self.recording_process.pid), signal.SIGTERM)
                    logger.info("Recording process terminated")
                    return True
                else:
                    logger.warning("Recording process not found or already terminated")
                    return False
        except Exception as e:
            logger.error(f"Error quitting application: {e}")
            return False

    def get_recording_info(self) -> Dict[str, Any]:
        """
        Get information about current recording

        Returns:
            Dictionary with recording information
        """
        duration = 0
        if self.recording_start_time and self.is_recording and not self.is_paused:
            duration = time.time() - self.recording_start_time

        return {
            "is_recording": self.is_recording,
            "is_paused": self.is_paused,
            "current_file": str(self.current_output_file)
            if self.current_output_file
            else None,
            "duration_seconds": round(duration, 1),
            "output_dir": str(self.output_dir),
            "process_alive": self.recording_process is not None
            and self.recording_process.poll() is None,
            "use_stdin_commands": self.use_stdin_commands,
        }

    def _monitor_recording_process(self):
        """
        Monitor recording process

        This method runs in a separate thread to monitor the recording process
        and update the internal state when the process terminates.
        """
        try:
            if self.recording_process:
                # Read process output
                stdout, stderr = self.recording_process.communicate()

                if stdout:
                    logger.debug(f"Recording STDOUT: {stdout.strip()}")
                if stderr:
                    logger.debug(f"Recording STDERR: {stderr.strip()}")

                # Check exit code
                return_code = self.recording_process.poll()
                if return_code is not None:
                    if return_code == 0:
                        logger.info("Recording process terminated successfully")
                    else:
                        logger.warning(
                            f"Recording process terminated with code: {return_code}"
                        )

                    self.is_recording = False
                    self.is_paused = False
                    self.stdin_pipe = None

        except Exception as e:
            logger.error(f"Error monitoring recording process: {e}")

    def _sanitize_filename(self, filename: str) -> str:
        """
        Sanitize filename by removing invalid characters

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        # Replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, "_")

        # Remove extra whitespace
        filename = " ".join(filename.split())

        # Limit length
        if len(filename) > 100:
            filename = filename[:100]

        return filename

    def list_recordings(self) -> List[Dict[str, Any]]:
        """
        Get list of recordings

        Returns:
            List of recording information dictionaries
        """
        recordings = []

        try:
            for file_path in self.output_dir.glob("*.mkv"):
                stat = file_path.stat()
                # Estimate duration based on file size (assuming 5 Mbps average)
                estimated_duration = (stat.st_size * 8) / (5 * 1024 * 1024)  # seconds

                recordings.append(
                    {
                        "filename": file_path.name,
                        "path": str(file_path),
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                        "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "duration_estimate": round(estimated_duration, 1),
                    }
                )

            # Sort by creation date (newest first)
            recordings.sort(key=lambda x: x["created"], reverse=True)

        except Exception as e:
            logger.error(f"Error getting recordings list: {e}")

        return recordings

    def cleanup_old_recordings(self, max_age_days: int = 30) -> int:
        """
        Clean up old recordings

        Args:
            max_age_days: Maximum age of recordings in days (default: 30)

        Returns:
            Number of deleted files
        """
        deleted_count = 0

        try:
            current_time = time.time()
            max_age_seconds = max_age_days * 24 * 60 * 60

            for file_path in self.output_dir.glob("*.mkv"):
                file_age = current_time - file_path.stat().st_mtime

                if file_age > max_age_seconds:
                    file_path.unlink()
                    deleted_count += 1
                    logger.info(f"Deleted old recording file: {file_path}")

            logger.info(f"Deleted {deleted_count} old recordings")

        except Exception as e:
            logger.error(f"Error cleaning up old recordings: {e}")

        return deleted_count

    def get_disk_usage(self) -> Dict[str, Any]:
        """
        Get disk usage information

        Returns:
            Dictionary with disk usage statistics
        """
        try:
            import shutil

            total, used, free = shutil.disk_usage(self.output_dir)

            # Total size of all recordings
            total_size = 0
            recordings = list(self.output_dir.glob("*.mkv"))
            for file_path in recordings:
                total_size += file_path.stat().st_size

            recordings_gb = round(total_size / (1024**3), 2)
            free_percent = round((free / total) * 100, 1) if total > 0 else 0
            recordings_percent = (
                round((total_size / total) * 100, 1) if total > 0 else 0
            )

            return {
                "total_gb": round(total / (1024**3), 2),
                "used_gb": round(used / (1024**3), 2),
                "free_gb": round(free / (1024**3), 2),
                "recordings_gb": recordings_gb,
                "recordings_count": len(recordings),
                "free_percent": free_percent,
                "recordings_percent": recordings_percent,
            }

        except Exception as e:
            logger.error(f"Error getting disk usage information: {e}")
            return {
                "total_gb": 0,
                "used_gb": 0,
                "free_gb": 0,
                "recordings_gb": 0,
                "recordings_count": 0,
                "free_percent": 0,
                "recordings_percent": 0,
            }

    def get_available_commands(self) -> Dict[str, List[str]]:
        """
        Get all available commands for SimpleScreenRecorder

        Returns:
            Dictionary with command categories and available commands
        """
        return {
            "stdin_commands": [
                "record-start",
                "record-pause",
                "record-cancel",
                "record-save",
                "schedule-activate",
                "schedule-deactivate",
                "window-show",
                "window-hide",
                "quit",
            ],
            "cli_options": [
                "--start-recording",
                "--start-hidden",
                "--activate-schedule",
                "--settingsfile",
                "--logfile",
                "--statsfile",
                "--no-systray",
                "--syncdiagram",
                "--benchmark",
                "--help",
                "--version",
            ],
            "recording_quality": ["high", "medium", "low"],
            "file_formats": [".mkv", ".mp4", ".webm", ".avi", ".ogg"],
        }


# Example usage
if __name__ == "__main__":
    # Test configuration
    test_config = {
        "output_dir": "./test_recordings",
        "quality": "medium",
        "fps": 30,
        "use_stdin_commands": True,
    }

    # Setup logging
    logging.basicConfig(level=logging.INFO)

    # Create integration
    ssr = SimpleScreenRecorderIntegration(test_config)

    print("SimpleScreenRecorder Integration Test")
    print("=" * 50)

    # Get available commands
    commands = ssr.get_available_commands()
    print("\nAvailable commands:")
    for category, cmd_list in commands.items():
        print(f"  {category}: {', '.join(cmd_list[:3])}...")

    # Get disk usage
    disk_info = ssr.get_disk_usage()
    print("\nDisk usage:")
    print(f"  Total: {disk_info['total_gb']} GB")
    print(f"  Free: {disk_info['free_gb']} GB ({disk_info['free_percent']}%)")
    print(
        f"  Recordings: {disk_info['recordings_gb']} GB ({disk_info['recordings_count']} files)"
    )

    # List recordings
    recordings = ssr.list_recordings()
    print(f"\nFound {len(recordings)} recordings")

    # Test recording
    print("\nStarting test recording...")
    process = ssr.start_recording("test_session", "integration_test")
    if process:
        print("Recording started successfully")
        time.sleep(2)

        # Get recording info
        info = ssr.get_recording_info()
        print(f"Recording info: {info}")

        # Pause recording
        print("Pausing recording...")
        ssr.pause_recording()
        time.sleep(1)

        # Resume recording
        print("Resuming recording...")
        ssr.resume_recording()
        time.sleep(1)

        # Stop recording
        print("Stopping recording...")
        ssr.stop_recording()
        print("Recording stopped")
    else:
        print("Failed to start recording")

    print("\nTest completed")
