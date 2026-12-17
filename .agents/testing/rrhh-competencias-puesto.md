# Pruebas — competencias por puesto

- [ ] Un puesto admite un solo perfil y la API no ofrece creación de versiones ni publicación.
- [ ] Crear el perfil de un puesto y agregar requisitos.
- [ ] Editar requisitos sincroniza empleados con contrato vigente en ese puesto.
- [ ] Cambiar el puesto mediante un nuevo contrato sincroniza el conjunto activo.
- [ ] Competencia común entre perfiles: conserva nivel y valoración.
- [ ] Competencia nueva: aparece `NO_EVALUADO`, sin nivel demostrado.
- [ ] Competencia retirada: queda inactiva, conserva historial y evidencias.
- [ ] Competencia reintroducida: se reactiva sin duplicar la valoración.
- [ ] Cambiar escala: invalida el nivel incompatible y registra historial.
- [ ] Sin perfil para el puesto: las competencias previas quedan inactivas.
- [ ] El análisis de brecha solo se ejecuta al pulsar Analizar brecha.
- [ ] La acreditación de un curso no cambia el nivel demostrado.
- [ ] PDI nuevo guarda el snapshot del perfil y sus requisitos.
- [ ] Cambiar el perfil después de crear el PDI no modifica su snapshot.
- [ ] Ejecutar migración desde `a0903f7c546a` y verificar una sola cabeza Alembic.
