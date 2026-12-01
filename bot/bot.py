from dotenv import load_dotenv
import paramiko
import logging
import re
import os

from telegram import Update
from telegram.ext import (
    Updater,
    CommandHandler,
    MessageHandler,
    Filters,
    ConversationHandler,
)

# Загружаем переменные окружения из файла .env
load_dotenv()

TOKEN = os.getenv("TOKEN")
HOST = os.getenv("RM_HOST")
PORT = int(os.getenv("RM_PORT"))
USERNAME = os.getenv("RM_USER")
PASSWORD = os.getenv("RM_PASSWORD")

# Подключаем логирование
logging.basicConfig(
    filename="logfile.txt",
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


# Обработчик команды /start
def start(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /start")

    # Список всех команд бота
    commands_list = [
        "/start - Запуск бота и получение списка команд",
        "/find_email - Поиск адресов электронной почты в тексте",
        "/find_phone_number - Поиск номеров телефона в тексте",
        "/verify_password - Проверка сложности пароля",
        "/get_release - Получение информации о релизе удаленного хоста",
        "/get_uname - Получение информации об архитектуре процессора, имени хоста системы и версии ядра удаленного хоста",
        "/get_uptime - Получение информации о времени работы удаленного хоста",
        "/get_df - Получение информации о состоянии файловой системы на удаленном хосте",
        "/get_free - Получение информации о состоянии оперативной памяти на удаленном хосте",
        "/get_mpstat - Получение информации о производительности системы удаленного хоста",
        "/get_w - Получение информации о работающих на удаленном хосте пользователях",
        "/get_auths - Получение информации о последних 10 входах на удаленный хост",
        "/get_critical - Получение информации о последних 5 критических событиях на удаленном хосте",
        "/get_ps - Получение информации о запущенных на удаленном хосте процессах",
        "/get_ss - Получение информации об используемых на удаленном хосте портах",
        "/get_apt_list - Получение информации об установленных на удаленном хосте пакетах",
        "/get_services - Получение информации о запущенных на удаленном хосте сервисах",
        "/get_repl_logs - Получение логов о репликации БД",
        "/get_emails - Получение данных из таблицы emails в БД",
        "/get_phone_numbers - Получение данных из таблицы phone_numbers в БД",
    ]

    # Объединяем список в одну строку с переносами для удобного вывода
    commands = "\n".join(commands_list)

    update.message.reply_text(
        f"Привет {user.full_name}!\n\nМои возможности:\n{commands}"
    )


# Обработчик для неизвестных команд или текстовых сообщений вне диалога
def text_message(update: Update, context):
    update.message.reply_text(
        "Неизвестная команда. Используйте /start для получения списка команд."
    )


# Точка входа для диалога поиска адресов электронной почты
def find_email_command(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /find_email")
    update.message.reply_text("Введите текст для поиска адресов электронной почты: ")

    return "find_email"


# Обработчик команды /find_email
def find_email(update: Update, context):
    user_input = update.message.text

    # Регулярное выражение для поиска адресов электронной почты
    email_address_regex = re.compile(r"\S+@\S+\.\S+")

    email_address_list = email_address_regex.findall(user_input)

    if not email_address_list:
        update.message.reply_text("В вашем тексте не найдены адреса электронной почты.")
        return ConversationHandler.END

    # Сохраняем найденные email-адреса
    context.user_data["saved_emails"] = email_address_list

    reply = "Найденные email-адреса:\n" + "\n".join(
        f"{i+1}. {e}" for i, e in enumerate(email_address_list)
    )
    update.message.reply_text(reply + "\n\nЗаписать найденные адреса в БД? (да/нет)")

    return "confirm_save_email"


# Обработчик сохранения найденных email-адресов в БД
def confirm_save_email(update: Update, context):
    if update.message.text.lower() == "да":
        emails = context.user_data.get("saved_emails", [])
        count = 0
        for email in emails:
            result = execute_ssh_command(
                f"docker exec -i -u postgres db_primary psql -d contacts_db -c \"INSERT INTO emails (email) VALUES ('{email}');\""
            )
            if "INSERT" in result:
                count += 1
        update.message.reply_text(
            f"Данные успешно записаны в БД: {count} из {len(emails)}."
        )
    else:
        update.message.reply_text("Данные не записаны в БД.")

    context.user_data.pop("saved_emails", None)
    return ConversationHandler.END


# Точка входа для диалога поиска телефонных номеров
def find_phone_number_command(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /find_phone_number"
    )
    update.message.reply_text("Введите текст для поиска телефонных номеров: ")

    return "find_phone_number"


# Обработчик команды /find_phone_number
def find_phone_number(update: Update, context):
    user_input = update.message.text

    # Регулярное выражение для поиска телефонных номеров
    phone_number_regex = re.compile(
        r"(?:\+7|8)[\s\-]?(?:\(?\d{3}\)?)[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}"
    )

    phone_number_list = phone_number_regex.findall(user_input)

    if not phone_number_list:
        update.message.reply_text("В вашем тексте не найдены телефонные номера")
        return ConversationHandler.END

    # Сохраняем найденные номера телефона
    context.user_data["saved_phone_numbers"] = phone_number_list

    reply = "Найденные номера телефонов:\n" + "\n".join(
        f"{i+1}. {e}" for i, e in enumerate(phone_number_list)
    )
    update.message.reply_text(
        reply + "\n\nЗаписать найденные номера телефонов в БД? (да/нет)"
    )

    return "confirm_save_phone_numbers"


# Обработчик сохранения найденных номеров телефона в БД
def confirm_save_phone_numbers(update: Update, context):
    if update.message.text.lower() == "да":
        phone_numbers = context.user_data.get("saved_phone_numbers", [])
        count = 0
        for phone_number in phone_numbers:
            result = execute_ssh_command(
                f"docker exec -i -u postgres db_primary psql -d contacts_db -c \"INSERT INTO phone_numbers (phone_number) VALUES ('{phone_number}');\""
            )
            if "INSERT" in result:
                count += 1
        update.message.reply_text(
            f"Данные успешно записаны в БД: {count} из {len(phone_numbers)}."
        )
    else:
        update.message.reply_text("Данные не записаны в БД.")

    context.user_data.pop("saved_phone_numbers", None)
    return ConversationHandler.END


# Точка входа для диалога проверки сложности пароля
def verify_password_command(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /verify_password"
    )
    update.message.reply_text("Введите пароль: ")

    return "verify_password"


# Обработчик команды /verify_password
def verify_password(update: Update, context):
    user_password = update.message.text

    # Регулярное выражение для проверки сложности пароля
    password_regex = re.compile(
        r"^(?=.*[A-Z])(?=.*[a-z])(?=.*\d)(?=.*[!@#$%^&*()]).{8,}$"
    )

    if re.match(password_regex, user_password):
        update.message.reply_text("Пароль сложный")
    else:
        update.message.reply_text("Пароль простой")

    return ConversationHandler.END


# Подключение к удаленному хосту по SSH и выполнение команды
def execute_ssh_command(command):
    # Инициализация клиента
    ssh_client = paramiko.SSHClient()

    # Автоматически добавлять ключ хоста, если он неизвестен
    ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    # Подключение к хосту по ssh
    ssh_client.connect(hostname=HOST, port=PORT, username=USERNAME, password=PASSWORD)
    logger.info(f"Подключение по ssh к {USERNAME}@{HOST}:{PORT}")

    # Выполнение команды на хосте и получение результата
    stdin, stdout, stderr = ssh_client.exec_command(command)
    logger.info(f"Выполнение команды {command}")
    data = stdout.read() + stderr.read()
    data = str(data).replace("\\n", "\n").replace("\\t", "\t")[2:-1]

    # Закрываем соединение
    ssh_client.close()
    logger.info(f"Соединение по ssh к {USERNAME}@{HOST}:{PORT} закрыто")

    return data


# Разбиение длинного текста на короткие по 4096 символов (лимит Telegram)
def send_long_message(update: Update, text: str, max_length: int = 4000):
    for i in range(0, len(text), max_length):
        chunk = text[i : i + max_length]
        update.message.reply_text(chunk)


# Обработчик команды /get_release
def get_release(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_release"
    )

    release_info = execute_ssh_command("cat /etc/os-release")

    update.message.reply_text(release_info)


# Обработчик команды /get_uname
def get_uname(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_uname")

    uname_info = execute_ssh_command("uname -a")

    update.message.reply_text(uname_info)


# Обработчик команды /get_uptime
def get_uptime(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_uptime")

    uptime_info = execute_ssh_command("uptime")

    update.message.reply_text(uptime_info)


# Обработчик команды /get_df
def get_df(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_df")

    df_info = execute_ssh_command("df -h")

    update.message.reply_text(df_info)


# Обработчик команды /get_free
def get_free(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_free")

    free_info = execute_ssh_command("free -h")

    update.message.reply_text(free_info)


# Обработчик команды /get_mpstat
def get_mpstat(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_mpstat")

    mpstat_info = execute_ssh_command("mpstat")

    update.message.reply_text(mpstat_info)


# Обработчик команды /get_w
def get_w(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_w")

    w_info = execute_ssh_command("w")

    update.message.reply_text(w_info)


# Обработчик команды /get_auths
def get_auths(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_auths")

    auths_info = execute_ssh_command("last -n 10")

    update.message.reply_text(auths_info)


# Обработчик команды /get_critical
def get_critical(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_critical"
    )

    critical_info = execute_ssh_command("journalctl -p crit -n 5 --no-pager")

    update.message.reply_text(critical_info)


# Обработчик команды /get_ps
def get_ps(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_ps")

    ps_info = execute_ssh_command("ps aux")
    send_long_message(update, ps_info)


# Обработчик команды /get_ss
def get_ss(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_ss")

    ss_info = execute_ssh_command("ss -tuln")

    send_long_message(update, ss_info)


# Точка входа для диалога получения информации об установленных пакетах
def get_apt_list_command(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_apt_list"
    )

    update.message.reply_text(
        "Выберите действие:\n - Введите all для вывода списка установленных пакетов\n - Введите название пакета для поиска информации о нём"
    )

    return "get_apt_list"


# Обработчик команды /get_apt_list
def get_apt_list(update: Update, context):
    user_input = update.message.text.strip()

    if user_input.lower() == "all":
        pckg_info = execute_ssh_command("apt list --installed")
        send_long_message(update, pckg_info)
    else:
        pckg_info = execute_ssh_command(f"apt show {user_input}")

        if "No packages found" in pckg_info:
            update.message.reply_text(f"Пакет {user_input} не найден")
        else:
            update.message.reply_text(pckg_info)

    return ConversationHandler.END


# Обработчик команды /get_services
def get_services(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_services"
    )

    services_info = execute_ssh_command(
        "systemctl list-units --type=service --state=running"
    )

    send_long_message(update, services_info)


# Обработчик команды /get_repl_logs
def get_repl_logs(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_repl_logs"
    )

    command = "docker exec -i -u postgres db_primary grep 'replication' /var/log/postgresql/postgresql.log"

    logs_info = execute_ssh_command(command)

    send_long_message(update, logs_info)


# Обработчик команды /get_emails
def get_emails(update: Update, context):
    user = update.effective_user
    logger.info(f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_emails")

    command = "docker exec -i -u postgres db_primary psql -d contacts_db -t -A -c 'SELECT email FROM emails;'"

    emails_info = execute_ssh_command(command)

    if not emails_info:
        update.message.reply_text("Таблица email-адресов пуста.")
    else:
        send_long_message(update, emails_info)


# Обработчик команды /get_phone_numbers
def get_phone_numbers(update: Update, context):
    user = update.effective_user
    logger.info(
        f"Пользователь {user.id} ({user.full_name}) вызвал команду /get_phone_numbers"
    )

    command = "docker exec -i -u postgres db_primary psql -d contacts_db -t -A -c 'SELECT phone_number FROM phone_numbers;'"

    phone_numbers_info = execute_ssh_command(command)

    if not phone_numbers_info:
        update.message.reply_text("Таблица номер телефона пуста.")
    else:
        send_long_message(update, phone_numbers_info)


def main():
    logger.info("Инициализация бота...")

    # Инициализируем объект для управления ботом
    updater = Updater(TOKEN, use_context=True)

    # Получаем диспетчер для регистрации обработчиков
    dp = updater.dispatcher

    # Создаем обработчик диалога для поиска адресов электронной почты
    conversation_handler_find_email = ConversationHandler(
        entry_points=[CommandHandler("find_email", find_email_command)],
        states={
            "find_email": [MessageHandler(Filters.text & ~Filters.command, find_email)],
            "confirm_save_email": [
                MessageHandler(Filters.text & ~Filters.command, confirm_save_email)
            ],
        },
        fallbacks=[],
    )

    # Создаем обработчик диалога для поиска телефонных номеров
    conversation_handler_find_phone_number = ConversationHandler(
        entry_points=[CommandHandler("find_phone_number", find_phone_number_command)],
        states={
            "find_phone_number": [
                MessageHandler(Filters.text & ~Filters.command, find_phone_number)
            ],
            "confirm_save_phone_numbers": [
                MessageHandler(
                    Filters.text & ~Filters.command, confirm_save_phone_numbers
                )
            ],
        },
        fallbacks=[],
    )

    # Создаем обработчик диалога для проверки сложности пароля
    conversation_handler_verify_password = ConversationHandler(
        entry_points=[CommandHandler("verify_password", verify_password_command)],
        states={
            "verify_password": [
                MessageHandler(Filters.text & ~Filters.command, verify_password)
            ],
        },
        fallbacks=[],
    )

    # Создаем обработчик диалога для получения информации об установленных пакетах
    conversation_handler_apt_list = ConversationHandler(
        entry_points=[CommandHandler("get_apt_list", get_apt_list_command)],
        states={
            "get_apt_list": [
                MessageHandler(Filters.text & ~Filters.command, get_apt_list)
            ],
        },
        fallbacks=[],
    )

    # Регистрируем обработчики команд
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(conversation_handler_find_email)
    dp.add_handler(conversation_handler_find_phone_number)
    dp.add_handler(conversation_handler_verify_password)
    dp.add_handler(CommandHandler("get_release", get_release))
    dp.add_handler(CommandHandler("get_uname", get_uname))
    dp.add_handler(CommandHandler("get_uptime", get_uptime))
    dp.add_handler(CommandHandler("get_df", get_df))
    dp.add_handler(CommandHandler("get_free", get_free))
    dp.add_handler(CommandHandler("get_mpstat", get_mpstat))
    dp.add_handler(CommandHandler("get_w", get_w))
    dp.add_handler(CommandHandler("get_auths", get_auths))
    dp.add_handler(CommandHandler("get_critical", get_critical))
    dp.add_handler(CommandHandler("get_ps", get_ps))
    dp.add_handler(CommandHandler("get_ss", get_ss))
    dp.add_handler(conversation_handler_apt_list)
    dp.add_handler(CommandHandler("get_services", get_services))
    dp.add_handler(CommandHandler("get_repl_logs", get_repl_logs))
    dp.add_handler(CommandHandler("get_emails", get_emails))
    dp.add_handler(CommandHandler("get_phone_numbers", get_phone_numbers))

    # Регистрируем обработчик текстовых сообщений
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, text_message))

    # Запускаем бота
    updater.start_polling()
    logger.info("Бот успешно запущен и ожидает сообщения")

    # Останавливаем бота при нажатии Ctrl+C
    updater.idle()
    logger.info("Бот остановлен")


if __name__ == "__main__":
    main()
