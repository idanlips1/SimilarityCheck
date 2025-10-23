FROM python:latest
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY en_core_web_sm-3.8.0-py3-none-any.whl .
RUN pip install en_core_web_sm-3.8.0-py3-none-any.whl
COPY . .
CMD ["python", "app.py"]