FROM python:3.12-slim
WORKDIR /app

# Chép requirements.txt trước mã nguồn: sửa code thì không phải cài lại thư viện.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY receiver.py sender.py web.py index.html ./

# Chạy bằng user thường, không phải root.
RUN useradd --create-home appuser
USER appuser

# Lệnh chạy của từng container nằm trong compose.yaml.
CMD ["uvicorn", "web:app", "--host", "0.0.0.0", "--port", "8000"]
