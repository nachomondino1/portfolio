"""Reporte semanal unificado de GoatCounter (todos los sitios en un solo mensaje).

Uso:
  python3 -m src.weekly_report            # imprime el reporte (necesita GOATCOUNTER_TOKEN)
  python3 -m src.weekly_report --send     # además lo manda por Telegram (TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID en el entorno)
"""
import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

SITES = [
    ("Portafolio", "portafolio-proyectos"),
    ("Alera", "alera"),
    ("Estadísticas de Fútbol Amateur", "buitres"),
    ("Recomendador de Películas", "notas-peliculas"),
    ("Juegos de Mesa", "boardgames"),
    ("Recetas", "recetas"),
    ("Evaluación de Alternativas", "evaluador-alternativas"),
    ("Análisis de Reseñas", "reviews-analysis"),
]


NOT_FOUND = "404"  # GoatCounter devuelve 404 en períodos sin ninguna visita


def fetch_total(code, start, end, token):
    """Visitas (pageviews) entre start y end (inclusive), o None si falla."""
    q = f"start={start.isoformat()}T00:00:00Z&end={end.isoformat()}T23:59:59Z"
    req = urllib.request.Request(
        f"https://{code}.goatcounter.com/api/v0/stats/total?{q}",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["total"]
    except urllib.error.HTTPError as e:
        print(f"WARNING {code}: HTTP {e.code} {e.read().decode()[:300]}", file=sys.stderr)
        return NOT_FOUND if e.code == 404 else None
    except (urllib.error.URLError, KeyError, ValueError) as e:
        print(f"WARNING {code}: {e}", file=sys.stderr)
        return None


def delta(cur, prev):
    if cur is None or prev is None:
        return "—"
    if prev == 0:
        return "nuevo" if cur else "="
    return f"{(cur - prev) / prev * 100:+.0f}%"


def plural(n):
    return f"{n} visita" if n == 1 else f"{n} visitas"


def build(today, token):
    end = today - timedelta(days=1)
    start = end - timedelta(days=6)
    pend = start - timedelta(days=1)
    pstart = pend - timedelta(days=6)
    rows = []
    for name, code in SITES:
        cur, prev = fetch_total(code, start, end, token), fetch_total(code, pstart, pend, token)
        # 404 en un solo período = sin visitas (el sitio existe); en ambos = sitio mal configurado
        if NOT_FOUND in (cur, prev):
            other = prev if cur == NOT_FOUND else cur
            cur, prev = (None, None) if other in (NOT_FOUND, None) else (cur if cur != NOT_FOUND else 0, prev if prev != NOT_FOUND else 0)
        rows.append((name, code, cur, prev))
    rows.sort(key=lambda r: -(r[2] or 0))
    total = sum(r[2] or 0 for r in rows)
    ptotal = sum(r[3] or 0 for r in rows)
    period = f"{start:%d/%m} al {end:%d/%m}"
    failed = [r[0] for r in rows if r[2] is None]

    def cell(n):
        return "—" if n is None else str(n)

    lines = [f"{'Proyecto':<22} {'Ahora':>5} {'Antes':>5} {'Cambio':>6}"]
    for name, _, cur, prev in rows:
        name = name if len(name) <= 22 else name[:21] + "…"
        lines.append(f"{name:<22} {cell(cur):>5} {cell(prev):>5} {delta(cur, prev):>6}")
    lines.append(f"{'Total':<22} {total:>5} {ptotal:>5} {delta(total, ptotal):>6}")

    msg = f"<b>Tráfico semanal</b>\n{period} · {plural(total)}\n\n<pre>{html.escape(chr(10).join(lines))}</pre>"
    if failed:
        msg += "\n⚠️ No se pudo leer: " + html.escape(", ".join(failed))
    return msg


def send(msg):
    """Manda el mensaje por un bot de Telegram (TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID)."""
    payload = {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True}
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req, timeout=30).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Telegram rechazó el envío ({e.code}): {e.read().decode()}")


if __name__ == "__main__":
    msg = build(datetime.now(timezone.utc).date(), os.environ["GOATCOUNTER_TOKEN"])
    print(msg)
    if "--send" in sys.argv:
        send(msg)
