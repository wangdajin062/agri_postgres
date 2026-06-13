FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir paho-mqtt==1.6.1 requests==2.31.0
COPY simulator.py .
CMD ["python", "-u", "simulator.py"]