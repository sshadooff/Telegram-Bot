#!/bin/bash

mkdir -p /var/lib/postgresql
chown -R postgres:postgres /var/lib/postgresql

if [ ! -s "$PGDATA/PG_VERSION" ]; then
  echo "Ждем основную БД и скачиваем данные..."
  # Используем стандартный su вместо su-exec
  until su postgres -c "pg_basebackup -h $PRIMARY_HOST -U replicator -D $PGDATA -Fp -Xs -P -R"
  do
    echo "Повтор через 2 секунды..."
    sleep 2
  done
fi

exec docker-entrypoint.sh postgres
