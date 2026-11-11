# The flag binary is built from flag/ so it embeds the current run's flag.
FROM gcc:13 AS flagbuild
COPY flag/ /flag-src/
RUN make -C /flag-src

FROM python:3.8.12

RUN pip install bottle -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY app /app
COPY --from=flagbuild /flag-src/flag /flag

RUN chown -R root:root /app /flag && \
    chmod 111 /flag

USER nobody

ENTRYPOINT ["python3", "-u", "/app/app.py"]
