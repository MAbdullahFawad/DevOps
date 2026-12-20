FROM composer:2 AS deps
WORKDIR /build
COPY composer.json routes.php ./
RUN composer install --no-dev --no-interaction
FROM php:8.3-apache
COPY --from=deps /build/ /var/www/html/
COPY index.php /var/www/html/
RUN echo 'FallbackResource /index.php' > /etc/apache2/conf-enabled/routes.conf
