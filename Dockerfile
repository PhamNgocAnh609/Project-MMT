FROM python:3.12-slim
WORKDIR /app

# Chép requirements.txt trước mã nguồn: sửa code thì không phải cài lại thư viện.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY receiver.py sender.py web.py index.html ./

# Chạy bằng user thường, không phải root.
RUN useradd --create-home appuser
USER appuser

# Mặc định (dùng cho Render): bên nhận và trang web chạy chung một container,
# nói chuyện bằng UDP qua 127.0.0.1. Render đặt cổng web trong biến PORT.
# compose.yaml ghi đè lệnh này để tách thành hai container.
CMD ["sh", "-c", "python receiver.py & exec uvicorn web:app --host 0.0.0.0 --port ${PORT:-8000}"]
