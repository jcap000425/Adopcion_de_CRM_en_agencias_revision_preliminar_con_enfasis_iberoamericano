# Adopcion_de_CRM_en_agencias_revision_preliminar_con_enfasis_iberoamericano
Contiene datos sobre el proceso de revisión preliminar y para que futuros investigadores puedan consultar y ampliar en investigaciones futuras
PAQUETE DE REPRODUCIBILIDAD — VERSIÓN FINAL PRELIMINAR (2026-12-08)
Artículo: Barreras, variables e indicadores para la adopción de CRM en agencias de viajes PYMES (revisión de alcance preliminar con énfasis iberoamericano)
Autor: José Carlos Aguila Pérez

QUÉ ES ESTE ESTUDIO
Revisión de alcance PRELIMINAR (no sistemática), reportada con PRISMA-ScR. Sin acceso a Scopus ni Web of Science. Las búsquedas nativas las ejecutó el autor
(SciELO, Dialnet, Redalyc, Latindex, CORE, DOAJ, Lens.org, OpenAlex, Google Scholar); la conversión, deduplicación, cribado y codificación. Las imágenes fueron creadas a través de los datos con IA Claude
bajo supervisión del autor. A ellas se suma una fase previa de 27 consultas por buscador web (02_busquedas/bitacora_busquedas.csv).

LIMITACIONES QUE DEBES CONOCER
- EBSCO no se consultó. OpenAlex solo entregó conteos agregados (facetas), no registros: re-exportar los 37 trabajos.
- Conteos distintos entre notas y archivos: Dialnet 37 (notas) vs 36 (Word); CORE 29 (notas) vs 39 (CSV). Se usan los de los archivos.
- Cribado con UN SOLO revisor: no hay doble revisión, por eso NO se reporta acuerdo entre revisores. Para obtenerlo, una persona externa
  debe completar 03_registros/cribado_segundo_revisor_plantilla.csv y ejecutar 05_codigo/cohen_kappa.py.
- Seis fuentes (Dialnet, Redalyc, SciELO, Latindex, CORE, Google Scholar) exportan solo título/metadatos: la etapa 1 actúa sobre el título (sensibilidad limitada).
- Algunos registros de Lens.org tienen resúmenes que no corresponden al título (p. ej., R0411, R0615, R0552). Autores y datos APA de Lens/DOAJ se generaron automáticamente
- Los mapas son redes de coocurrencia de CONCEPTOS CODIFICADOS (no de palabras clave de las bases). Se generaron con networkx.
- Hay 28 registros relevantes PENDIENTES (03_registros/pendientes_verificacion.csv) sin leer ni codificar.

CÓMO REPRODUCIR (orden)
1. pip install -r 05_codigo/requirements.txt ; Node.js con el paquete 'docx' (para el Word)
2. cd 05_codigo
3. python 01_parsear_busquedas_nativas.py      -> 03_registros/busquedas_nativas_unificado.csv, busquedas_nativas_resumen.csv, openalex_facetas.csv
4. python 02_cribado_automatico_y_dedup.py     -> cribado_etapa1_reglas.csv (deduplicación + reglas)
5. python 03_decisiones_y_corpus.py            -> cribado_decisiones_unificado.csv, estudios_incluidos.csv, matriz_codificacion.csv, pendientes, plantilla 2.º para revisores externos
6. python reproducir_analisis.py               -> 04_figuras/*.jpg (300 dpi), metricas.json, red_nodos.csv, red_aristas.csv, rendimiento_por_fuente.csv, datos_completos.xlsx

7. (opcional) python cohen_kappa.py            -> acuerdo entre revisores, SOLO si más revisores completan la plantilla

PARA AMPLIAR LA REVISIÓN
a) Ejecuta las cadenas recomendadas (Anexo A del artículo y 02_busquedas/cadenas_de_busqueda_por_repositorio.txt) en EBSCO, Scopus, Web of Science y las demás fuentes.
b) Pon las exportaciones en 07_busquedas_nativas_originales/ y adapta/añade un parser en 01_parsear_busquedas_nativas.py.
c) Lee los pendientes; añade filas a estudios_incluidos.csv y matriz_codificacion.csv (1 = el estudio respalda el concepto; ver codebook_conceptos.csv). Vuelve a ejecutar 5 a 8.

BITÁCORA DE DECISIONES
2026-11-28  Se cambia de revisión sistemática a revisión de alcance preliminar por falta de acceso a Scopus/WoS.
2026-11-28  Pariona (2018) y Di Renzo (2024) no se localizaron: no se citan.
2026-12-05  El autor aporta búsquedas nativas; se unifican 1.067 registros, se deduplican (906 únicos) y se aplican reglas de etapa 1 (150 candidatos).
2026-12-06  Se excluyen switching barriers del consumidor, actas/volúmenes con resumen genérico, documentos comerciales y tesis de caso único.
2026-12-07  Se añade el concepto V-IA (CRM con IA) al codebook al hallarse evidencia nueva; 8 estudios nuevos incluidos (E30–E37).
2026-12-07  No se encuentran revisores independientes: se entrega plantilla y script para un segundo revisor en futuras ampliaciones o investigaciones sistemáticas.
2026-12-08 Publicación del paquete de reproducibilidad en repositorio público del autor en Git Hub
