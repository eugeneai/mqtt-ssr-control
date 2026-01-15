# SimpleScreenRecorder Capabilities Summary

## Overview
Based on `man simplescreenrecorder`, SimpleScreenRecorder provides comprehensive screen recording functionality with both command-line interface and STDIN-based control. This document summarizes all available capabilities for programmatic control.

## Core Capabilities

### 1. Recording Control via STDIN Commands
SimpleScreenRecorder accepts commands through standard input when running:

| Command | Description | Use Case |
|---------|-------------|----------|
| `record-start` | Start recording | Begin new recording session |
| `record-pause` | Pause recording | Temporarily stop recording |
| `record-cancel` | Cancel recording and delete output file | Abort recording without saving |
| `record-save` | Finish recording and save output file | Complete recording session |
| `schedule-activate` | Activate recording schedule | Enable scheduled recordings |
| `schedule-deactivate` | Deactivate recording schedule | Disable scheduled recordings |
| `window-show` | Show application window | Make SSR window visible |
| `window-hide` | Hide application window | Hide SSR window |
| `quit` | Quit the application | Exit SimpleScreenRecorder |

### 2. Command-Line Options for Initialization
These options control how SimpleScreenRecorder starts:

| Option | Description | Default |
|--------|-------------|---------|
| `--start-recording` | Start recording immediately | Not set |
| `--start-hidden` | Start application in hidden form | Visible |
| `--activate-schedule` | Activate recording schedule immediately | Not active |
| `--settingsfile=FILE` | Load/save program settings to FILE | `~/.ssr/settings.conf` |
| `--logfile[=FILE]` | Write log messages to FILE | `~/.ssr/log-DATE_TIME.txt` |
| `--statsfile[=FILE]` | Write recording statistics to FILE | `/dev/shm/simplescreenrecorder-stats-PID` |
| `--no-systray` | Don't show system tray icon | Show tray icon |
| `--syncdiagram` | Show synchronization diagram (debugging) | Not shown |
| `--benchmark` | Run internal benchmark | Not run |
| `--help` | Show help message | - |
| `--version` | Show version information | - |

### 3. Recording Configuration Parameters
These parameters can be passed via command-line or settings file:

| Parameter | Type | Description | Typical Values |
|-----------|------|-------------|----------------|
| `--output-file` | string | Output file path | `.mkv`, `.mp4`, `.webm`, `.avi`, `.ogg` |
| `--video-bitrate` | integer | Video bitrate in kbps | 2000-20000 kbps |
| `--audio-bitrate` | integer | Audio bitrate in kbps | 64-320 kbps |
| `--fps` | integer | Frames per second | 15-60 fps |
| `--scale` | float | Scale factor | 0.1-2.0 |
| `--quality` | string | Preset quality level | "high", "medium", "low" |

### 4. File Locations
SimpleScreenRecorder uses specific directories for configuration and data:

| Path | Purpose | Contents |
|------|---------|----------|
| `~/.ssr/settings.conf` | Program settings | Recording preferences, window positions |
| `~/.ssr/logs/` | Log files | Debug and error logs |
| `/usr/share/simplescreenrecorder/input-profiles/` | System input profiles | Default recording profiles |
| `~/.ssr/input-profiles/` | User input profiles | Custom recording profiles |
| `/usr/share/simplescreenrecorder/output-profiles/` | System output profiles | Default encoding profiles |
| `~/.ssr/output-profiles/` | User output profiles | Custom encoding profiles |
| `/usr/share/simplescreenrecorder/translations/` | Translation files | UI language files |

## Integration Patterns

### Pattern 1: Direct Command-Line Control
```bash
# Start recording immediately
simplescreenrecorder --start-recording --output-file recording.mkv

# Start hidden with STDIN control
simplescreenrecorder --start-hidden --start-recording --output-file recording.mkv
```

### Pattern 2: STDIN-Based Control
```python
import subprocess

# Start SSR with STDIN access
process = subprocess.Popen(
    ["simplescreenrecorder", "--start-hidden", "--start-recording"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# Send commands via STDIN
process.stdin.write("record-pause\n")
process.stdin.flush()

process.stdin.write("record-start\n")
process.stdin.flush()

process.stdin.write("record-save\n")
process.stdin.flush()
```

### Pattern 3: Hybrid Approach
```python
# Start with specific parameters
command = [
    "simplescreenrecorder",
    "--start-hidden",
    "--start-recording",
    "--output-file", "output.mkv",
    "--video-bitrate", "10000",
    "--audio-bitrate", "192",
    "--fps", "30"
]

# Control via STDIN after startup
```

## Quality Presets

### High Quality
- Video bitrate: 10000 kbps
- Audio bitrate: 192 kbps
- Suitable for: Professional recordings, tutorials, presentations

### Medium Quality (Default)
- Video bitrate: 5000 kbps  
- Audio bitrate: 128 kbps
- Suitable for: General use, meetings, screen sharing

### Low Quality
- Video bitrate: 2000 kbps
- Audio bitrate: 64 kbps
- Suitable for: Quick demos, low-bandwidth streaming

## Supported File Formats

### Primary Formats
- **.mkv** (Matroska) - Recommended format with best compatibility
- **.mp4** (MPEG-4) - Good for web sharing
- **.webm** - Optimized for web playback
- **.avi** - Legacy Windows format
- **.ogg** - Open source format

### Codec Support
- Video: H.264, VP8, VP9, MPEG-4, MJPEG
- Audio: AAC, MP3, Vorbis, Opus, PCM

## Error Handling and Monitoring

### Exit Codes
- `0`: Success
- `1`: General error
- `2`: Command-line parsing error
- `3`: Initialization error
- `4`: Recording error

### Logging Levels
- **Error**: Critical failures
- **Warning**: Non-critical issues
- **Info**: General operation messages
- **Debug**: Detailed technical information

## Best Practices for Integration

### 1. Always Check Installation
```bash
which simplescreenrecorder
simplescreenrecorder --version
```

### 2. Use Appropriate Quality Settings
- Match quality to use case
- Consider disk space and bandwidth
- Test different presets for your needs

### 3. Implement Proper Cleanup
- Monitor disk usage
- Clean old recordings automatically
- Handle process termination gracefully

### 4. Error Recovery
- Check if process is still running
- Handle STDIN pipe errors
- Implement retry logic for commands

### 5. Resource Management
- Monitor CPU and memory usage
- Limit concurrent recordings
- Implement recording duration limits

## Common Use Cases

### 1. Automated Tutorial Recording
```python
# Start high-quality recording for tutorials
ssr.start_recording("tutorial_01", "python_introduction")
# Record for fixed duration or until manual stop
```

### 2. Meeting Recording
```python
# Start meeting recording
ssr.start_recording("meeting_20240115", "weekly_team_meeting")
# Pause during breaks
ssr.pause_recording()
# Resume after break
ssr.resume_recording()
```

### 3. Continuous Monitoring
```python
# Start recording
ssr.start_recording("monitoring", "system_demo")
# Split into hourly segments
for hour in range(8):
    time.sleep(3600)  # Record for 1 hour
    ssr.split_recording(f"monitoring_hour_{hour+1}", "continuation")
```

### 4. Scheduled Recordings
```python
# Activate schedule
ssr.activate_schedule()
# Recordings happen according to SSR's internal schedule
# Deactivate when done
ssr.deactivate_schedule()
```

## Limitations and Considerations

### 1. Platform Support
- **Linux**: Full support (primary platform)
- **Windows**: Limited support via compatibility layers
- **macOS**: Not officially supported

### 2. Performance Considerations
- Recording resolution affects performance
- Higher FPS requires more CPU
- Multiple recordings increase resource usage

### 3. Security Considerations
- Recordings may contain sensitive information
- Implement access controls for recording files
- Consider encryption for stored recordings

### 4. Storage Requirements
- High-quality recordings use significant disk space
- Implement automatic cleanup policies
- Monitor available disk space during recording

## Troubleshooting Guide

### Common Issues and Solutions

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| Recording doesn't start | SSR not installed | `sudo apt-get install simplescreenrecorder` |
| STDIN commands not working | Not started with `--start-hidden` | Add `--start-hidden` flag |
| Poor recording quality | Low bitrate settings | Increase video/audio bitrate |
| High CPU usage | High FPS or resolution | Reduce FPS or scale factor |
| Out of disk space | Large recordings | Implement cleanup, increase disk space |
| Permission denied | User lacks permissions | Check file permissions, run as appropriate user |

### Debugging Steps
1. Check if SSR process is running: `ps aux | grep simplescreenrecorder`
2. Verify STDIN pipe is open
3. Check log files for errors
4. Test with minimal configuration
5. Verify disk space and permissions

## API Reference Summary

### Core Methods (Python Integration)
```python
class SimpleScreenRecorderIntegration:
    # Initialization
    def __init__(self, config: dict)
    
    # Recording Control
    def start_recording(session_id: str, topic: str) -> Optional[Popen]
    def pause_recording() -> bool
    def resume_recording() -> bool
    def stop_recording() -> bool
    def cancel_recording() -> bool
    def split_recording(new_session_id: str, new_topic: str) -> Optional[Popen]
    
    # Application Control
    def show_window() -> bool
    def hide_window() -> bool
    def activate_schedule() -> bool
    def deactivate_schedule() -> bool
    def quit_application() -> bool
    
    # Information
    def get_recording_info() -> dict
    def get_available_commands() -> dict
    def get_disk_usage() -> dict
    def list_recordings() -> List[dict]
    def cleanup_old_recordings(max_age_days: int) -> int
```

## Conclusion

SimpleScreenRecorder provides a robust, feature-rich platform for programmatic screen recording control. By leveraging both command-line options and STDIN commands, developers can create sophisticated recording workflows for various applications including tutorials, meetings, monitoring, and automated testing.

The key strengths are:
1. **Flexible control** via both CLI and STDIN
2. **High-quality recording** with adjustable parameters
3. **Reliable operation** with proper error handling
4. **Extensive configuration** options for different use cases

For production use, always implement proper error handling, resource monitoring, and cleanup procedures to ensure reliable long-term operation.

---
*Based on `man simplescreenrecorder` and practical integration experience.*
*Last updated: $(date)*