# Руководство по безопасности
## MQTT Recording Controller

## Содержание
1. [Обзор безопасности](#обзор-безопасности)
2. [Архитектура безопасности](#архитектура-безопасности)
3. [Аутентификация и авторизация](#аутентификация-и-авторизация)
4. [Шифрование данных](#шифрование-данных)
5. [Безопасность сети](#безопасность-сети)
6. [Безопасность приложения](#безопасность-приложения)
7. [Безопасность данных](#безопасность-данных)
8. [Аудит и мониторинг](#аудит-и-мониторинг)
9. [Инциденты безопасности](#инциденты-безопасности)
10. [Соответствие требованиям](#соответствие-требованиям)

## Обзор безопасности

### Принципы безопасности
1. **Защита по умолчанию**: Все функции безопасности включены по умолчанию
2. **Минимальные привилегии**: Каждый компонент имеет только необходимые права
3. **Глубина защиты**: Многоуровневая защита на всех уровнях системы
4. **Непрерывный мониторинг**: Постоянный контроль безопасности
5. **Быстрое реагирование**: Процедуры на случай инцидентов

### Угрозы и меры защиты

| Угроза | Уровень риска | Меры защиты |
|--------|---------------|-------------|
| Неавторизованный доступ к MQTT | Высокий | TLS, аутентификация, ACL |
| Перехват данных | Средний | Шифрование трафика, VPN |
| Отказ в обслуживании | Средний | Ограничение подключений, мониторинг |
| Утечка данных | Высокий | Шифрование файлов, контроль доступа |
| Компрометация устройства | Высокий | Изоляция сети, обновления |

## Архитектура безопасности

### Компоненты безопасности
```
┌─────────────────────────────────────────────────────────┐
│                   Security Layer                         │
├─────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐│
│  │   TLS    │  │   Auth   │  │    ACL   │  │  Audit   ││
│  │  Layer   │  │  Layer   │  │  Layer   │  │  Layer   ││
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘│
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                Application Layer                         │
│  MQTT Controller • Recording Manager • Event Logger      │
└─────────────────────────────────────────────────────────┘
```

### Изоляция компонентов
```yaml
security:
  network_segmentation:
    mqtt_broker: "isolated_vlan"
    recording_controller: "trusted_zone"
    storage: "secure_zone"
    devices: "iot_vlan"
  
  process_isolation:
    recording_process: "separate_user"
    mqtt_client: "limited_privileges"
    file_access: "read_only_where_possible"
```

## Аутентификация и авторизация

### MQTT Аутентификация

#### Настройка Mosquitto
```bash
# Создание файла паролей
sudo mosquitto_passwd -c /etc/mosquitto/passwd recording_user
# Введите надежный пароль

# Создание ACL файла
sudo nano /etc/mosquitto/acl
```

#### ACL файл (access control list)
```
# Аутентификация пользователей
user recording_user
topic readwrite recording/#
topic readwrite device/#
topic readwrite control/#

user monitoring_user
topic read recording/status
topic read recording/events

user device_user
topic write device/button/#
topic read device/led/#

# Анонимный доступ (отключить в продакшене)
# user anonymous
# topic read public/#
```

#### Конфигурация Mosquitto
```ini
# /etc/mosquitto/mosquitto.conf
allow_anonymous false
password_file /etc/mosquitto/passwd
acl_file /etc/mosquitto/acl

# Дополнительные настройки безопасности
max_connections 100
max_queued_messages 1000
max_inflight_messages 100
max_keepalive 300
```

### Аутентификация устройств

#### Сертификаты устройств
```python
# Генерация сертификатов для устройств
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
import datetime

def generate_device_certificate(device_id):
    # Генерация ключа
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    
    # Создание сертификата
    subject = issuer = x509.Name([
        x509.NameAttribute(x509.NameOID.COMMON_NAME, device_id),
        x509.NameAttribute(x509.NameOID.ORGANIZATION_NAME, "Recording System"),
    ])
    
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.utcnow()
    ).not_valid_after(
        datetime.datetime.utcnow() + datetime.timedelta(days=365)
    ).add_extension(
        x509.SubjectAlternativeName([x509.DNSName(device_id)]),
        critical=False
    ).sign(key, hashes.SHA256())
    
    return key, cert
```

#### Проверка устройств
```python
class DeviceAuthenticator:
    def __init__(self, trusted_certs_dir):
        self.trusted_certs = self._load_trusted_certs(trusted_certs_dir)
        
    def authenticate_device(self, device_id, certificate):
        """Аутентификация устройства по сертификату"""
        # Проверка подписи
        if not self._verify_signature(certificate):
            return False
            
        # Проверка срока действия
        if not self._check_validity(certificate):
            return False
            
        # Проверка отзыва
        if self._is_revoked(certificate):
            return False
            
        # Проверка устройства в белом списке
        return device_id in self._get_allowed_devices()
```

## Шифрование данных

### Шифрование трафика MQTT

#### Настройка TLS для Mosquitto
```bash
# Генерация CA сертификата
openssl genrsa -out ca.key 2048
openssl req -new -x509 -days 3650 -key ca.key -out ca.crt

# Генерация сертификата сервера
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr
openssl x509 -req -days 365 -in server.csr \
  -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt

# Настройка Mosquitto
sudo cp ca.crt /etc/mosquitto/ca_certificates/
sudo cp server.crt /etc/mosquitto/certs/
sudo cp server.key /etc/mosquitto/certs/
sudo chown mosquitto:mosquitto /etc/mosquitto/certs/*
sudo chmod 600 /etc/mosquitto/certs/server.key
```

#### Конфигурация TLS
```ini
# /etc/mosquitto/mosquitto.conf
listener 8883
protocol mqtt

# TLS настройки
cafile /etc/mosquitto/ca_certificates/ca.crt
certfile /etc/mosquitto/certs/server.crt
keyfile /etc/mosquitto/certs/server.key

# Дополнительные настройки TLS
tls_version tlsv1.2
require_certificate true
use_identity_as_username true
```

### Шифрование файлов записей

#### Шифрование на лету
```python
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os

class RecordingEncryptor:
    def __init__(self, encryption_key):
        self.cipher = Fernet(encryption_key)
        
    @staticmethod
    def generate_key(password: str, salt: bytes = None):
        """Генерация ключа из пароля"""
        if salt is None:
            salt = os.urandom(16)
            
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
        
    def encrypt_file(self, input_path, output_path):
        """Шифрование файла записи"""
        with open(input_path, 'rb') as f:
            data = f.read()
            
        encrypted_data = self.cipher.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted_data)
            
    def decrypt_file(self, input_path, output_path):
        """Расшифровка файла записи"""
        with open(input_path, 'rb') as f:
            encrypted_data = f.read()
            
        decrypted_data = self.cipher.decrypt(encrypted_data)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted_data)
```

#### Управление ключами
```python
class KeyManager:
    def __init__(self, keystore_path):
        self.keystore_path = Path(keystore_path)
        self.keystore_path.mkdir(parents=True, exist_ok=True)
        
    def store_key(self, key_id, key_data, metadata=None):
        """Безопасное хранение ключа"""
        # Шифрование ключа мастер-ключом
        encrypted_key = self._encrypt_with_master_key(key_data)
        
        # Сохранение в защищенном хранилище
        key_file = self.keystore_path / f"{key_id}.key"
        with open(key_file, 'wb') as f:
            f.write(encrypted_key)
            
        # Сохранение метаданных
        if metadata:
            meta_file = self.keystore_path / f"{key_id}.meta"
            with open(meta_file, 'w') as f:
                json.dump(metadata, f)
                
    def rotate_keys(self, key_id):
        """Ротация ключей"""
        old_key = self.load_key(key_id)
        new_key = self.generate_new_key()
        
        # Перешифровка данных новым ключом
        self._reencrypt_data(old_key, new_key)
        
        # Обновление ключа в хранилище
        self.store_key(key_id, new_key)
        
        # Уничтожение старого ключа
        self._secure_erase(old_key)
```

## Безопасность сети

### Сегментация сети
```yaml
network_segmentation:
  vlan_configuration:
    vlan_10:
      name: "management"
      subnet: "10.0.10.0/24"
      devices: ["mqtt_broker", "controller"]
      access: "restricted"
      
    vlan_20:
      name: "recording"
      subnet: "10.0.20.0/24"
      devices: ["recording_stations"]
      access: "controlled"
      
    vlan_30:
      name: "storage"
      subnet: "10.0.30.0/24"
      devices: ["nas", "backup_server"]
      access: "restricted"
      
    vlan_40:
      name: "iot_devices"
      subnet: "10.0.40.0/24"
      devices: ["buttons", "leds", "sensors"]
      access: "isolated"
```

### Правила фаервола
```bash
# iptables правила
# Базовые правила
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT

# Разрешить localhost
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# Разрешить установленные соединения
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# MQTT порт (TLS)
iptables -A INPUT -p tcp --dport 8883 -j ACCEPT

# SSH (только с доверенных IP)
iptables -A INPUT -p tcp --dport 22 -s 10.0.10.0/24 -j ACCEPT

# Веб-интерфейс (если используется)
iptables -A INPUT -p tcp --dport 8080 -s 10.0.10.0/24 -j ACCEPT

# Защита от DoS
iptables -A INPUT -p tcp --dport 8883 -m limit --limit 60/minute --limit-burst 20 -j ACCEPT
iptables -A INPUT -p tcp --dport 8883 -j DROP
```

### VPN для удаленного доступа
```bash
# Настройка WireGuard
# Генерация ключей
wg genkey | tee privatekey | wg pubkey > publickey

# Конфигурация сервера
sudo nano /etc/wireguard/wg0.conf
```
```ini
[Interface]
Address = 10.0.100.1/24
ListenPort = 51820
PrivateKey = <сервер_приватный_ключ>

# Клиент администратора
[Peer]
PublicKey = <клиент_публичный_ключ>
AllowedIPs = 10.0.100.2/32
```

## Безопасность приложения

### Защита от инъекций
```python
class SecureMQTTHandler:
    def __init__(self):
        self.allowed_topics = {
            'recording/status',
            'recording/events',
            'device/button/recording',
            'device/led/recording',
            'control/recording/start',
            'control/recording/stop',
            'control/topic/change'
        }
        
    def validate_topic(self, topic):
        """Валидация MQTT топика"""
        # Проверка на инъекции
        if not re.match(r'^[a-zA-Z0-9_/\-]+$', topic):
            raise SecurityError("Invalid topic format")
            
        # Проверка разрешенных топиков
        if topic not in self.allowed_topics:
            # Проверка wildcard топиков
            if not any(fnmatch.fnmatch(topic, pattern) 
                      for pattern in self.allowed_wildcard_topics):
                raise SecurityError("Topic not allowed")
                
        return True
        
    def validate_payload(self, payload):
        """Валидация JSON payload"""
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            raise SecurityError("Invalid JSON")
            
        # Проверка размера
        if len(payload) > 1024 * 10:  # 10KB максимум
            raise SecurityError("Payload too large")
            
        # Проверка структуры
        if not self._validate_structure(data):
            raise SecurityError("Invalid payload structure")
            
        # Санитизация данных
        sanitized_data = self._sanitize_data(data)
        
        return sanitized_data
```

### Защита от переполнения буфера
```python
class SecureBuffer:
    MAX_BUFFER_SIZE = 1024 * 1024  # 1MB
    
    def __init__(self):
        self.buffer = bytearray()
        self.size = 0
        
    def append(self, data):
        """Безопасное добавление данных в буфер"""
        if self.size + len(data) > self.MAX_BUFFER_SIZE:
            raise BufferOverflowError("Buffer size exceeded")
            
        self.buffer.extend(data)
        self.size += len(data)
        
    def clear(self):
        """Безопасная очистка буфера"""
        # Обнуление памяти перед освобождением
        for i in range(len(self.buffer)):
            self.buffer[i] = 0
            
        self.buffer = bytearray()
        self.size = 0
```

### Защита от timing attacks
```python
import hmac
import hashlib
import time
from secrets import compare_digest

class SecureComparator:
    @staticmethod
    def constant_time_compare(a, b):
        """Сравнение строк с постоянным временем"""
        return compare_digest(a, b)
        
    @staticmethod
    def validate_hmac(message, received_hmac, secret_key):
        """Проверка HMAC с постоянным временем"""
        expected_hmac = hmac.new(
            secret_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return compare_digest(received_hmac, expected_hmac)
```

## Безопасность данных

### Классификация данных
```yaml
data_classification:
  level_1:  # Публичные данные
    description: "Нечувствительная информация"
    examples: ["системные статусы", "версии ПО"]
    protection: "базовая"
    
  level_2:  # Внутренние данные
    description: "Конфиденциальная информация для внутреннего использования"
    examples: ["логи событий", "статистика использования"]
    protection: "ограниченный доступ"
    
  level_3:  # Конфиденциальные данные
    description: "Чувствительная информация"
    examples: ["файлы записей", "метаданные лекций", "личные данные"]
    protection: "шифрование, строгий контроль доступа"
    
  level_4:  # Строго конфиденциальные данные
    description: "Критически важная информация"
    examples: ["ключи шифрования", "учетные данные", "аудиторские логи"]
    protection: "изоляция, многофакторная аутентификация, мониторинг"
```