# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2024-01-15

### Added
- Initial release of MQTT Screen Recording Controller
- Complete MQTT integration for SimpleScreenRecorder control
- Support for all SimpleScreenRecorder commands via STDIN
- Command-line interface with 12 comprehensive commands
- Configuration file support (YAML/JSON)
- Real-time monitoring mode
- Recording management (list, cleanup, disk usage)
- Quality presets (High, Medium, Low)
- Automatic filename patterns with session IDs and timestamps
- Thread-based process monitoring
- Graceful process termination
- Comprehensive error handling and logging
- Example configurations
- Complete documentation (usage guides, installation, capabilities)

### Features
- Remote control of screen recording via MQTT messages
- LED status indication for recording state
- Event logging with 1/10 second precision
- Topic switching during recordings
- Integration with SimpleScreenRecorder for automatic management
- Support for multiple file formats (.mkv, .mp4, .webm, .avi, .ogg)
- Systemd service configuration
- Desktop application launcher
- Cron job scheduling for automated tasks

### Technical
- Modern Python packaging with pyproject.toml
- MIT License
- Python 3.8+ compatibility
- Development dependencies (pytest, black, flake8, mypy)
- Optional dependencies for web interface and notifications
- Package data inclusion for configuration and documentation

## [Unreleased]

### Planned
- MQTT bridge integration layer
- Web interface with HTTP API
- Enhanced notification system (Telegram, Email)
- Advanced scheduling capabilities
- Video processing pipeline
- Cloud storage integration
- Multi-monitor support
- Performance optimizations
- Additional file format support
- Enhanced error recovery mechanisms