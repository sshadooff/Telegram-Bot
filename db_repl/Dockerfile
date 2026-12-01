FROM postgres:18-alpine
COPY repl_start.sh /usr/local/bin/repl_start.sh
RUN chmod +x /usr/local/bin/repl_start.sh
ENTRYPOINT ["/usr/local/bin/repl_start.sh"]
