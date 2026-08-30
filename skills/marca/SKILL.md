---
name: marca
description: Carga la identidad del usuario desde mi-marca.json y la aplica a cualquier pieza que se genere. Usar antes de producir cualquier contenido visual o escrito, y siempre que haga falta un color, una tipografía o la voz de la marca.
---

# La marca de quien usa este kit

**Nunca uses la identidad del autor del repo.** Todo sale de `mi-marca.json`.
Si no existe, di que hay que correr `/setup` y para.

## Cómo leerlo

```python
import json
CFG = json.load(open("mi-marca.json", encoding="utf-8"))
```

O desde Python, `tools/config.py` ya lo carga y valida.

## Las dos reglas de color

1. **El acento de `mi-marca.json` es para cuando el contenido es sobre la persona.**
2. **Si la pieza habla de una app, un repo o una herramienta concreta, el acento de
   esa pieza es el color oficial de ESA app.** Si el video es de n8n, todo es rojo
   n8n. Si es de Supabase, verde.

La marca no es un color. Es la estructura, el ritmo y la voz. El color se presta.

Los fondos alternan dentro de la misma pieza: el oscuro para código y terminal, el
claro para diagramas y logos.

## Tipografía

Exactamente dos, y no más:
- una **sans negra** para datos, nombres y cifras
- una **serif itálica** para conectores y respiros

**Verifica que el archivo exista antes de renderizar.** Si libass o el navegador no
encuentran la fuente, sustituyen por la del sistema **sin dar error** y la pieza sale
con otra tipografía. `tools/config.py` tiene `fuente(rol)` que ya lo comprueba.

## Voz

Sale de `marca.voz`. Si no dice otra cosa, por defecto:

- Frases cortas. Una idea por frase.
- **Nunca guiones largos.** Usa comas, puntos, o parte en dos frases.
- Sin buzzwords: nada de potenciar, desbloquear, sinergia, robusto, sin fricción.
- Sin emoji, salvo que `marca.voz` diga lo contrario.
- Nada de números inventados. Si dices una cifra, tiene que estar medida.

## Antes de entregar cualquier pieza

- ¿Los colores salen de `mi-marca.json` o del color oficial del tema?
- ¿Las dos tipografías existen en disco?
- ¿La voz coincide con `marca.voz`?
- ¿Hay algún dato que no puedas respaldar? Quítalo.
