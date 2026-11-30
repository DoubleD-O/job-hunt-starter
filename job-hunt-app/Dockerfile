FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    openssh-client \
    ca-certificates \
    curl \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && npm install -g @anthropic-ai/claude-code \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The runtime bind mount (see docker-compose.yml) replaces this build-time
# copy with the host's actual files, which are owned by a different uid
# than whatever runs the container - git's ownership-mismatch protection
# (CVE-2022-24765 hardening) refuses to operate on a repo it doesn't own
# unless explicitly told it's safe. This is always this project's own repo
# (or its parent - see docker-compose.yml's `..:/repo` mount) here, never
# untrusted, so this is safe to declare unconditionally. Both paths are
# declared since /repo is the real runtime repo root via docker-compose,
# while /app remains the image's own build-time fallback layout.
RUN git config --system --add safe.directory /app \
    && git config --system --add safe.directory /repo

# Runs as root (not the usual non-root pattern): on a Synology NAS, the
# filesystem ACLs on the bind-mounted repo denied a non-root container user
# even with matching chown and 777 mode bits. If your host doesn't have
# that problem, consider adding a non-root USER here.
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "-m", "app.runner"]
