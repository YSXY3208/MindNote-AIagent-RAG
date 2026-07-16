FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN pip install uv && \
    uv sync --no-dev && \
    rm -rf /root/.cache

COPY . .

EXPOSE 8001

CMD ["uv", "run", "python", "manage.py", "runserver", "0.0.0.0:8001"]