#!/usr/bin/env python3
"""
Базовые тесты для MQTT Recording Controller
"""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# Добавляем путь к модулям
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mqtt_recording_controller import (
    MQTTRecordingController,
    RecordingState,
    EventType
)
from event_logger import EventLogger, LogFormat
from recording_manager import RecordingManager


class TestEventLogger(unittest.TestCase):
    """Тесты для логгера событий"""

    def setUp(self):
        """Настройка тестового окружения"""
        self.temp_dir = tempfile.mkdtemp()
        self.logger = EventLogger(log_dir=self.temp_dir)

    def tearDown(self):
        """Очистка после тестов"""
        import shutil
        shutil.rmtree(self.temp_dir)

    def test_log_event_jsonl(self):
        """Тест логирования в JSONL формат"""
        # Логируем событие
        test_data = {"test": "data", "value": 123}
        self.logger.log_event(
            event_type="test_event",
            data=test_data,
            session_id="test_session",
            topic="Test Topic"
        )

        # Проверяем, что файл создан
        jsonl_file = Path(self.temp_dir) / "recording_events.jsonl"
        self.assertTrue(jsonl_file.exists())

        # Читаем и проверяем содержимое
        with open(jsonl_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        self.assertEqual(len(lines), 1)

        event = json.loads(lines[0])
        self.assertEqual(event["event"], "test_event")
        self.assertEqual(event["session_id"], "test_session")
        self.assertEqual(event["topic"], "Test Topic")
        self.assertEqual(event["data"], test_data)
        self.assertIn("timestamp", event)
        self.assertIn("description", event)

    def test_get_events(self):
        """Тест получения событий"""
        # Добавляем несколько событий
        for i in range(5):
            self.logger.log_event(
                event_type=f"event_{i}",
                data={"index": i},
                session_id="session_1"
            )

        # Получаем все события
        events = self.logger.get_events()
        self.assertEqual(len(events), 5)

        # Проверяем порядок (новые первыми)
        self.assertEqual(events[0]["event"], "event_4")
        self.assertEqual(events[-1]["event"], "event_0")

    def test_get_session_events(self):
        """Тест получения событий конкретной сессии"""
        # События для разных сессий
        self.logger.log_event("start", {}, session_id="session_a")
        self.logger.log_event("middle", {}, session_id="session_b")
        self.logger.log_event("end", {}, session_id="session_a")

        # Получаем события session_a
        session_events = self.logger.get_session_events("session_a")
        self.assertEqual(len(session_events), 2)

        # Проверяем порядок (старые первыми)
        self.assertEqual(session_events[0]["event"], "start")
        self.assertEqual(session_events[1]["event"], "end")

    def test_statistics(self):
        """Тест статистики"""
        # Добавляем события разных типов
        events_data = [
            ("start", "session_1"),
            ("stop", "session_1"),
            ("start", "session_2"),
            ("pause", "session_2"),
            ("resume", "session_2"),
        ]

        for event_type, session_id in events_data:
            self.logger.log_event(event_type, {}, session_id=session_id)

        stats = self.logger.get_statistics()

        self.assertEqual(stats["total_events"], 5)
        self.assertEqual(stats["sessions"], 2)
        self.assertIn("start", stats["by_type"])
        self.assertIn("stop", stats["by_type"])
        self.assertIn("pause", stats["by_type"])
        self.assertIn("resume", stats["by_type"])

        # Проверяем счетчики
        self.assertEqual(stats["by_type"]["start"], 2)
        self.assertEqual(stats["by_type"]["stop"], 1)
        self.assertEqual(stats["by_type"]["pause"], 1)
        self.assertEqual(stats["by_type"]["resume"], 1)


class TestRecordingManager(unittest.TestCase):
    """Тесты для менеджера записи"""

    def setUp(self):
        """Настройка тестового окружения"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = {
            "recording": {
                "command": "echo 'Test recording'",
                "stop_command": "echo 'Stop recording'",
                "output_dir": self.temp_dir,
                "auto_split_topics": True
            }
        }

        # Мокаем subprocess.Popen
        self.popen_patcher = patch('subprocess.Popen')
        self.mock_popen = self.popen_patcher.start()
        self.mock_process = MagicMock()
        self.mock_process.poll.return_value = None
        self.mock_process.communicate.return_value = ("", "")
        self.mock_popen.return_value = self.mock_process

    def tearDown(self):
        """Очистка после тестов"""
        import shutil
        shutil.rmtree(self.temp_dir)
        self.popen_patcher.stop()

    def test_initialization(self):
        """Тест инициализации менеджера"""
        manager = RecordingManager(self.config)

        self.assertFalse(manager.is_recording)
        self.assertFalse(manager.is_paused)
        self.assertIsNone(manager.current_output_file)
        self.assertEqual(len(manager.topic_history), 0)

        # Проверяем создание директории
        output_dir = Path(self.temp_dir)
        self.assertTrue(output_dir.exists())

    def test_start_recording(self):
        """Тест запуска записи"""
        manager = RecordingManager(self.config)

        # Запускаем запись
        process = manager.start_recording("test_session", "Test Topic")

        self.assertTrue(manager.is_recording)
        self.assertFalse(manager.is_paused)
        self.assertIsNotNone(manager.current_output_file)
        self.assertEqual(len(manager.topic_history), 1)

        # Проверяем историю тем
        history_entry = manager.topic_history[0]
        self.assertEqual(history_entry["session_id"], "test_session")
        self.assertEqual(history_entry["topic"], "Test Topic")
        self.assertIn("test_session", str(manager.current_output_file))
        self.assertIn("Test_Topic", str(manager.current_output_file))

        # Проверяем вызов команды
        self.mock_popen.assert_called_once()

    def test_stop_recording(self):
        """Тест остановки записи"""
        manager = RecordingManager(self.config)

        # Запускаем и останавливаем запись
        manager.start_recording("test_session", "Test Topic")
        manager.stop_recording()

        self.assertFalse(manager.is_recording)
        self.assertFalse(manager.is_paused)

        # Проверяем вызов команды остановки
        # (В реальном коде здесь будет subprocess.run)

    def test_sanitize_filename(self):
        """Тест очистки имени файла"""
        manager = RecordingManager(self.config)

        test_cases = [
            ("Test: File/Name?", "Test_ File_Name_"),
            ("Very Long " * 20, "Very Long " * 10 + "Very L"),
            ("Normal File Name", "Normal File Name"),
            ("File<with>special:chars", "File_with_special_chars"),
        ]

        for input_name, expected in test_cases:
            result = manager._sanitize_filename(input_name)
            self.assertEqual(result, expected)

    def test_get_recording_info(self):
        """Тест получения информации о записи"""
        manager = RecordingManager(self.config)

        # Информация без записи
        info = manager.get_recording_info()
        self.assertFalse(info["is_recording"])
        self.assertFalse(info["is_paused"])
        self.assertIsNone(info["current_file"])
        self.assertEqual(len(info["topic_history"]), 0)

        # Информация с записью
        manager.start_recording("test_session", "Test Topic")
        info = manager.get_recording_info()

        self.assertTrue(info["is_recording"])
        self.assertFalse(info["is_paused"])
        self.assertIsNotNone(info["current_file"])
        self.assertEqual(len(info["topic_history"]), 1)


class TestMQTTRecordingController(unittest.TestCase):
    """Тесты для MQTT контроллера"""

    def setUp(self):
        """Настройка тестового окружения"""
        self.temp_dir = tempfile.mkdtemp()

        # Конфигурация для тестов
        self.config = {
            "mqtt": {
                "broker": "localhost",
                "port": 1883,
                "username": "",
                "password": "",
                "keepalive": 60,
                "client_id": "test_client"
            },
            "recording": {
                "command": "echo 'Test recording'",
                "stop_command": "echo 'Stop recording'",
                "output_dir": self.temp_dir,
                "auto_split_topics": True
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
            "log_dir": self.temp_dir
        }

        # Мокаем MQTT клиент и другие зависимости
        self.mqtt_patcher = patch('paho.mqtt.client.Client')
        self.mock_mqtt = self.mqtt_patcher.start()
        self.mock_mqtt_instance = MagicMock()
        self.mock_mqtt.return_value = self.mock_mqtt_instance

        # Мокаем RecordingManager
        self.manager_patcher = patch('recording_manager.RecordingManager')
        self.mock_manager = self.manager_patcher.start()
        self.mock_manager_instance = MagicMock()
        self.mock_manager.return_value = self.mock_manager_instance

    def tearDown(self):
        """Очистка после тестов"""
        import shutil
        shutil.rmtree(self.temp_dir)
        self.mqtt_patcher.stop()
        self.manager_patcher.stop()

    def test_initialization(self):
        """Тест инициализации контроллера"""
        controller = MQTTRecordingController(self.config)

        self.assertEqual(controller.state, RecordingState.IDLE)
        self.assertIsNone(controller.current_session_id)
        self.assertIsNone(controller.recording_start_time)
        self.assertEqual(controller.current_topic, "Без темы")

        # Проверяем инициализацию компонентов
        self.assertIsNotNone(controller.mqtt_client)
        self.assertIsNotNone(controller.event_logger)
        self.assertIsNotNone(controller.recording_manager)

    def test_start_recording(self):
        """Тест начала записи"""
        controller = MQTTRecordingController(self.config)

        # Начинаем запись
        controller.start_recording("Test Topic")

        # Проверяем состояние
        self.assertEqual(controller.state, RecordingState.RECORDING)
        self.assertIsNotNone(controller.current_session_id)
        self.assertIsNotNone(controller.recording_start_time)
        self.assertEqual(controller.current_topic, "Test Topic")

        # Проверяем вызовы
        controller.recording_manager.start_recording.assert_called_once()
        controller.mqtt_client.publish.assert_called()

    def test_stop_recording(self):
        """Тест остановки записи"""
        controller = MQTTRecordingController(self.config)

        # Начинаем и останавливаем запись
        controller.start_recording("Test Topic")
        controller.stop_recording()

        # Проверяем состояние
        self.assertEqual(controller.state, RecordingState.IDLE)
        self.assertIsNone(controller.current_session_id)
        self.assertIsNone(controller.recording_start_time)

        # Проверяем вызовы
        controller.recording_manager.stop_recording.assert_called_once()
        controller.mqtt_client.publish.assert_called()

    def test_pause_and_resume(self):
        """Тест паузы и возобновления записи"""
        controller = MQTTRecordingController(self.config)

        # Начинаем запись
        controller.start_recording("Test Topic")
        self.assertEqual(controller.state, RecordingState.RECORDING)

        # Ставим на паузу
        controller.pause_recording()
        self.assertEqual(controller.state, RecordingState.PAUSED)

        # Возобновляем
        controller.resume_recording()
        self.assertEqual(controller.state, RecordingState.RECORDING)

        # Проверяем вызовы
        controller.recording_manager.pause_recording.assert_called_once()
        controller.recording_manager.resume_recording.assert_called_once()

    def test_change_topic(self):
        """Тест смены темы"""
        controller = MQTTRecordingController(self.config)

        # Начинаем запись
        controller.start_recording("Initial Topic")
        self.assertEqual(controller.current_topic, "Initial Topic")

        # Меняем тему
        controller.change_topic("New Topic")
        self.assertEqual(controller.current_topic, "New Topic")

        # Проверяем вызовы
        controller.mqtt_client.publish.assert_called()

        # Проверяем авторазделение
        if controller.config["recording"]["auto_split_topics"]:
            controller.recording_manager.split_recording_by_topic.assert_called_with("New Topic")

    def test_handle_button_recording(self):
        """Тест обработки нажатия кнопки записи"""
        controller = MQTTRecordingController(self.config)

        # Тестируем разные состояния

        # 1. Нажатие в состоянии IDLE -> начало записи
        payload = {"action": "pressed"}
        controller._handle_button_recording(payload)
        self.assertEqual(controller.state, RecordingState.RECORDING)

        # 2. Нажатие в состоянии RECORDING -> пауза
        payload = {"action": "pressed"}
        controller._handle_button_recording(payload)
        self.assertEqual(controller.state, RecordingState.PAUSED)

        # 3. Нажатие в состоянии PAUSED -> возобновление
        payload = {"action": "pressed"}
        controller._handle_button_recording(payload)
        self.assertEqual(controller.state, RecordingState.RECORDING)

        # 4. Отжатие в состоянии RECORDING -> остановка
        payload = {"action": "released"}
        controller._handle_button_recording(payload)
        self.assertEqual(controller.state, RecordingState.IDLE)

    def test_precise_timestamp(self):
        """Тест точной временной метки"""
        controller = MQTTRecordingController(self.config)

        timestamp = controller._get_precise_timestamp()

        # Проверяем формат ISO
        self.assertIn("T", timestamp)
        self.assertIn(":", timestamp)

        # Проверяем округление до 1/10 секунды
        # (микросекунды должны быть кратны 100000)
        if "." in timestamp:
            microsecond_part = timestamp.split(".")[1]
            if len(microsecond_part) >= 6:
                microseconds = int(microsecond_part[:6])
                self.assertEqual(microseconds % 100000, 0)


class TestIntegration(unittest.TestCase):
    """Интеграционные тесты"""

    def test_end_to_end_workflow(self):
        """Тест полного рабочего процесса"""
        # Создаем временные директории
        temp_dir = tempfile.mkdtemp()
        logs_dir = Path(temp_dir) / "logs"
        recordings_dir = Path(temp_dir) / "recordings"
        logs_dir.mkdir()
        recordings_dir.mkdir()

        try:
            # Создаем логгер
            logger = EventLogger(log_dir=str(logs_dir))

            # Симулируем сессию записи
            session_id = "test_session_001"

            # 1. Начало записи
            logger.log_event(
                EventType.RECORDING_STARTED.value,
                {"start_time": "2024-01-15T10:00:00.0"},
                session_id=session_id,
                topic="Введение"
            )

            # 2. Смена темы
            logger.log_event(
                EventType.TOPIC_CHANGED.value,
                {
                    "old_topic": "Введение",
                    "new_topic": "Основная часть",
                    "change_time": "2024-01-15T10:15:00.0"
                },
                session_id=session_id,
                topic="Основная часть"
            )

            # 3. Пауза
            logger.log_event(
                EventType.RECORDING_PAUSED.value,
                {"pause_time": "2024-01-15T10:30:00.0"},
                session_id=session_id
            )

            # 4. Возобновление
            logger.log_event(
                EventType.RECORDING_RESUMED.value,
                {"resume_time": "2024-01-15T10:35:00.0"},
                session_id=session_id
            )

            # 5.
