# база: маленький Linux с уже установленным Python
FROM python:3.14-slim

# логи сразу в консоль, без буферизации
ENV PYTHONUNBUFFERED=1

# рабочая папка внутри контейнера
WORKDIR /app

# сначала только список зависимостей — и сразу ставим их
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# потом весь остальной код
COPY . .

# запуск: Render сам передаёт порт в переменной PORT, локально будет 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]