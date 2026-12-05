FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/mpl \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements-dev.txt requirements.txt ./
RUN pip install -r requirements-dev.txt

COPY pyproject.toml ./
COPY src ./src
COPY tests ./tests
COPY scripts ./scripts
COPY data ./data
COPY run_all.sh README.md SUBMISSION.md ./
RUN pip install -e . && chmod +x run_all.sh

# One command: tests + sample data + benchmark + charts + adversarial gates (< 3 minutes).
# Mount ./reports to retrieve outputs:  docker run --rm -v "$PWD/reports:/app/reports" yubi-market-maker
CMD ["./run_all.sh"]
