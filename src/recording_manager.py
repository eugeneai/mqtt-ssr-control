#!/usr/bin/env python3
"""
Recording Manager
Управление процессом записи экрана через SimpleScreenRecorder
"""

import json
import logging
import os
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class RecordingManager:
    """Менеджер для управления процессом записи экрана"""

    def __init__(self, config: Dict[str, Any]):
        """Инициализация менеджера записи"""
        self.config = config
        self.recording_process = None
        self.is_recording = False
        self.is_paused = False
        self.current_output_file = None
        self.topic_history = []
        self.output_dir = Path(config["recording"]["output_dir"])

        # Создание директории для записей
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"Recording Manager инициализирован. Выходная директория: {self.output_dir}"
        )

    def start_recording(self, session_id: str, topic: str) -> subprocess.Popen:
        """
        Запуск записи экрана

        Args:
            session_id: ID сессии записи
            topic: Тема записи

        Returns:
            Объект процесса записи
        """
        if self.is_recording:
            logger.warning("Запись уже запущена")
            return self.recording_process

        # Создание имени файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{session_id}_{timestamp}_{self._sanitize_filename(topic)}.mkv"
        self.current_output_file = self.output_dir / filename

        # Формирование команды записи
        command = self.config["recording"]["command"]

        # Если команда содержит плейсхолдеры, заменяем их
        if "{output_file}" in command:
            command = command.replace("{output_file}", str(self.current_output_file))
        elif "{output_dir}" in command:
            command = command.replace("{output_dir}", str(self.output_dir))

        # Добавление темы в историю
        self.topic_history.append(
            {
                "timestamp": self._get_precise_timestamp(),
                "topic": topic,
                "session_id": session_id,
                "file": str(self.current_output_file),
            }
        )

        logger.info(f"Запуск записи: {command}")

        try:
            # Запуск процесса записи
            self.recording_process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            self.is_recording = True
            self.is_paused = False

            # Запуск мониторинга процесса
            monitor_thread = threading.Thread(
                target=self._monitor_recording_process, daemon=True
            )
            monitor_thread.start()

            logger.info(f"Запись запущена. Файл: {self.current_output_file}")
            return self.recording_process

        except Exception as e:
            logger.error(f"Ошибка запуска записи: {e}")
            raise

    def pause_recording(self):
        """Постановка записи на паузу"""
        if not self.is_recording or self.is_paused:
            logger.warning(
                "Невозможно поставить на паузу: запись не активна или уже на паузе"
            )
            return

        try:
            # Для SimpleScreenRecorder используем сигналы или команды паузы
            # В зависимости от версии и настроек
            pause_command = "simplescreenrecorder --pause-recording"

            subprocess.run(pause_command, shell=True, check=False)
            self.is_paused = True

            logger.info("Запись поставлена на паузу")

        except Exception as e:
            logger.error(f"Ошибка паузы записи: {e}")
            raise

    def resume_recording(self):
        """Возобновление записи после паузы"""
        if not self.is_recording or not self.is_paused:
            logger.warning("Невозможно возобновить: запись не на паузе")
            return

        try:
            # Команда возобновления записи
            resume_command = "simplescreenrecorder --resume-recording"

            subprocess.run(resume_command, shell=True, check=False)
            self.is_paused = False

            logger.info("Запись возобновлена")

        except Exception as e:
            logger.error(f"Ошибка возобновления записи: {e}")
            raise

    def stop_recording(self):
        """Остановка записи"""
        if not self.is_recording:
            logger.warning("Невозможно остановить: запись не активна")
            return

        try:
            # Команда остановки записи
            stop_command = self.config["recording"]["stop_command"]

            subprocess.run(stop_command, shell=True, check=False)

            # Если процесс все еще работает, завершаем его
            if self.recording_process and self.recording_process.poll() is None:
                self.recording_process.terminate()
                self.recording_process.wait(timeout=5)

            self.is_recording = False
            self.is_paused = False

            # Сохранение истории тем
            self._save_topic_history()

            logger.info("Запись остановлена")

        except Exception as e:
            logger.error(f"Ошибка остановки записи: {e}")
            # Принудительное завершение процесса
            if self.recording_process:
                self.recording_process.kill()
            raise

    def split_recording_by_topic(self, new_topic: str):
        """
        Разделение записи по теме (создание нового файла)

        Args:
            new_topic: Новая тема для записи
        """
        if not self.is_recording:
            logger.warning("Невозможно разделить запись: запись не активна")
            return

        try:
            # Останавливаем текущую запись
            self.stop_recording()

            # Небольшая пауза для завершения записи
            time.sleep(0.5)

            # Запускаем новую запись с новой темой
            # Генерируем новый session_id на основе времени
            new_session_id = f"session_{int(time.time())}"

            self.start_recording(new_session_id, new_topic)

            logger.info(f"Запись разделена по теме: {new_topic}")

        except Exception as e:
            logger.error(f"Ошибка разделения записи: {e}")
            raise

    def get_recording_info(self) -> Dict[str, Any]:
        """Получение информации о текущей записи"""
        return {
            "is_recording": self.is_recording,
            "is_paused": self.is_paused,
            "current_file": str(self.current_output_file)
            if self.current_output_file
            else None,
            "topic_history": self.topic_history,
            "output_dir": str(self.output_dir),
        }

    def _monitor_recording_process(self):
        """Мониторинг процесса записи"""
        try:
            if self.recording_process:
                # Чтение вывода процесса
                stdout, stderr = self.recording_process.communicate()

                if stdout:
                    logger.debug(f"STDOUT записи: {stdout}")
                if stderr:
                    logger.debug(f"STDERR записи: {stderr}")

                # Проверка кода завершения
                return_code = self.recording_process.poll()
                if return_code is not None and return_code != 0:
                    logger.warning(f"Процесс записи завершился с кодом: {return_code}")
                    self.is_recording = False
                    self.is_paused = False

        except Exception as e:
            logger.error(f"Ошибка мониторинга процесса записи: {e}")

    def _save_topic_history(self):
        """Сохранение истории тем в файл"""
        if not self.topic_history:
            return

        try:
            history_file = self.output_dir / "topic_history.json"

            # Загружаем существующую историю, если есть
            existing_history = []
            if history_file.exists():
                with open(history_file, "r", encoding="utf-8") as f:
                    existing_history = json.load(f)

            # Добавляем новую историю
            existing_history.extend(self.topic_history)

            # Сохраняем обновленную историю
            with open(history_file, "w", encoding="utf-8") as f:
                json.dump(existing_history, f, ensure_ascii=False, indent=2)

            logger.debug(f"История тем сохранена в {history_file}")

        except Exception as e:
            logger.error(f"Ошибка сохранения истории тем: {e}")

    def _sanitize_filename(self, filename: str) -> str:
        """
        Очистка имени файла от недопустимых символов

        Args:
            filename: Исходное имя файла

        Returns:
            Очищенное имя файла
        """
        # Замена недопустимых символов
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, "_")

        # Удаление лишних пробелов
        filename = " ".join(filename.split())

        # Ограничение длины
        if len(filename) > 100:
            filename = filename[:100]

        return filename

    def _get_precise_timestamp(self) -> str:
        """Получение точной временной метки (1/10 секунды)"""
        now = datetime.now()
        # Округление до 1/10 секунды
        microsecond = (now.microsecond // 100000) * 100000
        return now.replace(microsecond=microsecond).isoformat()

    def cleanup_old_recordings(self, max_age_days: int = 30):
        """
        Очистка старых записей

        Args:
            max_age_days: Максимальный возраст записей в днях
        """
        try:
            current_time = time.time()
            max_age_seconds = max_age_days * 24 * 60 * 60

            for file_path in self.output_dir.glob("*.mkv"):
                file_age = current_time - file_path.stat().st_mtime

                if file_age > max_age_seconds:
                    file_path.unlink()
                    logger.info(f"Удален старый файл записи: {file_path}")

        except Exception as e:
            logger.error(f"Ошибка очистки старых записей: {e}")
