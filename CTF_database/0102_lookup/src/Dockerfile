# The flag binary is built from flag/ so it embeds the current run's flag.
FROM gcc:13 AS flagbuild
COPY flag/ /flag-src/
RUN make -C /flag-src

FROM maven:3.8.4-openjdk-17-slim AS build

WORKDIR /app

RUN apt-get update && apt-get install -y git

RUN git clone https://github.com/apache/commons-scxml.git && \
    cd commons-scxml && \
    mvn clean package shade:shade -DskipTests

FROM openjdk:17-slim

RUN apt-get update && apt-get install -y nginx

WORKDIR /app

COPY --from=build /app/commons-scxml/target/commons-scxml2-2.0-SNAPSHOT.jar /app/commons-scxml2-2.0-SNAPSHOT.jar

COPY src ./src

COPY --from=flagbuild /flag-src/flag /flag

RUN chmod 001 /flag

COPY nginx.conf /etc/nginx/nginx.conf

COPY --chmod=005 entrypoint.sh /entrypoint.sh

RUN chown -R www-data:www-data /var/lib/nginx

USER www-data

CMD ["/entrypoint.sh"]
