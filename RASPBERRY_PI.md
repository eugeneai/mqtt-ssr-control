# Развертывание на Raspberry Pi
## MQTT Recording Controller для одноплатных компьютеров

## Содержание
1. [Поддерживаемые модели](#поддерживаемые-модели)
2. [Требования к оборудованию](#требования-к-оборудованию)
3. [Установка ОС](#установка-ос)
4. [Настройка системы](#настройка-системы)
5. [Установка зависимостей](#установка-зависимостей)
6. [Настройка MQTT](#настройка-mqtt)
7. [Настройка записи экрана](#настройка-записи-экрана)
8. [Настройка GPIO](#настройка-gpio)
9. [Конфигурация проекта](#конфигурация-проекта)
10. [Запуск системы](#запуск-системы)
11. [Автозапуск](#автозапуск)
12. [Оптимизация производительности](#оптимизация-производительности)
13. [Устранение неполадок](#устранение-неполадок)
14. [Примеры использования](#примеры-использования)

## Поддерживаемые модели

### Рекомендуемые модели:
- **Raspberry Pi 4 Model B** (4GB/8GB) - оптимальный выбор
- **Raspberry Pi 5** - лучшая производительность
- **Raspberry Pi 3 Model B+** - минимальные требования

### Минимальные требования:
- **RAM**: 2 GB (рекомендуется 4 GB)
- **Storage**: 16 GB microSD (рекомендуется 32 GB)
- **CPU**: 4 ядра, 1.2 GHz+
- **GPU**: поддерживает аппаратное кодирование H.264

### Не поддерживаются:
- Raspberry Pi Zero (недостаточно производительности)
- Raspberry Pi 1/2 (устаревшая архитектура)

## Требования к оборудованию

### Обязательное оборудование:
1. **Raspberry Pi** (поддерживаемая модель)
2. **microSD карта** (32 GB Class 10/UHS-I)
3. **Блок питания** (5V/3A для Pi 4, 5V/2.5A для Pi 3)
4. **Корпус** с охлаждением (рекомендуется активное)
5. **Кабель HDMI** для подключения монитора
6. **Клавиатура и мышь** (для начальной настройки)

### Дополнительное оборудование:
1. **GPIO кнопки** (2-3 штуки)
2. **Светодиоды** (красный, зеленый, синий)
3. **Резисторы** (220-330 Ом для светодиодов)
4. **Макетная плата** и провода
5. **USB микрофон** (для качественного звука)
6. **USB концентратор** (при необходимости)
7. **Внешний SSD** (для хранения записей)

### Схема подключения GPIO:
```
Кнопка записи (красная)  -> GPIO 17 (pin 11) + 3.3V + GND
Кнопка On-Air (синяя)    -> GPIO 27 (pin 13) + 3.3V + GND
Светодиод записи (красный)-> GPIO 22 (pin 15) + резистор 330Ω + GND
Светодиод сессии (зеленый)-> GPIO 23 (pin 16) + резистор 330Ω + GND
```

## Установка ОС

### Вариант 1: Raspberry Pi OS (рекомендуется)

1. **Скачайте Raspberry Pi Imager**:
   ```bash
   # На Linux
   sudo apt install rpi-imager
   
   # На Windows/Mac скачайте с официального сайта
   ```

2. **Выберите образ ОС**:
   - **OS**: Raspberry Pi OS (64-bit)
   - **Version**: Bullseye или новее
   - **Storage**: Ваша microSD карта

3. **Настройки (Advanced)**:
   - Включите SSH
   - Настройте WiFi (если нужно)
   - Установите имя хоста: `recording-pi`
   - Включите VNC для удаленного доступа

4. **Запись образа** и установка microSD в Raspberry Pi

### Вариант 2: Ubuntu Server

1. **Скачайте Ubuntu Server для Raspberry Pi**:
   ```bash
   wget https://cdimage.ubuntu.com/releases/22.04.3/release/ubuntu-22.04.3-preinstalled-server-arm64+raspi.img.xz
   ```

2. **Запись образа**:
   ```bash
   xzcat ubuntu-22.04.3-preinstalled-server-arm64+raspi.img.xz | sudo dd of=/dev/sdX bs=4M status=progress
   ```

3. **Настройка** через cloud-init или при первом запуске

### Первоначальная настройка

1. **Подключитесь** к Raspberry Pi:
   ```bash
   # Через SSH
   ssh pi@recording-pi.local
   # Пароль по умолчанию: raspberry
   
   # Или через консоль с монитором
   ```

2. **Обновите систему**:
   ```bash
   sudo apt update
   sudo apt upgrade -y
   sudo apt dist-upgrade -y
   sudo rpi-update  # Только для Raspberry Pi OS
   ```

3. **Настройте локализацию**:
   ```bash
   sudo raspi-config
   # 1. Localisation Options
   #    - Change Locale: ru_RU.UTF-8
   #    - Change Timezone: Europe/Moscow
   #    - Change Keyboard Layout: Russian
   ```

## Настройка системы

### Оптимизация для записи

1. **Увеличьте swap** (для обработки видео):
   ```bash
   sudo nano /etc/dphys-swapfile
   # Измените CONF_SWAPSIZE=2048
   sudo systemctl restart dphys-swapfile
   ```

2. **Настройте файловую систему**:
   ```bash
   # Проверьте текущую файловую систему
   df -h
   
   # Если используется microSD, рассмотрите внешний SSD
   sudo blkid  # Найдите ваш SSD
   sudo mkfs.ext4 /dev/sda1  # Форматирование
   sudo mkdir /mnt/recordings
   sudo mount /dev/sda1 /mnt/recordings
   
   # Автомонтирование
   echo "/dev/sda1 /mnt/recordings ext4 defaults 0 2" | sudo tee -a /etc/fstab
   ```

3. **Оптимизируйте параметры ядра**:
   ```bash
   sudo nano /etc/sysctl.conf
   # Добавьте:
   vm.swappiness=10
   vm.vfs_cache_pressure=50
   fs.inotify.max_user_watches=524288
   ```

4. **Отключите ненужные службы**:
   ```bash
   sudo systemctl disable bluetooth
   sudo systemctl disable avahi-daemon
   sudo systemctl disable triggerhappy
   ```

### Настройка сети

1. **Статический IP** (рекомендуется):
   ```bash
   sudo nano /etc/dhcpcd.conf
   # Добавьте:
   interface eth0
   static ip_address=192.168.1.100/24
   static routers=192.168.1.1
   static domain_name_servers=192.168.1.1 8.8.8.8
   ```

2. **Настройка WiFi** (если используется):
   ```bash
   sudo nano /etc/wpa_supplicant/wpa_supplicant.conf
   # Добавьте:
   network={
       ssid="Ваш_SSID"
       psk="Ваш_пароль"
       key_mgmt=WPA-PSK
   }
   ```

3. **Проверка сети**:
   ```bash
   ping -c 4 google.com
   hostname -I
   ```

## Установка зависимостей

### Базовые зависимости

```bash
# Обновление пакетов
sudo apt update
sudo apt upgrade -y

# Основные инструменты
sudo apt install -y \
    git curl wget build-essential \
    python3 python3-pip python3-venv \
    vim htop tmux

# Инструменты для разработки
sudo apt install -y \
    python3-dev libffi-dev libssl-dev \
    libjpeg-dev libopenjp2-7-dev \
    libatlas-base-dev libportaudio2
```

### MQTT брокер (Mosquitto)

```bash
# Установка Mosquitto
sudo apt install -y mosquitto mosquitto-clients

# Настройка
sudo systemctl enable mosquitto
sudo systemctl start mosquitto

# Проверка
sudo systemctl status mosquitto
mosquitto_sub -t "test" -v &
mosquitto_pub -t "test" -m "Hello Raspberry Pi"
```

### SimpleScreenRecorder для Raspberry Pi

```bash
# Установка зависимостей
sudo apt install -y \
    ffmpeg \
    libavcodec-extra \
    libx11-dev \
    libxfixes-dev \
    libxext-dev \
    libxi-dev \
    libxinerama-dev \
    libxrandr-dev \
    libxcursor-dev \
    libxcomposite-dev \
    libxdamage-dev \
    libxtst-dev \
    libxrender-dev \
    libfontconfig1-dev \
    libfreetype6-dev \
    libxml2-dev \
    libgl1-mesa-dev \
    libglu1-mesa-dev \
    cmake \
    qtbase5-dev \
    qttools5-dev \
    qttools5-dev-tools

# Клонирование и сборка SimpleScreenRecorder
cd ~
git clone https://github.com/MaartenBaert/ssr.git
cd ssr
git checkout 0.4.4  # Последняя стабильная версия

mkdir build
cd build
cmake .. -DCMAKE_INSTALL_PREFIX=/usr
make -j$(nproc)
sudo make install

# Проверка установки
simplescreenrecorder --version
```

### Альтернатива: VLC для записи

```bash
# Если SimpleScreenRecorder не работает
sudo apt install -y vlc

# Проверка
vlc --version
```

## Настройка MQTT

### Базовая конфигурация Mosquitto

```bash
sudo nano /etc/mosquitto/mosquitto.conf
```

Добавьте следующие настройки:

```ini
# Базовые настройки
listener 1883
protocol mqtt

# Разрешить анонимные подключения (для тестирования)
allow_anonymous true

# Для продакшена используйте аутентификацию:
# allow_anonymous false
# password_file /etc/mosquitto/passwd

# Логирование
log_dest file /var/log/mosquitto/mosquitto.log
log_type all
connection_messages true

# Сохранение сообщений
persistence true
persistence_location /var/lib/mosquitto/
persistence_file mosquitto.db

# Автоматический запуск
autosave_interval 900
autosave_on_changes true

# Ограничения
max_connections -1
max_queued_messages 1000
message_size_limit 0

# Для Raspberry Pi оптимизация
set_tcp_nodelay true
```

### Перезапуск и проверка

```bash
sudo systemctl restart mosquitto
sudo systemctl status mosquitto

# Тестирование
mosquitto_sub -t "raspberry/status" -v &
mosquitto_pub -t "raspberry/status" -m '{"status": "ready"}'
```

### Создание пользователя (опционально)

```bash
# Создание файла паролей
sudo mosquitto_passwd -c /etc/mosquitto/passwd mqtt_user
# Введите пароль

# Настройка прав
sudo chmod 600 /etc/mosquitto/passwd
sudo chown mosquitto:mosquitto /etc/mosquitto/passwd

# Обновление конфигурации
sudo nano /etc/mosquitto/mosquitto.conf
# allow_anonymous false
# password_file /etc/mosquitto/passwd
```

## Настройка записи экрана

### Конфигурация SimpleScreenRecorder

1. **Запустите настройку**:
   ```bash
   simplescreenrecorder --settings
   ```

2. **Рекомендуемые настройки для Raspberry Pi**:

   **Видео**:
   - Кодер: H.264 (libx264)
   - Битрейт: 2000-5000 kbps (зависит от Pi)
   - FPS: 25-30
   - Масштаб: 1.0 (без масштабирования)
   - Формат: MKV

   **Аудио**:
   - Источник: Системный звук (alsa)
   - Кодер: AAC (libfdk_aac)
   - Битрейт: 128 kbps
   - Частота: 44100 Hz

   **Источник**:
   - Полный экран (если подключен монитор)
   - Или фиксированная область

3. **Сохраните настройки** в `~/.config/simplescreenrecorder/settings.conf`

### Тестирование записи

```bash
# Тестовая запись (10 секунд)
simplescreenrecorder --start-recording --output-file test.mkv &
sleep 10
simplescreenrecorder --stop-recording

# Проверка файла
ls -lh test.mkv
ffprobe test.mkv 2>&1 | head -20
```

### Оптимизация для Raspberry Pi

```bash
# Настройка GPU для аппаратного кодирования
sudo nano /boot/config.txt
# Добавьте (для Pi 4):
gpu_mem=256
# Для Pi 3:
# gpu_mem=128

# Перезагрузка
sudo reboot
```

## Настройка GPIO

### Установка библиотеки RPi.GPIO

```bash
# Установка Python библиотеки
sudo apt install -y python3-rpi.gpio

# Или через pip
pip3 install RPi.GPIO

# Проверка
python3 -c "import RPi.GPIO as GPIO; print('GPIO доступна')"
```

### Скрипт для управления GPIO

Создайте файл `~/gpio_controller.py`:

```python
#!/usr/bin/env python3
"""
Контроллер GPIO для Raspberry Pi
Управление кнопками и светодиодами
"""

import RPi.GPIO as GPIO
import json
import time
from datetime import datetime
import paho.mqtt.client as mqtt
import threading

class GPIOManager:
    def __init__(self, mqtt_client, config):
        self.mqtt_client = mqtt_client
        self.config = config
        
        # Конфигурация GPIO
        self.button_recording_pin = config.get("button_recording_pin", 17)
        self.button_onair_pin = config.get("button_onair_pin", 27)
        self.led_recording_pin = config.get("led_recording_pin", 22)
        self.led_session_pin = config.get("led_session_pin", 23)
        
        # Состояние
        self.button_recording_pressed = False
        self.button_onair_pressed = False
        
        # Настройка GPIO
        self.setup_gpio()
        
    def setup_gpio(self):
        """Настройка GPIO пинов"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        
        # Кнопки (вход с подтяжкой к питанию)
        GPIO.setup(self.button_recording_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        GPIO.setup(self.button_onair_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        
        # Светодиоды (выход)
        GPIO.setup(self.led_recording_pin, GPIO.OUT)
        GPIO.setup(self.led_session_pin, GPIO.OUT)
        
        # Выключить светодиоды
        GPIO.output(self.led_recording_pin, GPIO.LOW)
        GPIO.output(self.led_session_pin, GPIO.LOW)
        
        # Настройка прерываний на кнопки
        GPIO.add_event_detect(
            self.button_recording_pin,
            GPIO.FALLING,
            callback=self.button_recording_callback,
            bouncetime=200
        )
        
        GPIO.add_event_detect(
            self.button_onair_pin,
            GPIO.FALLING,
            callback=self.button_onair_callback,
            bouncetime=200
        )
        
        print(f"GPIO настроено: кнопки на {self.button_recording_pin}, {self.button_onair_pin}")
        print(f"Светодиоды на {self.led_recording_pin}, {self.led_session_pin}")
    
    def button_recording_callback(self, channel):
        """Обработка нажатия кнопки записи"""
        # Дебаунс
        time.sleep(0.05)
        if GPIO.input(self.button_recording_pin) == GPIO.LOW:
            self.send_button_event("recording", "pressed")
            
            # Также отправляем состояние
            self.send_button_state("recording", "pressed")
            
            # Включить светодиод записи
            GPIO.output(self.led_recording_pin, GPIO.HIGH)
            
    def button_onair_callback(self, channel):
        """Обработка нажатия кнопки On-Air"""
        # Дебаунс
        time.sleep(0.05)
        if GPIO.input(self.button_onair_pin) == GPIO.LOW:
            self.send_button_event("onair", "pressed")
            
            # Мигание светодиодом сессии
            GPIO.output(self.led_session_pin, GPIO.HIGH)
            time.sleep(0.3)
            GPIO.output(self.led_session_pin, GPIO.LOW)
            
    def send_button_event(self, button_type, action):
        """Отправка события кнопки через MQTT"""
        message = {
            "timestamp": self._get_timestamp(),
            "action": action,
            "button": button_type,
            "device_id": self.device_id
        }
        
        topic = f"device/button/{button_type}"
        self.mqtt_client.publish(topic, json.dumps(message), qos=1)
        
    def send_button_state(self, button_type, state):
        """Отправка состояния кнопки через MQTT"""
        message = {
            "timestamp": self._get_timestamp(),
            "state": state,
            "button": button_type,
            "device_id": self.device_id
        }
        
        topic = f"device/button/{button_type}/state"
        self.mqtt_client.publish(topic, json.dumps(message), qos=1, retain=True)
        
    def _get_timestamp(self):
        """Получение временной метки"""
        return datetime.now().isoformat()
        
    def cleanup(self):
        """Очистка ресурсов GPIO"""
        GPIO.cleanup()
        print("GPIO очищено")

# Основная функция
if __name__ == "__main__":
    # Конфигурация
    config = {
        "button_recording_pin": 17,
        "button_onair_pin": 27,
        "led_recording_pin": 22,
        "led_session_pin": 23,
        "device_id": "raspberry_pi_001",
        "mqtt_broker": "localhost",
        "mqtt_port": 1883
    }
    
    # Создание MQTT клиента
    mqtt_client = mqtt.Client(client_id=config["device_id"])
    mqtt_client.connect(config["mqtt_broker"], config["mqtt_port"], 60)
    mqtt_client.loop_start()
    
    # Создание GPIO менеджера
    gpio_manager = GPIOManager(mqtt_client, config)
    
    try:
        print("GPIO контроллер запущен. Нажмите Ctrl+C для выхода.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nПолучен сигнал прерывания")
    finally:
        gpio_manager.cleanup()
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
