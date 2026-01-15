# Инструкция по развертыванию MQTT Recording Controller

## Содержание
1. [Обзор системы](#обзор-системы)
2. [Требования](#требования)
3. [Быстрая установка](#быстрая-установка)
4. [Ручная установка](#ручная-установка)
5. [Настройка MQTT брокера](#настройка-mqtt-брокера)
6. [Настройка SimpleScreenRecorder](#настройка-simplescreenrecorder)
7. [Конфигурация системы](#конфигурация-системы)
8. [Запуск системы](#запуск-системы)
9. [Тестирование](#тестирование)
10. [Интеграция с устройствами](#интеграция-с-устройствами)
11. [Мониторинг и логирование](#мониторинг-и-логирование)
12. [Автозапуск](#автозапуск)
13. [Устранение неполадок](#устранение-неполадок)
14. [Безопасность](#безопасность)
15. [Расширенные настройки](#расширенные-настройки)

## Обзор системы

MQTT Recording Controller - это система управления записью экрана с использованием протокола MQTT для удаленного управления. Система состоит из:

1. **MQTT-контроллера** (основное приложение)
2. **MQTT брокера** (сервер сообщений)
3. **SimpleScreenRecorder** (программа записи экрана)
4. **Устройств управления** (кнопки и светодиоды)

### Архитектура
```
┌─────────────────┐    MQTT    ┌─────────────────┐    Команды    ┌─────────────────────┐
│  Устройство с   │───────────▶│     MQTT       │──────────────▶│  SimpleScreen-     │
│  кнопками и     │◀───────────│   Контроллер   │◀──────────────│    Recorder        │
│  светодиодами   │   Статус   │                │   Статус      │                     │
└─────────────────┘            └─────────────────┘               └─────────────────────┘
         │                              │                                 │
         └───────────Журнал─────────────┴─────────────Файлы──────────────┘
```

## Требования

### Аппаратные требования
- Процессор: 2+ ядра
- Оперативная память: 4+ ГБ
- Дисковое пространство: 10+ ГБ для записей
- Видеокарта: поддерживающая аппаратное кодирование (рекомендуется)

### Программные требования
- **ОС**: Ubuntu 20.04+, Debian 11+, Fedora 34+ или совместимые дистрибутивы
- **Python**: 3.8+
- **MQTT брокер**: Mosquitto 2.0+
- **SimpleScreenRecorder**: 0.4.0+
- **FFmpeg**: 4.0+ (опционально, для обработки видео)

### Сетевые требования
- Статический IP адрес или DHCP с резервированием
- Порт 1883 (MQTT) открыт в локальной сети
- Доступ к интернету для обновлений (опционально)

## Быстрая установка

### Вариант 1: Автоматическая установка (рекомендуется)

1. Клонируйте репозиторий:
```bash
git clone <repository-url>
cd mqtt-py-test
```

2. Дайте права на выполнение скрипта установки:
```bash
chmod +x setup.sh
```

3. Запустите автоматическую установку:
```bash
./setup.sh
```

4. Следуйте инструкциям на экране. Скрипт выполнит:
   - Установку системных зависимостей
   - Настройку Python окружения
   - Установку и настройку MQTT брокера
   - Настройку SimpleScreenRecorder
   - Создание структуры директорий
   - Настройку автозапуска (опционально)

### Вариант 2: Минимальная установка

```bash
# Установка минимальных зависимостей
sudo apt-get update
sudo apt-get install -y python3 python3-pip mosquitto simplescreenrecorder

# Клонирование и настройка
git clone <repository-url>
cd mqtt-py-test

# Python зависимости
pip3 install -r requirements.txt

# Создание директорий
mkdir -p logs recordings

# Запуск MQTT брокера
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
```

## Ручная установка

### 1. Установка Python зависимостей

```bash
# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка пакетов
pip install --upgrade pip
pip install paho-mqtt python-dotenv pyyaml

# Или из requirements.txt
pip install -r requirements.txt
```

### 2. Создание структуры проекта

```bash
# Основные директории
mkdir -p logs recordings config docs examples

# Файлы конфигурации
touch .env
touch config/mqtt_config.yaml
```

## Настройка MQTT брокера

### Установка Mosquitto

```bash
# Ubuntu/Debian
sudo apt-get install mosquitto mosquitto-clients

# Fedora/RHEL
sudo dnf install mosquitto mosquitto-clients

# Arch Linux
sudo pacman -S mosquitto mosquitto-clients
```

### Базовая конфигурация

1. Редактируйте конфигурационный файл:
```bash
sudo nano /etc/mosquitto/mosquitto.conf
```

2. Добавьте следующие настройки:
```ini
# Базовые настройки
listener 1883
protocol mqtt

# Разрешить анонимные подключения (для тестирования)
allow_anonymous true

# Логирование
log_dest file /var/log/mosquitto/mosquitto.log
log_type all

# Сохранение сообщений
persistence true
persistence_location /var/lib/mosquitto/

# Автоматический запуск
autosave_interval 900
autosave_on_changes true
```

3. Перезапустите службу:
```bash
sudo systemctl restart mosquitto
sudo systemctl enable mosquitto
```

### Проверка работы MQTT

```bash
# В одном терминале - подписка
mosquitto_sub -t "test" -v

# В другом терминале - публикация
mosquitto_pub -t "test" -m "Hello MQTT"

# Должно появиться: test Hello MQTT
```

## Настройка SimpleScreenRecorder

### Установка

```bash
# Ubuntu/Debian
sudo apt-get install simplescreenrecorder

# Fedora
sudo dnf install simplescreenrecorder

# Arch Linux
sudo pacman -S simplescreenrecorder
```

### Первоначальная настройка

1. Запустите настройку:
```bash
simplescreenrecorder --settings
```

2. Рекомендуемые настройки:
   - **Источник**: Полный экран или область
   - **Формат**: MKV (рекомендуется)
   - **Качество**: Среднее (5000 Kbps)
   - **FPS**: 30
   - **Аудио**: Системный звук + микрофон

3. Сохраните настройки и закройте окно.

### Командная строка

Проверьте доступные команды:
```bash
simplescreenrecorder --help
```

Основные команды:
- `--start-recording` - начать запись
- `--stop-recording` - остановить запись
- `--pause-recording` - поставить на паузу
- `--resume-recording` - возобновить запись

## Конфигурация системы

### Файл .env

Создайте или отредактируйте файл `.env` в корне проекта:

```env
# ============================================
# Конфигурация MQTT Recording Controller
# ============================================

# Настройки MQTT брокера
MQTT_BROKER=localhost
MQTT_PORT=1883
MQTT_USERNAME=
MQTT_PASSWORD=
MQTT_USE_TLS=false

# Настройки записи
RECORDING_COMMAND=simplescreenrecorder --start-recording --output-file {output_file}
STOP_COMMAND=simplescreenrecorder --stop-recording
OUTPUT_DIR=./recordings

# Настройки качества записи
VIDEO_BITRATE=5000
AUDIO_BITRATE=128
FPS=30
SCALE=1.0

# Настройки логирования
LOG_DIR=./logs
LOG_FORMATS=jsonl,kdenlive
LOG_LEVEL=INFO

# Настройки устройства
DEVICE_ID=lecture_mic_001
LED_BRIGHTNESS=100
BUTTON_DEBOUNCE_MS=50

# Настройки поведения
AUTO_SPLIT_BY_TOPIC=true
MAX_RECORDING_HOURS=2
CLEANUP_OLD_DAYS=30
AUTO_START_ON_BOOT=false

# Настройки уведомлений
NOTIFY_ON_START=true
NOTIFY_ON_STOP=true
NOTIFY_ON_ERROR=true
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Настройки веб-интерфейса
WEB_INTERFACE_ENABLE=false
WEB_INTERFACE_PORT=8080
WEB_INTERFACE_HOST=0.0.0.0

# Настройки безопасности
ENABLE_AUTH=false
ALLOWED_CLIENTS=*
```

### Конфигурация MQTT топиков

По умолчанию используются следующие топики:

| Топик | Назначение | QoS | Retain |
|-------|------------|-----|--------|
| `recording/status` | Статус системы | 1 | Да |
| `recording/events` | События записи | 1 | Нет |
| `device/led/recording` | Управление светодиодом записи | 1 | Да |
| `device/led/session` | Управление светодиодом сессии | 1 | Да |
| `device/button/recording` | События кнопки записи | 1 | Нет |
| `device/button/recording/state` | Состояние кнопки записи | 1 | Да |
| `device/button/onair` | Кнопка On-Air | 1 | Нет |
| `control/recording/start` | Команда начала записи | 1 | Нет |
| `control/recording/stop` | Команда остановки записи | 1 | Нет |
| `control/topic/change` | Команда смены темы | 1 | Нет |

## Запуск системы

### Тестовый запуск

```bash
# Активация виртуального окружения
source venv/bin/activate

# Запуск в тестовом режиме
python run.py --test --verbose
```

### Продукционный запуск

```bash
# Запуск с конфигурационным файлом
python run.py --config .env

# Запуск в фоновом режиме
nohup python run.py > controller.log 2>&1 &

# Проверка работы
tail -f controller.log
```

### Использование systemd

1. Создайте файл сервиса:
```bash
sudo nano /etc/systemd/system/mqtt-recording-controller.service
```

2. Добавьте конфигурацию:
```ini
[Unit]
Description=MQTT Recording Controller
After=network.target mosquitto.service
Wants=mosquitto.service

[Service]
Type=simple
User=<ваш_пользователь>
WorkingDirectory=<путь_к_проекту>
Environment="PATH=<путь_к_проекту>/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=<путь_к_проекту>/venv/bin/python <путь_к_проекту>/run.py
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

3. Запустите сервис:
```bash
sudo systemctl daemon-reload
sudo systemctl enable mqtt-recording-controller
sudo systemctl start mqtt-recording-controller
sudo systemctl status mqtt-recording-controller
```

## Тестирование

### Тест MQTT подключения

```bash
# Подписка на статус
mosquitto_sub -t "recording/status" -v

# Отправка тестовой команды
mosquitto_pub -t "control/recording/start" -m '{"topic": "Тестовая запись"}'
```

### Тестовое устройство

```bash
# Запуск интерактивного теста
python examples/test_device.py --interactive

# Автоматическая симуляция
python examples/test_device.py --simulate
```

### Примеры использования

```bash
# Запуск всех примеров
python examples/usage_examples.py
```

### Проверка журналов

```bash
# Просмотр событий в реальном времени
tail -f logs/recording_events.jsonl

# Просмотр Kdenlive маркеров
cat logs/kdenlive_markers.xml

# Просмотр логов приложения
tail -f mqtt_controller.log
```

## Интеграция с устройствами

### Подключение физических устройств

#### Вариант 1: ESP32/ESP8266 с кнопками и светодиодами

Пример кода для ESP32 (Arduino IDE):

```cpp
#include <WiFi.h>
#include <PubSubClient.h>

// Настройки WiFi
const char* ssid = "your_SSID";
const char* password = "your_PASSWORD";

// Настройки MQTT
const char* mqtt_server = "192.168.1.100";
const int mqtt_port = 1883;

// Пины
const int buttonPin = 4;
const int recordingLedPin = 5;
const int sessionLedPin = 6;

WiFiClient espClient;
PubSubClient client(espClient);

void setup() {
  Serial.begin(115200);
  
  // Настройка пинов
  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(recordingLedPin, OUTPUT);
  pinMode(sessionLedPin, OUTPUT);
  
  // Подключение к WiFi
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  
  // Подключение к MQTT
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(mqttCallback);
  
  reconnectMQTT();
}

void loop() {
  if (!client.connected()) {
    reconnectMQTT();
  }
  client.loop();
  
  // Обработка кнопки
  static bool lastButtonState = HIGH;
  bool buttonState = digitalRead(buttonPin);
  
  if (buttonState != lastButtonState) {
    delay(50); // Дебаунс
    if (buttonState == LOW) {
      sendButtonPress();
    }
    lastButtonState = buttonState;
  }
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  // Обработка входящих сообщений
  String message;
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  
  if (String(topic) == "device/led/recording") {
    // Управление светодиодом записи
    if (message.indexOf("\"state\":\"on\"") != -1) {
      digitalWrite(recordingLedPin, HIGH);
    } else {
      digitalWrite(recordingLedPin, LOW);
    }
  }
}
```

#### Вариант 2: Raspberry Pi с GPIO

```python
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt
import json
import time

# Настройки GPIO
BUTTON_PIN = 17
LED_RECORDING_PIN = 27
LED_SESSION_PIN = 22

# Настройка GPIO
GPIO.setmode(GPIO.BCM)
GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(LED_RECORDING_PIN, GPIO.OUT)
GPIO.setup(LED_SESSION_PIN, GPIO.OUT)

# MQTT клиент
client = mqtt.Client()
client.connect("localhost", 1883, 60)

def button_callback(channel):
    # Отправка события нажатия кнопки
    message = {
        "timestamp": time.time(),
        "action": "pressed",
        "button": "recording",
        "device_id": "raspberry_pi_001"
    }
    client.publish("device/button/recording", json.dumps(message))

# Настройка прерывания на кнопку
GPIO.add_event_detect(BUTTON_PIN, GPIO.FALLING, 
                     callback=button_callback, bouncetime=200)

# Основной цикл
try:
    client.loop_start()
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nПолучен сигнал прерывания")
finally:
    GPIO.cleanup()
    client.loop_stop()
    client.disconnect()
    print("Устройство остановлено")
```

### Сценарий 25: Управление через веб-интерфейс

**Проблема**: Нужно управлять записью с любого устройства в сети.

**Решение**:
- Веб-интерфейс на Flask/FastAPI
- Управление через браузер
- Мобильная адаптация

**Конфигурация веб-интерфейса**:
```python
# web_interface.py
from flask import Flask, render_template, jsonify, request
import json

app = Flask(__name__)

@app.route('/')
def index():
    """Главная страница веб-интерфейса"""
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    """Получение статуса системы"""
    # Здесь код для получения статуса из MQTT или базы данных
    return jsonify({
        "recording": False,
        "session_id": None,
        "topic": "Без темы",
        "duration": 0
    })

@app.route('/api/start', methods=['POST'])
def start_recording():
    """Запуск записи через веб-интерфейс"""
    data = request.json
    topic = data.get('topic', 'Новая запись')
    
    # Отправка команды через MQTT
    # mqtt_client.publish('control/recording/start', json.dumps({'topic': topic}))
    
    return jsonify({"status": "success", "message": f"Запись '{topic}' запущена"})

@app.route('/api/stop', methods=['POST'])
def stop_recording():
    """Остановка записи через веб-интерфейс"""
    # Отправка команды через MQTT
    # mqtt_client.publish('control/recording/stop', '{}')
    
    return jsonify({"status": "success", "message": "Запись остановлена"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
```

## Мониторинг и логирование

### Просмотр логов в реальном времени

```bash
# Логи контроллера
sudo journalctl -u mqtt-recording-controller -f

# Логи MQTT брокера
sudo tail -f /var/log/mosquitto/mosquitto.log

# Логи SimpleScreenRecorder
tail -f ~/.config/simplescreenrecorder/log.txt

# События записи
tail -f logs/recording_events.jsonl
```

### Настройка централизованного логирования

```bash
# Настройка rsyslog для централизованного сбора логов
sudo nano /etc/rsyslog.d/50-mqtt-recording.conf
```

```conf
# Конфигурация rsyslog для MQTT Recording Controller
$ModLoad imfile
$InputFileName /var/log/mqtt-recording-controller/app.log
$InputFileTag mqtt-recording:
$InputFileStateFile stat-mqtt-recording
$InputFileSeverity info
$InputFileFacility local7
$InputRunFileMonitor

local7.* @@log-server:514
```

### Мониторинг с помощью Prometheus + Grafana

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'mqtt-recording'
    static_configs:
      - targets: ['localhost:9091']
    metrics_path: '/metrics'
```

```python
# prometheus_exporter.py
from prometheus_client import start_http_server, Gauge, Counter
import time
import psutil

# Метрики Prometheus
recording_status = Gauge('recording_active', 'Статус записи (1=активно, 0=неактивно)')
recording_duration = Gauge('recording_duration_seconds', 'Длительность текущей записи')
cpu_usage = Gauge('system_cpu_percent', 'Использование CPU')
memory_usage = Gauge('system_memory_percent', 'Использование памяти')
disk_usage = Gauge('system_disk_percent', 'Использование диска')

def update_metrics():
    """Обновление метрик Prometheus"""
    while True:
        # Обновление системных метрик
        cpu_usage.set(psutil.cpu_percent())
        memory_usage.set(psutil.virtual_memory().percent)
        disk_usage.set(psutil.disk_usage('/').percent)
        
        # Обновление метрик записи (пример)
        # Здесь должен быть код для получения статуса записи
        recording_status.set(0)  # 0 - неактивно, 1 - активно
        
        time.sleep(5)

if __name__ == '__main__':
    # Запуск HTTP сервера для Prometheus
    start_http_server(9091)
    update_metrics()
```

## Автозапуск

### Настройка systemd сервиса

```bash
# Создание файла сервиса
sudo nano /etc/systemd/system/mqtt-recording-controller.service
```

```ini
[Unit]
Description=MQTT Recording Controller
After=network.target mosquitto.service
Wants=mosquitto.service
Requires=network-online.target

[Service]
Type=simple
User=recording
Group=recording
WorkingDirectory=/opt/mqtt-recording-controller
Environment="PATH=/opt/mqtt-recording-controller/venv/bin:/usr/local/bin:/usr/bin:/bin"
Environment="PYTHONPATH=/opt/mqtt-recording-controller"
ExecStart=/opt/mqtt-recording-controller/venv/bin/python /opt/mqtt-recording-controller/run.py
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal
SyslogIdentifier=mqtt-recording-controller

# Ограничения безопасности
ProtectSystem=strict
ReadWritePaths=/opt/mqtt-recording-controller/recordings /opt/mqtt-recording-controller/logs
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

### Настройка пользователя и прав

```bash
# Создание пользователя для сервиса
sudo useradd -r -s /bin/false -m -d /opt/mqtt-recording-controller recording

# Настройка прав доступа
sudo chown -R recording:recording /opt/mqtt-recording-controller
sudo chmod 755 /opt/mqtt-recording-controller
sudo chmod 755 /opt/mqtt-recording-controller/recordings
sudo chmod 755 /opt/mqtt-recording-controller/logs

# Добавление пользователя в необходимые группы
sudo usermod -a -G video recording  # Для доступа к экрану
sudo usermod -a -G audio recording  # Для доступа к звуку
sudo usermod -a -G gpio recording   # Для доступа к GPIO (Raspberry Pi)
```

### Настройка автоматического обновления

```bash
# Создание скрипта обновления
sudo nano /opt/mqtt-recording-controller/update.sh
```

```bash
#!/bin/bash
# Скрипт автоматического обновления

set -e

echo "=== Начало обновления MQTT Recording Controller ==="
echo "Время: $(date)"

# Остановка сервиса
echo "Остановка сервиса..."
sudo systemctl stop mqtt-recording-controller

# Обновление кода
echo "Обновление кода из git..."
cd /opt/mqtt-recording-controller
git pull origin main

# Обновление зависимостей
echo "Обновление Python зависимостей..."
source venv/bin/activate
pip install -r requirements.txt --upgrade

# Применение миграций (если есть)
echo "Применение миграций..."
# python manage.py migrate  # Пример для Django

# Запуск тестов
echo "Запуск тестов..."
python -m pytest tests/ -v

# Запуск сервиса
echo "Запуск сервиса..."
sudo systemctl start mqtt-recording-controller

echo "=== Обновление завершено ==="
```

```bash
# Настройка автоматического обновления через cron
sudo crontab -e
# Добавить строку:
# 0 4 * * 0 /opt/mqtt-recording-controller/update.sh >> /var/log/mqtt-recording-update.log 2>&1
```

## Устранение неполадок

### Диагностика распространенных проблем

#### Проблема: Сервис не запускается
```bash
# Проверка статуса
sudo systemctl status mqtt-recording-controller

# Просмотр логов
sudo journalctl -u mqtt-recording-controller --since "5 minutes ago" --no-pager

# Проверка зависимостей
sudo systemctl status mosquitto
python -c "import paho.mqtt.client; print('MQTT библиотека OK')"
```

#### Проблема: Нет доступа к экрану
```bash
# Проверка пользователя в группе video
groups recording

# Проверка прав доступа к X серверу
ls -la /tmp/.X11-unix/

# Альтернатива: использование virtual display
sudo apt-get install xvfb
Xvfb :99 -screen 0 1920x1080x24 &
export DISPLAY=:99
```

#### Проблема: Нет звука в записи
```bash
# Проверка аудиоустройств
arecord -l
pactl list sources

# Проверка PulseAudio
pactl info

# Настройка монитора вывода
pactl load-module module-null-sink sink_name=recording_sink
pactl load-module module-loopback source=recording_sink.monitor
```

### Восстановление после сбоев

#### Резервное копирование конфигурации
```bash
# Создание резервной копии
sudo tar -czf /backup/mqtt-recording-$(date +%Y%m%d).tar.gz \
  /opt/mqtt-recording-controller/.env \
  /opt/mqtt-recording-controller/config/ \
  /etc/mosquitto/mosquitto.conf \
  /etc/systemd/system/mqtt-recording-controller.service
```

#### Восстановление из резервной копии
```bash
# Восстановление конфигурации
sudo tar -xzf /backup/mqtt-recording-20240115.tar.gz -C /

# Перезапуск сервисов
sudo systemctl daemon-reload
sudo systemctl restart mosquitto
sudo systemctl restart mqtt-recording-controller
```

## Производительность и оптимизация

### Оптимизация для различных сценариев

#### Сценарий: Одна лекция в день
```yaml
optimization:
  recording_quality: "high"
  auto_cleanup: true
  cleanup_days: 7
  max_concurrent_recordings: 1
```

#### Сценарий: Несколько параллельных записей
```yaml
optimization:
  recording_quality: "medium"
  auto_cleanup: true
  cleanup_days: 3
  max_concurrent_recordings: 3
  load_balancing: true
```

#### Сценарий: Непрерывная запись 24/7
```yaml
optimization:
  recording_quality: "low"
  auto_cleanup: true
  cleanup_days: 1
  max_concurrent_recordings: 1
  disk_monitoring: true
  auto_upload: true
```

### Мониторинг производительности

```bash
# Мониторинг в реальном времени
htop
iotop -o
iftop -n

# Сбор статистики
sar -u 1 5      # CPU
sar -r 1 5      # Память
sar -b 1 5      # Диск
sar -n DEV 1 5  # Сеть
```

## Заключение

MQTT Recording Controller - это мощная и гибкая система для управления записью экрана. Следуя данному руководству, вы сможете:

1. **Установить систему** на различные платформы
2. **Настроить компоненты** для вашего сценария использования
3. **Интегрировать с существующей инфраструктурой**
4. **Обеспечить безопасность** и надежность
5. **Мониторить и обслуживать** систему

### Дальнейшие шаги

1. **Начните с тестовой установки** в изолированной среде
2. **Протестируйте основные сценарии** использования
3. **Настройте мониторинг** и оповещения
4. **Создайте резервные копии** конфигурации
5. **План масштабирования** при необходимости

### Получение помощи

- **Документация**: [README.md](README.md), [docs/](docs/)
- **Примеры**: [examples/](examples/)
- **Сообщество**: Форум или чат проекта
- **Поддержка**: Создайте issue в репозитории

### Обновления и улучшения

Система постоянно развивается. Для получения обновлений:

```bash
# Подпишитесь на рассылку обновлений
# Или следите за репозиторием на GitHub
# Регулярно проверяйте документацию
```

---
**Последнее обновление:** Январь 2024  
**Версия руководства:** 1.0.0