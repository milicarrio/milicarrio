"""Genera assets/actividad.svg: contribuciones de los últimos 30 días.

Barras = contribuciones de cada día. Línea ámbar = total acumulado del período.
Lo corre la acción .github/workflows/actividad.yml una vez por día.

Uso:
  GITHUB_TOKEN=... python scripts/actividad.py milicarrio assets/actividad.svg
  python scripts/actividad.py --datos datos.json assets/actividad.svg   (para probar)
"""
import datetime as dt
import json
import os
import sys
import urllib.request

DIAS = 30
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
C = dict(bg1="#2b1d17", bg2="#3a271e", texto="#f7ead9", sub="#cdb59b",
         acento="#e9a23b", barra="#6b4a38", grilla="#3f2b21")
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


def traer(usuario, token):
    """Contribuciones por día del último año, desde la API GraphQL de GitHub."""
    consulta = """query($u:String!){user(login:$u){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": consulta, "variables": {"u": usuario}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        datos = json.load(r)
    semanas = datos["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for s in semanas for d in s["contributionDays"]]


def svg(dias):
    dias = sorted(dias)[-DIAS:]
    W, H = 1200, 320
    x0, x1, y0, y1 = 70, 1150, 250, 110  # área del gráfico (y crece hacia abajo)
    n = len(dias)
    paso = (x1 - x0) / max(n - 1, 1)
    xs = [x0 + i * paso for i in range(n)]
    cuentas = [c for _, c in dias]
    acum, s = [], 0
    for c in cuentas:
        s += c
        acum.append(s)
    total = s
    max_dia = max(cuentas) or 1
    max_acum = max(total, 1)
    activos = sum(1 for c in cuentas if c)

    def y_acum(v):
        return y0 - (y0 - y1) * v / max_acum

    ancho = max(paso * 0.55, 4)
    barras = "".join(
        f'<rect x="{x - ancho / 2:.1f}" y="{y0 - (y0 - y1) * c / max_dia * 0.6:.1f}" width="{ancho:.1f}" '
        f'height="{(y0 - y1) * c / max_dia * 0.6:.1f}" rx="3" fill="{C["barra"]}"/>'
        for x, c in zip(xs, cuentas) if c
    )
    puntos = " ".join(f"{x:.1f},{y_acum(v):.1f}" for x, v in zip(xs, acum))
    area = f"{xs[0]:.1f},{y0} {puntos} {xs[-1]:.1f},{y0}"
    largo = sum(((xs[i + 1] - xs[i]) ** 2 + (y_acum(acum[i + 1]) - y_acum(acum[i])) ** 2) ** 0.5
                for i in range(n - 1))
    linea = (f'<polyline points="{puntos}" fill="none" stroke="{C["acento"]}" stroke-width="4" '
             f'stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{largo:.0f}" stroke-dashoffset="0">'
             f'<animate attributeName="stroke-dashoffset" from="{largo:.0f}" to="0" dur="2s" fill="freeze"/></polyline>')
    fin = f'<circle cx="{xs[-1]:.1f}" cy="{y_acum(total):.1f}" r="7" fill="{C["acento"]}"/>'

    def etiqueta(fecha):
        d = dt.date.fromisoformat(fecha)
        return f"{d.day} {MESES[d.month - 1]}"

    marcas = ""
    for i in list(range(0, n, 7)) + ([n - 1] if (n - 1) % 7 else []):
        if i == n - 1 or n - 1 - i >= 4:
            marcas += (f'<text x="{xs[i]:.1f}" y="{y0 + 30}" text-anchor="middle" font-family="{MONO}" '
                       f'font-size="15" fill="{C["sub"]}">{etiqueta(dias[i][0])}</text>')
    grilla = "".join(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{C["grilla"]}" stroke-width="1"/>'
                     for y in (y1, (y0 + y1) / 2, y0))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Mi actividad en GitHub: {total} contribuciones en los últimos {DIAS} días">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["bg1"]}"/><stop offset="1" stop-color="{C["bg2"]}"/></linearGradient>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["acento"]}" stop-opacity="0.25"/><stop offset="1" stop-color="{C["acento"]}" stop-opacity="0"/></linearGradient></defs>
<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/>
<text x="{x0}" y="54" font-family="{FONT}" font-size="26" font-weight="700" fill="{C["texto"]}">Mi actividad</text>
<text x="{x0}" y="82" font-family="{MONO}" font-size="15" fill="{C["sub"]}">ÚLTIMOS {DIAS} DÍAS · {activos} DÍAS ACTIVOS</text>
<text x="{x1}" y="54" text-anchor="end" font-family="{FONT}" font-size="26" font-weight="700" fill="{C["acento"]}">{total} contribuciones</text>
<g font-family="{MONO}" font-size="13" fill="{C["sub"]}">
<rect x="{x1 - 330}" y="70" width="14" height="14" rx="3" fill="{C["barra"]}"/><text x="{x1 - 310}" y="82">por día</text>
<rect x="{x1 - 200}" y="75" width="22" height="4" rx="2" fill="{C["acento"]}"/><text x="{x1 - 170}" y="82">total acumulado</text>
</g>
{grilla}{barras}
<polygon points="{area}" fill="url(#area)"/>
{linea}{fin}{marcas}
</svg>
'''


def main():
    args = sys.argv[1:]
    if args and args[0] == "--datos":
        with open(args[1], encoding="utf-8") as f:
            dias = [tuple(d) for d in json.load(f)]
        salida = args[2]
    else:
        usuario, salida = args
        dias = traer(usuario, os.environ["GITHUB_TOKEN"])
        hoy = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
        dias = [d for d in dias if d[0] <= hoy]
    with open(salida, "w", encoding="utf-8") as f:
        f.write(svg(dias))


if __name__ == "__main__":
    main()
