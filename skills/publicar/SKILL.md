---
name: publicar
description: Lleva el registro de lo publicado para no repetir temas ni caras, y arma el paquete final de subida. Usar antes de publicar cualquier pieza y despues de subirla.
---

# Publicar sin repetirse

## Antes de producir nada, revisa el registro

`registro.md` en la raiz. Una linea por pieza publicada:

```
2026-08-29 | reel | subtitulos apilados | EDITOR | 1,203 vistas
```

**Regla de los 60 dias:** no repitas un tema ni una cara antes de 60 dias. Si el
tema ya salio, o le das un angulo distinto o eliges otro.

Si `registro.md` no existe, creralo con la cabecera y sigue.

## El paquete de subida

Cada pieza se entrega completa, nunca a medias:

1. El archivo final, verificado con `tools/verificar_reel.py`
2. El caption, con el conteo de caracteres y la primera linea aparte
3. La portada, si el formato la lleva
4. La palabra del CTA, que tiene que coincidir con la del video hablado

## Despues de publicar

1. Anade la linea a `registro.md`
2. A los 7 dias, vuelve y anota las vistas y los **comentarios**

## La metrica que importa

**Comentarios entre vistas, no vistas.**

- por debajo de 0.3% -> el problema es el regalo, no el video
- por encima de 1% -> el formato agarro, sube el volumen
- 3% es lo que hacen las cuentas que crecen con este formato

Las vistas suben y bajan solas. Los comentarios te dicen si la gente quiere lo que
ofreces.
