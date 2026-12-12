# Business English B2

Material de inglés profesional y de empresa, nivel B2, con explicaciones en español.

- **App (móvil y ordenador):** https://puigneropol.github.io/business-english-b2/ — vocabulario con tarjetas y audio, frases, test final y audios. En el móvil: menú del navegador → *Añadir a pantalla de inicio*.
- **Libro:** [Ingles_B2_Business_libro.pdf](Ingles_B2_Business_libro.pdf) — 12 unidades, 216 expresiones, gramática, ejercicios y soluciones.
- **Audios:** [audio/](audio) — una pista por unidad + [cuaderno de audición](Escucha_B2.pdf).

## Regenerar

Todo sale de `unidades.py` y `unidades2.py`:

```
python build.py     # libro PDF
python escucha.py   # audios + cuaderno de audición (edge-tts + ffmpeg, necesita internet)
python app.py       # app (index.html, manifest, sw.js, iconos)
```
