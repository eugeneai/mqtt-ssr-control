# Руководство по мониторингу и обслуживанию
## MQTT Recording Controller

## Содержание
1. [Обзор мониторинга](#обзор-мониторинга)
2. [Мониторинг системы](#мониторинг-системы)
3. [Мониторинг MQTT](#мониторинг-mqtt)
4. [Мониторинг записи](#мониторинг-записи)
5. [Мониторинг устройств](#мониторинг-устройств)
6. [Мониторинг производительности](#мониторинг-производительности)
7. [Аналитика и отчеты](#аналитика-и-отчеты)
8. [Оповещения и уведомления](#оповещения-и-уведомления)
9. [Проактивный мониторинг](#проактивный-мониторинг)
10. [Инструменты мониторинга](#инструменты-мониторинга)

## Обзор мониторинга

### Цели мониторинга
1. **Доступность**: Обеспечение бесперебойной работы системы
2. **Производительность**: Оптимальное использование ресурсов
3. **Надежность**: Минимизация сбоев и ошибок
4. **Безопасность**: Обнаружение угроз и аномалий
5. **Качество**: Обеспечение качества записей и сервиса

### Ключевые метрики
```yaml
monitoring_metrics:
  availability:
    - system_uptime
    - service_availability
    - mqtt_connectivity
    
  performance:
    - cpu_usage
    - memory_usage
    - disk_io
    - network_throughput
    
  quality:
    - recording_quality
    - audio_levels
    - video_fps
    - encoding_bitrate
    
  business:
    - recordings_count
    - total_duration
    - active_sessions
    - error_rate
```

## Мониторинг системы

### Мониторинг ресурсов

#### Команды для мониторинга
```bash
# Мониторинг CPU
top -b -n 1 | grep -E "(Cpu|PID.*COMMAND)"
mpstat -P ALL 1 5

# Мониторинг памяти
free -h
vmstat 1 5

# Мониторинг диска
df -h
iostat -x 1 5

# Мониторинг сети
iftop -n
nethogs

# Мониторинг процессов
ps aux --sort=-%cpu | head -10
ps aux --sort=-%mem | head -10
```

#### Скрипт мониторинга системы
```python
#!/usr/bin/env python3
"""
Системный мониторинг MQTT Recording Controller
"""

import psutil
import time
import json
from datetime import datetime
import paho.mqtt.client as mqtt

class SystemMonitor:
    def __init__(self, mqtt_client, interval=60):
        self.mqtt_client = mqtt_client
        self.interval = interval
        self.metrics_topic = "monitoring/system/metrics"
        
    def collect_metrics(self):
        """Сбор системных метрик"""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "cpu": {
                "percent": psutil.cpu_percent(interval=1),
                "percent_per_core": psutil.cpu_percent(interval=1, percpu=True),
                "load_avg": psutil.getloadavg()
            },
            "memory": {
                "total": psutil.virtual_memory().total,
                "available": psutil.virtual_memory().available,
                "percent": psutil.virtual_memory().percent,
                "used": psutil.virtual_memory().used
            },
            "disk": {
                "total": psutil.disk_usage('/').total,
                "used": psutil.disk_usage('/').used,
                "free": psutil.disk_usage('/').free,
                "percent": psutil.disk_usage('/').percent
            },
            "network": {
                "bytes_sent": psutil.net_io_counters().bytes_sent,
                "bytes_recv": psutil.net_io_counters().bytes_recv,
                "packets_sent": psutil.net_io_counters().packets_sent,
                "packets_recv": psutil.net_io_counters().packets_recv
            },
            "processes": {
                "total": len(psutil.pids()),
                "recording": self._count_recording_processes()
            }
        }
        return metrics
    
    def _count_recording_processes(self):
        """Подсчет процессов записи"""
        count = 0
        for proc in psutil.process_iter(['name']):
            try:
                if 'simplescreenrecorder' in proc.info['name'].lower():
                    count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return count
    
    def publish_metrics(self):
        """Публикация метрик в MQTT"""
        metrics = self.collect_metrics()
        self.mqtt_client.publish(
            self.metrics_topic,
            json.dumps(metrics),
            qos=1,
            retain=True
        )
        return metrics
    
    def run(self):
        """Запуск мониторинга"""
        while True:
            try:
                self.publish_metrics()
                time.sleep(self.interval)
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Ошибка мониторинга: {e}")
                time.sleep(self.interval)
```

### Мониторинг журналов

#### Настройка logrotate
```bash
# /etc/logrotate.d/mqtt-recording-controller
/var/log/mqtt-recording-controller/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 644 root root
    sharedscripts
    postrotate
        systemctl reload mqtt-recording-controller > /dev/null 2>&1 || true
    endscript
}
```

#### Мониторинг ошибок в реальном времени
```bash
# Отслеживание ошибок в логах
tail -f /var/log/mqtt-recording-controller/error.log | grep -E "(ERROR|CRITICAL|FAILED)"

# Анализ логов за последний час
journalctl -u mqtt-recording-controller --since "1 hour ago" --no-pager

# Поиск частых ошибок
grep -o "ERROR:.*" /var/log/mqtt-recording-controller/app.log | sort | uniq -c | sort -rn
```

## Мониторинг MQTT

### Мониторинг подключений

#### Команды Mosquitto
```bash
# Статистика Mosquitto
mosquitto_sub -t "\$SYS/#" -v

# Активные подключения
mosquitto_sub -t "\$SYS/broker/connection/#" -v

# Статистика сообщений
mosquitto_sub -t "\$SYS/broker/messages/#" -v

# Мониторинг конкретного клиента
mosquitto_sub -t "\$SYS/broker/clients/recording_controller" -v
```

#### Скрипт мониторинга MQTT
```python
#!/usr/bin/env python3
"""
MQTT мониторинг
"""

import json
import time
from datetime import datetime
import paho.mqtt.client as mqtt

class MQTTMonitor:
    def __init__(self, broker="localhost", port=1883):
        self.client = mqtt.Client(client_id="mqtt_monitor")
        self.broker = broker
        self.port = port
        self.metrics = {}
        
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        
    def on_connect(self, client, userdata, flags, rc):
        """Callback при подключении"""
        if rc == 0:
            print("MQTT мониторинг подключен")
            # Подписка на системные топики
            client.subscribe("$SYS/#", qos=1)
            client.subscribe("recording/#", qos=1)
            client.subscribe("device/#", qos=1)
        else:
            print(f"Ошибка подключения: {rc}")
    
    def on_message(self, client, userdata, msg):
        """Callback при получении сообщения"""
        try:
            # Обработка системных топиков
            if msg.topic.startswith("$SYS/"):
                self.process_sys_topic(msg.topic, msg.payload)
            
            # Обработка топиков записи
            elif msg.topic.startswith("recording/"):
                self.process_recording_topic(msg.topic, msg.payload)
                
            # Обработка топиков устройств
            elif msg.topic.startswith("device/"):
                self.process_device_topic(msg.topic, msg.payload)
                
        except Exception as e:
            print(f"Ошибка обработки сообщения: {e}")
    
    def process_sys_topic(self, topic, payload):
        """Обработка системных топиков"""
        key = topic.replace("$SYS/", "").replace("/", "_")
        self.metrics[key] = {
            "value": payload.decode(),
            "timestamp": datetime.now().isoformat()
        }
        
        # Проверка критических метрик
        self.check_critical_metrics(topic, payload)
    
    def check_critical_metrics(self, topic, payload):
        """Проверка критических метрик"""
        value = payload.decode()
        
        # Проверка нагрузки
        if "load" in topic and float(value) > 5.0:
            self.send_alert(f"Высокая нагрузка системы: {value}")
            
        # Проверка памяти
        elif "memory" in topic and float(value) > 90:
            self.send_alert(f"Высокое использование памяти: {value}%")
            
        # Проверка подключений
        elif "clients/connected" in topic and int(value) > 100:
            self.send_alert(f"Много подключений: {value}")
    
    def send_alert(self, message):
        """Отправка оповещения"""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "level": "WARNING",
            "message": message,
            "source": "mqtt_monitor"
        }
        
        self.client.publish(
            "monitoring/alerts",
            json.dumps(alert),
            qos=1
        )
        print(f"ALERT: {message}")
    
    def run(self):
        """Запуск мониторинга"""
        self.client.connect(self.broker, self.port, 60)
        self.client.loop_forever()
```

### Мониторинг качества связи

#### Проверка задержки и потерь
```bash
# Проверка задержки до MQTT брокера
ping -c 10 localhost | grep -E "(min/avg/max|packet loss)"

# Проверка сетевой задержки
mtr --report --report-cycles 10 localhost

# Мониторинг сетевого трафика
bmon -p eth0 -o format:fmt='$(attr:rxrate:bytes) $(attr:txrate:bytes)\n'
```

## Мониторинг записи

### Мониторинг процесса записи

#### Скрипт мониторинга записи
```python
#!/usr/bin/env python3
"""
Мониторинг процесса записи
"""

import subprocess
import time
import json
from datetime import datetime
import psutil

class RecordingMonitor:
    def __init__(self, mqtt_client):
        self.mqtt_client = mqtt_client
        self.monitoring_topic = "monitoring/recording/status"
        
    def check_recording_process(self):
        """Проверка процесса записи"""
        processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                if 'simplescreenrecorder' in proc.info['name'].lower():
                    processes.append({
                        "pid": proc.info['pid'],
                        "name": proc.info['name'],
                        "cpu_percent": proc.info['cpu_percent'],
                        "memory_percent": proc.info['memory_percent'],
                        "status": proc.status()
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        return processes
    
    def check_recording_files(self, recordings_dir):
        """Проверка файлов записи"""
        import os
        from pathlib import Path
        
        files_info = []
        recordings_path = Path(recordings_dir)
        
        if recordings_path.exists():
            for file_path in recordings_path.glob("*.mkv"):
                stat = file_path.stat()
                files_info.append({
                    "filename": file_path.name,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    "age_hours": round((time.time() - stat.st_mtime) / 3600, 2)
                })
        
        return files_info
    
    def check_disk_space(self, path):
        """Проверка свободного места на диске"""
        import shutil
        
        total, used, free = shutil.disk_usage(path)
        
        return {
            "total_gb": round(total / (1024**3), 2),
            "used_gb": round(used / (1024**3), 2),
            "free_gb": round(free / (1024**3), 2),
            "free_percent": round((free / total) * 100, 1)
        }
    
    def publish_monitoring_data(self):
        """Публикация данных мониторинга"""
        monitoring_data = {
            "timestamp": datetime.now().isoformat(),
            "recording_processes": self.check_recording_process(),
            "recording_files": self.check_recording_files("./recordings"),
            "disk_space": self.check_disk_space("./recordings"),
            "system_load": psutil.getloadavg()
        }
        
        # Проверка условий для оповещений
        self.check_alerts(monitoring_data)
        
        # Публикация данных
        self.mqtt_client.publish(
            self.monitoring_topic,
            json.dumps(monitoring_data),
            qos=1,
            retain=True
        )
        
        return monitoring_data
    
    def check_alerts(self, data):
        """Проверка условий для оповещений"""
        # Проверка свободного места
        if data["disk_space"]["free_percent"] < 10:
            self.send_alert(
                "CRITICAL",
                f"Мало свободного места: {data['disk_space']['free_percent']}%"
            )
        
        # Проверка нагрузки системы
        load_avg = data["system_load"][0]
        if load_avg > 4.0:
            self.send_alert(
                "WARNING",
                f"Высокая нагрузка системы: {load_avg}"
            )
        
        # Проверка количества процессов записи
        if len(data["recording_processes"]) > 3:
            self.send_alert(
                "WARNING",
                f"Много процессов записи: {len(data['recording_processes'])}"
            )
    
    def send_alert(self, level, message):
        """Отправка оповещения"""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            "source": "recording_monitor"
        }
        
        self.mqtt_client.publish(
            "monitoring/alerts",
            json.dumps(alert),
            qos=1
        )
```

### Мониторинг качества записи

#### Проверка качества видео
```bash
# Проверка параметров видеофайла
ffprobe -v error -show_format -show_streams recording.mkv

# Проверка битрейта
ffprobe -v error -select_streams v:0 -show_entries stream=bit_rate -of default=noprint_wrappers=1:nokey=1 recording.mkv

# Проверка FPS
ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of default=noprint_wrappers=1:nokey=1 recording.mkv

# Проверка разрешения
ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=s=x:p=0 recording.mkv
```

#### Скрипт проверки качества
```python
#!/usr/bin/env python3
"""
Проверка качества записи
"""

import subprocess
import json
from datetime import datetime
from pathlib import Path

class QualityMonitor:
    def __init__(self, recordings_dir):
        self.recordings_dir = Path(recordings_dir)
        
    def analyze_video_file(self, file_path):
        """Анализ видеофайла"""
        try:
            # Используем ffprobe для анализа
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(file_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            data = json.loads(result.stdout)
            
            analysis = {
                "filename": file_path.name,
                "timestamp": datetime.now().isoformat(),
                "format": {},
                "video_streams": [],
                "audio_streams": [],
                "issues": []
            }
            
            # Анализ формата
            if 'format' in data:
                analysis['format'] = {
                    "format_name": data['format'].get('format_name', 'unknown'),
                    "duration_seconds": float(data['format'].get('duration', 0)),
                    "size_bytes": int(data['format'].get('size', 0)),
                    "bit_rate": int(data['format'].get('bit_rate', 0))
                }
            
            # Анализ видеопотоков
            if 'streams' in data:
                for stream in data['streams']:
                    if stream.get('codec_type') == 'video':
                        video_info = {
                            "codec": stream.get('codec_name', 'unknown'),
                            "width": stream.get('width', 0),
                            "height": stream.get('height', 0),
                            "fps": self._parse_fps(stream.get('r_frame_rate', '0/0')),
                            "bitrate": int(stream.get('bit_rate', 0)),
                            "pix_fmt": stream.get('pix_fmt', 'unknown')
                        }
                        analysis['video_streams'].append(video_info)
                        
                        # Проверка качества видео
                        self._check_video_quality(video_info, analysis['issues'])
                    
                    elif stream.get('codec_type') == 'audio':
                        audio_info = {
                            "codec": stream.get('codec_name', 'unknown'),
                            "sample_rate": stream.get('sample_rate', 0),
                            "channels": stream.get('channels', 0),
                            "bitrate": int(stream.get('bit_rate', 0))
                        }
                        analysis['audio_streams'].append(audio_info)
                        
                        # Проверка качества аудио
                        self._check_audio_quality(audio_info, analysis['issues'])
            
            return analysis
            
        except Exception as e:
            logger.error(f"Ошибка анализа файла {file_path}: {e}")
            return None
    
    def _parse_fps(self, fps_str):
        """Парсинг FPS из строки формата 'num/den'"""
        try:
            if '/' in fps_str:
                num, den = fps_str.split('/')
                return float(num) / float(den)
            else:
                return float(fps_str)
        except:
            return 0.0
    
    def _check_video_quality(self, video_info, issues):
        """Проверка качества видео"""
        # Проверка битрейта
        if video_info['bitrate'] < 1000000:  # < 1 Mbps
            issues.append(f"Низкий битрейт видео: {video_info['bitrate']/1000:.0f} kbps")
        
        # Проверка FPS
        if video_info['fps'] < 15:
            issues.append(f"Низкий FPS: {video_info['fps']:.1f}")
        
        # Проверка разрешения
        if video_info['width'] < 640 or video_info['height'] < 480:
            issues.append(f"Низкое разрешение: {video_info['width']}x{video_info['height']}")
    
    def _check_audio_quality(self, audio_info, issues):
        """Проверка качества аудио"""
        # Проверка битрейта
        if audio_info['bitrate'] < 64000:  # < 64 kbps
            issues.append(f"Низкий битрейт аудио: {audio_info['bitrate']/1000:.0f} kbps")
        
        # Проверка частоты дискретизации
        if audio_info['sample_rate'] < 22050:
            issues.append(f"Низкая частота дискретизации: {audio_info['sample_rate']} Hz")
        
        # Проверка количества каналов
        if audio_info['channels'] < 1:
            issues.append("Отсутствует аудио")
    
    def run_quality_check(self):
        """Запуск проверки качества всех записей"""
        quality_report = {
            "timestamp": datetime.now().isoformat(),
            "total_files": 0,
            "files_analyzed": 0,
            "quality_issues": [],
            "files_with_issues": [],
            "statistics": {
                "video_bitrate_avg": 0,
                "audio_bitrate_avg": 0,
                "duration_total": 0
            }
        }
        
        total_video_bitrate = 0
        total_audio_bitrate = 0
        total_duration = 0
        
        for file_path in self.recordings_dir.glob("*.mkv"):
            quality_report['total_files'] += 1
            
            analysis = self.analyze_video_file(file_path)
            if analysis:
                quality_report['files_analyzed'] += 1
                
                # Сбор статистики
                if analysis['video_streams']:
                    total_video_bitrate += analysis['video_streams'][0]['bitrate']
                if analysis['audio_streams']:
                    total_audio_bitrate += analysis['audio_streams'][0]['bitrate']
                if analysis['format']:
                    total_duration += analysis['format']['duration_seconds']
                
                # Проверка проблем
                if analysis['issues']:
                    quality_report['files_with_issues'].append({
                        "filename": file_path.name,
                        "issues": analysis['issues']
                    })
                    quality_report['quality_issues'].extend(analysis['issues'])
        
        # Расчет статистики
        if quality_report['files_analyzed'] > 0:
            quality_report['statistics']['video_bitrate_avg'] = \
                total_video_bitrate / quality_report['files_analyzed']
            quality_report['statistics']['audio_bitrate_avg'] = \
                total_audio_bitrate / quality_report['files_analyzed']
            quality_report['statistics']['duration_total'] = total_duration
        
        return quality_report

# Пример использования
if __name__ == "__main__":
    # Настройка логирования
    logging.basicConfig(level=logging.INFO)
    
    # Создание монитора качества
    quality_monitor = QualityMonitor("./recordings")
    
    # Запуск проверки
    report = quality_monitor.run_quality_check()
    
    print("Отчет о качестве записей:")
    print(f"Всего файлов: {report['total_files']}")
    print(f"Проанализировано: {report['files_analyzed']}")
    print(f"Файлов с проблемами: {len(report['files_with_issues'])}")
    
    if report['files_with_issues']:
        print("\nПроблемы:")
        for file_info in report['files_with_issues']:
            print(f"  {file_info['filename']}:")
            for issue in file_info['issues']:
                print(f"    - {issue}")
    
    print(f"\nСредний битрейт видео: {report['statistics']['video_bitrate_avg']/1000:.0f} kbps")
    print(f"Средний битрейт аудио: {report['statistics']['audio_bitrate_avg']/1000:.0f} kbps")
    print(f"Общая длительность: {report['statistics']['duration_total']/3600:.1f} часов")
