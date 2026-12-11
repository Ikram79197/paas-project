# Template genere par le PaaS pour les applications PHP (index.php ou composer.json)
# Apache + PHP 8.3 sur le port 80. Si un dossier public/ existe (Laravel, Symfony), il devient la racine du site.
FROM php:8.3-apache

# Extensions courantes : bases de donnees (MySQL, PostgreSQL) et archives pour Composer
RUN apt-get update && apt-get install -y --no-install-recommends libpq-dev unzip git \
 && docker-php-ext-install pdo_mysql mysqli pdo_pgsql \
 && a2enmod rewrite \
 && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer

WORKDIR /var/www/html
COPY . .

# Dependances Composer (si le projet en a), puis racine du site et droits pour Apache
RUN if [ -f composer.json ]; then composer install --no-dev --optimize-autoloader --no-interaction; fi \
 && if [ -d public ]; then \
      sed -ri 's#/var/www/html#/var/www/html/public#g' /etc/apache2/sites-available/000-default.conf; \
    fi \
 && sed -ri 's#AllowOverride None#AllowOverride All#g' /etc/apache2/apache2.conf \
 && chown -R www-data:www-data /var/www/html

EXPOSE 80
