FROM python:3.11-slim

# Tools the shell test harness (python/tests/shell/) needs on the system path.
# git is installed for the release tests, but the harness still guards it by
# default; wget and the Docker CLI are not installed: the harness always fakes them.
RUN apt-get update \
    && apt-get install -y --no-install-recommends jq openssl curl ca-certificates zip unzip git \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1000 tingle
WORKDIR /app

COPY python/requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY python/ .
RUN chown -R tingle:tingle /app
USER tingle

CMD ["pytest"]
