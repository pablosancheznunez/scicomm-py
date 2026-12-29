# En español

`scicomm` es un paquete de Python para estudiar la comunicación científica en
redes sociales y en la web, con personas y con modelos de lenguaje.

* **Sin programar**: `pip install "scicomm[app]"` y `scicomm app` abren
  **scicomm studio** en el navegador, en español o inglés: reunir
  publicaciones, leerlas, medirlas, preparar hojas de codificación, calcular el
  acuerdo y exportar a Excel, un informe HTML, un proyecto y el código Python de
  cada paso ([más](studio.md)).
* **Recoge** noticias y publicaciones de Bluesky y Mastodon, sin claves, y lee las exportaciones de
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
* **Investiga** lo que se cita: OpenAlex y Crossref dicen qué artículo es,
  quién lo financió (ERC, MSCA, AEI, con el proyecto de CORDIS), si se
  retractó o corrigió y cuántos días tardó en llegar a las redes.
* **Lee noticias**, no solo redes: periódicos, agencias (SINC, Europa Press),
  revistas, notas de prensa y el SMC España por RSS; noticias de todo el
  mundo con GDELT; titulares con Google News; y exportaciones de Media Cloud,
  MyNews o Factiva.
* **Mide la reproducibilidad en la comunicación**: si la noticia habla de
  replicación, prerregistro, datos y código abiertos, acceso abierto,
  preprints, diseño, muestra, limitaciones e incertidumbre; qué hizo de verdad
  el estudio (texto completo en PubMed Central, replicaciones posteriores en
  OpenAlex); y la brecha entre ambos.
* **Sigue la cadena** estudio → nota de prensa → noticia → redes: notas de
  EurekAlert y de gabinetes (CNIO, CNIC, CSIC, UGR), qué noticias las cubren,
  cuánto copian (*churnalism*) y qué información sobre reproducibilidad se
  pierde o se añade en cada paso.
* **Identifica quién habla**: autores, expertos independientes, empresas,
  autoridades o pacientes.
* **Vigila correcciones**: vuelve a leer las noticias y detecta cambios, notas
  de corrección y retiradas.
* **Más canales y lenguas**: pódcasts, Telegram, Wikipedia; medios y reglas en
  catalán, gallego, euskera y portugués.
* **Mide la exageración**: afirmaciones causales, consejos, resultados en
  ratones contados como en personas, riesgos relativos; y los criterios de
  calidad de las noticias de salud.
* **Sigue a los estudios después**: retracciones que siguen circulando y
  citas posteriores a la cobertura.
* **Equidad**: género de las fuentes, instituciones y comunidades
  autónomas, ciencia española o extranjera, comparación entre países.
* **Observatorio**: indicadores mensuales, informe, conjunto de datos abierto
  y un kit de validación con codificadores humanos.
* **Comparte y repite**: un informe HTML y un manifiesto del estudio.
* **No guarda nada** en el ordenador ni en la nube si no se pide: consulta las
  fuentes cuando hacen falta.
* **Valida las reglas** con codificación humana
  (`validation_sample()`, `rules_as_codes()` y `evaluate()`).
* **Compara** cada post con el resumen del artículo que cita (fidelidad:
  causalidad exagerada, de ratones a humanos, consejos que el estudio no da).
* **Procesa el lenguaje**: embeddings multilingües (también locales con
  Ollama), temas, búsqueda semántica, frases sin respaldo en el resumen y
  extracción de científicos, instituciones y financiadores.
* **Estudia instituciones**: SINC, el ERC, Horizon Europe, el CSIC, el ISCIII
  y el SMC España, y la investigación que financian el ERC, las MSCA y la AEI.
* **Protege** a las personas: seudónimos estables para cuentas y menciones.

```bash
pip install scicomm
```

```python
import scicomm as sc

# ninguna fuente pide cuenta ni clave
posts = sc.combine(
    sc.google_news("vacunas", lang="es", country="ES"), sc.bluesky_search("vacunas", lang="es")
)
estilo = sc.text_features(posts, lang="es")
afirmaciones = sc.claims(posts, lang="es")
```

La guía completa está en inglés; el [estudio de validación](validation.md)
explica cómo comparar modelos con codificadores humanos paso a paso.

Para citarlo: <https://doi.org/10.5281/zenodo.25276703>.
