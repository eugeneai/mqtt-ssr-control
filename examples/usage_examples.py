#!/usr/bin/env python3
"""
Примеры использования MQTT Recording Controller
Различные сценарии работы с системой управления записью
"""

import json
import time
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt


class UsageExamples:
    """Класс с примерами использования системы"""

    def __init__(self, broker="localhost", port=1883):
        """Инициализация MQTT клиента"""
        self.client = mqtt.Client(client_id="usage_examples", protocol=mqtt.MQTTv5)
        self.client.connect(broker, port, 60)
        self.client.loop_start()

    def _get_timestamp(self):
        """Получение временной метки с точностью до 1/10 секунды"""
        now = datetime.now()
        microsecond = (now.microsecond // 100000) * 100000
        return now.replace(microsecond=microsecond).isoformat()

    def example_1_basic_recording(self):
        """Пример 1: Базовая запись лекции"""
        print("\n" + "=" * 60)
        print("Пример 1: Базовая запись лекции")
        print("=" * 60)

        # 1. Начало записи
        start_message = {
            "timestamp": self._get_timestamp(),
            "command": "start_recording",
            "topic": "Лекция по математике: Введение в анализ",
            "description": "Первая лекция курса"
        }

        print("1. Отправка команды начала записи...")
        self.client.publish("control/recording/start", json.dumps(start_message), qos=1)
        time.sleep(2)

        # 2. Смена темы во время записи
        topic_change_message = {
            "timestamp": self._get_timestamp(),
            "command": "change_topic",
            "new_topic": "Пределы и непрерывность функций",
            "description": "Переход к следующей теме"
        }

        print("2. Смена темы во время записи...")
        self.client.publish("control/topic/change", json.dumps(topic_change_message), qos=1)
        time.sleep(2)

        # 3. Остановка записи
        stop_message = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "description": "Конец лекции"
        }

        print("3. Остановка записи...")
        self.client.publish("control/recording/stop", json.dumps(stop_message), qos=1)

        print("\n✅ Базовая запись завершена")
        print("   Проверьте файлы в директории recordings/")
        print("   Проверьте журнал событий в logs/recording_events.jsonl")

    def example_2_interactive_lecture(self):
        """Пример 2: Интерактивная лекция с паузами"""
        print("\n" + "=" * 60)
        print("Пример 2: Интерактивная лекция с паузами")
        print("=" * 60)

        # Эмуляция устройства с кнопками
        device_id = "lecture_mic_001"

        print("Сценарий:")
        print("1. Начало лекции")
        print("2. Пауза для вопросов")
        print("3. Возобновление")
        print("4. Смена темы")
        print("5. Окончание лекции")

        input("\nНажмите Enter для начала симуляции...")

        # 1. Нажатие кнопки записи (начало)
        button_press = {
            "timestamp": self._get_timestamp(),
            "action": "pressed",
            "button": "recording",
            "device_id": device_id
        }

        print("\n1. 🟢 Нажатие кнопки записи...")
        self.client.publish("device/button/recording", json.dumps(button_press), qos=1)
        time.sleep(1)

        # 2. Пауза для вопросов (нажатие кнопки во время записи)
        print("2. ⏸️  Пауза для вопросов студентов...")
        self.client.publish("device/button/recording", json.dumps(button_press), qos=1)
        time.sleep(3)

        # 3. Возобновление записи
        print("3. ▶️  Возобновление лекции...")
        self.client.publish("device/button/recording", json.dumps(button_press), qos=1)
        time.sleep(2)

        # 4. Смена темы через кнопку On-Air
        onair_press = {
            "timestamp": self._get_timestamp(),
            "action": "pressed",
            "button": "onair",
            "device_id": device_id
        }

        print("4. 🔄 Смена темы (кнопка On-Air)...")
        self.client.publish("device/button/onair", json.dumps(onair_press), qos=1)
        time.sleep(1)

        # Команда смены темы
        topic_change = {
            "timestamp": self._get_timestamp(),
            "command": "change_topic",
            "new_topic": "Практические примеры и задачи",
            "description": "Переход к практической части"
        }

        self.client.publish("control/topic/change", json.dumps(topic_change), qos=1)
        time.sleep(2)

        # 5. Остановка записи (отжатие кнопки)
        button_release = {
            "timestamp": self._get_timestamp(),
            "action": "released",
            "button": "recording",
            "device_id": device_id
        }

        print("5. 🔴 Остановка записи (отжатие кнопки)...")
        self.client.publish("device/button/recording", json.dumps(button_release), qos=1)

        print("\n✅ Интерактивная лекция завершена")
        print("   В журнале должны быть события:")
        print("   - recording_started")
        print("   - recording_paused")
        print("   - recording_resumed")
        print("   - topic_changed")
        print("   - recording_stopped")

    def example_3_multi_session_recording(self):
        """Пример 3: Запись нескольких сессий"""
        print("\n" + "=" * 60)
        print("Пример 3: Запись нескольких сессий")
        print("=" * 60)

        sessions = [
            {
                "topic": "Утренняя сессия: Алгебра",
                "duration": 3,
                "description": "Первая сессия дня"
            },
            {
                "topic": "Дневная сессия: Геометрия",
                "duration": 4,
                "description": "Вторая сессия после перерыва"
            },
            {
                "topic": "Вечерняя сессия: Тригонометрия",
                "duration": 2,
                "description": "Финальная сессия"
            }
        ]

        for i, session in enumerate(sessions, 1):
            print(f"\nСессия {i}/{len(sessions)}: {session['topic']}")

            # Начало сессии
            start_msg = {
                "timestamp": self._get_timestamp(),
                "command": "start_recording",
                "topic": session["topic"],
                "description": session["description"]
            }

            print(f"  🟢 Начало записи ({session['duration']} сек)...")
            self.client.publish("control/recording/start", json.dumps(start_msg), qos=1)
            time.sleep(session["duration"])

            # Остановка сессии (кроме последней)
            if i < len(sessions):
                stop_msg = {
                    "timestamp": self._get_timestamp(),
                    "command": "stop_recording",
                    "description": f"Конец сессии {i}"
                }

                print(f"  🔴 Остановка записи...")
                self.client.publish("control/recording/stop", json.dumps(stop_msg), qos=1)
                time.sleep(1)  # Пауза между сессиями

        # Финальная остановка
        final_stop = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "description": "Конец всех сессий"
        }

        print("\n  🔴 Финальная остановка записи...")
        self.client.publish("control/recording/stop", json.dumps(final_stop), qos=1)

        print("\n✅ Все сессии записаны")
        print(f"   Должно быть создано {len(sessions)} файлов в recordings/")

    def example_4_error_handling(self):
        """Пример 4: Обработка ошибок и уведомления"""
        print("\n" + "=" * 60)
        print("Пример 4: Обработка ошибок и уведомления")
        print("=" * 60)

        print("Сценарии ошибок:")
        print("1. Попытка остановить неактивную запись")
        print("2. Попытка сменить тему без активной записи")
        print("3. Неверный формат сообщения")

        input("\nНажмите Enter для демонстрации...")

        # 1. Остановка неактивной записи
        print("\n1. Попытка остановить неактивную запись...")
        stop_msg = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "description": "Тест ошибки"
        }
        self.client.publish("control/recording/stop", json.dumps(stop_msg), qos=1)
        time.sleep(1)

        # 2. Смена темы без активной записи
        print("2. Попытка сменить тему без активной записи...")
        topic_msg = {
            "timestamp": self._get_timestamp(),
            "command": "change_topic",
            "new_topic": "Тестовая тема"
        }
        self.client.publish("control/topic/change", json.dumps(topic_msg), qos=1)
        time.sleep(1)

        # 3. Неверный формат сообщения
        print("3. Отправка неверного формата сообщения...")
        self.client.publish("control/recording/start", "НЕВЕРНЫЙ_JSON", qos=1)
        time.sleep(1)

        print("\n✅ Тесты ошибок завершены")
        print("   Проверьте логи на наличие сообщений об ошибках")

    def example_5_integration_with_external_tools(self):
        """Пример 5: Интеграция с внешними инструментами"""
        print("\n" + "=" * 60)
        print("Пример 5: Интеграция с внешними инструментами")
        print("=" * 60)

        print("Возможности интеграции:")
        print("1. Экспорт маркеров в Kdenlive")
        print("2. Интеграция с системой уведомлений")
        print("3. Автоматическая обработка записей")

        # 1. Создание тестовой записи с маркерами
        print("\n1. Создание тестовой записи с маркерами...")

        # Запуск записи
        start_msg = {
            "timestamp": self._get_timestamp(),
            "command": "start_recording",
            "topic": "Тест интеграции",
            "description": "Запись для теста интеграции"
        }
        self.client.publish("control/recording/start", json.dumps(start_msg), qos=1)
        time.sleep(2)

        # Добавление нескольких маркеров
        markers = [
            "Введение",
            "Основная часть",
            "Примеры",
            "Заключение"
        ]

        for i, marker in enumerate(markers):
            topic_msg = {
                "timestamp": self._get_timestamp(),
                "command": "change_topic",
                "new_topic": marker,
                "description": f"Маркер {i+1}: {marker}"
            }
            print(f"  Добавлен маркер: {marker}")
            self.client.publish("control/topic/change", json.dumps(topic_msg), qos=1)
            time.sleep(1)

        # Остановка записи
        stop_msg = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "description": "Конец теста интеграции"
        }
        self.client.publish("control/recording/stop", json.dumps(stop_msg), qos=1)

        print("\n✅ Тест интеграции завершен")
        print("   Проверьте файл logs/kdenlive_markers.xml")
        print("   Файл содержит маркеры для импорта в Kdenlive")

    def example_6_monitoring_and_analytics(self):
        """Пример 6: Мониторинг и аналитика"""
        print("\n" + "=" * 60)
        print("Пример 6: Мониторинг и аналитика")
        print("=" * 60)

        print("Мониторинг в реальном времени:")

        # Подписка на топики статуса
        def on_message(client, userdata, msg):
            try:
                data = json.loads(msg.payload.decode())
                if msg.topic == "recording/status":
                    print(f"\n📊 Статус системы:")
                    print(f"   Состояние: {data.get('state', 'N/A')}")
                    print(f"   Тема: {data.get('topic', 'N/A')}")
                    print(f"   Длительность: {data.get('recording_time', 0):.1f} сек")
                elif msg.topic == "recording/events":
                    print(f"\n📝 Событие: {data.get('event', 'N/A')}")
                    print(f"   Описание: {data.get('description', 'N/A')}")
            except:
                pass

        # Установка обработчика
        original_callback = self.client.on_message
        self.client.on_message = on_message

        # Подписка на топики
        self.client.subscribe("recording/status", qos=1)
        self.client.subscribe("recording/events", qos=1)

        print("\nЗапуск тестовой записи для мониторинга...")

        # Тестовая запись
        start_msg = {
            "timestamp": self._get_timestamp(),
            "command": "start_recording",
            "topic": "Тест мониторинга",
            "description": "Запись для теста мониторинга"
        }
        self.client.publish("control/recording/start", json.dumps(start_msg), qos=1)

        # Ждем и меняем тему
        time.sleep(3)
        topic_msg = {
            "timestamp": self._get_timestamp(),
            "command": "change_topic",
            "new_topic": "Анализ данных мониторинга"
        }
        self.client.publish("control/topic/change", json.dumps(topic_msg), qos=1)

        # Ждем и останавливаем
        time.sleep(2)
        stop_msg = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "description": "Конец теста мониторинга"
        }
        self.client.publish("control/recording/stop", json.dumps(stop_msg), qos=1)

        # Восстановление оригинального обработчика
        time.sleep(1)
        self.client.on_message = original_callback
        self.client.unsubscribe("recording/status")
        self.client.unsubscribe("recording/events")

        print("\n✅ Мониторинг завершен")
        print("   В реальном времени отображались:")
        print("   - Статус системы")
        print("   - События записи")

    def run_all_examples(self):
        """Запуск всех примеров"""
        print("🚀 Запуск всех примеров использования MQTT Recording Controller")
        print("=" * 80)

        examples = [
            ("Базовая запись лекции", self.example_1_basic_recording),
            ("Интерактивная лекция с паузами", self.example_2_interactive_lecture),
            ("Запись нескольких сессий", self.example_3_multi_session_recording),
            ("Обработка ошибок", self.example_4_error_handling),
            ("Интеграция с внешними инструментами", self.example_5_integration_with_external_tools),
            ("Мониторинг и аналитика", self.example_6_monitoring_and_analytics),
        ]

        for name, example_func in examples:
            input(f"\nНажмите Enter для запуска: {name}...")
            try:
                example_func()
                time.sleep(1)
            except KeyboardInterrupt:
                print("\n⏹️  Пример прерван пользователем")
                break
            except Exception as e:
                print(f"\n❌ Ошибка в примере: {e}")

        print("\n" + "=" * 80)
        print("🎉 Все примеры завершены!")
        print("\nСледующие шаги:")
        print("1. Проверьте директорию recordings/ - там должны быть файлы записей")
        print("2. Проверьте директорию logs/ - там должны быть журналы событий")
        print("3. Изучите файл docs/protocol.md для понимания протокола")
        print("4. Запустите систему: python run.py")
        print("5. Для тестирования: python examples/test_device.py --interactive")

    def cleanup(self):
        """Очистка ресурсов
