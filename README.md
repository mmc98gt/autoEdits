# AutoReelGen

MVP local para analizar brutos y audio, revisar un plan de montaje auditable y
exportar JSON o FCPXML editable.

## Arranque

```powershell
python -m pip install -e .
python -m autoreelgen
```

La aplicacion abre una UI local sin argumentos obligatorios. Para mejorar el
analisis instala FFmpeg en `PATH` y las dependencias opcionales:

```powershell
python -m pip install -e ".[media]"
```

Sin esas herramientas el MVP sigue funcionando: usa metadatos basicos,
sidecars de transcripcion opcionales y una escena completa por clip.

## Tests

```powershell
python -m unittest discover -s tests -v
```
