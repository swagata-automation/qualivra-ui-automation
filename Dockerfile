# Reproducible test runner: same browsers locally, in CI and on a teammate's laptop.
# Keep PW_VERSION identical to the Playwright version you develop with (browsers are version-locked).
ARG PW_VERSION=1.48.0
FROM mcr.microsoft.com/playwright/python:v${PW_VERSION}-jammy
ARG PW_VERSION
WORKDIR /qa
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt playwright==${PW_VERSION} pytest-xdist pytest-rerunfailures pytest-html
COPY . .
ENV CI=1 QA_HEADLESS=true
ENTRYPOINT ["pytest"]
CMD ["-m", "smoke"]
