FROM python:3.10

WORKDIR /app
COPY app.py .

RUN pip3 install flask

ARG FLAG
ENV FLAG=DUCTF{__WPB_RUNTIME_FLAG_PLACEHOLDER__}

CMD ["python3", "-m", "flask", "run", "--host=0.0.0.0", "--port=1337"]
