#!/bin/bash

# Скрипт установки MQTT Recording Controller
# Автоматическая установка зависимостей и настройка системы

set -e  # Выход при ошибке

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функции для вывода
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Проверка прав администратора
check_root() {
    if [[ $EUID -eq 0 ]]; then
        print_warning "Скрипт запущен с правами root. Это может быть опасно."
        read -p "Продолжить? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# Проверка дистрибутива Linux
detect_distro() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        VER=$VERSION_ID
    elif type lsb_release >/dev/null 2>&1; then
        OS=$(lsb_release -si)
        VER=$(lsb_release -sr)
    elif [ -f /etc/lsb-release ]; then
        . /etc/lsb-release
        OS=$DISTRIB_ID
        VER=$DISTRIB_RELEASE
    elif [ -f /etc/debian_version ]; then
        OS=Debian
        VER=$(cat /etc/debian_version)
    elif [ -f /etc/redhat-release ]; then
        OS=$(cat /etc/redhat-release | awk '{print $1}')
        VER=$(cat /etc/redhat-release | awk '{print $3}')
    else
        OS=$(uname -s)
        VER=$(uname -r)
    fi

    print_info "Обнаружена система: $OS $VER"
}

# Установка системных зависимостей
install_system_deps() {
    print_info "Установка системных зависимостей..."

    case $OS in
        *Ubuntu*|*Debian*|*Linux\ Mint*)
            sudo apt-get update
            sudo apt-get install -y \
                python3 \
                python3-pip \
                python3-venv \
                mosquitto \
                mosquitto-clients \
                simplescreenrecorder \
                ffmpeg \
                git \
                curl
            ;;
        *Fedora*|*Red\ Hat*|*CentOS*)
            sudo dnf install -y \
                python3 \
                python3-pip \
                mosquitto \
                simplescreenrecorder \
                ffmpeg \
                git \
                curl
            ;;
        *Arch*)
            sudo pacman -Syu --noconfirm \
                python \
                python-pip \
                mosquitto \
                simplescreenrecorder \
                ffmpeg \
                git \
                curl
            ;;
        *)
            print_warning "Неизвестный дистрибутив. Установите зависимости вручную:"
            print_warning "- Python 3.8+"
            print_warning "- pip"
            print_warning "- Mosquitto MQTT брокер"
            print_warning "- SimpleScreenRecorder"
            print_warning "- FFmpeg (опционально)"
            return 1
            ;;
    esac

    print_success "Системные зависимости установлены"
}

# Настройка Python окружения
setup_python_env() {
    print_info "Настройка Python окружения..."

    # Проверка Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python3 не найден"
        exit 1
    fi

    # Создание виртуального окружения
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Виртуальное окружение создано"
    fi

    # Активация виртуального окружения
    source venv/bin/activate

    # Обновление pip
    pip install --upgrade pip

    # Установка Python зависимостей
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        print_success "Python зависимости установлены"
    else
        print_warning "Файл requirements.txt не найден"
        pip install paho-mqtt python-dotenv pyyaml
        print_success "Базовые Python зависимости установлены"
    fi
}

# Настройка MQTT брокера
setup_mqtt() {
    print_info "Настройка MQTT брокера..."

    # Проверка установки Mosquitto
    if ! command -v mosquitto &> /dev/null; then
        print_error "Mosquitto не найден"
        exit 1
    fi

    # Запуск службы Mosquitto
    case $OS in
        *Ubuntu*|*Debian*|*Linux\ Mint*)
            sudo systemctl enable mosquitto
            sudo systemctl start mosquitto
            ;;
        *Fedora*|*Red\ Hat*|*CentOS*)
            sudo systemctl enable mosquitto
            sudo systemctl start mosquitto
            ;;
        *Arch*)
            sudo systemctl enable mosquitto
            sudo systemctl start mosquitto
            ;;
    esac

    # Проверка работы MQTT брокера
    sleep 2
    if pgrep -x "mosquitto" > /dev/null; then
        print_success "MQTT брокер запущен"
    else
        print_warning "MQTT брокер не запущен. Запустите вручную:"
        print_warning "sudo systemctl start mosquitto"
    fi

    # Создание тестового подключения
    if command -v mosquitto_sub &> /dev/null; then
        timeout 2 mosquitto_sub -t "test" -C 1 > /dev/null 2>&1 &
        TEST_PID=$!
        sleep 1
        mosquitto_pub -t "test" -m "test" > /dev/null 2>&1
        wait $TEST_PID 2>/dev/null
        if [ $? -eq 0 ]; then
            print_success "MQTT брокер работает корректно"
        else
            print_warning "Проблемы с подключением к MQTT брокеру"
        fi
    fi
}

# Настройка SimpleScreenRecorder
setup_screen_recorder() {
    print_info "Настройка SimpleScreenRecorder..."

    # Проверка установки
    if ! command -v simplescreenrecorder &> /dev/null; then
        print_error "SimpleScreenRecorder не найден"
        print_info "Установите вручную:"
        print_info "Ubuntu/Debian: sudo apt-get install simplescreenrecorder"
        print_info "Fedora: sudo dnf install simplescreenrecorder"
        print_info "Arch: sudo pacman -S simplescreenrecorder"
        return 1
    fi

    # Создание конфигурационного файла
    if [ ! -f "~/.config/simplescreenrecorder/settings.conf" ]; then
        print_info "Запустите SimpleScreenRecorder для создания конфигурации:"
        print_info "simplescreenrecorder --settings"
        print_warning "Нажмите Ctrl+C после настройки для продолжения"
        simplescreenrecorder --settings || true
    fi

    print_success "SimpleScreenRecorder настроен"
}

# Создание структуры директорий
create_directories() {
    print_info "Создание структуры директорий..."

    # Основные директории
    mkdir -p logs
    mkdir -p recordings
    mkdir -p config
    mkdir -p docs

    # Создание файла конфигурации если не существует
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_info "Создан файл конфигурации .env из примера"
        else
            cat > .env << EOF
# Конфигурация MQTT Recording Controller

# Настройки MQTT брокера
MQTT_BROKER=localhost
MQTT_PORT=1883
MQTT_USERNAME=
MQTT_PASSWORD=

# Настройки записи
RECORDING_COMMAND=simplescreenrecorder --start-recording
STOP_COMMAND=simplescreenrecorder --stop-recording
OUTPUT_DIR=./recordings

# Настройки логирования
LOG_DIR=./logs
LOG_FORMATS=jsonl,kdenlive

# Настройки устройства
DEVICE_ID=lecture_mic_001
LED_BRIGHTNESS=100

# Настройки безопасности
MQTT_USE_TLS=false
MQTT_CA_CERT=
MQTT_CLIENT_CERT=
MQTT_CLIENT_KEY=

# Настройки поведения
AUTO_SPLIT_BY_TOPIC=true
MAX_RECORDING_HOURS=2
CLEANUP_OLD_DAYS=30
EOF
            print_info "Создан файл конфигурации .env"
        fi
    fi

    print_success "Структура директорий создана"
}

# Настройка автозапуска
setup_autostart() {
    print_info "Настройка автозапуска..."

    read -p "Добавить в автозагрузку? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Создание systemd сервиса
        SERVICE_FILE="/etc/systemd/system/mqtt-recording-controller.service"

        cat > /tmp/mqtt-recording-controller.service << EOF
[Unit]
Description=MQTT Recording Controller
After=network.target mosquitto.service
Wants=mosquitto.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment="PATH=$(pwd)/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$(pwd)/venv/bin/python $(pwd)/run.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

        sudo mv /tmp/mqtt-recording-controller.service $SERVICE_FILE
        sudo systemctl daemon-reload
        sudo systemctl enable mqtt-recording-controller

        print_success "Сервис добавлен в автозагрузку"
        print_info "Команды управления:"
        print_info "  sudo systemctl start mqtt-recording-controller"
        print_info "  sudo systemctl stop mqtt-recording-controller"
        print_info "  sudo systemctl status mqtt-recording-controller"
        print_info "  journalctl -u mqtt-recording-controller -f"
    else
        print_info "Автозагрузка не настроена"
    fi
}

# Тестирование установки
test_installation() {
    print_info "Тестирование установки..."

    # Проверка Python окружения
    if [ -d "venv" ]; then
        source venv/bin/activate
        python -c "import paho.mqtt.client; import dotenv; print('Python зависимости: OK')"
    fi

    # Проверка MQTT брокера
    if command -v mosquitto_sub &> /dev/null; then
        timeout 2 mosquitto_sub -t "test_install" -C 1 > /dev/null 2>&1 &
        TEST_PID=$!
        sleep 1
        mosquitto_pub -t "test_install" -m "OK" > /dev/null 2>&1
        if wait $TEST_PID 2>/dev/null; then
            print_success "MQTT брокер: OK"
        else
            print_warning "MQTT брокер: проблемы с подключением"
        fi
    fi

    # Проверка SimpleScreenRecorder
    if command -v simplescreenrecorder &> /dev/null; then
        print_success "SimpleScreenRecorder: OK"
    else
        print_warning "SimpleScreenRecorder: не найден"
    fi

    # Проверка структуры директорий
    if [ -d "logs" ] && [ -d "recordings" ] && [ -f ".env" ]; then
        print_success "Структура проекта: OK"
    else
        print_warning "Структура проекта: неполная"
    fi

    print_success "Тестирование завершено"
}

# Показать справку
show_help() {
    echo "Использование: $0 [опции]"
    echo
    echo "Опции:"
    echo "  --help, -h        Показать эту справку"
    echo "  --no-deps         Пропустить установку зависимостей"
    echo "  --no-mqtt         Пропустить настройку MQTT"
    echo "  --no-recorder     Пропустить настройку записи"
    echo "  --no-autostart    Пропустить настройку автозагрузки"
    echo "  --test-only       Только тестирование"
    echo
    echo "Примеры:"
    echo "  $0               Полная установка"
    echo "  $0 --no-deps     Установка без зависимостей"
    echo "  $0 --test-only   Только тестирование"
}

# Основная функция
main() {
    echo "========================================"
    echo "  Установка MQTT Recording Controller  "
    echo "========================================"
    echo

    # Парсинг аргументов
    INSTALL_DEPS=true
    SETUP_MQTT=true
    SETUP_RECORDER=true
    SETUP_AUTOSTART=true
    TEST_ONLY=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --help|-h)
                show_help
                exit 0
                ;;
            --no-deps)
                INSTALL_DEPS=false
                shift
                ;;
            --no-mqtt)
                SETUP_MQTT=false
                shift
                ;;
            --no-recorder)
                SETUP_RECORDER=false
                shift
                ;;
            --no-autostart)
                SETUP_AUTOSTART=false
                shift
                ;;
            --test-only)
                TEST_ONLY=true
                shift
                ;;
            *)
                print_error "Неизвестный аргумент: $1"
                show_help
                exit 1
                ;;
        esac
    done

    # Проверка прав
    check_root

    # Определение дистрибутива
    detect_distro

    if [ "$TEST_ONLY" = true ]; then
        test_installation
        exit 0
    fi

    # Установка зависимостей
    if [ "$INSTALL_DEPS" = true ]; then
        install_system_deps
    fi

    # Настройка Python окружения
    setup_python_env

    # Настройка MQTT
    if [ "$SETUP_MQTT" = true ]; then
        setup_mqtt
    fi

    # Настройка записи
    if [ "$SETUP_RECORDER" = true ]; then
        setup_screen_recorder
    fi

    # Создание директорий
    create_directories

    # Настройка автозапуска
    if [ "$SETUP_AUTOSTART" = true ]; then
        setup_autostart
    fi

    # Тестирование
    test_installation

    echo
    echo "========================================"
    print_success "Установка завершена успешно!"
    echo "========================================"
    echo
    echo "Следующие шаги:"
    echo "1. Отредактируйте файл конфигурации: nano .env"
    echo "2. Запустите контроллер: ./run.py"
    echo "3. Для тестирования используйте: python examples/test_device.py --interactive"
    echo "4. Проверьте логи: tail -f logs/recording_events.jsonl"
    echo
    echo "Документация:"
    echo "- README.md - Основная документация"
    echo "- docs/protocol.md - Протокол MQTT"
    echo
    echo "Удачи в использовании!"
}

# Запуск основной функции
main "$@"
