# Makefile для MQTT Recording Controller
# Управление проектом и автоматизация задач

.PHONY: help install test run clean deploy setup

# Переменные
VENV = venv
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip
PROJECT_NAME = mqtt-recording-controller
VERSION = 1.0.0

# Цвета для вывода
RED = \033[0;31m
GREEN = \033[0;32m
YELLOW = \033[1;33m
BLUE = \033[0;34m
NC = \033[0m # No Color

# Помощь
help:
	@echo "$(BLUE)MQTT Recording Controller - Makefile$(NC)"
	@echo ""
	@echo "$(GREEN)Доступные команды:$(NC)"
	@echo ""
	@echo "  $(YELLOW)Установка и настройка:$(NC)"
	@echo "    make setup           - Полная установка системы"
	@echo "    make install         - Установка Python зависимостей"
	@echo "    make venv            - Создание виртуального окружения"
	@echo "    make deps            - Установка системных зависимостей"
	@echo ""
	@echo "  $(YELLOW)Запуск и тестирование:$(NC)"
	@echo "    make run             - Запуск контроллера"
	@echo "    make test            - Запуск тестов"
	@echo "    make test-device     - Запуск тестового устройства"
	@echo "    make examples        - Запуск примеров использования"
	@echo "    make monitor         - Мониторинг системы"
	@echo ""
	@echo "  $(YELLOW)Разработка:$(NC)"
	@echo "    make lint            - Проверка кода"
	@echo "    make format          - Форматирование кода"
	@echo "    make type-check      - Проверка типов"
	@echo "    make docs            - Генерация документации"
	@echo ""
	@echo "  $(YELLOW)Управление системой:$(NC)"
	@echo "    make start           - Запуск как сервис"
	@echo "    make stop            - Остановка сервиса"
	@echo "    make status          - Статус сервиса"
	@echo "    make logs            - Просмотр логов"
	@echo "    make clean           - Очистка временных файлов"
	@echo "    make clean-all       - Полная очистка"
	@echo ""
	@echo "  $(YELLOW)Развертывание:$(NC)"
	@echo "    make deploy          - Развертывание на сервере"
	@echo "    make backup          - Резервное копирование"
	@echo "    make restore         - Восстановление из резервной копии"
	@echo ""
	@echo "  $(YELLOW)Информация:$(NC)"
	@echo "    make version         - Показать версию"
	@echo "    make info            - Информация о системе"
	@echo "    make help            - Эта справка"

# Установка и настройка
setup: deps venv install
	@echo "$(GREEN)✅ Система установлена и настроена$(NC)"

install: venv
	@echo "$(BLUE)📦 Установка Python зависимостей...$(NC)"
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "$(GREEN)✅ Зависимости установлены$(NC)"

venv:
	@echo "$(BLUE)🐍 Создание виртуального окружения...$(NC)"
	python3 -m venv $(VENV) || python -m venv $(VENV)
	@echo "$(GREEN)✅ Виртуальное окружение создано$(NC)"

deps:
	@echo "$(BLUE)🔧 Установка системных зависимостей...$(NC)"
	@if [ -f /etc/debian_version ]; then \
		sudo apt-get update && sudo apt-get install -y \
			python3 python3-pip python3-venv \
			mosquitto mosquitto-clients \
			simplescreenrecorder ffmpeg git curl; \
	elif [ -f /etc/redhat-release ]; then \
		sudo dnf install -y \
			python3 python3-pip \
			mosquitto simplescreenrecorder ffmpeg git curl; \
	elif [ -f /etc/arch-release ]; then \
		sudo pacman -Syu --noconfirm \
			python python-pip \
			mosquitto simplescreenrecorder ffmpeg git curl; \
	else \
		echo "$(YELLOW)⚠️  Неизвестный дистрибутив. Установите зависимости вручную.$(NC)"; \
	fi
	@echo "$(GREEN)✅ Системные зависимости установлены$(NC)"

# Запуск и тестирование
run: venv
	@echo "$(BLUE)🚀 Запуск MQTT Recording Controller...$(NC)"
	$(PYTHON) run.py

test: venv
	@echo "$(BLUE)🧪 Запуск тестов...$(NC)"
	$(PYTHON) -m pytest tests/ -v

test-device: venv
	@echo "$(BLUE)🎮 Запуск тестового устройства...$(NC)"
	$(PYTHON) examples/test_device.py --interactive

examples: venv
	@echo "$(BLUE)📚 Запуск примеров использования...$(NC)"
	$(PYTHON) examples/usage_examples.py

monitor:
	@echo "$(BLUE)📊 Мониторинг системы...$(NC)"
	@echo "$(YELLOW)MQTT статус:$(NC)"
	mosquitto_sub -t "recording/status" -v -C 5 || true
	@echo ""
	@echo "$(YELLOW)Последние события:$(NC)"
	tail -n 10 logs/recording_events.jsonl 2>/dev/null || echo "Файл логов не найден"
	@echo ""
	@echo "$(YELLOW)Использование диска:$(NC)"
	df -h . | tail -1

# Разработка
lint: venv
	@echo "$(BLUE)🔍 Проверка кода...$(NC)"
	$(PYTHON) -m flake8 src/ --max-line-length=100
	$(PYTHON) -m flake8 examples/ --max-line-length=100
	@echo "$(GREEN)✅ Проверка кода завершена$(NC)"

format: venv
	@echo "$(BLUE)🎨 Форматирование кода...$(NC)"
	$(PYTHON) -m black src/ examples/ tests/
	@echo "$(GREEN)✅ Код отформатирован$(NC)"

type-check: venv
	@echo "$(BLUE)📝 Проверка типов...$(NC)"
	$(PYTHON) -m mypy src/ --ignore-missing-imports
	@echo "$(GREEN)✅ Проверка типов завершена$(NC)"

docs:
	@echo "$(BLUE)📖 Генерация документации...$(NC)"
	@if [ -f "$(PYTHON)" ]; then \
		$(PYTHON) -m pdoc --html src/ --output-dir docs/api/ --force; \
		echo "$(GREEN)✅ Документация сгенерирована в docs/api/$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  Виртуальное окружение не найдено. Сначала выполните make venv$(NC)"; \
	fi

# Управление системой
start:
	@echo "$(BLUE)▶️  Запуск сервиса...$(NC)"
	@if [ -f /etc/systemd/system/mqtt-recording-controller.service ]; then \
		sudo systemctl start mqtt-recording-controller; \
		sudo systemctl enable mqtt-recording-controller; \
		echo "$(GREEN)✅ Сервис запущен$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  Сервис не настроен. Используйте make setup$(NC)"; \
	fi

stop:
	@echo "$(BLUE)⏹️  Остановка сервиса...$(NC)"
	@if [ -f /etc/systemd/system/mqtt-recording-controller.service ]; then \
		sudo systemctl stop mqtt-recording-controller; \
		sudo systemctl disable mqtt-recording-controller; \
		echo "$(GREEN)✅ Сервис остановлен$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  Сервис не найден$(NC)"; \
	fi

status:
	@echo "$(BLUE)📊 Статус системы...$(NC)"
	@if [ -f /etc/systemd/system/mqtt-recording-controller.service ]; then \
		sudo systemctl status mqtt-recording-controller --no-pager; \
	else \
		echo "$(YELLOW)Сервис не настроен$(NC)"; \
	fi
	@echo ""
	@echo "$(YELLOW)Процессы:$(NC)"
	ps aux | grep -E "(python.*run|simplescreenrecorder)" | grep -v grep || echo "Не запущены"
	@echo ""
	@echo "$(YELLOW)MQTT брокер:$(NC)"
	systemctl status mosquitto --no-pager 2>/dev/null | head -5 || echo "Mosquitto не установлен"

logs:
	@echo "$(BLUE)📋 Просмотр логов...$(NC)"
	@echo "$(YELLOW)Журнал событий:$(NC)"
	tail -f logs/recording_events.jsonl 2>/dev/null || echo "Файл не найден"

clean:
	@echo "$(BLUE)🧹 Очистка временных файлов...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.log" -delete
	find . -type f -name ".coverage" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✅ Временные файлы удалены$(NC)"

clean-all: clean
	@echo "$(BLUE)🔥 Полная очистка...$(NC)"
	rm -rf $(VENV)
	rm -rf recordings/*.mkv 2>/dev/null || true
	rm -rf logs/*.log 2>/dev/null || true
	rm -rf logs/*.jsonl 2>/dev/null || true
	rm -rf docs/api/ 2>/dev/null || true
	@echo "$(GREEN)✅ Проект полностью очищен$(NC)"

# Развертывание
deploy: test
	@echo "$(BLUE)🚀 Развертывание на сервере...$(NC)"
	@echo "$(YELLOW)Копирование файлов...$(NC)"
	rsync -avz --exclude='venv' --exclude='recordings' --exclude='logs' . /opt/$(PROJECT_NAME)/
	@echo "$(YELLOW)Настройка сервиса...$(NC)"
	sudo cp systemd/mqtt-recording-controller.service /etc/systemd/system/
	sudo systemctl daemon-reload
	sudo systemctl enable mqtt-recording-controller
	sudo systemctl restart mqtt-recording-controller
	@echo "$(GREEN)✅ Развертывание завершено$(NC)"

backup:
	@echo "$(BLUE)💾 Резервное копирование...$(NC)"
	@TIMESTAMP=$$(date +%Y%m%d_%H%M%S); \
	BACKUP_FILE="backup_$(PROJECT_NAME)_$$TIMESTAMP.tar.gz"; \
	tar -czf $$BACKUP_FILE recordings/ logs/ .env config/; \
	echo "$(GREEN)✅ Резервная копия создана: $$BACKUP_FILE$(NC)"

restore:
	@echo "$(BLUE)🔄 Восстановление из резервной копии...$(NC)"
	@if [ -z "$(BACKUP)" ]; then \
		echo "$(RED)❌ Укажите файл резервной копии: make restore BACKUP=backup.tar.gz$(NC)"; \
		exit 1; \
	fi; \
	tar -xzf $(BACKUP); \
	echo "$(GREEN)✅ Восстановление завершено$(NC)"

# Информация
version:
	@echo "$(BLUE)📌 Версия системы: $(VERSION)$(NC)"

info:
	@echo "$(BLUE)📊 Информация о системе$(NC)"
	@echo ""
	@echo "$(YELLOW)Проект:$(NC) $(PROJECT_NAME) v$(VERSION)"
	@echo "$(YELLOW)Python:$(NC) $$(python3 --version 2>/dev/null || echo 'Не найден')"
	@echo "$(YELLOW)Pip:$(NC) $$(pip3 --version 2>/dev/null | head -1 || echo 'Не найден')"
	@echo "$(YELLOW)MQTT:$(NC) $$(mosquitto -h 2>/dev/null | head -1 || echo 'Не найден')"
	@echo "$(YELLOW)SimpleScreenRecorder:$(NC) $$(simplescreenrecorder --version 2>/dev/null || echo 'Не найден')"
	@echo ""
	@echo "$(YELLOW)Директории:$(NC)"
	@echo "  Записи: $$(du -sh recordings/ 2>/dev/null || echo '0B')"
	@echo "  Логи: $$(du -sh logs/ 2>/dev/null || echo '0B')"
	@echo "  Виртуальное окружение: $$(if [ -d "$(VENV)" ]; then echo "Создано"; else echo "Не создано"; fi)"
	@echo ""
	@echo "$(YELLOW)Последние записи:$(NC)"
	@ls -la recordings/*.mkv 2>/dev/null | head -5 || echo "  Записей нет"

# Автоматические зависимости
requirements.txt: venv
	@echo "$(BLUE)📝 Обновление requirements.txt...$(NC)"
	$(PIP) freeze > requirements.txt
	@echo "$(GREEN)✅ requirements.txt обновлен$(NC)"

# По умолчанию
.DEFAULT_GOAL := help
