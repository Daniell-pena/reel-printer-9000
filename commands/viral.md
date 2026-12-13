---
description: Saca las metricas reales de videos virales para copiar el formato con datos.
argument-hint: <archivo de urls | url suelta | perfil>
---

# /viral $ARGUMENTS

Nunca describas un formato que no hayas medido.

1. Si `$ARGUMENTS` es un archivo con URLs:
   `python "${CLAUDE_PLUGIN_ROOT}/tools/viral.py" enriquecer $ARGUMENTS virales.csv`
2. Si es una URL suelta y quieres estudiarla:
   `python "${CLAUDE_PLUGIN_ROOT}/tools/viral.py" bajar $ARGUMENTS`
   Luego **sacale cuadros con ffmpeg y miralos**. Asi se saca un formato: midiendo
   donde va la cara, donde el grafico, cada cuanto cambia el plano, que color usa.
3. Si necesitas descubrir videos de un perfil o hashtag:
   `python "${CLAUDE_PLUGIN_ROOT}/tools/viral.py" apify instagram <cuenta> 30`
   Cuesta creditos de Apify. Si la cuenta esta bloqueada, el script te lo dice.

## Que se puede sacar gratis, probado

| | vistas | likes | comentarios |
|---|---|---|---|
| TikTok, video suelto | si | si | si |
| Instagram, reel suelto | **no** | si | si |
| listar un perfil | no, hace falta Apify | | |

Instagram no da las vistas gratis. Si necesitas la tasa de comentarios entre
vistas, mide sobre TikTok o paga el descubrimiento.

## Como leer los numeros

**Comentarios entre vistas, no vistas.** Es la senal que mueve el algoritmo y la
unica que te dice si la gente quiere lo que ofreces.

- 3% = una cuenta que crece con CTA de comentario
- 0.1% = el resto

Si tu tasa esta por debajo de 0.3%, el problema es el regalo, no el video.

## Al terminar

Reporta lo que MIDIO el script, no lo que parece. Si una fuente no dio un dato,
dilo en vez de estimarlo.
