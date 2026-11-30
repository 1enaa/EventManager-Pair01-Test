
FROM nginx:alpine

COPY nginx.conf /etc/nginx/nginx.conf
COPY index.html /usr/share/nginx/html/index.html

RUN mkdir -p /tmp/client_temp /tmp/proxy_temp /tmp/fastcgi_temp /tmp/uwsgi_temp /tmp/scgi_temp \
    && chown -R 1000:1000 /tmp /var/cache/nginx /var/log/nginx \
    && touch /tmp/nginx.pid \
    && chown 1000:1000 /tmp/nginx.pid

USER 1000:1000

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
