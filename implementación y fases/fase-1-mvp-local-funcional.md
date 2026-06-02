# Fase 1 - MVP Local Funcional

## Objetivo

Construir una primera version usable desde interfaz grafica que permita seleccionar brutos y audio, analizar de forma local, generar un `EditDecisionPlan` y exportar una timeline basica a Resolve o a un formato intermedio.

## Estado

Estado actual: Completado.

La vertical funcional del MVP esta implementada y validada con tests
sinteticos. Las mejoras que requieren Resolve, FFmpeg o empaquetado de
escritorio quedan registradas como trabajo posterior no bloqueante.

## Resultado esperado

El usuario abre la app sin parametros, selecciona medios, pulsa analizar, revisa una propuesta basica y genera una salida editable.

## Entregables

- Aplicacion arrancable sin parametros.
- Proyecto local persistente.
- UI de seleccion de brutos y audio.
- Configuracion basica visible.
- Registro inicial de proveedores locales.
- Pipeline minimo de audio.
- Pipeline minimo de video.
- Planner inicial.
- Preview basico de decisiones.
- Exportacion JSON.
- Exportacion Resolve basica o FCPXML/OTIO si Resolve no esta disponible.
- Tests de contratos y planner.

## Checklist principal

- [x] Elegir stack de UI.
- [x] Definir estructura del proyecto de codigo.
- [x] Implementar arranque simple.
- [x] Implementar creacion/apertura de proyecto.
- [x] Implementar selectores de archivos/carpetas.
- [x] Implementar configuracion basica desde UI.
- [x] Implementar job queue local.
- [x] Implementar escaneo de medios.
- [x] Implementar transcripcion local inicial.
- [x] Implementar deteccion de escenas inicial.
- [x] Implementar contratos `ProjectConfig`, `AudioAnalysis`, `VisualAnalysis`, `EditDecisionPlan`.
- [x] Implementar planner inicial.
- [x] Implementar preview basico.
- [x] Implementar exportador JSON.
- [x] Implementar exportador Resolve o alternativa FCPXML/OTIO.
- [x] Implementar tests minimos.
- [x] Actualizar documentacion y estado de fase.

## Tareas detalladas

### 1.1 Decision de stack

Checklist:

- [x] Comparar PySide6, Tauri/React, Electron y web local.
- [x] Evaluar empaquetado en Windows.
- [x] Evaluar integracion con Python y trabajos largos.
- [x] Evaluar preview de miniaturas y timeline.
- [x] Registrar decision en `docs/09-riesgos-decisiones.md` o ADR.

Criterio de aceptacion:

- Hay una decision escrita que justifica el stack y sus tradeoffs.

### 1.2 Estructura de proyecto

Checklist:

- [x] Crear estructura de carpetas de codigo segun `docs/02-arquitectura.md`.
- [x] Separar UI, orquestador, modelos, analisis, planner, storage y exportadores.
- [x] Definir convencion de configuracion global y por proyecto.
- [x] Definir ubicacion de cache y artefactos generados.
- [x] Evitar hardcodear modelos o rutas de usuario.

Criterio de aceptacion:

- La estructura inicial permite agregar proveedores y exportadores sin mezclar responsabilidades.

### 1.3 Aplicacion arrancable sin parametros

Checklist:

- [x] Crear entrada principal de app.
- [x] Arrancar sin argumentos obligatorios.
- [x] Mostrar pantalla inicial de proyectos.
- [x] Permitir abrir ultimo proyecto.
- [ ] Manejar errores de arranque con mensaje visual.

Criterio de aceptacion:

- El usuario puede abrir la app sin terminal ni parametros.

### 1.4 Proyecto local y configuracion

Checklist:

- [x] Crear modelo de proyecto.
- [x] Guardar nombre, rutas, formato, estilo y proveedores.
- [x] Permitir editar configuracion desde UI.
- [x] Persistir cambios de forma segura.
- [x] Validar rutas inexistentes o movidas.

Criterio de aceptacion:

- Cerrar y abrir la app conserva el proyecto y su configuracion.

### 1.5 Ingesta de medios

Checklist:

- [x] Escanear carpeta de brutos.
- [x] Detectar extensiones soportadas.
- [x] Extraer metadatos basicos con herramienta local.
- [ ] Mostrar listado de medios en UI.
- [x] Registrar errores por archivo sin detener todo el job.

Criterio de aceptacion:

- Un archivo corrupto no rompe el analisis completo.

### 1.6 Audio minimo

Checklist:

- [x] Integrar primer proveedor local de transcripcion.
- [x] Generar timestamps por segmento.
- [x] Segmentar por frases o pausas.
- [x] Guardar `AudioAnalysis`.
- [ ] Mostrar transcripcion en UI.

Criterio de aceptacion:

- Un audio corto produce segmentos usables para planificar cortes.

### 1.7 Video minimo

Checklist:

- [x] Detectar escenas.
- [x] Extraer keyframes o miniaturas.
- [x] Generar descripcion simple o tags iniciales.
- [x] Guardar `VisualAnalysis`.
- [ ] Mostrar escenas detectadas en UI.

Criterio de aceptacion:

- Cada bruto analizado produce escenas con inicio, fin y miniatura.

### 1.8 Planner inicial

Checklist:

- [x] Construir consulta visual por segmento.
- [x] Buscar candidatos.
- [x] Aplicar scoring inicial.
- [x] Evitar repeticion inmediata de mismo bruto.
- [x] Ajustar duracion al segmento de audio.
- [x] Guardar razones y confianza.

Criterio de aceptacion:

- Cada segmento obtiene una decision o una razon clara de ausencia.

### 1.9 Preview basico

Checklist:

- [x] Mostrar timeline propuesta.
- [x] Mostrar segmento de audio, clip elegido, razon y confianza.
- [x] Mostrar alternativas si existen.
- [x] Permitir regenerar toda la propuesta.
- [ ] Preparar bloqueo manual aunque no sea avanzado todavia.

Criterio de aceptacion:

- El usuario puede inspeccionar la propuesta antes de exportar.

### 1.10 Exportacion

Checklist:

- [x] Exportar `EditDecisionPlan` a JSON.
- [x] Validar rangos antes de exportar.
- [x] Detectar Resolve disponible si se implementa API directa.
- [x] Crear timeline no destructiva o archivo alternativo.
- [x] Reportar resultado en `ExportResult`.

Criterio de aceptacion:

- Siempre queda un JSON depurable aunque falle Resolve.

### 1.11 Tests y validacion

Checklist:

- [x] Test de contratos.
- [x] Test de conversion segundos/frames.
- [x] Test de planner con datos sinteticos.
- [x] Test de proveedor fallback para validar swappability.
- [x] Test de proyecto minimo.

Criterio de aceptacion:

- El MVP no depende de medios reales para validar la logica critica.

## Criterios para cerrar la fase

- [x] App abre sin parametros.
- [x] Proyecto minimo funciona de inicio a salida.
- [x] Hay preview antes de exportar.
- [x] Hay JSON depurable.
- [x] Hay al menos una ruta de salida editable.
- [x] Tests criticos pasan.
- [x] Fase documentada con evidencia.

## Riesgos

- Intentar demasiada calidad visual en el MVP.
- Crear una UI incompleta con configuracion oculta.
- Acoplar el planner al proveedor local inicial.
- Depender de Resolve para validar todo.

## Registro de avance

### 2026-06-02 - Vertical funcional inicial

Estado: Completado
Tipo: Implementacion / Tests / UI

Cambios:

- Creada app FastAPI arrancable sin parametros con UI web local.
- Implementada persistencia SQLite para proyectos y jobs.
- Implementados selectores nativos de carpeta y audio desde UI.
- Implementados contratos Pydantic, validaciones y conversion segundos/frames.
- Implementados proveedores locales intercambiables: sidecar/fallback,
  faster-whisper opcional, plano completo fallback y PySceneDetect opcional.
- Implementado cache visual por hash SHA-256.
- Implementadas miniaturas JPG por FFmpeg con SVG local de respaldo.
- Implementado planner auditable con confianza, razones y alternativas.
- Implementados preview basico y exportadores JSON y FCPXML.
- Implementado diagnostico Resolve protegido: siempre conserva JSON y evita
  modificar timelines mientras no se valide la API en un entorno real.
- Anadidos 8 tests sinteticos de contratos, proveedores, planner, cache y
  flujo completo.

Evidencia:

- `app/backend/autoreelgen/`
- `app/frontend/`
- `tests/`
- `README.md`
- `python -m unittest discover -s tests -v`
- `npm.cmd run build` desde `app/frontend/`

Mejoras posteriores no bloqueantes:

- Mostrar errores de arranque antes de que el backend local este disponible.
- Mostrar inventario, transcripcion y explorador completo de escenas en UI.
- Permitir bloquear decisiones manuales antes de regenerar.
- Generar keyframes adicionales y senales visuales avanzadas con FFmpeg.
- Integrar escritura directa no destructiva con Resolve en entorno con SDK.
- Integrar build React + TypeScript en el empaquetado; la UI funcional actual
  se sirve como assets estaticos para no bloquear el arranque.
- Validar arranque empaquetado sin terminal en Windows.
