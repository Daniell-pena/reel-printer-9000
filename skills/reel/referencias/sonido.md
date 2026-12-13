# Efectos de sonido y música

El sonido es la mitad de la retención y casi nadie lo trabaja. Estas son las reglas.

---

## La regla de los 3 segundos

**Algo tiene que pasar cada 3 segundos o menos:** un efecto, un corte duro, un zoom
in o un zoom out. Es lo que sostiene la atención.

El motor no te obliga. Si montas a mano, ponle un `assert` a tu propio script:

```python
peor = max(golpes[i+1] - golpes[i] for i in range(len(golpes)-1))
assert peor <= GOLPE_MAX, f"hueco de {peor:.2f}s, el limite es {GOLPE_MAX}"
```

---

## El efecto va 0.07 s ANTES que su gráfico

No después, y no al mismo tiempo. El oído llega antes que el ojo, y si el sonido
entra tarde se siente pegado con cinta.

---

## El sonido tiene que tener sentido físico

Esto es lo que separa un reel bien sonorizado de uno con efectos puestos al azar.
**El sonido describe lo que el gráfico hace en el mundo real:**

| el gráfico | el sonido |
|---|---|
| algo sube o entra desde abajo | barrido que **sube** de tono |
| algo baja o desaparece | barrido que **baja**, por debajo de 3 kHz |
| se tacha una palabra | rayón de marcador, banda que barre 900 a 3500 Hz |
| cambia un número | chime corto, un solo golpe |
| algo cruza la pantalla | whoosh con estéreo, de un lado al otro |
| aparece un panel duro | impacto seco, sin cola |
| corte entre dos tomas | whoosh corto, 0.12 s |

Si el gráfico baja y el sonido sube, se nota aunque nadie sepa explicar por qué.

---

## La librería: 429 efectos que puedes usar

Vienen en `sonidos/`, por categoría: clic, texto, imagen, transición, notificación,
dinero, error, éxito y más. Los puedes usar en videos que cobras: licencias en
[`sonidos/LICENCIAS.txt`](../../../sonidos/LICENCIAS.txt).

```bash
python tools/sonidos.py            # lista las categorías
```

En `apoyo.json` pones la categoría (`"sonido": "dinero"`) y el motor elige un archivo
que no haya sonado ya en ese video. Su pico queda 9 dB debajo del nivel medio de la voz.

**No uses** glitch, risers ni golpes graves encima de la voz, ni nada antes de 0.3 s.

## O los haces con código

`tools/sfx.py` los genera con numpy, por si quieres un sonido propio.

Un efecto sintetizado es una envolvente más un contenido espectral:
- **whoosh**: ruido rosa con un filtro pasa banda que barre, envolvente rápida
- **chime**: dos o tres senos en armonía, ataque instantáneo, cola de 0.4 s
- **rayón**: ruido con banda estrecha barriendo de 900 a 3500 Hz, 0.34 s
- **caída**: dos voces bajando juntas, todo por debajo de 3 kHz, 0.9 s

Todos normalizados con aire, para que no saturen al sumarse con la voz.

---

## Música

**La música va debajo, no encima.** Cama a **0.085 de ganancia** contra la voz a 1.0.
Si la escuchas conscientemente, está muy alta.

- Una sola pieza por video. Cambiar de canción a mitad se nota y distrae.
- Sin letra. Compite con lo que dices.
- Sin drop ni cambio brusco: el ritmo lo marcan tus cortes, no la canción.
- Entra 0.3 s antes que la primera palabra y sale con un fundido de 0.5 s.

**Ojo con el audio del carrete:** si la música tiene derechos, Instagram te puede
silenciar el video o limitar el alcance sin avisar. Para Reels es más seguro poner
el video **sin música** y elegir el audio dentro de Instagram, que además te mete en
el carrusel de ese audio. Por eso el motor saca siempre **dos versiones**:

```
reel.mp4               con música
reel-sin-musica.mp4    para subir y ponerle audio en la app
```

---

## Voz

La cadena completa está en [`audio.md`](audio.md). Lo mínimo:

- `highpass=f=85`, compresor 3.5:1 umbral -20 dB, limitador 0.95
- `loudnorm I=-16` **por toma**, antes de concatenar
- master a `loudnorm I=-14:TP=-1.0`, el estándar de Instagram
- **`aresample=48000` después de loudnorm**, o el AAC te queda a 96 kHz

---

## Antes de dar el video por bueno

```bash
python tools/verificar_reel.py salida.mp4 subs.ass
```

Te dice el LUFS real, el true peak y el sample rate. **Reporta lo que midió**, no
lo que esperabas.
