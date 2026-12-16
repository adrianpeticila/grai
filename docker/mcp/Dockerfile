FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# Dedicated unprivileged runtime user (UID/GID 10001 for any host-mounted files)
RUN groupadd --gid 10001 grai \
    && useradd --uid 10001 --gid grai --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin grai \
    && pip install --no-cache-dir grai-mcp==0.1.5

USER 10001:10001

ENTRYPOINT ["grai-gate-mcp"]
