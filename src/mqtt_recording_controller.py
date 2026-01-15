#!/usr/bin/env python3
"""
MQTT Recording Controller
Основной контроллер для управления записью экрана через MQTT
"""

import json
import logging
import os
import signal
import subprocess
import threading
import time
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, Optional

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class RecordingState(Enum):
    """Состояния записи"""

    IDLE = "idle"  # Ожидание
    RECORDING = "recording"  # Запись активна
    PAUSED = "paused"  # Запись на паузе
    STOPPED = "stopped"  # Запись остановлена


class EventType(Enum):
    """Типы событий"""

    RECORDING_STARTED = "recording_started"
    RECORDING_STOPPED = "recording_stopped"
    RECORDING_PAUSED = "recording_paused"
    RECORDING_RESUMED = "recording_resumed"
    TOPIC_CHANGED = "topic_changed"
    BUTTON_PRESSED = "button_pressed"
    BUTTON_RELEASED = "button_released"
    ON_AIR_PRESSED = "on_air_pressed"
    ERROR = "error"


class MQTTRecordingController:
    """Основной контроллер записи через MQTT"""

    def __init__(self, config: Dict[str, Any] = None):
        """Инициализация контроллера"""
        self.config = config or self._load_default_config()
        self.state = RecordingState.IDLE
        self.current_session_id = None
        self.current_topic = "Без темы"
        self.recording_start_time = None
        self.recording_process = None

        # Инициализация компонентов
        self.mqtt_client = self._init_mqtt_client()
        self.event_logger = EventLogger(self.config.get("log_dir", "./logs"))
        self.recording_manager = RecordingManager(self.config)

        # Подписка на топики
        self._setup_mqtt_subscriptions()

        logger.info("MQTT Recording Controller инициализирован")

    def _load_default_config(self) -> Dict[str, Any]:
        """Загрузка конфигурации по умолчанию"""
        return {
            "mqtt": {
                "broker": os.getenv("MQTT_BROKER", "localhost"),
                "port": int(os.getenv("MQTT_PORT", 1883)),
                "username": os.getenv("MQTT_USERNAME", ""),
                "password": os.getenv("MQTT_PASSWORD", ""),
                "keepalive": 60,
                "client_id": f"recording_controller_{int(time.time())}",
            },
            "recording": {
                "command": os.getenv(
                    "RECORDING_COMMAND", "simplescreenrecorder --start-recording"
                ),
                "stop_command": os.getenv(
                    "STOP_COMMAND", "simplescreenrecorder --stop-recording"
                ),
                "output_dir": os.getenv("OUTPUT_DIR", "./recordings"),
                "auto_split_topics": True,
            },
            "topics": {
                "status": "recording/status",
                "events": "recording/events",
                "led_recording": "device/led/recording",
                "led_session": "device/led/session",
                "button_recording": "device/button/recording",
                "button_recording_state": "device/button/recording/state",
                "button_onair": "device/button/onair",
                "control_start": "control/recording/start",
                "control_stop": "control/recording/stop",
                "control_topic": "control/topic/change",
            },
            "log_dir": os.getenv("LOG_DIR", "./logs"),
        }

    def _init_mqtt_client(self) -> mqtt.Client:
        """Инициализация MQTT клиента"""
        client = mqtt.Client(
            client_id=self.config["mqtt"]["client_id"], protocol=mqtt.MQTTv5
        )

        # Настройка callbacks
        client.on_connect = self._on_mqtt_connect
        client.on_disconnect = self._on_mqtt_disconnect
        client.on_message = self._on_mqtt_message

        # Аутентификация
        if self.config["mqtt"]["username"]:
            client.username_pw_set(
                self.config["mqtt"]["username"], self.config["mqtt"]["password"]
            )

        return client

    def _setup_mqtt_subscriptions(self):
        """Настройка подписок на MQTT топики"""
        topics = self.config["topics"]
        self.subscriptions = [
            (topics["button_recording"], 0),
            (topics["button_recording_state"], 0),
            (topics["button_onair"], 0),
            (topics["control_start"], 0),
            (topics["control_stop"], 0),
            (topics["control_topic"], 0),
        ]

    def _on_mqtt_connect(self, client, userdata, flags, rc, properties=None):
        """Callback при подключении к MQTT брокеру"""
        if rc == 0:
            logger.info("Успешно подключен к MQTT брокеру")

            # Подписка на топики
            for topic, qos in self.subscriptions:
                client.subscribe(topic, qos=qos)
                logger.debug(f"Подписан на топик: {topic}")

            # Публикация статуса
            self._publish_status()
        else:
            logger.error(f"Ошибка подключения к MQTT: {rc}")

    def _on_mqtt_disconnect(self, client, userdata, rc, properties=None):
        """Callback при отключении от MQTT брокера"""
        if rc != 0:
            logger.warning(f"Неожиданное отключение от MQTT: {rc}")
        else:
            logger.info("Отключен от MQTT брокера")

    def _on_mqtt_message(self, client, userdata, msg):
        """Callback при получении MQTT сообщения"""
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            logger.debug(f"Получено сообщение: {msg.topic} -> {payload}")

            # Обработка сообщений по топикам
            self._handle_mqtt_message(msg.topic, payload)

        except json.JSONDecodeError:
            logger.error(f"Неверный JSON в сообщении: {msg.payload}")
        except Exception as e:
            logger.error(f"Ошибка обработки сообщения: {e}")

    def _handle_mqtt_message(self, topic: str, payload: Dict[str, Any]):
        """Обработка входящих MQTT сообщений"""
        topics = self.config["topics"]

        if topic == topics["button_recording"]:
            self._handle_button_recording(payload)
        elif topic == topics["button_recording_state"]:
            self._handle_button_state(payload)
        elif topic == topics["button_onair"]:
            self._handle_onair_button(payload)
        elif topic == topics["control_start"]:
            self.start_recording(payload.get("topic", "Новая запись"))
        elif topic == topics["control_stop"]:
            self.stop_recording()
        elif topic == topics["control_topic"]:
            self.change_topic(payload.get("topic", "Новая тема"))

    def _handle_button_recording(self, payload: Dict[str, Any]):
        """Обработка нажатия кнопки записи"""
        action = payload.get("action", "")

        if action == "pressed":
            logger.info("Кнопка записи нажата")
            self._publish_led_state("recording", True)

            if self.state == RecordingState.IDLE:
                self.start_recording()
            elif self.state == RecordingState.RECORDING:
                self.pause_recording()
            elif self.state == RecordingState.PAUSED:
                self.resume_recording()

        elif action == "released":
            logger.info("Кнопка записи отжата")
            self._publish_led_state("recording", False)

            if self.state == RecordingState.RECORDING:
                self.stop_recording()

    def _handle_button_state(self, payload: Dict[str, Any]):
        """Обработка состояния кнопки"""
        state = payload.get("state", "")

        if state == "pressed":
            logger.debug("Кнопка записи: нажата")
        elif state == "released":
            logger.debug("Кнопка записи: отжата")

    def _handle_onair_button(self, payload: Dict[str, Any]):
        """Обработка кнопки on-air"""
        action = payload.get("action", "")

        if action == "pressed":
            logger.info("Кнопка on-air нажата для смены состояния")
            self._publish_led_state("session", True)

            # Переключение состояния записи
            if self.state == RecordingState.IDLE:
                self.start_recording()
            elif self.state == RecordingState.RECORDING:
                self.pause_recording()
            elif self.state == RecordingState.PAUSED:
                self.resume_recording()

            # Мигание светодиодом сессии
            threading.Timer(
                0.5, lambda: self._publish_led_state("session", False)
            ).start()

    def start_recording(self, topic: str = None):
        """Начало записи"""
        if self.state == RecordingState.RECORDING:
            logger.warning("Запись уже активна")
            return

        if topic:
            self.current_topic = topic

        # Генерация ID сессии
        self.current_session_id = f"session_{int(time.time())}"
        self.recording_start_time = self._get_precise_timestamp()

        try:
            # Запуск записи экрана
            self.recording_process = self.recording_manager.start_recording(
                self.current_session_id, self.current_topic
            )

            # Обновление состояния
            self.state = RecordingState.RECORDING

            # Логирование события
            event_data = {
                "session_id": self.current_session_id,
                "topic": self.current_topic,
                "start_time": self.recording_start_time,
            }
            self.event_logger.log_event(EventType.RECORDING_STARTED, event_data)

            # Публикация статуса
            self._publish_status()
            self._publish_led_state("recording", True)

            logger.info(f"Начата запись: {self.current_topic}")

        except Exception as e:
            logger.error(f"Ошибка запуска записи: {e}")
            self._publish_error(f"Ошибка запуска записи: {str(e)}")

    def pause_recording(self):
        """Пауза записи"""
        if self.state != RecordingState.RECORDING:
            logger.warning("Невозможно поставить на паузу: запись не активна")
            return

        try:
            # Пауза записи
            self.recording_manager.pause_recording()

            # Обновление состояния
            self.state = RecordingState.PAUSED

            # Логирование события
            event_data = {
                "session_id": self.current_session_id,
                "pause_time": self._get_precise_timestamp(),
            }
            self.event_logger.log_event(EventType.RECORDING_PAUSED, event_data)

            # Публикация статуса
            self._publish_status()
            self._publish_led_state("recording", False)

            logger.info("Запись поставлена на паузу")

        except Exception as e:
            logger.error(f"Ошибка паузы записи: {e}")
            self._publish_error(f"Ошибка паузы записи: {str(e)}")

    def resume_recording(self):
        """Возобновление записи после паузы"""
        if self.state != RecordingState.PAUSED:
            logger.warning("Невозможно возобновить: запись не на паузе")
            return

        try:
            # Возобновление записи
            self.recording_manager.resume_recording()

            # Обновление состояния
            self.state = RecordingState.RECORDING

            # Логирование события
            event_data = {
                "session_id": self.current_session_id,
                "resume_time": self._get_precise_timestamp(),
            }
            self.event_logger.log_event(EventType.RECORDING_RESUMED, event_data)

            # Публикация статуса
            self._publish_status()
            self._publish_led_state("recording", True)

            logger.info("Запись возобновлена")

        except Exception as e:
            logger.error(f"Ошибка возобновления записи: {e}")
            self._publish_error(f"Ошибка возобновления записи: {str(e)}")

    def stop_recording(self):
        """Остановка записи"""
        if self.state == RecordingState.IDLE:
            logger.warning("Невозможно остановить: запись не активна")
            return

        try:
            # Остановка записи
            self.recording_manager.stop_recording()

            # Логирование события
            event_data = {
                "session_id": self.current_session_id,
                "stop_time": self._get_precise_timestamp(),
                "duration": self._calculate_duration(),
            }
            self.event_logger.log_event(EventType.RECORDING_STOPPED, event_data)

            # Обновление состояния
            self.state = RecordingState.IDLE
            self.current_session_id = None
            self.recording_start_time = None

            # Публикация статуса
            self._publish_status()
            self._publish_led_state("recording", False)

            logger.info("Запись остановлена")

        except Exception as e:
            logger.error(f"Ошибка остановки записи: {e}")
            self._publish_error(f"Ошибка остановки записи: {str(e)}")

    def change_topic(self, new_topic: str):
        """Смена темы во время записи"""
        if not new_topic:
            logger.warning("Не указана новая тема")
            return

        old_topic = self.current_topic
        self.current_topic = new_topic

        # Логирование события
        event_data = {
            "session_id": self.current_session_id,
            "old_topic": old_topic,
            "new_topic": new_topic,
            "change_time": self._get_precise_timestamp(),
        }
        self.event_logger.log_event(EventType.TOPIC_CHANGED, event_data)

        # Мигание светодиодом сессии
        self._publish_led_state("session", True)
        threading.Timer(0.3, lambda: self._publish_led_state("session", False)).start()

        # Если включено авторазделение по темам
        if (
            self.config["recording"]["auto_split_topics"]
            and self.state == RecordingState.RECORDING
        ):
            self.recording_manager.split_recording_by_topic(new_topic)

        logger.info(f"Тема изменена: {old_topic} -> {new_topic}")

    def _publish_status(self):
        """Публикация текущего статуса"""
        status = {
            "timestamp": self._get_precise_timestamp(),
            "state": self.state.value,
            "session_id": self.current_session_id,
            "topic": self.current_topic,
            "recording_time": self._calculate_duration()
            if self.recording_start_time
            else 0,
        }

        self.mqtt_client.publish(
            self.config["topics"]["status"], json.dumps(status), qos=1, retain=True
        )

    def _publish_led_state(self, led_type: str, state: bool):
        """Публикация состояния светодиода"""
        topic = self.config["topics"][f"led_{led_type}"]
        message = {
            "timestamp": self._get_precise_timestamp(),
            "led": led_type,
            "state": "on" if state else "off",
        }

        self.mqtt_client.publish(topic, json.dumps(message), qos=1, retain=True)

    def _publish_error(self, error_message: str):
        """Публикация ошибки"""
        error_event = {
            "timestamp": self._get_precise_timestamp(),
            "event": EventType.ERROR.value,
            "error": error_message,
        }

        self.mqtt_client.publish(
            self.config["topics"]["events"], json.dumps(error_event), qos=1
        )

    def _get_precise_timestamp(self) -> str:
        """Получение точной временной метки (1/10 секунды)"""
        now = datetime.now()
        # Округление до 1/10 секунды
        microsecond = (now.microsecond // 100000) * 100000
        return now.replace(microsecond=microsecond).isoformat()

    def _calculate_duration(self) -> float:
        """Расчет длительности записи"""
        if not self.recording_start_time:
            return 0.0

        start = datetime.fromisoformat(self.recording_start_time)
        now = datetime
