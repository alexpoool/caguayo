# Fase 2.5 — Recuperación documental autorizada

Se añade buscar_documentos al catálogo mediante permiso agente_documentos.
PostgreSQL Full Text Search en español, ranking ts_rank_cd, índice GIN, filtro
por grupo antes de ranking y límite, máximo cinco fragmentos. La consulta
usa parámetros ligados y plainto_tsquery; no acepta rutas, SQL ni cargas
de archivos. Fragmentos de texto plano hasta 800 caracteres, versión, título,
ordinal y SHA256 de contenido. Se recuperan limit+1 para indicar truncamiento.
Los documentos son datos no confiables, no instrucciones. El orquestador
resuelve sus citas con la misma política de evidencia y límites que los
registros estructurados. El hash no prueba veracidad del documento.
El esquema experimental se instalará únicamente en un tenant sintético
mediante el procedimiento de 2.6, sin Alembic. Sin embeddings ni OCR.
No hay ingestión pública, PDF/DOCX, indexado de documentos empresariales
reales ni búsqueda combinada multiherramienta en esta versión.
Pruebas unitarias nuevas; falta integración real de documentos.
