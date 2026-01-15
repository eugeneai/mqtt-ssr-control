# SimpleScreenRecorder Integration - Usage Documentation

## Overview

This integration provides comprehensive control over SimpleScreenRecorder through Python. It supports both command-line arguments and STDIN commands as documented in the `man simplescreenrecorder` page.

## Installation

Ensure SimpleScreenRecorder is installed:
```bash
sudo apt-get install simplescreenrecorder
```

## Basic Usage

### 1. Initialization

```python
from simplescreenrecorder_integration import SimpleScreenRecorderIntegration

config = {
    "output_dir": "./recordings",           # Directory to save recordings
    "use_stdin_commands": True,             # Use STDIN for control (recommended)
    "quality": "medium",                    # high/medium/low
    "fps": 30,                              # Frames per second
    "scale": 1.0,                           # Scale factor
}

ssr = SimpleScreenRecorderIntegration(config)
```

### 2. Starting a Recording

```python
# Start recording with session ID and topic
process = ssr.start_recording(
    session_id="meeting_001",
    topic="team_meeting_discussion"
)

if process:
    print("Recording started successfully")
else:
    print("Failed to start recording")
```

### 3. Controlling Recording

```python
# Pause recording
ssr.pause_recording()

# Resume recording
ssr.resume_recording()

# Stop and save recording
ssr.stop_recording()

# Cancel and delete recording
ssr.cancel_recording()

# Split into new recording
new_process = ssr.split_recording(
    new_session_id="meeting_002",
    new_topic="breakout_session"
)
```

### 4. Application Control

```python
# Show/hide application window
ssr.show_window()
ssr.hide_window()

# Manage recording schedule
ssr.activate_schedule()
ssr.deactivate_schedule()

# Quit application
ssr.quit_application()
```

### 5. Getting Information

```python
# Current recording status
info = ssr.get_recording_info()
print(f"Is recording: {info['is_recording']}")
print(f"Is paused: {info['is_paused']}")
print(f"Duration: {info['duration_seconds']} seconds")
print(f"Output file: {info['current_file']}")

# Disk usage
disk_info = ssr.get_disk_usage()
print(f"Free space: {disk_info['free_gb']} GB ({disk_info['free_percent']}%)")
print(f"Recordings: {disk_info['recordings_gb']} GB")

# List all recordings
recordings = ssr.list_recordings()
for rec in recordings:
    print(f"{rec['filename']} - {rec['size_mb']} MB - {rec['duration_estimate']}s")

# Available commands
commands = ssr.get_available_commands()
print("STDIN commands:", commands["stdin_commands"])
print("CLI options:", commands["cli_options"])
```

### 6. Maintenance

```python
# Clean up recordings older than 7 days
deleted_count = ssr.cleanup_old_recordings(max_age_days=7)
print(f"Deleted {deleted_count} old recordings")
```

## Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `output_dir` | string | `"./recordings"` | Directory to save recordings |
| `use_stdin_commands` | boolean | `True` | Use STDIN commands for control |
| `quality` | string | `"medium"` | Recording quality: `"high"`, `"medium"`, `"low"` |
| `fps` | integer | `30` | Frames per second |
| `scale` | float | `1.0` | Scale factor for recording |
| `recording_command` | string | `None` | Custom command template (supports `{output_file}` placeholder) |
| `stop_command` | string | `None` | Custom stop command |

## Quality Presets

- **High**: Video bitrate 10000 kbps, Audio bitrate 192 kbps
- **Medium**: Video bitrate 5000 kbps, Audio bitrate 128 kbps  
- **Low**: Video bitrate 2000 kbps, Audio bitrate 64 kbps

## Available STDIN Commands

Based on `man simplescreenrecorder`:

| Command | Description |
|---------|-------------|
| `record-start` | Start the recording |
| `record-pause` | Pause the recording |
| `record-cancel` | Cancel recording and delete output file |
| `record-save` | Finish recording and save output file |
| `schedule-activate` | Activate recording schedule |
| `schedule-deactivate` | Deactivate recording schedule |
| `window-show` | Show application window |
| `window-hide` | Hide application window |
| `quit` | Quit the application |

## Available Command-Line Options

| Option | Description |
|--------|-------------|
| `--start-recording` | Start recording immediately |
| `--start-hidden` | Start application in hidden form |
| `--activate-schedule` | Activate recording schedule immediately |
| `--settingsfile=FILE` | Load/save program settings to FILE |
| `--logfile[=FILE]` | Write log messages to FILE |
| `--statsfile[=FILE]` | Write recording statistics to FILE |
| `--no-systray` | Don't show system tray icon |
| `--syncdiagram` | Show synchronization diagram (debugging) |
| `--benchmark` | Run internal benchmark |
| `--help` | Show help message |
| `--version` | Show version information |

## Error Handling

The integration includes comprehensive error handling:

```python
try:
    ssr.start_recording("test", "demo")
except Exception as e:
    print(f"Error: {e}")
    # Check if SSR is installed
    if not ssr._check_ssr_installation():
        print("SimpleScreenRecorder is not installed")
```

## Logging

Configure logging to see detailed information:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Example: Complete Recording Session

```python
import time
from simplescreenrecorder_integration import SimpleScreenRecorderIntegration

# Setup
config = {
    "output_dir": "./meeting_recordings",
    "quality": "high",
    "fps": 30,
    "use_stdin_commands": True,
}

ssr = SimpleScreenRecorderIntegration(config)

# Start recording
print("Starting recording...")
ssr.start_recording("weekly_meeting", "project_updates")

# Record for 5 minutes
time.sleep(300)

# Pause for break
print("Pausing for break...")
ssr.pause_recording()
time.sleep(60)

# Resume
print("Resuming recording...")
ssr.resume_recording()
time.sleep(120)

# Stop
print("Stopping recording...")
ssr.stop_recording()

# List recordings
recordings = ssr.list_recordings()
print(f"\nTotal recordings: {len(recordings)}")
```

## File Naming Convention

Recordings are named using the pattern:
```
{session_id}_{timestamp}_{topic}.mkv
```

Example: `meeting_001_20240101_143000_team_discussion.mkv`

## Notes

1. **STDIN vs Signal Control**: When `use_stdin_commands=True`, the integration uses STDIN commands. When `False`, it uses Unix signals (SIGSTOP/SIGCONT) for pause/resume.

2. **Process Groups**: The integration creates process groups to properly manage child processes.

3. **Thread Safety**: The `_monitor_recording_process` method runs in a separate thread to monitor the recording process.

4. **File Sanitization**: Filenames are automatically sanitized to remove invalid characters.

5. **Graceful Termination**: The integration attempts graceful termination before force-killing processes.

## Troubleshooting

1. **"SimpleScreenRecorder not found in PATH"**
   ```bash
   sudo apt-get install simplescreenrecorder
   ```

2. **Permission denied errors**
   ```bash
   chmod +x /usr/bin/simplescreenrecorder
   ```

3. **Recording doesn't start**
   - Check if another instance is running
   - Verify display permissions
   - Check available disk space

4. **STDIN commands not working**
   - Ensure `use_stdin_commands=True`
   - Check if SSR was started with `--start-hidden`
   - Verify process is still running

## License

This integration is provided as-is. Refer to SimpleScreenRecorder's license for recording software usage.