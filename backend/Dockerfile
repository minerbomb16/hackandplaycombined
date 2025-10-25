FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
ENV PORT=8000

WORKDIR /app
COPY . .

# Install uv package manager
RUN pip install uv

# Install dependencies from pyproject.toml and lock
RUN uv sync --frozen

# Ensure .env and memory.json exist
RUN touch .env && chmod 600 .env
RUN touch memory.json

EXPOSE 8000
ENV PORT=8000

CMD ["uv", "run", "main.py"]