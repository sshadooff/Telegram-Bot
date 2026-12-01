FROM postgres:18-alpine
COPY init.sql /docker-entrypoint-initdb.d/
COPY 01_hba.sh /docker-entrypoint-initdb.d/
RUN chmod +x /docker-entrypoint-initdb.d/01_hba.sh
RUN mkdir -p /var/log/postgresql && chown -R postgres:postgres /var/log/postgresql
