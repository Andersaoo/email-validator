# Email Domain Validator

Скрипт проверяет email-адреса:
- Наличие MX-записей домена
- Существование пользователя через SMTP‑рукопожатие (без отправки письма)

## Установка

1. Убедитесь, что установлен Python 3.6+.
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   

Использование 
Передайте один или несколько email через пробел(замените на нужные):

```bash
   python email_validator.py  user@gmail.com user@yahoo.com user@nonexistentdomain.xyz