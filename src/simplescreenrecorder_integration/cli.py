#!/usr/bin/env python3
"""
Command-line interface for SimpleScreenRecorder Integration.

This module provides a CLI for controlling SimpleScreenRecorder
through the integration class.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from . import SimpleScreenRecorderIntegration


def setup_logging(verbose: bool = False) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def load_config(config_file: Optional[str] = None) -> Dict:
    """Load configuration from file or use defaults."""
    default_config = {
        "output_dir": "./recordings",
        "use_stdin_commands": True,
        "quality": "medium",
        "fps": 30,
        "scale": 1.0,
    }

    if config_file:
        config_path = Path(config_file)
        if config_path.exists():
            try:
                with open(config_path, "r") as f:
                    if config_path.suffix.lower() == ".json":
                        file_config = json.load(f)
                    else:
                        # Assume YAML if not JSON
                        import yaml

                        file_config = yaml.safe_load(f)

                # Merge with defaults
                default_config.update(file_config)
                logging.info(f"Loaded configuration from {config_file}")
            except Exception as e:
                logging.error(f"Error loading config file {config_file}: {e}")
                sys.exit(1)
        else:
            logging.warning(f"Config file {config_file} not found, using defaults")

    return default_config


def print_recording_info(info: Dict) -> None:
    """Print recording information in a formatted way."""
    print("\n" + "=" * 50)
    print("RECORDING INFORMATION")
    print("=" * 50)

    status = "🟢 Recording" if info["is_recording"] else "🔴 Stopped"
    if info["is_paused"]:
        status = "⏸️  Paused"

    print(f"Status: {status}")
    print(f"Current file: {info['current_file'] or 'None'}")
    print(f"Duration: {info['duration_seconds']} seconds")
    print(f"Output directory: {info['output_dir']}")
    print(f"Process alive: {info['process_alive']}")
    print(f"Using STDIN commands: {info['use_stdin_commands']}")
    print("=" * 50)


def print_disk_usage(disk_info: Dict) -> None:
    """Print disk usage information."""
    print("\n" + "=" * 50)
    print("DISK USAGE")
    print("=" * 50)

    print(f"Total: {disk_info['total_gb']:.2f} GB")
    print(f"Used: {disk_info['used_gb']:.2f} GB")
    print(f"Free: {disk_info['free_gb']:.2f} GB ({disk_info['free_percent']:.1f}%)")
    print(f"Recordings: {disk_info['recordings_gb']:.2f} GB")
    print(f"Recording files: {disk_info['recordings_count']}")
    print(f"Recordings % of total: {disk_info['recordings_percent']:.1f}%")
    print("=" * 50)


def print_recordings_list(recordings: List[Dict]) -> None:
    """Print list of recordings."""
    if not recordings:
        print("\nNo recordings found.")
        return

    print(f"\nFound {len(recordings)} recording(s):")
    print("-" * 80)
    print(
        f"{'No.':<4} {'Filename':<40} {'Size (MB)':<10} {'Duration':<10} {'Created':<20}"
    )
    print("-" * 80)

    for i, rec in enumerate(recordings, 1):
        filename = rec["filename"]
        if len(filename) > 37:
            filename = filename[:34] + "..."

        size = f"{rec['size_mb']:.1f}"
        duration = f"{rec['duration_estimate']:.0f}s"
        created = rec["created"][:19]  # Remove microseconds

        print(f"{i:<4} {filename:<40} {size:<10} {duration:<10} {created:<20}")

    print("-" * 80)


def start_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle start command."""
    if not args.session_id:
        print("Error: Session ID is required for start command")
        sys.exit(1)

    topic = args.topic or "recording"

    print(f"Starting recording...")
    print(f"  Session ID: {args.session_id}")
    print(f"  Topic: {topic}")

    process = ssr.start_recording(args.session_id, topic)

    if process:
        print("✅ Recording started successfully")

        if args.info:
            time.sleep(1)  # Give it a moment to start
            info = ssr.get_recording_info()
            print_recording_info(info)
    else:
        print("❌ Failed to start recording")
        sys.exit(1)


def stop_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle stop command."""
    print("Stopping recording...")

    if ssr.stop_recording():
        print("✅ Recording stopped successfully")
    else:
        print("❌ Failed to stop recording (may not be recording)")
        sys.exit(1)


def pause_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle pause command."""
    print("Pausing recording...")

    if ssr.pause_recording():
        print("✅ Recording paused")
    else:
        print("❌ Failed to pause recording")
        sys.exit(1)


def resume_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle resume command."""
    print("Resuming recording...")

    if ssr.resume_recording():
        print("✅ Recording resumed")
    else:
        print("❌ Failed to resume recording")
        sys.exit(1)


def cancel_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle cancel command."""
    print("Cancelling recording...")

    if ssr.cancel_recording():
        print("✅ Recording cancelled and file deleted")
    else:
        print("❌ Failed to cancel recording")
        sys.exit(1)


def split_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle split command."""
    if not args.new_session_id:
        print("Error: New session ID is required for split command")
        sys.exit(1)

    new_topic = args.new_topic or "continued"

    print(f"Splitting recording...")
    print(f"  New session ID: {args.new_session_id}")
    print(f"  New topic: {new_topic}")

    process = ssr.split_recording(args.new_session_id, new_topic)

    if process:
        print("✅ Recording split successfully")
    else:
        print("❌ Failed to split recording")
        sys.exit(1)


def info_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle info command."""
    info = ssr.get_recording_info()
    print_recording_info(info)


def list_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle list command."""
    recordings = ssr.list_recordings()
    print_recordings_list(recordings)


def disk_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle disk command."""
    disk_info = ssr.get_disk_usage()
    print_disk_usage(disk_info)


def cleanup_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle cleanup command."""
    max_age = args.days or 30

    print(f"Cleaning up recordings older than {max_age} days...")

    deleted = ssr.cleanup_old_recordings(max_age)

    if deleted > 0:
        print(f"✅ Deleted {deleted} old recording(s)")
    else:
        print("✅ No old recordings to delete")


def commands_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle commands command."""
    available_commands = ssr.get_available_commands()

    print("\n" + "=" * 50)
    print("AVAILABLE COMMANDS")
    print("=" * 50)

    print("\n📝 STDIN Commands:")
    for cmd in available_commands["stdin_commands"]:
        print(f"  • {cmd}")

    print("\n⚙️  Command-line Options:")
    for opt in available_commands["cli_options"]:
        print(f"  • {opt}")

    print(f"\n🎚️  Quality Presets: {', '.join(available_commands['recording_quality'])}")
    print(f"📁 Supported Formats: {', '.join(available_commands['file_formats'])}")
    print("=" * 50)


def control_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle control commands."""
    command_map = {
        "show-window": ssr.show_window,
        "hide-window": ssr.hide_window,
        "activate-schedule": ssr.activate_schedule,
        "deactivate-schedule": ssr.deactivate_schedule,
        "quit": ssr.quit_application,
    }

    if args.control_command not in command_map:
        print(f"Error: Unknown control command '{args.control_command}'")
        print(f"Available: {', '.join(command_map.keys())}")
        sys.exit(1)

    print(f"Executing {args.control_command}...")

    if command_map[args.control_command]():
        print(f"✅ {args.control_command} executed successfully")
    else:
        print(f"❌ Failed to execute {args.control_command}")
        sys.exit(1)


def monitor_command(args, ssr: SimpleScreenRecorderIntegration) -> None:
    """Handle monitor command."""
    print("Monitoring recording status...")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            info = ssr.get_recording_info()

            status = "🟢 REC" if info["is_recording"] else "🔴 STOP"
            if info["is_paused"]:
                status = "⏸️  PAUSE"

            duration = f"{info['duration_seconds']:6.1f}s"
            filename = info["current_file"] or "No file"

            print(f"\r{status} | {duration} | {filename[:50]:50}", end="", flush=True)

            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\nMonitoring stopped")


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        description="SimpleScreenRecorder Integration CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s start --session-id meeting_001 --topic "Team Meeting"
  %(prog)s stop
  %(prog)s pause
  %(prog)s info
  %(prog)s list
  %(prog)s disk
  %(prog)s cleanup --days 7
  %(prog)s commands
  %(prog)s monitor
        """,
    )

    # Global arguments
    parser.add_argument("-c", "--config", help="Configuration file (JSON or YAML)")
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging"
    )

    # Subcommands
    subparsers = parser.add_subparsers(
        dest="command",
        title="commands",
        description="Available commands",
        required=True,
    )

    # Start command
    start_parser = subparsers.add_parser("start", help="Start a new recording")
    start_parser.add_argument(
        "--session-id", required=True, help="Session ID for the recording"
    )
    start_parser.add_argument("--topic", help="Topic/description for the recording")
    start_parser.add_argument(
        "--info", action="store_true", help="Show recording info after starting"
    )

    # Stop command
    subparsers.add_parser("stop", help="Stop the current recording")

    # Pause command
    subparsers.add_parser("pause", help="Pause the current recording")

    # Resume command
    subparsers.add_parser("resume", help="Resume a paused recording")

    # Cancel command
    subparsers.add_parser("cancel", help="Cancel and delete the current recording")

    # Split command
    split_parser = subparsers.add_parser(
        "split", help="Split current recording and start new one"
    )
    split_parser.add_argument(
        "--new-session-id", required=True, help="New session ID for the split recording"
    )
    split_parser.add_argument("--new-topic", help="New topic for the split recording")

    # Info command
    subparsers.add_parser("info", help="Show current recording information")

    # List command
    subparsers.add_parser("list", help="List all recordings")

    # Disk command
    subparsers.add_parser("disk", help="Show disk usage information")

    # Cleanup command
    cleanup_parser = subparsers.add_parser("cleanup", help="Clean up old recordings")
    cleanup_parser.add_argument(
        "--days", type=int, help="Maximum age in days (default: 30)"
    )

    # Commands command
    subparsers.add_parser("commands", help="Show all available commands")

    # Control command
    control_parser = subparsers.add_parser(
        "control", help="Control application features"
    )
    control_parser.add_argument(
        "control_command",
        choices=[
            "show-window",
            "hide-window",
            "activate-schedule",
            "deactivate-schedule",
            "quit",
        ],
        help="Control command to execute",
    )

    # Monitor command
    subparsers.add_parser("monitor", help="Monitor recording status in real-time")

    return parser


def main() -> None:
    """Main entry point for CLI."""
    parser = create_parser()
    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)

    # Load configuration
    config = load_config(args.config)

    # Create integration instance
    try:
        ssr = SimpleScreenRecorderIntegration(config)
    except Exception as e:
        logging.error(f"Failed to initialize SimpleScreenRecorder integration: {e}")
        sys.exit(1)

    # Command mapping
    command_handlers = {
        "start": start_command,
        "stop": stop_command,
        "pause": pause_command,
        "resume": resume_command,
        "cancel": cancel_command,
        "split": split_command,
        "info": info_command,
        "list": list_command,
        "disk": disk_command,
        "cleanup": cleanup_command,
        "commands": commands_command,
        "control": control_command,
        "monitor": monitor_command,
    }

    # Execute command
    if args.command in command_handlers:
        command_handlers[args.command](args, ssr)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
