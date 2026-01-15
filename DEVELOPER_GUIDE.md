# Руководство для разработчиков
## MQTT Recording Controller - Архитектура и разработка

## Содержание
1. [Обзор архитектуры](#обзор-архитектуры)
2. [Структура проекта](#структура-проекта)
3. [Протокол MQTT](#протокол-mqtt)
4. [Компоненты системы](#компоненты-системы)
5. [Разработка новых функций](#разработка-новых-функций)
6. [Тестирование](#тестирование)
7. [Отладка](#отладка)
8. [Интеграция](#интеграция)
9. [Производительность](#производительность)
10. [Безопасность](#безопасность)

## Обзор архитектуры

### Модель системы
```
┌─────────────────────────────────────────────────────────────┐
│                    MQTT Recording Controller                 │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │   MQTT   │  │ Recording│  │  Event   │  │  Config  │   │
│  │  Client  │◀─┤  Manager │◀─┤  Logger  │◀─┤  Manager │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│         │             │              │              │       │
│         ▼             ▼              ▼              ▼       │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                State Machine                        │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    External Systems                         │
├─────────────────────────────────────────────────────────────┤
│  • MQTT Broker (Mosquitto)                                  │
│  • SimpleScreenRecorder                                     │
│  • Physical Devices (Buttons/LEDs)                          │
│  • Monitoring Tools                                         │
└─────────────────────────────────────────────────────────────┘
```

### Принципы проектирования
1. **Модульность**: Каждый компонент выполняет одну четкую задачу
2. **Асинхронность**: Использование потоков для неблокирующих операций
3. **Событийность**: Реакция на события MQTT и системные события
4. **Масштабируемость**: Возможность добавления новых функций
5. **Надежность**: Обработка ошибок и восстановление состояния

## Структура проекта

### Директории
```
mqtt-py-test/
├── src/                          # Исходный код
│   ├── mqtt_recording_controller.py  # Основной контроллер
│   ├── recording_manager.py      # Управление записью
│   ├── event_logger.py           # Логирование событий
│   ├── mqtt_client.py           # MQTT клиент (расширенный)
│   └── simplescreenrecorder_integration.py  # Интеграция с SSR
├── config/                       # Конфигурационные файлы
│   ├── default_config.yaml      # Конфигурация по умолчанию
│   └── mqtt_config.json         # Настройки MQTT
├── tests/                        # Тесты
│   ├── test_basic.py            # Базовые тесты
│   ├── test_integration.py      # Интеграционные тесты
│   └── test_performance.py      # Тесты производительности
├── examples/                     # Примеры использования
│   ├── test_device.py           # Тестовое устройство
│   ├── usage_examples.py        # Примеры использования
│   └── custom_integration.py    # Примеры интеграции
├── docs/                        # Документация
│   ├── protocol.md              # Протокол MQTT
│   ├── api.md                   # API документация
│   └── architecture.md          # Архитектурная документация
├── logs/                        # Логи (создается автоматически)
├── recordings/                  # Записи (создается автоматически)
└── scripts/                     # Вспомогательные скрипты
```

### Основные модули

#### 1. Основной контроллер (`mqtt_recording_controller.py`)
- **Назначение**: Координация работы всех компонентов
- **Ключевые классы**:
  - `MQTTRecordingController`: Основной класс контроллера
  - `RecordingState`: Enum состояний записи
  - `EventType`: Enum типов событий

#### 2. Менеджер записи (`recording_manager.py`)
- **Назначение**: Управление процессом записи экрана
- **Ключевые функции**:
  - Запуск/остановка SimpleScreenRecorder
  - Управление файлами записи
  - Мониторинг процесса записи

#### 3. Логгер событий (`event_logger.py`)
- **Назначение**: Логирование событий в различных форматах
- **Поддерживаемые форматы**:
  - JSON Lines (`.jsonl`)
  - Kdenlive XML (`.xml`)
  - CSV (опционально)

#### 4. MQTT клиент (`mqtt_client.py`)
- **Назначение**: Работа с MQTT протоколом
- **Особенности**:
  - Поддержка MQTT v5.0
  - Автоматическое переподключение
  - QoS 1 для важных сообщений

## Протокол MQTT

### Версия протокола
- **MQTT**: v5.0 (совместимо с v3.1.1)
- **Кодировка**: UTF-8
- **Формат данных**: JSON

### Топики

#### Публикация (от контроллера)
```python
TOPICS = {
    "status": "recording/status",           # QoS 1, Retain
    "events": "recording/events",           # QoS 1
    "led_recording": "device/led/recording", # QoS 1, Retain
    "led_session": "device/led/session",    # QoS 1, Retain
}
```

#### Подписка (контроллер слушает)
```python
TOPICS_SUBSCRIBE = {
    "button_recording": "device/button/recording",
    "button_state": "device/button/recording/state",
    "button_onair": "device/button/onair",
    "control_start": "control/recording/start",
    "control_stop": "control/recording/stop",
    "control_topic": "control/topic/change",
}
```

### Формат сообщений

#### Статус системы
```json
{
  "timestamp": "2024-01-15T10:30:45.100000",
  "state": "recording",
  "session_id": "session_1705339845",
  "topic": "Лекция по математике",
  "recording_time": 125.5,
  "version": "1.0.0"
}
```

#### Событие записи
```json
{
  "timestamp": "2024-01-15T10:30:45.100000",
  "event": "recording_started",
  "session_id": "session_1705339845",
  "topic": "Лекция по математике",
  "data": {
    "output_file": "/recordings/session_1705339845.mkv",
    "start_time": "2024-01-15T10:30:45.100000"
  },
  "description": "Начало записи: Лекция по математике"
}
```

## Компоненты системы

### State Machine (Машина состояний)

#### Состояния
```python
class RecordingState(Enum):
    IDLE = "idle"          # Ожидание
    RECORDING = "recording" # Запись активна
    PAUSED = "paused"      # Запись на паузе
    STOPPED = "stopped"    # Запись остановлена
```

#### Переходы состояний
```
      ┌─────────────┐
      │     IDLE    │
      └──────┬──────┘
         start_recording()
             │
             ▼
      ┌─────────────┐
      │  RECORDING  │◀─────┐
      └──────┬──────┘      │
    pause_recording()  resume_recording()
             │              │
             ▼              │
      ┌─────────────┐       │
      │   PAUSED    │───────┘
      └──────┬──────┘
    stop_recording()
             │
             ▼
      ┌─────────────┐
      │   STOPPED   │
      └─────────────┘
```

### Event Logger Architecture

#### Классы
```python
class EventLogger:
    """Основной класс логгера"""
    
    def log_event(self, event_type: str, data: Dict, **kwargs):
        """Логирование события"""
        
    def get_events(self, **filters) -> List[Dict]:
        """Получение событий с фильтрацией"""
        
    def export(self, format: LogFormat) -> str:
        """Экспорт в указанный формат"""
```

#### Поддерживаемые форматы
```python
class LogFormat(Enum):
    JSONL = "jsonl"        # JSON Lines
    KDENLIVE = "kdenlive"  # Kdenlive XML
    CSV = "csv"           # CSV для анализа
    BOTH = "both"         # Несколько форматов
```

## Разработка новых функций

### Добавление нового типа события

1. **Добавить в EventType**:
```python
class EventType(Enum):
    # Существующие события...
    CUSTOM_EVENT = "custom_event"
```

2. **Добавить обработку в контроллере**:
```python
def _handle_custom_event(self, data: Dict):
    """Обработка кастомного события"""
    event_data = {
        "custom_field": data.get("field"),
        "timestamp": self._get_precise_timestamp()
    }
    self.event_logger.log_event(
        EventType.CUSTOM_EVENT.value,
        event_data,
        session_id=self.current_session_id
    )
```

3. **Добавить в протокол MQTT**:
```python
# В конфигурации
"topics": {
    "custom_event": "control/custom/event",
}

# Обработка сообщения
def _handle_mqtt_message(self, topic: str, payload: Dict):
    if topic == self.config["topics"]["custom_event"]:
        self._handle_custom_event(payload)
```

### Создание нового формата логов

1. **Создать класс формата**:
```python
class CustomLogFormat(LogFormat):
    CUSTOM = "custom"
    
class CustomLogger:
    def __init__(self, log_dir: str):
        self.log_file = Path(log_dir) / "custom.log"
        
    def log(self, event: Dict) -> bool:
        """Логирование в кастомном формате"""
        # Реализация формата
        pass
```

2. **Интегрировать в EventLogger**:
```python
class EventLogger:
    def __init__(self, log_dir: str, formats: List[LogFormat]):
        if LogFormat.CUSTOM in formats:
            self.custom_logger = CustomLogger(log_dir)
            
    def _log_to_custom(self, event_record: Dict):
        """Логирование в кастомный формат"""
        if hasattr(self, 'custom_logger'):
            self.custom_logger.log(event_record)
```

### Добавление нового устройства

1. **Создать класс устройства**:
```python
class CustomDevice:
    def __init__(self, device_id: str, mqtt_client):
        self.device_id = device_id
        self.mqtt_client = mqtt_client
        
    def connect(self):
        """Подключение устройства"""
        self.mqtt_client.subscribe(f"device/{self.device_id}/#")
        
    def handle_message(self, topic: str, payload: Dict):
        """Обработка сообщений для устройства"""
        if "custom_command" in topic:
            self._handle_custom_command(payload)
```

2. **Интегрировать в контроллер**:
```python
class MQTTRecordingController:
    def __init__(self, config: Dict):
        # Инициализация устройств
        self.devices = []
        if "custom_devices" in config:
            for device_config in config["custom_devices"]:
                device = CustomDevice(
                    device_config["id"],
                    self.mqtt_client
                )
                self.devices.append(device)
```

## Тестирование

### Типы тестов

#### 1. Модульные тесты
```python
def test_start_recording():
    """Тест начала записи"""
    controller = MQTTRecordingController(test_config)
    controller.start_recording("Test Topic")
    
    assert controller.state == RecordingState.RECORDING
    assert controller.current_topic == "Test Topic"
    assert controller.current_session_id is not None
```

#### 2. Интеграционные тесты
```python
def test_end_to_end_workflow():
    """Тест полного рабочего процесса"""
    # 1. Запуск контроллера
    # 2. Отправка команды начала записи
    # 3. Проверка состояния
    # 4. Отправка команды смены темы
    # 5. Проверка журнала событий
    # 6. Остановка записи
    # 7. Проверка выходных файлов
```

#### 3. Тесты производительности
```python
def test_performance_high_load():
    """Тест под высокой нагрузкой"""
    # Отправка 1000 сообщений в секунду
    # Мониторинг использования ресурсов
    # Проверка стабильности системы
```

### Запуск тестов

```bash
# Все тесты
make test

# Конкретный тест
python -m pytest tests/test_basic.py -v

# Тесты с покрытием
python -m pytest --cov=src tests/

# Тесты производительности
python -m pytest tests/test_performance.py -v
```

## Отладка

### Логирование

#### Уровни логирования
```python
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,  # DEBUG, INFO, WARNING, ERROR
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('debug.log'),
        logging.StreamHandler()
    ]
)
```

#### Структурированные логи
```python
import structlog

logger = structlog.get_logger()

def process_message(topic: str, payload: Dict):
    logger.info(
        "message_received",
        topic=topic,
        payload_size=len(str(payload)),
        processing_time=time.time() - start_time
    )
```

### Инструменты отладки

#### 1. MQTT мониторинг
```bash
# Просмотр всех сообщений
mosquitto_sub -t "#" -v

# Отладка конкретного топика
mosquitto_sub -t "recording/status" -v

# Тестирование публикации
mosquitto_pub -t "control/recording/start" -m '{"topic": "Test"}'
```

#### 2. Мониторинг процессов
```bash
# Процессы системы
ps aux | grep -E "(python|simplescreenrecorder)"

# Использование ресурсов
top -p $(pgrep -f "python.*run")

# Мониторинг сети
sudo tcpdump -i any port 1883 -v
```

#### 3. Отладка Python
```python
import pdb

def debug_function():
    # Точка останова
    pdb.set_trace()
    
    # Или используйте breakpoint() в Python 3.7+
    breakpoint()
    
    # Логирование переменных
    import inspect
    frame = inspect.currentframe()
    locals_dict = frame.f_locals
```

### Профилирование

#### Профилирование CPU
```python
import cProfile
import pstats

def profile_function():
    pr = cProfile.Profile()
    pr.enable()
    
    # Код для профилирования
    controller.process_messages()
    
    pr.disable()
    
    # Сохранение результатов
    stats = pstats.Stats(pr)
    stats.sort_stats('cumulative')
    stats.print_stats(20)
```

#### Профилирование памяти
```python
from memory_profiler import profile

@profile
def memory_intensive_function():
    # Код, использующий много памяти
    large_list = [i for i in range(1000000)]
    return sum(large_list)
```

## Интеграция

### Интеграция с SimpleScreenRecorder

#### Командный интерфейс
```python
class SimpleScreenRecorderIntegration:
    def start_recording(self, output_file: str) -> bool:
        """Запуск записи"""
        command = f"simplescreenrecorder --start-recording --output-file {output_file}"
        return self._run_command(command)
    
    def stop_recording(self) -> bool:
        """Остановка записи"""
        command = "simplescreenrecorder --stop-recording"
        return self._run_command(command)
```

#### Мониторинг процесса
```python
def monitor_recording_process(self):
    """Мониторинг процесса записи"""
    while self.recording_process:
        # Проверка состояния процесса
        return_code = self.recording_process.poll()
        
        if return_code is not None:
            # Процесс завершился
            if return_code == 0:
                logger.info("Процесс записи завершился успешно")
            else:
                logger.error(f"Процесс записи завершился с ошибкой: {return_code}")
            
            self.is_recording = False
            self.is_paused = False
            break
            
        # Проверка использования ресурсов
        try:
            proc = psutil.Process(self.recording_process.pid)
            cpu_percent = proc.cpu_percent(interval=1)
            memory_mb = proc.memory_info().rss / 1024 / 1024
            
            if cpu_percent > 90:
                logger.warning(f"Высокая загрузка CPU процессом записи: {cpu_percent}%")
            if memory_mb > 500:
                logger.warning(f"Высокое использование памяти процессом записи: {memory_mb:.1f}MB")
                
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
            
        time.sleep(5)
```

### Интеграция с FFmpeg (альтернатива)

#### Прямая запись через FFmpeg
```python
class FFmpegRecordingIntegration:
    def __init__(self, config):
        self.config = config
        self.recording_process = None
        
    def start_recording(self, output_file):
        """Запуск записи через FFmpeg"""
        command = self._build_ffmpeg_command(output_file)
        
        self.recording_process = subprocess.Popen(
            command,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        return self.recording_process
        
    def _build_ffmpeg_command(self, output_file):
        """Формирование команды FFmpeg"""
        # Базовые параметры
        params = [
            "ffmpeg",
            "-f", "x11grab",  # Захват экрана X11
            "-video_size", "1920x1080",
            "-framerate", "30",
            "-i", ":0.0",  # Основной дисплей
            "-f", "pulse",  # Захват звука PulseAudio
            "-i", "default",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
            output_file
        ]
        
        return " ".join(params)
```

## Производительность

### Оптимизация для записи экрана

#### Кэширование и буферизация
```python
class OptimizedRecordingManager:
    def __init__(self, config):
        self.config = config
        self.buffer_size = config.get("buffer_size", 1024 * 1024)  # 1MB
        self.write_buffer = bytearray()
        self.buffer_lock = threading.Lock()
        
    def write_data(self, data):
        """Буферизованная запись данных"""
        with self.buffer_lock:
            self.write_buffer.extend(data)
            
            # Запись при заполнении буфера
            if len(self.write_buffer) >= self.buffer_size:
                self._flush_buffer()
                
    def _flush_buffer(self):
        """Сброс буфера на диск"""
        if self.write_buffer:
            # Асинхронная запись
            threading.Thread(
                target=self._async_write,
                args=(bytes(self.write_buffer),),
                daemon=True
            ).start()
            
            self.write_buffer = bytearray()
```

#### Оптимизация использования памяти
```python
class MemoryOptimizer:
    def __init__(self):
        self.memory_limit_mb = 500
        self.monitor_thread = None
        
    def start_monitoring(self):
        """Мониторинг использования памяти"""
        self.monitor_thread = threading.Thread(
            target=self._monitor_memory,
            daemon=True
        )
        self.monitor_thread.start()
        
    def _monitor_memory(self):
        """Мониторинг использования памяти"""
        while True:
            memory_usage = psutil.virtual_memory().percent
            
            if memory_usage > 80:
                self._reduce_memory_usage()
                
            time.sleep(10)
            
    def _reduce_memory_usage(self):
        """Снижение использования памяти"""
        # Очистка кэшей
        import gc
        gc.collect()
        
        # Очистка буферов
        if hasattr(self, 'write_buffer'):
            self.write_buffer = bytearray()
```

## Безопасность

### Защита конфигурации

#### Шифрование чувствительных данных
```python
from cryptography.fernet import Fernet
import base64

class ConfigEncryptor:
    def __init__(self, key_file="config.key"):
        self.key_file = key_file
        self.key = self._load_or_generate_key()
        self.cipher = Fernet(self.key)
        
    def _load_or_generate_key(self):
        """Загрузка или генерация ключа"""
        if os.path.exists(self.key_file):
            with open(self.key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_file, "wb") as f:
                f.write(key)
            os.chmod(self.key_file, 0o600)
            return key
            
    def encrypt_config(self, config_data):
        """Шифрование конфигурации"""
        json_data = json.dumps(config_data).encode()
        encrypted = self.cipher.encrypt(json_data)
        return base64.b64encode(encrypted).decode()
        
    def decrypt_config(self, encrypted_data):
        """Расшифровка конфигурации"""
        encrypted = base64.b64decode(encrypted_data.encode())
        decrypted = self.cipher.decrypt(encrypted)
        return json.loads(decrypted.decode())
```

### Аудит безопасности

#### Логирование безопасности
```python
class SecurityAudit:
    def __init__(self, audit_log_file="security_audit.log"):
        self.audit_log_file = audit_log_file
        
    def log_event(self, event_type, user, details):
        """Логирование события безопасности"""
        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "user": user,
            "details": details,
            "ip_address": self._get_client_ip(),
            "user_agent": self._get_user_agent()
        }
        
        with open(self.audit_log_file, "a") as f:
            f.write(json.dumps(audit_entry) + "\n")
            
    def _get_client_ip(self):
        """Получение IP клиента"""
        # Реализация зависит от используемого фреймворка
        return "unknown"
        
    def _get_user_agent(self):
        """Получение User-Agent"""
        # Реализация зависит от используемого фреймворка
        return "unknown"
```

## Расширенные возможности

### Плагинная архитектура

#### Базовый класс плагина
```python
from abc import ABC, abstractmethod

class RecordingPlugin(ABC):
    """Базовый класс плагина записи"""
    
    @abstractmethod
    def initialize(self, config):
        """Инициализация плагина"""
        pass
        
    @abstractmethod
    def process_event(self, event_type, data):
        """Обработка события"""
        pass
        
    @abstractmethod
    def cleanup(self):
        """Очистка ресурсов плагина"""
        pass

class PluginManager:
    def __init__(self):
        self.plugins = []
        
    def load_plugin(self, plugin_class, config):
        """Загрузка плагина"""
        plugin = plugin_class()
        plugin.initialize(config)
        self.plugins.append(plugin)
        return plugin
        
    def process_event(self, event_type, data):
        """Обработка события всеми плагинами"""
        for plugin in self.plugins:
            try:
                plugin.process_event(event_type, data)
            except Exception as e:
                logger.error(f"Ошибка в плагине {plugin.__class__.__name__}: {e}")
```

#### Пример плагина для уведомлений
```python
class NotificationPlugin(RecordingPlugin):
    def __init__(self):
        self.notification_channels = []
        
    def initialize(self, config):
        """Инициализация плагина уведомлений"""
        self.notification_channels = config.get("notification_channels", [])
        
    def process_event(self, event_type, data):
        """Обработка события для уведомлений"""
        if event_type in ["recording_started", "recording_stopped", "error"]:
            self._send_notification(event_type, data)
            
    def _send_notification(self, event_type, data):
        """Отправка уведомления"""
        message = self._format_message(event_type, data)
        
        for channel in self.notification_channels:
            if channel["type"] == "telegram":
                self._send_telegram(channel, message)
            elif channel["type"] == "email":
                self._send_email(channel, message)
                
    def _format_message(self, event_type, data):
        """Форматирование сообщения"""
        messages = {
            "recording_started": "🎥 Запись начата: {topic}",
            "recording_stopped": "⏹️ Запись остановлена. Длительность: {duration}",
            "error": "🚨 Ошибка: {error}"
        }
        
        template = messages.get(event_type, "Событие: {event_type}")
        return template.format(**data)
```

### Микросервисная архитектура

#### REST API для управления
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="MQTT Recording Controller API")

class RecordingRequest(BaseModel):
    topic: str
    duration_minutes: Optional[int] = None
    
class RecordingResponse(BaseModel):
    session_id: str
    status: str
    start_time: str

@app.post("/api/recordings/start", response_model=RecordingResponse)
async def start_recording(request: RecordingRequest):
    """Запуск записи через API"""
    try:
        controller = get_controller()
        controller.start_recording(request.topic)
        
        return RecordingResponse(
            session_id=controller.current_session_id,
            status="recording",
            start_time=controller.recording_start_time
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/recordings/{session_id}/stop")
async def stop_recording(session_id: str):
    """Остановка записи через API"""
    try:
        controller = get_controller()
        if controller.current_session_id == session_id:
            controller.stop_recording()
            return {"status": "stopped"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

#### WebSocket для реального времени
```python
import websockets
import asyncio
import json

class WebSocketServer:
    def __init__(self, host="localhost", port=8765):
        self.host = host
        self.port = port
        self.clients = set()
        
    async def handler(self, websocket):
        """Обработчик WebSocket соединений"""
        self.clients.add(websocket)
        try:
            async for message in websocket:
                await self.process_message(websocket, message)
        finally:
            self.clients.remove(websocket)
            
    async def process_message(self, websocket, message):
        """Обработка сообщений WebSocket"""
        try:
            data = json.loads(message)
            command = data.get("command")
            
            if command == "subscribe":
                await self.subscribe(websocket, data.get("topics", []))
            elif command == "unsubscribe":
                await self.unsubscribe(websocket, data.get("topics", []))
                
        except json.JSONDecodeError:
            await websocket.send(json.dumps({"error": "Invalid JSON"}))
            
    async def broadcast(self, topic, data):
        """Широковещательная рассылка сообщений"""
        message = json.dumps({"topic": topic, "data": data})
        
        for client in self.clients:
            try:
                await client.send(message)
            except:
                pass
                
    async def run(self):
        """Запуск WebSocket сервера"""
        async with websockets.serve(self.handler, self.host, self.port):
            await asyncio.Future()  # Бесконечное ожидание
```

## Заключение

Данное руководство для разработчиков охватывает ключевые аспекты архитектуры и разработки MQTT Recording Controller. Система спроектирована с учетом:

1. **Модульности** - каждый компонент выполняет одну четкую задачу
2. **Расширяемости** - возможность добавления новых функций через плагины
3. **Надежности** - обработка ошибок и восстановление состояния
4. **Производительности** - оптимизация для ресурсоемких операций записи
5. **Безопасности** - защита данных и аутентификация

### Дальнейшее развитие

1. **Кластерная архитектура** - распределение нагрузки между несколькими узлами
2. **Искусственный интеллект** - автоматическая разметка и анализ записей
3. **Облачная интеграция** - бесшовная работа с облачными провайдерами
4. **Мобильные приложения** - управление с мобильных устройств
5. **Аналитика в реальном времени** - мгновенная обработка и визуализация данных

### Вклад в проект

Мы приветствуем вклад в развитие проекта:

1. **Сообщения об ошибках** - создавайте issues с подробным описанием
2. **Запросы функций** - предлагайте новые идеи и сценарии использования
3. **Pull requests** - присылайте исправления и новые функции
4. **Документация** - помогайте улучшать документацию
5. **Тестирование** - тестируйте систему в различных окружениях

### Ресурсы

- **Документация**: [docs/](docs/)
- **Примеры**: [examples/](examples/)
- **Тесты**: [tests/](tests/)
- **API**: [docs/api.md](docs/api.md)
- **Протокол**: [docs/protocol.md](docs/protocol.md)

### Лицензия

Проект распространяется под лицензией MIT. Подробности в файле [LICENSE](LICENSE).

---
**Последнее обновление:** Январь 2024  
**Версия руководства:** 1.0.0
        if self