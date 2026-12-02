# Telegram Bot + БД

Проект: Telegram-бот на Python + база данных PostgreSQL (primary + реплика).
Два способа развёртывания - в двух ветках: `docker` (контейнеры) и `ansible` (3 ВМ, без контейнеров).

## Требования

- Docker и Docker Compose (для ветки `docker`)
- Ansible на управляющей машине + 3 ВМ Ubuntu с пользователем `ansible` и sudo (для ветки `ansible`)

---

## Ветка `docker` - развёртывание в контейнерах

```bash
# Клонируем репозиторий с GitHub на рабочую машину
git clone https://github.com/sshadooff/Telegram-Bot.git

# Заходим в папку проекта
cd Telegram-Bot

# Переключаемся на ветку с контейнерной сборкой
git checkout docker

# Создаём файл .env — в него вписываем токен бота, адрес/порт/логин/пароль БД и пароли репликации
nano .env

# Собираем образы локально и запускаем все сервисы: primary БД, реплика БД и бот
docker compose up -d --build

# Проверяем, что все контейнеры в статусе Up
docker compose ps

# При необходимости смотрим логи бота
docker compose logs -f bot
```

Пример `.env`:

```
TOKEN=<токен>
RM_HOST=<IP-адрес хоста>
RM_PORT=<Порт ssh>
RM_USER=<Имя пользователя на удаленном хосте>
RM_PASSWORD=<Пароль пользователя на удаленном хосте>
REPL_PASSWORD=<Пароль для пользователя replicator>
POSTGRES_PASSWORD=<Пароль от БД>
```

## Ветка `ansible` - развёртывание на 3 ВМ

Сервисы не в контейнерах: vm1 - primary БД, vm2 - реплика, vm3 - бот.

```bash
# Клонируем репозиторий на управляющую машину
git clone https://github.com/sshadooff/Telegram-Bot.git

# Заходим в папку проекта
cd Telegram-Bot

# Переключаемся на ветку со сценарием Ansible
git checkout ansible

# Открываем inventory - файл со списком целевых машин
# В inventory заменяем IP трёх ВМ в группах [db1], [db2], [bot] на свои, заменяем имя пользователя на свое при необходимости
nano inventory

# Проверяем, что Ansible видит все три ВМ по SSH - ожидаем SUCCESS от каждой
ansible all -i inventory -m ping

# Запускаем playbook
# --ask-vault-pass нужен, чтобы расшифровать vars.yaml с токеном и паролями
ansible-playbook -i inventory playbook_tg_bot.yml --ask-vault-pass
```
