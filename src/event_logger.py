#!/usr/bin/env python3
"""
Event Logger
Логирование событий записи в различных форматах
"""

import json
import logging
import os
import xml.etree.ElementTree as ET
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.dom import minidom

logger = logging.getLogger(__name__)


class LogFormat(Enum):
    """Форматы логирования"""

    JSONL = "jsonl"  # JSON Lines
    KDENLIVE = "kdenlive"  # Kdenlive XML
    BOTH = "both"  # Оба формата


class EventLogger:
    """Логгер событий записи"""

    def __init__(self, log_dir: str = "./logs", formats: List[LogFormat] = None):
        """Инициализация логгера"""
        self.log_dir = Path(log_dir)
        self.formats = formats or [LogFormat.JSONL, LogFormat.KDENLIVE]

        # Создание директории для логов
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Файлы логов
        self.jsonl_file = self.log_dir / "recording_events.jsonl"
        self.kdenlive_file = self.log_dir / "kdenlive_markers.xml"

        # Инициализация файлов
        self._init_log_files()

        logger.info(f"Event Logger инициализирован. Директория: {self.log_dir}")

    def _init_log_files(self):
        """Инициализация файлов логов"""
        # JSONL файл - создаем если не существует
        if not self.jsonl_file.exists():
            self.jsonl_file.touch()
            logger.debug(f"Создан JSONL файл: {self.jsonl_file}")

        # Kdenlive XML файл - создаем с базовой структурой
        if LogFormat.KDENLIVE in self.formats and not self.kdenlive_file.exists():
            self._create_kdenlive_template()
            logger.debug(f"Создан Kdenlive файл: {self.kdenlive_file}")

    def _create_kdenlive_template(self):
        """Создание шаблона Kdenlive XML файла"""
        # Создаем корневой элемент
        root = ET.Element("kdenlive-doc")
        root.set("version", "1.1")

        # Создаем элемент markers
        markers = ET.SubElement(root, "markers")

        # Создаем pretty XML
        xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")

        # Удаляем стандартную XML декларацию и добавляем комментарий
        lines = xml_str.split("\n")
        if len(lines) > 1:
            # Вставляем комментарий после XML декларации
            lines.insert(1, "<!-- Маркеры для записи экрана -->")
            lines.insert(2, "<!-- Создано автоматически MQTT Recording Controller -->")

        with open(self.kdenlive_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def log_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        session_id: Optional[str] = None,
        topic: Optional[str] = None,
    ):
        """
        Логирование события

        Args:
            event_type: Тип события
            data: Данные события
            session_id: ID сессии (опционально)
            topic: Тема (опционально)
        """
        # Создаем запись события
        event_record = self._create_event_record(event_type, data, session_id, topic)

        # Логируем в выбранных форматах
        if LogFormat.JSONL in self.formats:
            self._log_to_jsonl(event_record)

        if LogFormat.KDENLIVE in self.formats:
            self._log_to_kdenlive(event_record)

        logger.debug(f"Записано событие: {event_type}")

    def _create_event_record(
        self,
        event_type: str,
        data: Dict[str, Any],
        session_id: Optional[str],
        topic: Optional[str],
    ) -> Dict[str, Any]:
        """Создание записи события"""
        timestamp = self._get_precise_timestamp()

        record = {
            "timestamp": timestamp,
            "event": event_type,
            "data": data.copy(),  # Копируем чтобы не менять оригинал
        }

        # Добавляем опциональные поля
        if session_id:
            record["session_id"] = session_id

        if topic:
            record["topic"] = topic

        # Добавляем человекочитаемое описание
        record["description"] = self._get_event_description(event_type, data, topic)

        return record

    def _get_event_description(
        self, event_type: str, data: Dict[str, Any], topic: Optional[str]
    ) -> str:
        """Получение человекочитаемого описания события"""
        descriptions = {
            "recording_started": f"Начало записи: {topic or 'Без темы'}",
            "recording_stopped": f"Остановка записи. Длительность: {data.get('duration', 0):.1f} сек",
            "recording_paused": "Запись поставлена на паузу",
            "recording_resumed": "Запись возобновлена",
            "topic_changed": f"Смена темы: {data.get('old_topic', '?')} → {data.get('new_topic', '?')}",
            "button_pressed": "Кнопка записи нажата",
            "button_released": "Кнопка записи отжата",
            "on_air_pressed": "Кнопка On-Air нажата",
            "error": f"Ошибка: {data.get('error', 'Неизвестная ошибка')}",
        }

        return descriptions.get(event_type, f"Событие: {event_type}")

    def _log_to_jsonl(self, event_record: Dict[str, Any]):
        """Логирование в JSONL формат"""
        try:
            with open(self.jsonl_file, "a", encoding="utf-8") as f:
                json_line = json.dumps(event_record, ensure_ascii=False)
                f.write(json_line + "\n")
        except Exception as e:
            logger.error(f"Ошибка записи в JSONL: {e}")

    def _log_to_kdenlive(self, event_record: Dict[str, Any]):
        """Логирование в Kdenlive XML формат"""
        try:
            # Загружаем существующий XML
            tree = ET.parse(self.kdenlive_file)
            root = tree.getroot()

            # Находим или создаем элемент markers
            markers = root.find("markers")
            if markers is None:
                markers = ET.SubElement(root, "markers")

            # Создаем маркер
            marker = self._create_kdenlive_marker(event_record)
            markers.append(marker)

            # Сохраняем с форматированием
            xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")
            with open(self.kdenlive_file, "w", encoding="utf-8") as f:
                f.write(xml_str)

        except Exception as e:
            logger.error(f"Ошибка записи в Kdenlive XML: {e}")
            # Создаем новый файл при ошибке
            self._create_kdenlive_template()

    def _create_kdenlive_marker(self, event_record: Dict[str, Any]) -> ET.Element:
        """Создание маркера Kdenlive"""
        marker = ET.Element("marker")

        # Извлекаем время в секундах (для Kdenlive)
        timestamp_str = event_record["timestamp"]
        try:
            dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            # Преобразуем в секунды с миллисекундами
            seconds = dt.timestamp()
            marker.set("time", f"{seconds:.3f}")
        except:
            marker.set("time", "0.0")

        # Тип маркера в зависимости от события
        event_type = event_record["event"]
        marker_types = {
            "recording_started": "0",  # Начало
            "recording_stopped": "1",  # Конец
            "recording_paused": "2",  # Пауза
            "recording_resumed": "3",  # Возобновление
            "topic_changed": "4",  # Смена темы
        }

        marker.set("type", marker_types.get(event_type, "0"))
        marker.set("comment", event_record["description"])

        # Добавляем дополнительные атрибуты
        if "session_id" in event_record:
            marker.set("session", event_record["session_id"])

        if "topic" in event_record:
            marker.set("topic", event_record["topic"])

        return marker

    def get_events(
        self, limit: Optional[int] = None, event_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Получение событий из лога

        Args:
            limit: Максимальное количество событий
            event_type: Фильтр по типу события

        Returns:
            Список событий
        """
        events = []

        try:
            if self.jsonl_file.exists():
                with open(self.jsonl_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            try:
                                event = json.loads(line)

                                # Фильтрация по типу события
                                if event_type and event.get("event") != event_type:
                                    continue

                                events.append(event)

                                # Ограничение количества
                                if limit and len(events) >= limit:
                                    break

                            except json.JSONDecodeError as e:
                                logger.warning(f"Ошибка чтения JSON строки: {e}")

        except Exception as e:
            logger.error(f"Ошибка чтения событий: {e}")

        # Сортируем по времени (новые первыми)
        events.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        return events

    def get_session_events(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Получение событий конкретной сессии

        Args:
            session_id: ID сессии

        Returns:
            Список событий сессии
        """
        all_events = self.get_events()
        session_events = [
            event for event in all_events if event.get("session_id") == session_id
        ]

        # Сортируем по времени (старые первыми)
        session_events.sort(key=lambda x: x.get("timestamp", ""))

        return session_events

    def export_kdenlive_markers(self, output_file: Optional[str] = None) -> str:
        """
        Экспорт маркеров в отдельный Kdenlive файл

        Args:
            output_file: Путь к выходному файлу

        Returns:
            Путь к экспортированному файлу
        """
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = self.log_dir / f"kdenlive_export_{timestamp}.xml"
        else:
            output_file = Path(output_file)

        try:
            # Копируем основной файл
            import shutil

            shutil.copy2(self.kdenlive_file, output_file)

            logger.info(f"Маркеры экспортированы в: {output_file}")
            return str(output_file)

        except Exception as e:
            logger.error(f"Ошибка экспорта маркеров: {e}")
            raise

    def clear_old_events(self, max_age_days: int = 30):
        """
        Очистка старых событий

        Args:
            max_age_days: Максимальный возраст событий в днях
        """
        try:
            current_time = datetime.now().timestamp()
            max_age_seconds = max_age_days * 24 * 60 * 60

            # Читаем все события
            events = self.get_events()

            # Фильтруем по возрасту
            recent_events = []
            for event in events:
                timestamp_str = event.get("timestamp", "")
                try:
                    dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                    event_age = current_time - dt.timestamp()

                    if event_age <= max_age_seconds:
                        recent_events.append(event)

                except:
                    # Если не удалось разобрать время, сохраняем событие
                    recent_events.append(event)

            # Перезаписываем файл
            with open(self.jsonl_file, "w", encoding="utf-8") as f:
                for event in recent_events:
                    json_line = json.dumps(event, ensure_ascii=False)
                    f.write(json_line + "\n")

            logger.info(f"Очищены старые события старше {max_age_days} дней")

        except Exception as e:
            logger.error(f"Ошибка очистки старых событий: {e}")

    def _get_precise_timestamp(self) -> str:
        """Получение точной временной метки (1/10 секунды)"""
        now = datetime.now()
        # Округление до 1/10 секунды
        microsecond = (now.microsecond // 100000) * 100000
        return now.replace(microsecond=microsecond).isoformat()

    def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики по событиям"""
        events = self.get_events()

        if not events:
            return {"total_events": 0, "by_type": {}, "sessions": 0, "last_event": None}

        # Статистика по типам событий
        by_type = {}
        sessions = set()

        for event in events:
            event_type = event.get("event", "unknown")
            by_type[event_type] = by_type.get(event_type, 0) + 1

            session_id = event.get("session_id")
            if session_id:
                sessions.add(session_id)

        return {
            "total_events": len(events),
            "by_type": by_type,
            "sessions": len(sessions),
            "last_event": events[0] if events else None,
            "first_event": events[-1] if events else None,
        }
