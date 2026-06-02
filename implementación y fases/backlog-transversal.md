# Backlog Transversal

Este backlog recoge tareas que cruzan varias fases o que no deben bloquear el avance inmediato.

## Infraestructura y repositorio

- [ ] Definir rama principal definitiva.
- [ ] Crear politica de commits.
- [ ] Definir versionado de la app.
- [ ] Definir convencion de releases.
- [ ] Definir estructura de issues o tareas si se usa GitHub Projects.
- [ ] Agregar licencia cuando se decida distribucion.

## Calidad y pruebas

- [ ] Crear dataset minimo de prueba con medios pequenos.
- [x] Crear proveedores falsos o fallback para tests.
- [x] Crear tests de contratos.
- [x] Crear tests de planner.
- [x] Crear tests de exportadores.
- [ ] Crear pruebas de UI para flujo basico.
- [ ] Definir benchmarks de rendimiento.

## Seguridad y privacidad

- [ ] Definir almacenamiento seguro de claves API.
- [x] Definir politica local-only.
- [ ] Registrar datos enviados a cloud.
- [ ] Permitir borrar cache sensible.
- [ ] Documentar riesgos de privacidad por proveedor.

## Distribucion

- [ ] Definir instalador Windows.
- [ ] Integrar build React + TypeScript en el empaquetado de escritorio.
- [ ] Validar arranque empaquetado sin terminal en Windows.
- [ ] Definir estrategia para modelos locales.
- [ ] Definir deteccion de GPU.
- [ ] Definir requisitos minimos de hardware.
- [ ] Preparar futura compatibilidad macOS/Linux.

## UX

- [x] Definir flujo simple completo.
- [ ] Definir modo avanzado.
- [ ] Definir nomenclatura de perfiles.
- [x] Definir estados visuales de jobs.
- [x] Definir mensajes de error accionables.
- [ ] Mostrar errores de arranque antes de que el backend local este disponible.
- [x] Definir preview de timeline.
- [ ] Mostrar inventario completo de medios antes del analisis.
- [ ] Mostrar transcripcion y explorador de escenas en UI.
- [ ] Permitir bloquear decisiones manuales antes de regenerar.

## Modelos

- [ ] Evaluar modelos locales de transcripcion.
- [ ] Evaluar modelos locales de captions.
- [ ] Evaluar embeddings visuales.
- [ ] Evaluar reranking local.
- [ ] Definir matriz de coste/calidad por proveedor.

## Resolve e interoperabilidad

- [ ] Validar versiones de Resolve soportadas.
- [ ] Validar rutas SDK en Windows.
- [ ] Implementar escritura directa no destructiva con Resolve API en entorno con SDK.
- [x] Evaluar FCPXML frente a OTIO para MVP.
- [ ] Definir estrategia de bins.
- [ ] Definir estrategia de pistas.
- [ ] Definir exportacion no destructiva.

## Reglas de mantenimiento

- Si una tarea transversal se vuelve necesaria para cerrar una fase, moverla o duplicarla en el archivo de fase correspondiente.
- Si una tarea queda obsoleta, marcarla con nota y razon.
- Si una tarea requiere decision arquitectonica, crear o actualizar ADR.
