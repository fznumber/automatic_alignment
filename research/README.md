# Scripts de investigación (no forman parte de la entrega)

Esta carpeta contiene los **prototipos y diagnósticos** usados durante el
desarrollo de la solución. Están aquí por trazabilidad histórica, **no** son
parte del pipeline que produce la entrega final.

| Script | Qué hace | ¿Lee `truth()`? |
|---|---|---|
| `proto_fit.py` | Problema inverso linealizado sobre los observables del modelo (`observables()`), con comparación contra la verdad de la semilla de práctica para puntuar el prototipo. | Sí, solo `seed < 1000` |
| `proto_hybrid.py` | Gauss-Newton con Jacobiano del modelo y residuo de la simulación, sobre un directorio de imágenes ya adquirido. | No |
| `proto_local.py` | Estimador de rejilla local (chirp-aware) usado por `measure.py`. | No |
| `diagnose_objective.py` | Evalúa el coste de la etapa directa en varios `theta` (nominal, archivado, baseline actual) con **los mismos observables**, para localizar si el fallo está en los datos o en el solver. | No |

## Reglas

* Los scripts de investigación **nunca** se invocan desde `run_pipeline.sh`,
  `acquire.py`, `measure.py`, `calibrate.py`, `fit.py` ni `submit.py`.
* `proto_fit.py` sólo puede ejecutarse con **semillas de práctica**
  (`seed < 1000`), que es exactamente el rango en el que el reto oficial
  permite consultar `truth()`. El propio oráculo rechaza `truth()` para
  semillas secretas (`seed >= 1000`).
* Contra el servidor de evaluación (`--backend server`) la solución sólo usa
  las llamadas públicas: `info`, `elements`, `nominal`, `hidden_parameters`,
  `set_lens`, `set_deflector`, `set_specimen`, `set_ht_offset`, `reset`,
  `acquire` y `state`.

La comprobación automática de estas reglas vive en
[`tests/test_compliance.py`](../tests/test_compliance.py) y se ejecuta en CI.
