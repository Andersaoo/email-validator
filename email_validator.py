import sys
import dns.resolver
import smtplib
import socket
import time

def get_mx_records(domain):
    """
    Пытаемся получить MX-записи для домена.
    Возвращаем список кортежей (приоритет, сервер), отсортированный по приоритету.
    Если домен не существует — вернём None.
    Если MX-записей нет — вернём пустой список.
    """
    try:
        # Запрашиваем MX-записи
        answers = dns.resolver.resolve(domain, 'MX')
        # Извлекаем приоритет и имя сервера (убираем точку в конце)
        mx_records = [(rdata.preference, str(rdata.exchange).rstrip('.')) for rdata in answers]
        # Сортируем по приоритету (меньше число — выше приоритет)
        mx_records.sort(key=lambda x: x[0])
        return mx_records
    except dns.resolver.NXDOMAIN:
        # Такой домен вообще не существует
        return None
    except dns.resolver.NoAnswer:
        # Домен есть, но у него нет MX-записей (может быть, только A-запись)
        return []
    except dns.resolver.Timeout:
        # DNS-сервер не ответил вовремя — считаем, что что-то не так
        return []
    except Exception as e:
        # Любая другая ошибка DNS (например, неправильное имя)
        print(f"Ошибка DNS для {domain}: {e}")
        return []

def smtp_verify_user(mx_host, email, timeout=10):
    """
    Подключаемся к почтовому серверу mx_host и пытаемся проверить,
    существует ли ящик email, используя команду RCPT TO.
    Возвращаем:
      - True  — сервер подтвердил, что ящик есть
      - False — сервер сказал, что такого ящика нет
      - None  — не удалось проверить (ошибка соединения, сервер не даёт проверять и т.п.)
    """
    try:
        # Создаём SMTP-соединение с таймаутом
        server = smtplib.SMTP(timeout=timeout)
        server.connect(mx_host, 25)
        # Представляемся серверу (HELO / EHLO)
        server.ehlo_or_helo_if_needed()

        # Указываем отправителя — берём фиктивный адрес, чтобы не светить реальный
        # Некоторые серверы могут проверять существование отправителя, но для проверки получателя это не критично
        fake_sender = "verify@example.com"
        server.mail(fake_sender)

        # Пытаемся проверить получателя (команда RCPT TO)
        code, message = server.rcpt(email)
        server.quit()

        # Коды ответов SMTP:
        # 250 — OK, пользователь существует
        # 251 — пользователь не локальный, но сервер согласен принять (тоже считаем успехом)
        # 550 — пользователь не существует
        # 553 — ящик не существует
        if code in (250, 251):
            return True
        elif code in (550, 553):
            return False
        else:
            # Другие коды (например, 450 временная ошибка) — не можем точно сказать
            return None

    except (socket.timeout, socket.error, smtplib.SMTPException) as e:
        # Ошибки соединения или протокола — сервер недоступен или отвалился
        print(f"SMTP-ошибка при подключении к {mx_host}: {e}")
        return None
    except Exception as e:
        # Всё остальное, что может пойти не так
        print(f"Неожиданная ошибка SMTP: {e}")
        return None

def verify_email(email):
    """
    Основная функция, которая проверяет один email.
    Возвращает строку с одним из трёх статусов:
      - "домен валиден"                     (есть MX и пользователь существует)
      - "домен отсутствует"                  (домен не существует или ящик не найден)
      - "MX-записи отсутствуют или некорректны" (нет MX или проверка SMTP не удалась)
    """
    # Проверяем, есть ли @ и не пустые ли части
    if '@' not in email:
        return "некорректный email (нет @)"
    local, domain = email.rsplit('@', 1)
    if not local or not domain:
        return "некорректный email"

    # Шаг 1: получаем MX-записи
    mx_records = get_mx_records(domain)
    if mx_records is None:
        return "домен отсутствует"
    if not mx_records:
        return "MX-записи отсутствуют или некорректны"

    # Берём сервер с самым высоким приоритетом (первый после сортировки)
    priority, mx_host = mx_records[0]

    # Шаг 2: проверяем существование пользователя через SMTP
    result = smtp_verify_user(mx_host, email)

    if result is True:
        return "домен валиден"
    elif result is False:
        # Сервер явно сказал, что такого ящика нет
        return "домен отсутствует"
    else:
        # Не смогли проверить — относим к категории "проблемы с MX"
        return "MX-записи отсутствуют или некорректны"

def main():
    # Читаем email-адреса из аргументов командной строки
    if len(sys.argv) < 2:
        print("Использование: python email_validator.py email1 [email2 ...]")
        sys.exit(1)

    emails = sys.argv[1:]
    for email in emails:
        status = verify_email(email)
        print(f"{email}: {status}")

if __name__ == "__main__":
    main()