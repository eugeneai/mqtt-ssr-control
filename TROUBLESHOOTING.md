# Руководство по устранению неполадок
## MQTT Recording Controller

## Содержание
1. [Общие принципы устранения неполадок](#общие-принципы-устранения-неполадок)
2. [Быстрая диагностика](#быстрая-диагностика)
3. [Проблемы с MQTT](#проблемы-с-mqtt)
4. [Проблемы с записью экрана](#проблемы-с-записью-экрана)
5. [Проблемы с устройствами](#проблемы-с-устройствами)
6. [Проблемы с файловой системой](#проблемы-с-файловой-системой)
7. [Проблемы с сетью](#проблемы-с-сетью)
8. [Проблемы с производительностью](#проблемы-с-производительностью)
9. [Восстановление после сбоев](#восстановление-после-сбоев)
10. [Часто задаваемые вопросы](#часто-задаваемые-вопросы)

## Общие принципы устранения неполадок

### Методология диагностики
1. **Определите симптомы**: Что именно не работает?
2. **Проверьте логи**: Какие ошибки записаны в журналах?
3. **Воспроизведите проблему**: Можно ли воспроизвести ошибку?
4. **Изолируйте компонент**: Какой компонент вызывает проблему?
5. **Примените решение**: Используйте соответствующее решение
6. **Проверьте результат**: Убедитесь, что проблема решена

### Инструменты диагностики
```bash
# Основные команды для диагностики
sudo systemctl status mqtt-recording-controller  # Статус службы
journalctl -u mqtt-recording-controller -f       # Логи в реальном времени
tail -f logs/recording_events.jsonl              # Журнал событий
mosquitto_sub -t "#" -v                          # Мониторинг MQTT
htop                                             # Мониторинг ресурсов
```

### Структура логов
```
logs/
├── mqtt_controller.log          # Основной лог приложения
├── recording_events.jsonl       # События записи
├── system.log                   # Системные сообщения
└── error.log                    # Ошибки приложения
```

## Быстрая диагностика

### Чек-лист быстрой диагностики

#### Шаг 1: Проверка основных служб
```bash
# 1. Проверка MQTT брокера
sudo systemctl status mosquitto
# Должно быть: active (running)

# 2. Проверка контроллера
sudo systemctl status mqtt-recording-controller
# Должно быть: active (running)

# 3. Проверка SimpleScreenRecorder
which simplescreenrecorder
# Должен вернуть путь к исполняемому файлу
```

#### Шаг 2: Проверка подключений
```bash
# 1. Проверка MQTT подключения
mosquitto_pub -t "test" -m "test" && echo "MQTT OK" || echo "MQTT ERROR"

# 2. Проверка сетевых портов
netstat -tlnp | grep -E "(1883|8883)"
# Должны быть открыты порты MQTT

# 3. Проверка дискового пространства
df -h /  # Проверка свободного места
```

#### Шаг 3: Проверка конфигурации
```bash
# 1. Проверка файла конфигурации
cat .env | grep -v "^#" | grep -v "^$"

# 2. Проверка прав доступа
ls -la .env recordings/ logs/

# 3. Проверка зависимостей
python3 -c "import paho.mqtt.client; import dotenv; print('Зависимости OK')"
```

### Скрипт автоматической диагностики
```bash
#!/bin/bash
# diagnostic.sh - Скрипт автоматической диагностики

echo "=== Диагностика MQTT Recording Controller ==="
echo "Время: $(date)"
echo ""

# Проверка служб
echo "1. Проверка служб:"
services=("mosquitto" "mqtt-recording-controller")
for service in "${services[@]}"; do
    status=$(systemctl is-active $service 2>/dev/null)
    if [ "$status" = "active" ]; then
        echo "  ✅ $service: активна"
    else
        echo "  ❌ $service: не активна"
    fi
done

echo ""

# Проверка портов
echo "2. Проверка портов:"
ports=("1883" "8883")
for port in "${ports[@]}"; do
    if netstat -tln | grep -q ":$port "; then
        echo "  ✅ Порт $port: открыт"
    else
        echo "  ❌ Порт $port: закрыт"
    fi
done

echo ""

# Проверка дискового пространства
echo "3. Проверка дискового пространства:"
df -h . | tail -1 | awk '{print "  📊 Использовано: "$3" из "$2" ("$5")"}'

echo ""

# Проверка логов
echo "4. Проверка последних ошибок:"
if [ -f "logs/error.log" ]; then
    errors=$(tail -5 logs/error.log | grep -i error)
    if [ -z "$errors" ]; then
        echo "  ✅ Ошибок не обнаружено"
    else
        echo "  ⚠️  Обнаружены ошибки:"
        echo "$errors" | sed 's/^/    /'
    fi
else
    echo "  ℹ️  Файл логов не найден"
fi

echo ""
echo "=== Диагностика завершена ==="
```

## Проблемы с MQTT

### Симптом: Не удается подключиться к MQTT брокеру

#### Возможные причины и решения:
1. **MQTT брокер не запущен**
   ```bash
   # Решение: Запустите брокер
   sudo systemctl start mosquitto
   sudo systemctl enable mosquitto
   ```

2. **Неверные настройки подключения**
   ```bash
   # Проверьте настройки в .env
   grep -E "(MQTT_BROKER|MQTT_PORT)" .env
   
   # Решение: Исправьте настройки
   # MQTT_BROKER=localhost
   # MQTT_PORT=1883
   ```

3. **Брандмауэр блокирует подключение**
   ```bash
   # Проверьте правила брандмауэра
   sudo iptables -L -n | grep 1883
   
   # Решение: Разрешите порт
   sudo ufw allow 1883/tcp
   ```

4. **Проблемы с аутентификацией**
   ```bash
   # Проверьте логи аутентификации
   sudo tail -f /var/log/mosquitto/mosquitto.log | grep -i auth
   
   # Решение: Проверьте логин/пароль
   # Или временно отключите аутентификацию для тестирования
   ```

#### Диагностические команды:
```bash
# Тестирование подключения
mosquitto_sub -h localhost -p 1883 -t "test" -v &
sleep 1
mosquitto_pub -h localhost -p 1883 -t "test" -m "OK"
# Если видите "test OK" - подключение работает

# Проверка сетевой связности
ping -c 4 localhost
telnet localhost 1883
```

### Симптом: Сообщения не доставляются

#### Возможные причины:
1. **Неправильный QoS**
   ```python
   # Решение: Используйте QoS 1 для важных сообщений
   client.publish(topic, message, qos=1)
   ```

2. **Превышен лимит сообщений**
   ```bash
   # Проверьте настройки Mosquitto
   grep -E "(max_queued_messages|max_inflight)" /etc/mosquitto/mosquitto.conf
   
   # Решение: Увеличьте лимиты
   # max_queued_messages 1000
   # max_inflight_messages 100
   ```

3. **Проблемы с retain сообщениями**
   ```bash
   # Очистите retain сообщения
   mosquitto_pub -t "recording/status" -n -r
   ```

#### Диагностика:
```bash
# Мониторинг системных топиков
mosquitto_sub -t "\$SYS/#" -v

# Проверка статистики сообщений
mosquitto_sub -t "\$SYS/broker/messages/#" -v
```

### Симптом: Высокая задержка сообщений

#### Решения:
1. **Оптимизация сетевых настроек**
   ```bash
   # Настройте TCP параметры
   sudo sysctl -w net.core.rmem_max=262144
   sudo sysctl -w net.core.wmem_max=262144
   ```

2. **Уменьшите размер сообщений**
   ```python
   # Используйте сжатие для больших сообщений
   import zlib
   compressed = zlib.compress(json.dumps(data).encode())
   ```

3. **Настройте keepalive**
   ```python
   # Увеличьте интервал keepalive
   client.connect(broker, port, keepalive=120)
   ```

## Проблемы с записью экрана

### Симптом: Запись не запускается

#### Диагностика:
```bash
# 1. Проверьте наличие SimpleScreenRecorder
which simplescreenrecorder

# 2. Проверьте версию
simplescreenrecorder --version

# 3. Проверьте запуск вручную
simplescreenrecorder --start-recording --output-file test.mkv &
sleep 2
simplescreenrecorder --stop-recording

# 4. Проверьте файл
ls -lh test.mkv
```

#### Возможные решения:
1. **SimpleScreenRecorder не установлен**
   ```bash
   # Установите SimpleScreenRecorder
   sudo apt-get install simplescreenrecorder
   ```

2. **Недостаточно прав**
   ```bash
   # Дайте права на запись
   sudo chmod +x /usr/bin/simplescreenrecorder
   
   # Или запустите от root (не рекомендуется)
   sudo simplescreenrecorder --settings
   ```

3. **Проблемы с конфигурацией**
   ```bash
   # Создайте конфигурацию
   simplescreenrecorder --settings
   # Настройте и сохраните
   ```

4. **Конфликт с другими программами записи**
   ```bash
   # Закройте другие программы записи
   pkill -f "obs|kazam|recordmydesktop"
   ```

### Симптом: Запись прерывается

#### Диагностика:
```bash
# 1. Проверьте процессы записи
ps aux | grep -i screenrecorder

# 2. Проверьте использование ресурсов
top -p $(pgrep -f simplescreenrecorder)

# 3. Проверьте логи SimpleScreenRecorder
tail -f ~/.config/simplescreenrecorder/log.txt
```

#### Решения:
1. **Недостаточно памяти**
   ```bash
   # Увеличьте swap
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   ```

2. **Перегрев процессора**
   ```bash
   # Проверьте температуру
   sensors
   
   # Уменьшите качество записи
   # В настройках: качество -> среднее
   ```

3. **Проблемы с диском**
   ```bash
   # Проверьте скорость записи
   dd if=/dev/zero of=testfile bs=1G count=1 oflag=direct
   
   # Используйте SSD или быстрый диск
   ```

### Симптом: Плохое качество записи

#### Диагностика:
```bash
# Анализ видеофайла
ffprobe -v error -show_format -show_streams recording.mkv

# Проверка битрейта
ffprobe -v error -select_streams v:0 \
  -show_entries stream=bit_rate \
  -of default=noprint_wrappers=1:nokey=1 recording.mkv
```

#### Решения:
1. **Увеличьте битрейт**
   ```bash
   # В настройках SimpleScreenRecorder:
   # Видео битрейт: 5000-10000 kbps
   ```

2. **Уменьшите разрешение**
   ```bash
   # Масштаб: 0.75 или 0.5
   # Или выберите фиксированную область
   ```

3. **Используйте аппаратное кодирование**
   ```bash
   # В настройках кодера:
   # H.264 NVENC (для NVIDIA)
   # H.264 VAAPI (для Intel/AMD)
   ```

### Симптом: Нет звука в записи

#### Диагностика:
```bash
# 1. Проверьте аудиоустройства
arecord -l
pactl list sources

# 2. Проверьте аудио в файле
ffprobe -v error -select_streams a:0 \
  -show_entries stream=codec_name,sample_rate,channels \
  -of default=noprint_wrappers=1 recording.mkv

# 3. Тест записи звука
arecord -d 5 -f cd test.wav
aplay test.wav
```

#### Решения:
1. **Выберите правильное аудиоустройство**
   ```bash
   # В настройках SimpleScreenRecorder:
   # Источник звука: PulseAudio -> Монитор
   ```

2. **Увеличьте уровень звука**
   ```bash
   # Проверьте уровни
   alsamixer
   
   # Или используйте pavucontrol
   sudo apt-get install pavucontrol
   pavucontrol
   ```

3. **Проверьте миксинг звука**
   ```bash
   # Включите мониторинг вывода
   pactl load-module module-loopback latency_msec=1
   ```

## Проблемы с устройствами

### Симптом: Кнопки не работают

#### Диагностика для GPIO (Raspberry Pi):
```bash
# 1. Проверьте подключение GPIO
gpio readall

# 2. Проверьте права доступа
ls -l /dev/gpiomem
# Должно быть: crw-rw---- 1 root gpio

# 3. Тест кнопки вручную
echo "17" > /sys/class/gpio/export
echo "in" > /sys/class/gpio/gpio17/direction
cat /sys/class/gpio/gpio17/value
# Нажмите кнопку - значение должно измениться
```

#### Решения:
1. **Добавьте пользователя в группу gpio**
   ```bash
   sudo usermod -a -G gpio $USER
   # Перезайдите в систему
   ```

2. **Проверьте физическое подключение**
   ```
   Кнопка должна быть подключена:
   - Один контакт к GPIO пину
   - Другой контакт к GND
   - Используйте подтягивающий резистор или
     включите внутреннюю подтяжку в коде
   ```

3. **Настройте debounce**
   ```python
   # В коде устройства
   GPIO.add_event_detect(pin, GPIO.FALLING, 
                        callback=callback, 
                        bouncetime=200)  # 200ms debounce
   ```

### Симптом: Светодиоды не горят

#### Диагностика:
```bash
# 1. Проверьте подключение
# Светодиод: анод(+) -> резистор -> GPIO
#           катод(-) -> GND

# 2. Тест светодиода вручную
echo "22" > /sys/class/gpio/export
echo "out" > /sys/class/gpio/gpio22/direction
echo "1" > /sys/class/gpio/gpio22/value  # Включить
echo "0" > /sys/class/gpio/gpio22/value  # Выключить
```

#### Решения:
1. **Используйте правильный резистор**
   ```
   Для 3.3V и светодиода 2V, 20mA:
   R = (3.3 - 2) / 0.02 = 65 Ом
   Используйте резистор 68-100 Ом
   ```

2. **Проверьте полярность**
   ```
   Анод (+) - длинная ножка
   Катод (-) - короткая ножка, метка на корпусе
   ```

3. **Увеличьте яркость в коде**
   ```python
   # Используйте ШИМ для управления яркостью
   led = GPIO.PWM(pin, 100)  # Частота 100Hz
   led.start(0)  # Начальная яркость 0%
   led.ChangeDutyCycle(50)  # Установить яркость 50%
   ```

### Симптом: Устройство не подключается по WiFi

#### Диагностика:
```bash
# 1. Проверьте статус WiFi
iwconfig wlan0
sudo iwlist wlan0 scan | grep -E "(ESSID|Signal)"

# 2. Проверьте конфигурацию
cat /etc/wpa_supplicant/wpa_supplicant.conf

# 3. Проверьте логи WiFi
sudo journalctl -u wpa_supplicant --since "5 minutes ago"
```

#### Решения:
1. **Проверьте SSID и пароль**
   ```bash
   # Обновите конфигурацию WiFi
   sudo nano /etc/wpa_supplicant/wpa_supplicant.conf
   # network={
   #     ssid="Ваш_SSID"
   #     psk="Ваш_пароль"
   # }
   
   # Перезапустите WiFi
   sudo wpa_cli -i wlan0 reconfigure
   ```

2. **Проверьте мощность сигнала**
   ```bash
   # Если сигнал слабый, используйте WiFi усилитель
   # или переместите устройство ближе к роутеру
   ```

3. **Настройте статический IP**
   ```bash
   # /etc/dhcpcd.conf
   interface wlan0
   static ip_address=192.168.1.100/24
   static routers=192.168.1.1
   static domain_name_servers=192.168.1.1 8.8.8.8
   ```

## Проблемы с файловой системой

### Симптом: Недостаточно места на диске

#### Диагностика:
```bash
# 1. Проверьте использование диска
df -h
du -sh recordings/* | sort -rh | head -10

# 2. Найдите большие файлы
find recordings/ -type f -size +100M -exec ls -lh {} \;

# 3. Проверьте квоты
quota -u $USER
```

#### Решения:
1. **Очистите старые записи**
   ```bash
   # Удалите записи старше 30 дней
   find recordings/ -name "*.mkv" -mtime +30 -delete
   
   # Или используйте встроенную очистку
   python -c "from recording_manager import RecordingManager; rm = RecordingManager(config); rm.cleanup_old_recordings(30)"
   ```

2. **Увеличьте размер диска**
   ```bash
   # Для Raspberry Pi с microSD
   sudo raspi-config
   # Advanced Options -> Expand Filesystem
   
   # Или используйте внешний диск
   sudo mount /dev/sda1 /mnt/external
   ln -sf /mnt/external/recordings recordings
   ```

3. **Настройте автоматическую очистку**
   ```bash
   # Добавьте в crontab
   crontab -e
   # 0 2 * * * find /path/to/recordings -name "*.mkv" -mtime +30 -delete
   ```

### Симптом: Ошибки записи файлов

#### Диагностика:
```bash
# 1. Проверьте права доступа
ls -la recordings/
stat recordings/latest.mkv

# 2. Проверьте файловую систему
sudo fsck /dev/mmcblk0p2

# 3. Проверьте inodes
df -i
```

#### Решения:
1. **Исправьте права доступа**
   ```bash
   sudo chown -R $USER:$USER recordings/
   sudo chmod -R 755 recordings/
   ```

2. **Используйте другую файловую систему**
   ```bash
   # Для записей лучше использовать ext4 или xfs
   sudo mkfs.ext4 /dev/sda1
   sudo mount /dev/sda1 /mnt/recordings
   ```

3. **Увеличьте лимит открытых файлов**
   ```bash
   # /etc/security/limits.conf
   * soft nofile 65536
   * hard nofile 65536
   ```

## Проблемы с сетью

### Симптом: Высокая задержка сети

#### Диагностика:
```bash
# 1. Проверьте пинг до MQTT брокера
ping -c 10 mqtt-broker.local

# 2. Проверьте потери пакетов
mtr --report --report-cycles 10 mqtt-broker.local

# 3. Проверьте сетевую нагрузку
iftop -n
```

#### Решения:
1. **Оптимизируйте сетевые настройки**
   ```bash
   # Увеличьте буферы TCP
   sudo sysctl -w net.core.rmem_max=26214400
   sudo sysctl -w net.core.wmem_max=26214400
   sudo sysctl -w net.ipv4.tcp_rmem="4096 87380 26214400"
   sudo sysctl -w net.ipv4.tcp_wmem="4096 65536 26214400"
   ```

2. **Используйте проводное соединение**
   ```bash
   # WiFi может быть нестабильным для записи
   # Используйте Ethernet для надежности
   ```

3. **Настройте QoS на роутере**
   ```
   Настройте приоритет трафика MQTT (порт 1883/8883)
   на вашем роутере для уменьшения задержки
   ```

### Симптом: Прерывистое соединение

#### Диагностика:
```bash
# 1. Мониторинг соединения
sudo tcpdump -i any port 1883 -c 100

# 2. Проверьте логи сети
sudo journalctl -u systemd-networkd --since "1 hour ago"

# 3. Проверьте ARP таблицу
arp -a
```

#### Решения:
1. **Настройте статический ARP**
   ```bash
   sudo arp -s mqtt-broker.local 192.168.1.100
   ```

2. **Используйте keepalive**
   ```python
   # В коде MQTT клиента
   client.connect(broker, port, keepalive=60)
   client.reconnect_delay_set(min_delay=1, max_delay=120)
   ```

3. **Настройте сетевой мост**
   ```bash
   # Если используете виртуализацию
   sudo brctl addbr br0
   sudo brctl addif br0 eth0
   sudo ifconfig br0 up
   ```

## Проблемы с производительностью

### Симптом: Высокая загрузка CPU

#### Диагностика:
```bash
# 1. Найдите процессы с высокой загрузкой
top -b -n 1 | head -20
pidstat 1 5

# 2. Проверьте прерывания
cat /proc/interrupts | head -20

# 3. Проверьте температуру
vcgencmd measure_temp
```

#### Решения:
1. **Оптимизируйте настройки записи**
   ```bash
   # Уменьшите качество записи
   # FPS: 30 -> 25
   # Битрейт: 5000 -> 3000 kbps
   # Разрешение: 1920x1080 -> 1280x720
   ```

2. **Используйте аппаратное кодирование**
   ```bash
   # Включите аппаратное кодирование в настройках
   # Кодер: H.264 (NVENC/VAAPI/QSV)
   ```

3. **Настройте планировщик процессов**
   ```bash
   # Установите высокий приоритет для записи
   sudo renice -n -10 $(pgrep simplescreenrecorder)
   
   # Или используйте taskset для привязки к ядрам
   taskset -cp 2,3 $(pgrep simplescreenrecorder)
   ```

### Симптом: Высокое использование памяти

#### Диагностика:
```bash
# 1. Проверьте использование памяти
free -h
cat /proc/meminfo | grep -E "(MemTotal|MemFree|Buffers|Cached)"

# 2. Найдите процессы с утечкой памяти
ps aux --sort=-%mem | head -10

# 3. Проверьте swap
swapon --show
```

#### Решения:
1. **Увеличьте swap**
   ```bash
   sudo fallocate -l 2G /swapfile
   sudo chmod 600 /swapfile
   sudo mkswap /swapfile
   sudo swapon /swapfile
   
   # Добавьте в /etc/fstab
   /swapfile none swap sw 0 0
   ```

2. **Ограничьте использование памяти**
   ```bash
   # Используйте cgroups для ограничения
   sudo systemd-run --scope -p MemoryMax=2G simplescreenrecorder
   ```

3. **Оптимизируйте кэширование**
   ```bash
   # Настройте параметры ядра
   sudo sysctl -w vm.swappiness=10
   sudo sysctl -w vm.vfs_cache_pressure=50
   ```

## Восстановление после сбоев

### Симптом: Система не загружается

#### Восстановление:
1. **Используйте загрузочный диск**
   ```bash
   # Загрузитесь с live USB
   # Смонтируйте системный диск
   sudo mount /dev/mmcblk0p2 /mnt
   sudo mount /dev/mmcblk0p1 /mnt/boot
   
   # Исправьте проблемы
   sudo chroot /mnt
   fsck -y /
   dpkg --configure -a
   ```

2. **Восстановите конфигурацию**
   ```bash
   # Из резервной копии
   tar -xzf backup.tar.gz -C /
   
   # Или из облака
   scp user@backup-server:/backups/latest.tar.gz .
   tar -xzf latest.tar.gz
   ```

3. **Переустановите систему**
   ```bash
   # Крайняя мера
   sudo apt-get install --reinstall mqtt-recording-controller
   sudo systemctl daemon-reload
   sudo systemctl enable --now mqtt-recording-controller
   ```

### Симптом: Потеря данных записи

#### Восстановление:
1. **Восстановите из временных файлов**
   ```bash
   # SimpleScreenRecorder создает временные файлы
   find /tmp -name "*.mkv.*" -exec cp {} recordings/ \;
   
   # Или проверьте скрытые файлы
   ls -la recordings/.*.mkv
   ```

2. **Используйте инструменты восстановления**
   ```bash
   # Для ext4 файловой системы
   sudo extundelete /dev/sda1 --restore-file recordings/lost.mkv
   
   # Или photorec для любых файлов
   sudo photorec /dev/sda1
   ```

3. **Восстановите из облачного бэкапа**
   ```bash
   # Если настроена синхронизация с облаком
   rclone copy cloud-backup:recordings/ recordings/
   ```

## Часто задаваемые вопросы

### Вопрос: Как сделать резервную копию системы?
**Ответ:**
```bash
# Полная резервная копия
sudo tar -czf backup_$(date +%Y%m%d).tar.gz \
  --exclude=./recordings/*.mkv \
  --exclude=./venv \
  .

# Или используйте rsync
rsync -avz --progress . backup-server:/backups/recording-controller/
```

### Вопрос: Как обновить систему?
**Ответ:**
```bash
# Обновление из git
cd mqtt-py-test
git pull origin main

# Обновление зависимостей
source venv/bin/activate
pip install -r requirements.txt --upgrade

# Перезапуск службы
sudo systemctl restart mqtt-recording-controller
```

### Вопрос: Как добавить новое устройство?
**Ответ:**
1. Подключите устройство к сети
2. Настройте MQTT клиент на устройстве
3. Добавьте устройство в конфигурацию:
```yaml
devices:
  - id: "new_device_001"
    type: "button"
    topic: "device/button/new"
    actions:
      - "start_recording"
      - "stop_recording"
```

### Вопрос: Как настроить удаленный доступ?
**Ответ:**
```bash
# 1. Настройте VPN (рекомендуется)
sudo apt-get install wireguard
# Следуйте инструкции в SECURITY.md

# 2. Или используйте SSH туннель
ssh -L 1883:localhost:1883 user@recording-pi

# 3. Или настройте обратный прокси
# с аутентификацией и TLS
```

### Вопрос: Как мониторить систему в реальном времени?
**Ответ:**
```bash
# 1. Используйте встроенный мониторинг
mosquitto_sub -t "monitoring/#" -v

# 2. Или настройте Grafana + Prometheus
# Инструкции в MONITORING.md

# 3. Или используйте веб-интерфейс
# Запустите: python -m http.server 8080
# Откройте: http://localhost:8080/status.html
```

### Вопрос: Как оптимизировать для низкопроизводительного оборудования?
**Ответ:**
1. Уменьшите качество записи (битрейт, FPS, разрешение)
2. Используйте аппаратное кодирование если доступно
3. Увеличьте swap память
4. Отключите ненужные службы
5. Используйте легковесный дистрибутив (Raspberry Pi OS Lite)

### Вопрос: Как интегрировать с другими системами?
**Ответ:**
1. **С LMS (Moodle, Canvas)**: Используйте SCORM экспорт
2. **С календарем**: Используйте календарные события для автоматического запуска
3. **С системой тикетов**: Отправляйте уведомления при ошибках
4. **С облачным хранилищем**: Настройте автоматическую загрузку записей

### Вопрос: Как обеспечить безопасность системы?
**Ответ:**
1. Используйте TLS для MQTT
2. Настройте аутентификацию и ACL
3. Регулярно обновляйте систему
4. Используйте брандмауэр
5. Ведите аудит действий
6. Подробнее в SECURITY.md

---

## Заключение

Данное руководство охватывает наиболее распространенные проблемы и их решения. Если вы столкнулись с проблемой, которая не описана здесь:

1. Проверьте логи системы
2. Воспроизведите проблему для диагностики
3. Обратитесь к документации соответствующего компонента
4. Создайте issue в репозитории проекта

Помните: регулярное обслуживание и мониторинг помогут предотвратить многие проблемы до их возникновения.

**Последнее обновление:** Январь 2024  
**Версия руководства:** 1.0.0