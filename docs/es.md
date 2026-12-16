# En español

`scicomm` es un paquete de Python para estudiar la comunicación científica en
redes sociales y en la web, con personas y con modelos de lenguaje.

* **Recoge** publicaciones de YouTube y Bluesky, y lee las exportaciones de
  TikTok Research API, Meta Content Library, X y Reddit, en una misma tabla.
* **Enlaza** cada publicación con la investigación que cita (DOI, arXiv,
  PubMed, revistas, preprints, universidades).
* **Mide** el estilo y la certeza (atenuadores y potenciadores, en inglés y
  español), la legibilidad (Fernández Huerta) y detecta afirmaciones que
  merece la pena verificar.
* **Codifica** con libros de códigos listos (encuadres de Semetko y
  Valkenburg y de Nisbet, afirmaciones verificables, comunicador, propósito,
  sentimiento, contenido visual), por personas y por modelos, locales
  (Ollama) o remotos (Claude, OpenAI).
* **Evalúa** la fiabilidad entre codificadores (alfa de Krippendorff), el
  acuerdo de cada modelo con las personas y su estabilidad al repetir.
* **Protege** a las personas: seudónimos estables para cuentas y menciones.

```bash
pip install scicomm
```

```python
import scicomm as sc

sc.bluesky_login()
posts = sc.bluesky_search("vacunas", lang="es", since="2025-01-01", max_results=500)
estilo = sc.text_features(posts, lang="es")
afirmaciones = sc.claims(posts, lang="es")
```

La guía completa está en inglés; el [estudio de validación](validation.md)
explica cómo comparar modelos con codificadores humanos paso a paso.

Para citarlo: <https://doi.org/10.5281/zenodo.25276703>.
