# OPERATION SKYBRIDGE — §207 text-to-action encounter preview
# Stdlib-only: no pip install, no compiled deps. Copies the exact four files
# the gateway chain needs; nothing else from the repo ships.
FROM python:3.12-slim

WORKDIR /app

COPY preview_gateway.py \
     text_to_action_encounter.py \
     education.py \
     education-registry.json \
     ./

# Fly and Render both inject $PORT; the gateway reads it (default 8080).
# State dir: ephemeral on free tiers — arena state resets on restart.
# That is accepted for the preview; a persistent disk is the paid upgrade.
ENV PORT=8080 \
    PREVIEW_DATA_DIR=/data \
    PYTHONUNBUFFERED=1

RUN mkdir -p /data

EXPOSE 8080

CMD ["python", "preview_gateway.py"]
