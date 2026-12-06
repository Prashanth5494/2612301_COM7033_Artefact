# PRASHANTH NENAVATH
# STUDENT ID-2612301
# Optional container image for the Student Support Case Management System.
# The app runs as a non-root user with production settings. Secrets are NOT
# baked into the image: they are passed as environment variables at run time.

FROM python:3.12-slim

# No .pyc files in the image, and unbuffered logs for the container runtime.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    DATA_DIR=/data \
    LOG_DIR=/data/logs \
    DEMO_TOOLS_ENABLED=false

WORKDIR /srv/sscms

# Install pinned dependencies first so this layer is cached between builds.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only what the application needs (see .dockerignore).
COPY app ./app
COPY wsgi.py .

# Least privilege: a dedicated user that owns only the data volume.
RUN useradd --system --uid 10001 --home /srv/sscms sscms \
    && mkdir -p /data/logs \
    && chown -R sscms:sscms /data \
    && chmod 700 /data
USER sscms
VOLUME ["/data"]

EXPOSE 8000

# waitress trusts the X-Forwarded-* headers only from the reverse proxy in
# front of the container. The container port must not be published directly
# to the internet; only the proxy (for example Nginx) should reach it.
CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--ident=sscms", \
     "--trusted-proxy=*", "--trusted-proxy-count=1", \
     "--trusted-proxy-headers=x-forwarded-for x-forwarded-proto x-forwarded-host", \
     "wsgi:app"]
