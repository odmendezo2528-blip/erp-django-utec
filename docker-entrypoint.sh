#!/bin/sh
set -e

echo "==> [entrypoint] Ejecutando migraciones..."
python manage.py migrate --noinput

echo "==> [entrypoint] Recolectando estáticos..."
python manage.py collectstatic --noinput --clear

# ── W16: worker de Celery embebido (opción gratuita de Render) ───────
# Render Free no ofrece Background Workers: el worker corre en segundo
# plano dentro del mismo contenedor que Gunicorn.
#   --pool=solo           → un solo proceso (cabe en 512 MB)
#   --without-gossip/mingle/heartbeat → menos conexiones a Redis
# Se activa con CELERY_EMBEDDED_WORKER=1 y requiere REDIS_URL.
#
# W18: Beat (tareas programadas) también va embebido con --beat, porque
# Render Free no tiene Background Workers. Solo debe existir UN Beat:
# el servicio web debe tener 1 instancia. Se desactiva con
# CELERY_EMBEDDED_BEAT=0. El archivo del schedule va a /tmp (disco efímero).
if [ "${CELERY_EMBEDDED_WORKER:-0}" = "1" ] && [ -n "${REDIS_URL:-}" ]; then
    BEAT_OPTS=""
    if [ "${CELERY_EMBEDDED_BEAT:-1}" = "1" ]; then
        BEAT_OPTS="--beat --schedule=/tmp/celerybeat-schedule"
        echo "==> [entrypoint] Celery Beat embebido ACTIVADO (reporte diario ${REPORTE_DIARIO_HORA:-08:00} hora MX)."
    fi
    echo "==> [entrypoint] Iniciando worker de Celery embebido (cola erp_django)..."
    # shellcheck disable=SC2086
    celery -A core worker \
        --loglevel=info \
        --queues=erp_django \
        --pool=solo \
        --without-gossip --without-mingle --without-heartbeat \
        $BEAT_OPTS &
else
    echo "==> [entrypoint] Worker de Celery embebido DESACTIVADO."
fi

echo "==> [diag] stripe (python plano):"
python -c "import stripe; print(stripe.VERSION, stripe.apps)" || true
echo "==> [diag] stripe (con Django cargado):"
python manage.py shell -c "import stripe; print(stripe.VERSION, stripe.apps)" || true
python -m pip list 2>/dev/null | grep -i -E "^(stripe|django|typing_extensions) " || true

echo "==> [entrypoint] Iniciando Gunicorn..."
exec gunicorn core.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 --log-file - --access-logfile -