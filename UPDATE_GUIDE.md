# Руководство по обновлению системы
## MQTT Recording Controller

## Содержание
1. [Обновление системы](#обновление-системы)
2. [Обновление зависимостей](#обновление-зависимостей)
3. [Обновление конфигурации](#обновление-конфигурации)
4. [Миграция данных](#миграция-данных)
5. [Откат обновлений](#откат-обновлений)
6. [Автоматическое обновление](#автоматическое-обновление)
7. [Обновление в кластере](#обновление-в-кластере)
8. [Тестирование обновлений](#тестирование-обновлений)
9. [Часто задаваемые вопросы](#часто-задаваемые-вопросы)

## Обновление системы

### Проверка текущей версии

```bash
# Проверка версии системы
python run.py --version

# Проверка версий компонентов
python -c "import paho.mqtt; print(f'MQTT: {paho.mqtt.__version__}')"
python -c "import simplescreenrecorder_integration; print('SimpleScreenRecorder интеграция доступна')"

# Проверка версии ОС
cat /etc/os-release
uname -a
```

### Подготовка к обновлению

#### Шаг 1: Резервное копирование
```bash
# Создание полной резервной копии
BACKUP_DIR="/backup/mqtt-recording-$(date +%Y%m%d)"
sudo mkdir -p $BACKUP_DIR

# Копирование конфигурации
sudo cp -r /opt/mqtt-recording-controller/.env $BACKUP_DIR/
sudo cp -r /opt/mqtt-recording-controller/config/ $BACKUP_DIR/
sudo cp /etc/mosquitto/mosquitto.conf $BACKUP_DIR/

# Копирование данных
sudo cp -r /opt/mqtt-recording-controller/recordings/ $BACKUP_DIR/
sudo cp -r /opt/mqtt-recording-controller/logs/ $BACKUP_DIR/

# Копирование системных файлов
sudo cp /etc/systemd/system/mqtt-recording-controller.service $BACKUP_DIR/

# Создание архива
sudo tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
sudo rm -rf $BACKUP_DIR

echo "Резервная копия создана: $BACKUP_DIR.tar.gz"
```

#### Шаг 2: Проверка зависимостей
```bash
# Проверка системных зависимостей
which mosquitto
which simplescreenrecorder
which python3

# Проверка Python зависимостей
python3 -c "import paho.mqtt.client, dotenv, yaml; print('Основные зависимости OK')"
```

#### Шаг 3: Остановка системы
```bash
# Остановка сервисов
sudo systemctl stop mqtt-recording-controller
sudo systemctl stop mosquitto

# Проверка остановки
sudo systemctl status mqtt-recording-controller
sudo systemctl status mosquitto
```

### Обновление из Git репозитория

#### Метод 1: Полное обновление
```bash
# Переход в директорию проекта
cd /opt/mqtt-recording-controller

# Сохранение текущей конфигурации
cp .env .env.backup
cp -r config/ config.backup/

# Обновление кода
git fetch origin
git checkout main
git pull origin main

# Восстановление конфигурации
cp .env.backup .env
cp -r config.backup/* config/

# Обновление зависимостей
source venv/bin/activate
pip install -r requirements.txt --upgrade

# Применение миграций (если есть)
python manage.py migrate  # Для Django проектов
# Или
python -m alembic upgrade head  # Для Alembic миграций

# Запуск системы
sudo systemctl start mosquitto
sudo systemctl start mqtt-recording-controller
```

#### Метод 2: Обновление с сохранением изменений
```bash
cd /opt/mqtt-recording-controller

# Сохранение локальных изменений
git stash

# Обновление
git pull origin main

# Восстановление изменений
git stash pop

# Разрешение конфликтов (если есть)
# git mergetool
```

#### Метод 3: Обновление до конкретной версии
```bash
cd /opt/mqtt-recording-controller

# Просмотр доступных версий
git tag -l

# Обновление до конкретной версии
git fetch --tags
git checkout v1.2.0

# Обновление зависимостей для этой версии
source venv/bin/activate
pip install -r requirements.txt
```

### Обновление из архива

```bash
# Скачивание новой версии
wget https://github.com/username/mqtt-recording-controller/releases/download/v1.2.0/mqtt-recording-controller-v1.2.0.tar.gz

# Распаковка
sudo tar -xzf mqtt-recording-controller-v1.2.0.tar.gz -C /opt/

# Копирование конфигурации из старой версии
sudo cp /opt/mqtt-recording-controller-old/.env /opt/mqtt-recording-controller/
sudo cp -r /opt/mqtt-recording-controller-old/config/ /opt/mqtt-recording-controller/

# Обновление зависимостей
cd /opt/mqtt-recording-controller
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Обновление systemd сервиса
sudo cp systemd/mqtt-recording-controller.service /etc/systemd/system/
sudo systemctl daemon-reload
```

## Обновление зависимостей

### Обновление системных зависимостей

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get upgrade -y
sudo apt-get install --only-upgrade \
    mosquitto \
    mosquitto-clients \
    simplescreenrecorder \
    ffmpeg \
    python3 \
    python3-pip

# Fedora/RHEL
sudo dnf update
sudo dnf upgrade mosquitto simplescreenrecorder ffmpeg python3

# Arch Linux
sudo pacman -Syu
sudo pacman -S mosquitto simplescreenrecorder ffmpeg python
```

### Обновление Python зависимостей

```bash
# Обновление всех зависимостей
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt --upgrade

# Обновление конкретных пакетов
pip install --upgrade paho-mqtt python-dotenv pyyaml

# Проверка устаревших пакетов
pip list --outdated

# Обновление с фиксацией версий
pip install paho-mqtt==2.1.0 python-dotenv==1.0.0
```

### Обновление файла requirements.txt

```bash
# Генерация нового requirements.txt
pip freeze > requirements.txt

# Или с указанием версий
pip freeze | grep -v "pkg-resources" > requirements.txt

# Проверка конфликтов зависимостей
pip check
```

## Обновление конфигурации

### Автоматическое обновление конфигурации

```python
#!/usr/bin/env python3
"""
Скрипт автоматического обновления конфигурации
"""

import json
import yaml
from pathlib import Path

class ConfigUpdater:
    def __init__(self, config_dir):
        self.config_dir = Path(config_dir)
        
    def update_config(self, old_version, new_version):
        """Обновление конфигурации между версиями"""
        config_file = self.config_dir / "config.yaml"
        
        if not config_file.exists():
            print("Конфигурационный файл не найден")
            return False
            
        # Загрузка текущей конфигурации
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
            
        # Применение изменений в зависимости от версий
        if old_version == "1.0.0" and new_version == "1.1.0":
            config = self._update_1_0_to_1_1(config)
        elif old_version == "1.1.0" and new_version == "1.2.0":
            config = self._update_1_1_to_1_2(config)
            
        # Сохранение обновленной конфигурации
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
            
        print(f"Конфигурация обновлена с {old_version} до {new_version}")
        return True
        
    def _update_1_0_to_1_1(self, config):
        """Обновление с версии 1.0.0 до 1.1.0"""
        # Добавление новых полей
        if "mqtt" not in config:
            config["mqtt"] = {}
            
        config["mqtt"]["keepalive"] = config.get("mqtt", {}).get("keepalive", 60)
        config["mqtt"]["clean_session"] = config.get("mqtt", {}).get("clean_session", True)
        
        # Изменение структуры
        if "recording" in config and "quality" not in config["recording"]:
            config["recording"]["quality"] = "medium"
            
        return config
        
    def _update_1_1_to_1_2(self, config):
        """Обновление с версии 1.1.0 до 1.2.0"""
        # Добавление раздела безопасности
        if "security" not in config:
            config["security"] = {
                "enable_tls": False,
                "require_auth": False,
                "allowed_clients": ["*"]
            }
            
        # Добавление раздела мониторинга
        if "monitoring" not in config:
            config["monitoring"] = {
                "enable_prometheus": False,
                "metrics_port": 9091,
                "health_check_interval": 30
            }
            
        return config

# Использование
updater = ConfigUpdater("/opt/mqtt-recording-controller/config")
updater.update_config("1.0.0", "1.1.0")
```

### Ручное обновление конфигурации

#### Обновление .env файла
```bash
# Создание резервной копии
cp .env .env.backup

# Добавление новых переменных
cat >> .env << 'EOF'

# Новые настройки в версии 1.2.0
ENABLE_WEB_INTERFACE=false
WEB_INTERFACE_PORT=8080
PROMETHEUS_METRICS=false
METRICS_PORT=9091
EOF

# Проверка синтаксиса
python -c "from dotenv import load_dotenv; load_dotenv(); print('Конфигурация загружена')"
```

#### Обновление конфигурации MQTT
```bash
# Резервное копирование конфигурации Mosquitto
sudo cp /etc/mosquitto/mosquitto.conf /etc/mosquitto/mosquitto.conf.backup

# Добавление новых настроек
sudo tee -a /etc/mosquitto/mosquitto.conf << 'EOF'

# Новые настройки для версии 1.2.0
max_keepalive 300
retain_available true
max_packet_size 268435455
EOF

# Проверка конфигурации
sudo mosquitto -c /etc/mosquitto/mosquitto.conf --test
```

## Миграция данных

### Миграция базы данных событий

```python
#!/usr/bin/env python3
"""
Миграция данных между версиями
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime

class DataMigrator:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        
    def migrate_events_v1_to_v2(self):
        """Миграция событий с версии 1.x до 2.x"""
        old_file = self.data_dir / "events.jsonl"
        new_file = self.data_dir / "events_v2.jsonl"
        
        if not old_file.exists():
            print("Файл событий не найден")
            return False
            
        migrated_count = 0
        with open(old_file, 'r') as f_in, open(new_file, 'w') as f_out:
            for line in f_in:
                try:
                    event = json.loads(line.strip())
                    
                    # Преобразование формата
                    new_event = self._convert_event_v1_to_v2(event)
                    
                    # Запись нового формата
                    f_out.write(json.dumps(new_event) + "\n")
                    migrated_count += 1
                    
                except json.JSONDecodeError as e:
                    print(f"Ошибка чтения строки: {e}")
                    continue
                    
        print(f"Мигрировано {migrated_count} событий")
        return True
        
    def _convert_event_v1_to_v2(self, event):
        """Преобразование события из формата v1 в v2"""
        # Добавление новых полей
        if "metadata" not in event:
            event["metadata"] = {}
            
        event["metadata"]["version"] = "2.0"
        event["metadata"]["migrated_at"] = datetime.now().isoformat()
        
        # Переименование полей
        if "time" in event:
            event["timestamp"] = event.pop("time")
            
        if "type" in event:
            event["event_type"] = event.pop("type")
            
        # Добавление вычисляемых полей
        if "duration" not in event and "start_time" in event and "end_time" in event:
            start = datetime.fromisoformat(event["start_time"])
            end = datetime.fromisoformat(event["end_time"])
            event["duration_seconds"] = (end - start).total_seconds()
            
        return event
        
    def migrate_to_database(self):
        """Миграция из файлов в базу данных"""
        import sqlite3
        
        # Создание базы данных
        db_file = self.data_dir / "events.db"
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Создание таблицы
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                session_id TEXT,
                topic TEXT,
                data TEXT,
                metadata TEXT
            )
        ''')
        
        # Миграция данных
        events_file = self.data_dir / "events_v2.jsonl"
        if events_file.exists():
            with open(events_file, 'r') as f:
                for line in f:
                    event = json.loads(line.strip())
                    
                    cursor.execute('''
                        INSERT INTO events (timestamp, event_type, session_id, topic, data, metadata)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        event.get("timestamp"),
                        event.get("event_type"),
                        event.get("session_id"),
                        event.get("topic"),
                        json.dumps(event.get("data", {})),
                        json.dumps(event.get("metadata", {}))
                    ))
                    
            conn.commit()
            print("Данные мигрированы в базу данных")
            
        conn.close()
        return True

# Использование
migrator = DataMigrator("/opt/mqtt-recording-controller/data")
migrator.migrate_events_v1_to_v2()
migrator.migrate_to_database()
```

### Миграция файлов записей

```bash
#!/bin/bash
# Миграция файлов записей

SOURCE_DIR="/opt/mqtt-recording-controller/recordings"
DEST_DIR="/opt/mqtt-recording-controller/recordings_v2"

# Создание новой структуры
mkdir -p $DEST_DIR/{raw,processed,archived}

# Миграция с преобразованием имен
for file in $SOURCE_DIR/*.mkv; do
    if [ -f "$file" ]; then
        # Извлечение метаданных из имени файла
        filename=$(basename "$file")
        
        # Пример: session_12345_20240115_103045_математика.mkv
        if [[ $filename =~ session_([0-9]+)_([0-9]{8})_([0-9]{6})_(.+)\.mkv ]]; then
            session_id="${BASH_REMATCH[1]}"
            date="${BASH_REMATCH[2]}"
            time="${BASH_REMATCH[3]}"
            topic="${BASH_REMATCH[4]}"
            
            # Новое имя файла
            new_name="${date}_${time}_${session_id}_${topic}.mkv"
            
            # Копирование с сохранением метаданных
            cp "$file" "$DEST_DIR/raw/$new_name"
            
            # Создание файла метаданных
            cat > "$DEST_DIR/raw/${new_name}.meta" << EOF
{
  "original_filename": "$filename",
  "session_id": "$session_id",
  "date": "$date",
  "time": "$time",
  "topic": "$topic",
  "migrated_at": "$(date -Iseconds)"
}
EOF
            
            echo "Мигрирован: $filename -> $new_name"
        fi
    fi
done

echo "Миграция файлов завершена"
```

## Откат обновлений

### Откат к предыдущей версии

```bash
#!/bin/bash
# Скрипт отката обновления

set -e

echo "=== Начало отката обновления ==="

# Остановка серви