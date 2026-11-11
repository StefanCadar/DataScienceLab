FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV WORDPRESS_VERSION=6.6.2
ENV PUPPETEER_CACHE_DIR=/opt/bot/.cache

# --- system deps: apache + php8.3 + mysql + node + supervisor + chromium runtime libs ---
RUN apt-get update && apt-get install -y --no-install-recommends \
    apache2 libapache2-mod-php php php-mysql php-cli php-curl php-gd php-mbstring php-xml php-zip php-intl \
    mysql-server \
    curl wget ca-certificates supervisor coreutils \
    nodejs npm \
    libnss3 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 \
    libxfixes3 libxrandr2 libgbm1 libasound2t64 libpangocairo-1.0-0 libgtk-3-0t64 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

# --- apache modules + vhost on :1337 ---
COPY conf/000-archive.conf /etc/apache2/sites-available/000-archive.conf
COPY conf/001-archive-ssl.conf /etc/apache2/sites-available/001-archive-ssl.conf
RUN a2enmod rewrite headers ssl \
    && a2dissite 000-default 2>/dev/null; a2ensite 000-archive 001-archive-ssl \
    && sed -ri 's/^Listen 80$//' /etc/apache2/ports.conf \
    && sed -ri 's/^Listen 443.*$//' /etc/apache2/ports.conf \
    && echo 'ServerName localhost' >> /etc/apache2/apache2.conf \
    && mkdir -p /etc/archive \
    && rm -f /var/log/apache2/*.log

# --- WordPress core (pinned) + wp-cli ---
WORKDIR /var/www/html
RUN rm -rf /var/www/html/* \
    && curl -sfSL https://wordpress.org/wordpress-${WORDPRESS_VERSION}.tar.gz -o /tmp/wp.tgz \
    && tar -xzf /tmp/wp.tgz --strip-components=1 -C /var/www/html \
    && rm /tmp/wp.tgz
RUN curl -sfSL https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar -o /usr/local/bin/wp \
    && chmod +x /usr/local/bin/wp

# users
RUN useradd -r -m -d /home/archivistbot -s /usr/sbin/nologin archivistbot \
    && useradd -r -M -d /keeper -s /usr/sbin/nologin keeper

# keeper
COPY keeper/keeper.php /opt/keeper/keeper.php
RUN mkdir -p /run/keeper /keeper \
    && chown keeper:keeper /run/keeper /keeper /opt/keeper/keeper.php \
    && chmod 0755 /run/keeper

COPY flag.txt /keeper/flag.txt
RUN chown keeper:keeper /keeper/flag.txt && chmod 0400 /keeper/flag.txt

# plugins
COPY app/archive-plugin/ /var/www/html/wp-content/plugins/archive/
COPY app/mu-plugins/ /var/www/html/wp-content/mu-plugins/

# bot
COPY bot/ /opt/bot/
RUN cd /opt/bot && npm install --omit=dev --no-audit --no-fund \
    && chown -R archivistbot:archivistbot /opt/bot

# --- process supervisor + boot script ---
COPY supervisord.conf /etc/supervisor/conf.d/archive.conf
COPY start.sh /start.sh
RUN chmod +x /start.sh

EXPOSE 1337
EXPOSE 1338
CMD ["/start.sh"]
