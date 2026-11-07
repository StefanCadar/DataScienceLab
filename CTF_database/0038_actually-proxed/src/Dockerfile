FROM golang:1.20-alpine3.17

WORKDIR /app

COPY . ./

RUN go build -o out/ ./...
USER 1000:1000
ENV FLAG=DUCTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}
EXPOSE 1337

ENTRYPOINT [ "./docker-entrypoint.sh" ]
