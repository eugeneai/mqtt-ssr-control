#!/usr/bin/env python3
"""
Пример устройства для тестирования MQTT Recording Controller
Эмулирует кнопки и светодиоды для управления записью
"""

import json
import logging
import random
import time
from datetime import datetime
from enum import Enum

import paho.mqtt.client as mqtt

# Настройка логирования
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class DeviceState(Enum):
    """Состояния устройства"""

    IDLE = "idle"
    RECORDING = "recording"
    PAUSED = "paused"


class TestDevice:
    """Тестовое устройство с кнопками и светодиодами"""

    def __init__(self, device_id="test_device_001", broker="localhost", port=1883):
        """Инициализация тестового устройства"""
        self.device_id = device_id
        self.state = DeviceState.IDLE
        self.led_recording = False
        self.led_session = False
        self.button_recording_pressed = False
        self.button_onair_pressed = False

        # Инициализация MQTT клиента
        self.mqtt_client = mqtt.Client(
            client_id=f"test_device_{device_id}", protocol=mqtt.MQTTv5
        )

        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_message = self._on_mqtt_message

        # Подключение к брокеру
        self.mqtt_client.connect(broker, port, 60)
        self.mqtt_client.loop_start()

        # Подписка на топики состояния
        self.mqtt_client.subscribe("recording/status", qos=1)
        self.mqtt_client.subscribe("device/led/recording", qos=1)
        self.mqtt_client.subscribe("device/led/session", qos=1)

        logger.info(f"Тестовое устройство {device_id} инициализировано")

    def _on_mqtt_connect(self, client, userdata, flags, rc, properties=None):
        """Callback при подключении к MQTT брокеру"""
        if rc == 0:
            logger.info("Успешно подключен к MQTT брокеру")
        else:
            logger.error(f"Ошибка подключения к MQTT: {rc}")

    def _on_mqtt_message(self, client, userdata, msg):
        """Callback при получении MQTT сообщения"""
        try:
            payload = json.loads(msg.payload.decode("utf-8"))

            if msg.topic == "recording/status":
                self._handle_status_message(payload)
            elif msg.topic == "device/led/recording":
                self._handle_led_message("recording", payload)
            elif msg.topic == "device/led/session":
                self._handle_led_message("session", payload)

        except json.JSONDecodeError:
            logger.error(f"Неверный JSON в сообщении: {msg.payload}")

    def _handle_status_message(self, payload):
        """Обработка сообщения со статусом"""
        state = payload.get("state", "")

        state_map = {
            "idle": DeviceState.IDLE,
            "recording": DeviceState.RECORDING,
            "paused": DeviceState.PAUSED,
            "stopped": DeviceState.IDLE,
        }

        if state in state_map:
            self.state = state_map[state]
            logger.info(f"Состояние устройства обновлено: {self.state.value}")

    def _handle_led_message(self, led_type, payload):
        """Обработка сообщения управления светодиодом"""
        state = payload.get("state", "off")

        if led_type == "recording":
            self.led_recording = state == "on"
            logger.info(f"Светодиод записи: {'ВКЛ' if self.led_recording else 'ВЫКЛ'}")
        elif led_type == "session":
            self.led_session = state == "on"
            logger.info(f"Светодиод сессии: {'ВКЛ' if self.led_session else 'ВЫКЛ'}")

    def _get_timestamp(self):
        """Получение временной метки"""
        now = datetime.now()
        # Округление до 1/10 секунды
        microsecond = (now.microsecond // 100000) * 100000
        return now.replace(microsecond=microsecond).isoformat()

    def press_recording_button(self):
        """Нажатие кнопки записи"""
        if self.button_recording_pressed:
            logger.warning("Кнопка записи уже нажата")
            return

        self.button_recording_pressed = True

        message = {
            "timestamp": self._get_timestamp(),
            "action": "pressed",
            "button": "recording",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("device/button/recording", json.dumps(message), qos=1)

        # Также публикуем состояние
        state_message = {
            "timestamp": self._get_timestamp(),
            "state": "pressed",
            "button": "recording",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish(
            "device/button/recording/state",
            json.dumps(state_message),
            qos=1,
            retain=True,
        )

        logger.info("Кнопка записи нажата")

    def release_recording_button(self):
        """Отжатие кнопки записи"""
        if not self.button_recording_pressed:
            logger.warning("Кнопка записи не нажата")
            return

        self.button_recording_pressed = False

        message = {
            "timestamp": self._get_timestamp(),
            "action": "released",
            "button": "recording",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("device/button/recording", json.dumps(message), qos=1)

        # Также публикуем состояние
        state_message = {
            "timestamp": self._get_timestamp(),
            "state": "released",
            "button": "recording",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish(
            "device/button/recording/state",
            json.dumps(state_message),
            qos=1,
            retain=True,
        )

        logger.info("Кнопка записи отжата")

    def press_onair_button(self):
        """Нажатие кнопки On-Air"""
        if self.button_onair_pressed:
            logger.warning("Кнопка On-Air уже нажата")
            return

        self.button_onair_pressed = True

        message = {
            "timestamp": self._get_timestamp(),
            "action": "pressed",
            "button": "onair",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("device/button/onair", json.dumps(message), qos=1)

        logger.info("Кнопка On-Air нажата")

        # Автоматическое отжатие через 0.5 секунды
        time.sleep(0.5)
        self.button_onair_pressed = False

    def send_start_command(self, topic="Тестовая запись"):
        """Отправка команды начала записи"""
        message = {
            "timestamp": self._get_timestamp(),
            "command": "start_recording",
            "topic": topic,
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("control/recording/start", json.dumps(message), qos=1)

        logger.info(f"Команда начала записи отправлена: {topic}")

    def send_stop_command(self):
        """Отправка команды остановки записи"""
        message = {
            "timestamp": self._get_timestamp(),
            "command": "stop_recording",
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("control/recording/stop", json.dumps(message), qos=1)

        logger.info("Команда остановки записи отправлена")

    def send_topic_change(self, new_topic="Новая тема"):
        """Отправка команды смены темы"""
        message = {
            "timestamp": self._get_timestamp(),
            "command": "change_topic",
            "new_topic": new_topic,
            "device_id": self.device_id,
        }

        self.mqtt_client.publish("control/topic/change", json.dumps(message), qos=1)

        logger.info(f"Команда смены темы отправлена: {new_topic}")

    def simulate_user_session(self):
        """Симуляция сессии пользователя"""
        logger.info("Начало симуляции пользовательской сессии")

        # 1. Начало записи
        time.sleep(2)
        self.press_recording_button()
        time.sleep(0.5)
        self.release_recording_button()

        # 2. Запись в течение 10 секунд
        logger.info("Запись... (10 секунд)")
        time.sleep(10)

        # 3. Смена темы
        self.press_onair_button()
        time.sleep(1)
        self.send_topic_change("Практическая часть")

        # 4. Запись еще 5 секунд
        logger.info("Запись с новой темой... (5 секунд)")
        time.sleep(5)

        # 5. Пауза записи
        self.press_recording_button()
        time.sleep(0.5)
        self.release_recording_button()

        logger.info("Запись на паузе... (3 секунды)")
        time.sleep(3)

        # 6. Возобновление записи
        self.press_recording_button()
        time.sleep(0.5)
        self.release_recording_button()

        logger.info("Запись возобновлена... (5 секунд)")
        time.sleep(5)

        # 7. Остановка записи
        self.press_recording_button()
        time.sleep(0.5)
        self.release_recording_button()

        logger.info("Симуляция завершена")

    def get_status(self):
        """Получение статуса устройства"""
        return {
            "device_id": self.device_id,
            "state": self.state.value,
            "led_recording": self.led_recording,
            "led_session": self.led_session,
            "button_recording_pressed": self.button_recording_pressed,
            "button_onair_pressed": self.button_onair_pressed,
        }

    def stop(self):
        """Остановка устройства"""
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
        logger.info("Тестовое устройство остановлено")


def main():
    """Основная функция"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Тестовое устройство для MQTT Recording Controller"
    )

    parser.add_argument(
        "--device-id",
        type=str,
        default=f"test_device_{int(time.time())}",
        help="ID устройства",
    )

    parser.add_argument(
        "--broker", type=str, default="localhost", help="Адрес MQTT брокера"
    )

    parser.add_argument("--port", type=int, default=1883, help="Порт MQTT брокера")

    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Запустить симуляцию пользовательской сессии",
    )

    parser.add_argument(
        "--interactive", action="store_true", help="Интерактивный режим"
    )

    args = parser.parse_args()

    # Создание устройства
    device = TestDevice(device_id=args.device_id, broker=args.broker, port=args.port)

    try:
        if args.simulate:
            # Автоматическая симуляция
            device.simulate_user_session()
        elif args.interactive:
            # Интерактивный режим
            print("Тестовое устройство запущено в интерактивном режиме")
            print("Команды:")
            print("  1 - Нажать кнопку записи")
            print("  2 - Отжать кнопку записи")
            print("  3 - Нажать кнопку On-Air")
            print("  4 - Начать запись (команда)")
            print("  5 - Остановить запись (команда)")
            print("  6 - Сменить тему (команда)")
            print("  7 - Показать статус")
            print("  8 - Симуляция сессии")
            print("  0 - Выход")

            while True:
                cmd = input("\nВведите команду: ").strip()

                if cmd == "1":
                    device.press_recording_button()
                elif cmd == "2":
                    device.release_recording_button()
                elif cmd == "3":
                    device.press_onair_button()
                elif cmd == "4":
                    topic = input("Введите тему: ").strip() or "Тестовая запись"
                    device.send_start_command(topic)
                elif cmd == "5":
                    device.send_stop_command()
                elif cmd == "6":
                    topic = input("Введите новую тему: ").strip() or "Новая тема"
                    device.send_topic_change(topic)
                elif cmd == "7":
                    status = device.get_status()
                    print("\nСтатус устройства:")
                    for key, value in status.items():
                        print(f"  {key}: {value}")
                elif cmd == "8":
                    device.simulate_user_session()
                elif cmd == "0":
                    break
                else:
                    print("Неизвестная команда")
        else:
            # Простой режим - просто ждем
            print("Тестовое устройство запущено. Нажмите Ctrl+C для выхода.")
            print("Используйте --interactive для интерактивного режима")
            print("Используйте --simulate для автоматической симуляции")

            while True:
                time.sleep(1)

    except KeyboardInterrupt:
        print("\nПолучен сигнал прерывания")
    finally:
        device.stop()


if __name__ == "__main__":
    main()
