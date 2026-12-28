FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc AS wheels
COPY requirements.txt .
RUN pip wheel --no-cache-dir -r requirements.txt -w /wheels
FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc
WORKDIR /srv
ARG SHARE_TOOLS=false
RUN apk upgrade --no-cache && if [ "$SHARE_TOOLS" = true ]; then apk add --no-cache bash coreutils gnupg diffutils; fi
COPY requirements.txt .
RUN --mount=type=bind,from=wheels,source=/wheels,target=/wheels pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && pip check
COPY app app
COPY alembic alembic
COPY alembic.ini .
ENV PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--no-access-log"]
