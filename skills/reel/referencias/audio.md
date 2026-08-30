# Audio de voz

## "Suena filtrada" casi nunca son los agudos

Cuando una toma suena tapada, apagada o menos clara que otra, el reflejo es subirle
agudos. **Está mal casi siempre.** Lo que suena mal es **barro en 250-500 Hz**: el
sonido de caja, la reflexión de la pared.

Medición real sobre tres tomas del mismo reel, cada banda relativa a **500-1000 Hz de
la misma toma** (el cuerpo de la voz):

| toma | 80-250 Hz | 250-500 Hz | 4-8 kHz |
|---|---|---|---|
| A | +3.1 | +4.8 | -34.2 |
| B | +5.5 | **+7.3** | -40.3 |
| C (la que suena bien) | -0.4 | **-0.3** | **-47.4** |

La toma que suena **bien tiene 13 dB MENOS de agudos** que la que suena tapada. Lo
que la hace sonar clara es que está **plana en los graves-medios**.

---

## La normalización correcta

**Mide cada banda contra 500-1000 Hz de la misma toma.** Es la única normalización
que separa el barro del cuerpo de la voz.

Dos formas de medir que fallan, las dos probadas:

1. **Normalizar contra el promedio de bandas.** El barro se reparte entre las bandas
   y desaparece del cálculo. Te da que no hay problema cuando sí lo hay.
2. **Casar el espectro entero contra la toma buena.** Como la toma buena tiene menos
   agudos, el corrector les pide -16 dB arriba a las otras y las deja **aún más
   tapadas**.

---

## El corte que funciona

Un `equalizer` por toma, con el exceso medido:

```
equalizer=f=160:t=q:w=0.8:g=-1.0,equalizer=f=350:t=q:w=0.8:g=-7.1
```

**`w=0.8` (ancho).** Con `w=1.0` se queda a la mitad, porque la banda va de 250 a
500 Hz y una campana estrecha no la cubre.

Resuélvelo con un bucle amortiguado: mide, corrige, vuelve a medir. En un caso real
las tres tomas pasaron de +4.8 / +7.3 / -0.3 dB de barro a +1.6 / +1.1 / +0.9, y la
dispersión de agudos bajó de 13 dB a 2.6.

---

## Cadena por toma, antes de concatenar

```
highpass=f=85, <corte de barro si hace falta>, compresor 3.5:1 umbral -20 dB,
limitador 0.95, loudnorm I=-16
```

## Master

```
loudnorm I=-14:TP=-1.0, aresample=48000
```

**`aresample=48000` no es opcional.** `loudnorm` saca 192 kHz y el AAC te queda a
96 kHz si no lo fuerzas. Añade también `-ar 48000` al encode.

-14 LUFS y -1 dBTP es el estándar de Instagram.

---

## Corte de audio en un match cut

**Seco, siempre.** Nunca `acrossfade`: hace fade-in sobre la primera palabra de la
segunda toma y se oye pisada. El video sí lleva `xfade` de 0.10 s; el audio no.
