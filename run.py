#!/usr/bin/env python3
"""
Основной скрипт запуска MQTT Recording Controller
"""

import argparse
import logging
import os
import signal
import sys
import time
from pathlib import Path

# Добавляем путь к модулям
sys.path.insert(0, str(Path(__file__).parent / "src"))

from mqtt_recording_controller import MQTTRecordingController

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("mqtt_controller.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


class RecordingControllerApp:
    """Приложение контроллера записи"""

    def __init__(self, config_file=None):
        """Инициализация приложения"""
        self.controller = None
        self.config_file = config_file
        self.running = False

    def start(self):
        """Запуск приложения"""
        try:
            logger.info("Запуск MQTT Recording Controller...")

            # Создание контроллера
            self.controller = MQTTRecordingController()

            # Подключение к MQTT брокеру
            config = self.controller.config["mqtt"]
            logger.info(
                f"Подключение к MQTT брокеру {config['broker']}:{config['port']}"
            )

            self.controller.mqtt_client.connect(
                config["broker"], config["port"], config["keepalive"]
            )

            # Запуск MQTT цикла в отдельном потоке
            self.controller.mqtt_client.loop_start()

            self.running = True
            logger.info("MQTT Recording Controller запущен")

            # Обработка сигналов
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)

            # Основной цикл
            self._main_loop()

        except KeyboardInterrupt:
            logger.info("Получен сигнал прерывания")
            self.stop()
        except Exception as e:
            logger.error(f"Ошибка запуска: {e}")
            self.stop()
            sys.exit(1)

    def _main_loop(self):
        """Основной цикл приложения"""
        try:
            while self.running:
                # Периодическая публикация статуса
                if self.controller:
                    self.controller._publish_status()

                # Проверка состояния каждые 5 секунд
                time.sleep(5)

        except KeyboardInterrupt:
            logger.info("Получен сигнал прерывания в основном цикле")
        except Exception as e:
            logger.error(f"Ошибка в основном цикле: {e}")

    def stop(self):
        """Остановка приложения"""
        if not self.running:
            return

        logger.info("Остановка MQTT Recording Controller...")
        self.running = False

        try:
            # Остановка записи если активна
            if self.controller and self.controller.state.name == "RECORDING":
                logger.info("Остановка активной записи...")
                self.controller.stop_recording()

            # Отключение от MQTT
            if self.controller and self.controller.mqtt_client:
                logger.info("Отключение от MQTT брокера...")
                self.controller.mqtt_client.loop_stop()
                self.controller.mqtt_client.disconnect()

            logger.info("MQTT Recording Controller остановлен")

        except Exception as e:
            logger.error(f"Ошибка при остановке: {e}")

    def _signal_handler(self, signum, frame):
        """Обработчик сигналов"""
        logger.info(f"Получен сигнал {signum}")
        self.stop()
        sys.exit(0)


def parse_arguments():
    """Парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(
        description="MQTT Recording Controller - система управления записью экрана"
    )

    parser.add_argument("--config", "-c", type=str, help="Путь к файлу конфигурации")

    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Подробный вывод логов"
    )

    parser.add_argument(
        "--test", "-t", action="store_true", help="Тестовый режим (без реальной записи)"
    )

    parser.add_argument(
        "--status", "-s", action="store_true", help="Показать статус и выйти"
    )

    parser.add_argument(
        "--version", action="version", version="MQTT Recording Controller v1.0.0"
    )

    return parser.parse_args()


def check_dependencies():
    """Проверка зависимостей"""
    logger.info("Проверка зависимостей...")

    # Проверка Python
    if sys.version_info < (3, 8):
        logger.error("Требуется Python 3.8 или выше")
        return False

    # Проверка наличия SimpleScreenRecorder
    try:
        import subprocess

        result = subprocess.run(
            ["which", "simplescreenrecorder"], capture_output=True, text=True
        )

        if result.returncode != 0:
            logger.warning("SimpleScreenRecorder не найден в PATH")
            logger.warning("Установите: sudo apt-get install simplescreenrecorder")
            # Не блокируем запуск, но предупреждаем
    except Exception as e:
        logger.warning(f"Ошибка проверки SimpleScreenRecorder: {e}")

    # Проверка Python пакетов
    required_packages = ["paho.mqtt", "dotenv"]
    missing_packages = []

    for package in required_packages:
        try:
            __import__(package.replace(".", "_"))
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        logger.error(f"Отсутствуют пакеты: {', '.join(missing_packages)}")
        logger.error("Установите: pip install -r requirements.txt")
        return False

    logger.info("Все зависимости удовлетворены")
    return True


def show_status():
    """Показать статус системы"""
    print("=" * 50)
    print("MQTT Recording Controller - Статус системы")
    print("=" * 50)

    # Проверка конфигурации
    config_path = Path(".env")
    if config_path.exists():
        print(f"✓ Конфигурационный файл: {config_path}")
    else:
        print(f"✗ Конфигурационный файл не найден: {config_path}")
        print("  Создайте .env файл из .env.example")

    # Проверка директорий
    required_dirs = ["logs", "recordings"]
    for dir_name in required_dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"✓ Директория: {dir_path}")
        else:
            print(f"✗ Директория не найдена: {dir_path}")
            print(f"  Будет создана при запуске")

    # Проверка MQTT брокера
    try:
        import socket

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(("localhost", 1883))

        if result == 0:
            print("✓ MQTT брокер доступен на localhost:1883")
        else:
            print("✗ MQTT брокер недоступен на localhost:1883")
            print("  Установите и запустите Mosquitto:")
            print("  sudo apt-get install mosquitto mosquitto-clients")
            print("  sudo systemctl start mosquitto")

        sock.close()
    except Exception as e:
        print(f"✗ Ошибка проверки MQTT брокера: {e}")

    print("=" * 50)
    print("Команды для тестирования:")
    print("  mosquitto_pub -t 'control/recording/start' -m '{\"topic\":\"Тест\"}'")
    print("  mosquitto_pub -t 'control/recording/stop' -m '{}'")
    print("  mosquitto_pub -t 'control/topic/change' -m '{\"topic\":\"Новая тема\"}'")
    print("=" * 50)


def main():
    """Основная функция"""
    args = parse_arguments()

    # Настройка уровня логирования
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Включен подробный режим логирования")

    # Показать статус и выйти
    if args.status:
        show_status()
        return

    # Проверка зависимостей
    if not check_dependencies():
        logger.error("Не удовлетворены зависимости. Завершение работы.")
        sys.exit(1)

    # Тестовый режим
    if args.test:
        logger.info("Запуск в тестовом режиме (без реальной записи)")
        os.environ["RECORDING_COMMAND"] = "echo 'Тестовая запись'"
        os.environ["STOP_COMMAND"] = "echo 'Остановка теста'"

    # Запуск приложения
    app = RecordingControllerApp(args.config)

    try:
        app.start()
    except KeyboardInterrupt:
        logger.info("Приложение завершено пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
