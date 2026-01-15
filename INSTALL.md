# Installation Guide for SimpleScreenRecorder MQTT Integration

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Quick Installation](#quick-installation)
3. [Detailed Installation](#detailed-installation)
4. [Configuration](#configuration)
5. [Running the Application](#running-the-application)
6. [System Integration](#system-integration)
7. [Troubleshooting](#troubleshooting)
8. [Updating](#updating)

## Prerequisites

### System Requirements
- **Operating System**: Linux (Ubuntu/Debian recommended)
- **Python**: 3.8 or higher
- **SimpleScreenRecorder**: Latest version
- **MQTT Broker**: Mosquitto or similar (optional for MQTT features)
- **Disk Space**: Minimum 1GB free space for recordings

### Required System Packages
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    simplescreenrecorder \
    ffmpeg \
    mosquitto \
    mosquitto-clients
```

### Verify Installation
```bash
# Check Python version
python3 --version

# Check SimpleScreenRecorder installation
simplescreenrecorder --version

# Check MQTT broker (if using MQTT)
systemctl status mosquitto
```

## Quick Installation

### Method 1: Using pip (Recommended)
```bash
# Clone the repository
git clone https://github.com/yourusername/simplescreenrecorder-mqtt-integration.git
cd simplescreenrecorder-mqtt-integration

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install package
pip install -e .
```

### Method 2: From PyPI (When available)
```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install from PyPI
pip install simplescreenrecorder-mqtt-integration
```

### Method 3: Development Installation
```bash
# Clone repository
git clone https://github.com/yourusername/simplescreenrecorder-mqtt-integration.git
cd simplescreenrecorder-mqtt-integration

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install with development dependencies
pip install -e ".[dev]"

# Run tests
pytest
```

## Detailed Installation

### Step 1: System Preparation
```bash
# Update system packages
sudo apt-get update
sudo apt-get upgrade -y

# Install required system packages
sudo apt-get install -y \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    python3-venv \
    git \
    wget \
    curl
```

### Step 2: Install SimpleScreenRecorder
```bash
# Install from official repository
sudo add-apt-repository ppa:maarten-baert/simplescreenrecorder
sudo apt-get update
sudo apt-get install simplescreenrecorder

# Verify installation
simplescreenrecorder --version
```

### Step 3: Install MQTT Broker (Optional)
```bash
# Install Mosquitto MQTT broker
sudo apt-get install -y mosquitto mosquitto-clients

# Enable and start the service
sudo systemctl enable mosquitto
sudo systemctl start mosquitto

# Test MQTT connection
mosquitto_sub -h localhost -t "test" &
mosquitto_pub -h localhost -t "test" -m "Hello MQTT"
```

### Step 4: Set Up Python Environment
```bash
# Create project directory
mkdir -p ~/projects/simplescreenrecorder
cd ~/projects/simplescreenrecorder

# Clone the repository
git clone https://github.com/yourusername/simplescreenrecorder-mqtt-integration.git
cd simplescreenrecorder-mqtt-integration

# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip setuptools wheel
```

### Step 5: Install Python Dependencies
```bash
# Install core dependencies
pip install paho-mqtt python-dotenv

# Install optional dependencies (if needed)
pip install pyyaml requests websockets

# Install development dependencies (for contributors)
pip install pytest black flake8 mypy
```

### Step 6: Verify Installation
```bash
# Test the CLI
ssr-mqtt-controller --help

# Test SimpleScreenRecorder integration
python3 -c "from simplescreenrecorder_integration import SimpleScreenRecorderIntegration; print('Import successful')"

# Test MQTT connectivity (if using MQTT)
python3 -c "import paho.mqtt.client as mqtt; print('MQTT library available')"
```

## Configuration

### Basic Configuration File
Create `config.yaml` in your project directory:
```yaml
# Basic recording settings
output_dir: "./recordings"
use_stdin_commands: true
quality: "medium"
fps: 30
scale: 1.0

# MQTT settings (optional)
mqtt:
  broker: "localhost"
  port: 1883
  username: null
  password: null

# Logging
logging:
  level: "INFO"
  file: "./logs/app.log"
```

### Environment Variables
Create `.env` file:
```bash
# Application settings
SSR_OUTPUT_DIR="./recordings"
SSR_QUALITY="medium"
SSR_FPS=30

# MQTT settings
MQTT_BROKER="localhost"
MQTT_PORT=1883
MQTT_USERNAME=""
MQTT_PASSWORD=""

# Logging
LOG_LEVEL="INFO"
LOG_FILE="./logs/app.log"
```

### Directory Structure Setup
```bash
# Create necessary directories
mkdir -p recordings logs config

# Set permissions
chmod 755 recordings logs config

# Create example configuration files
cp examples/basic_config.yaml config/
cp examples/mqtt_config.json config/
```

## Running the Application

### Using the CLI
```bash
# Activate virtual environment
source .venv/bin/activate

# Show help
ssr-mqtt-controller --help

# Start a recording
ssr-mqtt-controller start --session-id "meeting_001" --topic "Team Meeting"

# Check recording status
ssr-mqtt-controller info

# List recordings
ssr-mqtt-controller list

# Stop recording
ssr-mqtt-controller stop
```

### Running as a Service
Create systemd service file `/etc/systemd/system/ssr-mqtt.service`:
```ini
[Unit]
Description=SimpleScreenRecorder MQTT Integration
After=network.target mosquitto.service
Wants=mosquitto.service

[Service]
Type=simple
User=yourusername
WorkingDirectory=/home/yourusername/projects/simplescreenrecorder
Environment="PATH=/home/yourusername/projects/simplescreenrecorder/.venv/bin"
ExecStart=/home/yourusername/projects/simplescreenrecorder/.venv/bin/ssr-mqtt-controller monitor
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable ssr-mqtt.service
sudo systemctl start ssr-mqtt.service
sudo systemctl status ssr-mqtt.service
```

### Docker Installation (Alternative)
```bash
# Build Docker image
docker build -t ssr-mqtt-integration .

# Run container
docker run -d \
  --name ssr-mqtt \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  -e DISPLAY=$DISPLAY \
  -v ./recordings:/app/recordings \
  -v ./config:/app/config \
  ssr-mqtt-integration
```

## System Integration

### Desktop Shortcut
Create `~/.local/share/applications/ssr-mqtt.desktop`:
```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=SimpleScreenRecorder MQTT Controller
Comment=Control screen recording via MQTT
Exec=/home/yourusername/projects/simplescreenrecorder/.venv/bin/ssr-mqtt-controller monitor
Icon=camera-web
Terminal=true
Categories=AudioVideo;Recorder;
```

### Cron Job for Automatic Cleanup
Add to crontab (`crontab -e`):
```bash
# Clean up old recordings daily at 2 AM
0 2 * * * /home/yourusername/projects/simplescreenrecorder/.venv/bin/ssr-mqtt-controller cleanup --days 7 >> /var/log/ssr-cleanup.log 2>&1

# Check disk space hourly
0 * * * * /home/yourusername/projects/simplescreenrecorder/.venv/bin/ssr-mqtt-controller disk >> /var/log/ssr-disk.log 2>&1
```

### Network Configuration
If using MQTT over network:
```bash
# Configure firewall (if needed)
sudo ufw allow 1883/tcp  # MQTT default port
sudo ufw allow 9001/tcp  # MQTT over WebSockets

# Configure Mosquitto for remote access
sudo nano /etc/mosquitto/mosquitto.conf
```
Add to mosquitto.conf:
```ini
listener 1883 0.0.0.0
allow_anonymous false
password_file /etc/mosquitto/passwd
```

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: SimpleScreenRecorder not found
```bash
# Check if installed
which simplescreenrecorder

# Install if missing
sudo apt-get install simplescreenrecorder

# Check PATH
echo $PATH
```

#### Issue 2: Permission denied for recordings directory
```bash
# Check permissions
ls -la recordings/

# Fix permissions
chmod 755 recordings
chown $USER:$USER recordings -R
```

#### Issue 3: MQTT connection failed
```bash
# Test MQTT broker
mosquitto_sub -h localhost -t "test" -v

# Check broker status
sudo systemctl status mosquitto

# Check firewall
sudo ufw status
```

#### Issue 4: Python import errors
```bash
# Check virtual environment
which python
which pip

# Reinstall dependencies
pip install --force-reinstall -r requirements.txt

# Check Python path
python -c "import sys; print(sys.path)"
```

#### Issue 5: Recording doesn't start
```bash
# Check if another instance is running
ps aux | grep simplescreenrecorder

# Check available disk space
df -h

# Check display permissions
echo $DISPLAY
xhost +
```

### Debug Mode
```bash
# Run with verbose logging
ssr-mqtt-controller --verbose start --session-id "test" --topic "debug"

# Check logs
tail -f logs/app.log

# Test individual components
python3 -m simplescreenrecorder_integration.example
```

### Getting Help
```bash
# Show all available commands
ssr-mqtt-controller commands

# Show version information
ssr-mqtt-controller --version

# Check system information
python3 -c "import platform; print(platform.platform())"
```

## Updating

### Update from Git Repository
```bash
# Navigate to project directory
cd ~/projects/simplescreenrecorder/simplescreenrecorder-mqtt-integration

# Pull latest changes
git pull origin main

# Update dependencies
source .venv/bin/activate
pip install --upgrade -r requirements.txt

# Restart service (if running as service)
sudo systemctl restart ssr-mqtt.service
```

### Update from PyPI
```bash
# Update package
pip install --upgrade simplescreenrecorder-mqtt-integration

# Check version
pip show simplescreenrecorder-mqtt-integration
```

### Backup Configuration
```bash
# Backup configuration files
cp config/* ~/backup/ssr-config-$(date +%Y%m%d)

# Backup recordings (if needed)
rsync -av recordings/ ~/backup/recordings-$(date +%Y%m%d)
```

## Support

### Documentation
- [User Guide](docs/USER_GUIDE.md)
- [API Reference](docs/API.md)
- [Configuration Reference](docs/CONFIGURATION.md)

### Community
- [GitHub Issues](https://github.com/yourusername/simplescreenrecorder-mqtt-integration/issues)
- [Discussion Forum](https://github.com/yourusername/simplescreenrecorder-mqtt-integration/discussions)
- [Wiki](https://github.com/yourusername/simplescreenrecorder-mqtt-integration/wiki)

### Reporting Issues
When reporting issues, please include:
1. Operating system and version
2. Python version
3. SimpleScreenRecorder version
4. Error messages and logs
5. Steps to reproduce the issue

## License
This project is licensed under the MIT License. See [LICENSE](LICENSE) file for details.

---

*Last updated: $(date)*
*For the latest updates, check the [GitHub repository](https://github.com/yourusername/simplescreenrecorder-mqtt-integration)*