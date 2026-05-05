FROM python:3.11-slim

WORKDIR /app

# Install system tools (needed for arp/ping)
RUN apt-get update && apt-get install -y iputils-ping net-tools && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN mkdir -p /logs

COPY . .

EXPOSE 80

CMD ["python", "app.py"]