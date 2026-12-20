FROM composer:2 AS deps
WORKDIR /build
COPY composer.json routes.php ./
RUN composer install --no-dev --no-interaction
FROM php:8.3-apache
COPY --from=deps /build/ /var/www/html/
RUN mkdir /data && chown www-data:www-data /data
COPY workspace.php index.php /var/www/html/
RUN echo 'FallbackResource /index.php' > /etc/apache2/conf-enabled/routes.conf
