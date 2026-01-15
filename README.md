# MQTT Screen Recording Controller

## Описание проекта

Система управления записью экрана с использованием MQTT протокола для удаленного управления процессом записи и индикации состояния.

## Основные функции

1. **Управление записью экрана** через MQTT сообщения
2. **Индикация состояния** с помощью светодиодов на удаленном устройстве
3. **Ведение журнала** событий записи с точностью до 1/10 секунды
4. **Интеграция с SimpleScreenRecorder** для автоматического управления записью
5. **Поддержка смены тем** во время записи

## Архитектура системы

### Компоненты

1. **MQTT-клиент** (этот проект) - центральный контроллер
2. **Устройство с кнопками и светодиодами** - физический интерфейс управления
3. **SimpleScreenRecorder** - программа для записи экрана
4. **Брокер MQTT** (например, Mosquitto) - сервер сообщений

### Топики MQTT

#### Публикация (от клиента):
- `recording/status` - текущий статус записи
- `recording/events` - события записи (on-air/off-air/topic-change)
- `device/led/recording` - управление светодиодом записи
- `device/led/session` - управление светодиодом сессии

#### Подписка (клиент слушает):
- `device/button/recording` - события кнопки записи
- `device/button/recording/state` - состояние кнопки записи
- `device/button/onair` - события кнопки on-air
- `control/recording/start` - команда начала записи
- `control/recording/stop` - команда остановки записи
- `control/topic/change` - команда смены темы

## Сообщения

### Формат сообщений
Все сообщения в формате JSON:
```json
{
  "timestamp": "2024-01-15T17:45:30.123456",
  "event": "recording_started",
  "data": {
    "session_id": "session_001",
    "topic": "Лекция по математике"
  }
}
```

### Типы событий

1. **Начало записи (on-air)**:
   - Зажигает светодиод записи
   - Запускает SimpleScreenRecorder
   - Начинает новую сессию

2. **Остановка записи (off-air)**:
   - Выключает светодиод записи
   - Приостанавливает запись (или останавливает)
   - Сохраняет временную метку

3. **Смена темы**:
   - Зажигает светодиод сессии
   - Добавляет маркер в журнал
   - Может создавать новый файл записи

4. **Кнопка записи**:
   - "нажата" - начало записи
   - "отжата" - остановка записи
   - "нажата для смены состояния" - toggle режим

## Журналирование

### Форматы журналов

1. **Текстовый журнал (JSON Lines)**:
   ```json
   {"timestamp": "2024-01-15T17:45:30.1", "event": "recording_started", "session": "001", "topic": "Введение"}
   {"timestamp": "2024-01-15T17:50:15.3", "event": "topic_changed", "session": "001", "topic": "Основные понятия"}
   ```

2. **Файл Kdenlive** (XML):
   - Создает маркеры для монтажа
   - Указывает моменты on-air/off-air
   - Отмечает смены тем

### Точность
Все временные метки с точностью до 1/10 секунды (100 мс).

## Установка и настройка

### Зависимости
```bash
pip install paho-mqtt
pip install python-dotenv
```

### Конфигурация
Создайте файл `.env`:
```env
MQTT_BROKER=localhost
MQTT_PORT=1883
MQTT_USERNAME=
MQTT_PASSWORD=
RECORDING_COMMAND=simplescreenrecorder --start-recording
STOP_COMMAND=simplescreenrecorder --stop-recording
LOG_DIR=./logs
```

### Запуск
```bash
python src/mqtt_recording_controller.py
```

## Интеграция с SimpleScreenRecorder

Система использует командную строку SimpleScreenRecorder для:
- Автоматического запуска записи при начале on-air
- Остановки/паузы записи при off-air
- Создания новых файлов при смене темы

## Безопасность

- Поддержка TLS/SSL для MQTT
- Аутентификация по логину/паролю
- Изоляция топиков по клиентам
- Ведение логов доступа

## Расширенные возможности

1. **Веб-интерфейс** для мониторинга
2. **API REST** для интеграции с другими системами
3. **Плагины** для разных программ записи
4. **Уведомления** (Telegram, Email)
5. **Статистика** использования

## Структура проекта

```
mqtt-py-test/
├── src/
│   ├── mqtt_recording_controller.py
│   ├── recording_manager.py
│   ├── mqtt_client.py
│   └── logger.py
├── config/
│   ├── default_config.yaml
│   └── mqtt_config.json
├── logs/
│   ├── recording_events.log
│   └── kdenlive_markers.xml
├── docs/
│   └── protocol.md
├── tests/
│   └── test_mqtt_client.py
├── requirements.txt
└── README.md
```

## Лицензия

MIT License