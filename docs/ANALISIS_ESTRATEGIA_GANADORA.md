# Análisis: qué necesitamos para que la solución sea ganadora

## Resumen ejecutivo

`automatic_alignment` ya ha demostrado que el reto es **identificable**: los 18 parámetros ocultos del nivel L1 pueden determinarse bien con el diseño de referencia. Sin embargo, el resultado actual todavía no demuestra que el estimador sea suficientemente robusto y calibrado para ganar en las semillas secretas.

Los números de referencia son:

| Métrica | Resultado actual en la semilla 3 |
|---|---:|
| Accuracy | 0,5203 |
| Interval score | 0,565 |
| Score total | 0,538 |
| Línea base nominal | 0,4076 |
| Adquisiciones | 37 |
| Presupuesto disponible | 3000 |
| Accuracy esperada por el análisis Fisher/CRB | ≈ 0,956 |

La conclusión principal es:

> **No nos falta información; nos falta una inferencia más robusta, una medición más precisa y una incertidumbre calibrada con varias semillas.**

El mayor riesgo técnico no es la identificabilidad, sino que el pipeline actual no reconstruya de forma limpia el mejor artefacto archivado y que el ajuste caiga en mínimos locales incorrectos. El mayor riesgo de evaluación es que el rendimiento se haya validado solamente con la semilla 3.

Este documento define qué falta, por qué importa y en qué orden debe abordarse.

---

## 1. Diagnóstico del estado actual

### 1.1 La información ya está disponible

El diseño oficial de 37 configuraciones reproduce el análisis de identifiabilidad del organizador:

- los 18 parámetros de L1 aparecen como `well`;
- la razón máxima CRB/prior es aproximadamente 0,02;
- todos los parámetros están por debajo del umbral de `well`;
- el límite local de información sugiere una accuracy cercana a 0,956.

Esto significa que no necesitamos demostrar otra vez que el reto puede resolverse, ni utilizar primero las 3000 adquisiciones para cambiar la conclusión de identificabilidad.

### 1.2 El score actual está limitado principalmente por la accuracy

La puntuación del reto es:

\[
S = 0.6\,A + 0.4\,I
\]

donde \(A\) es la accuracy y \(I\) el interval score.

Con la accuracy actual \(A=0.520\), incluso un interval score perfecto \(I=1\) produciría solamente:

\[
S_{\max}=0.6(0.520)+0.4(1)=0.712
\]

Por tanto, **ajustar únicamente las incertidumbres no es suficiente para ganar**. Es necesario elevar primero la exactitud de las estimaciones.

Ejemplos del impacto necesario:

- Para alcanzar \(S=0.85\) con \(I=0.85\), se necesita aproximadamente \(A=0.817\).
- Para alcanzar \(S=0.90\) con \(I=0.90\), se necesita aproximadamente \(A=0.90\).

### 1.3 El problema inverso es multimodal

El diagnóstico experimental encontró que:

- la solución verdadera es el mínimo global del coste directo;
- el estimador actual puede terminar en un mínimo local estricto;
- ese mínimo puede estar a unos 4 σ prior de la verdad;
- entre ambos existe una barrera con un factor aproximado de 18 en el coste;
- la barrera se concentra en un modo común de `log M`;
- GN, SVD, steepest descent, escaneos 1D, homotopías y otras variantes locales probadas no la cruzan de forma fiable.

Este diagnóstico explica por qué el problema no se resuelve únicamente porque el CRB sea favorable: **estar en la cuenca correcta es una condición computacional distinta de disponer de información suficiente**.

### 1.4 El pipeline y el mejor artefacto no son equivalentes

La submission archivada consigue 0,538 en la semilla 3. Sin embargo, la bitácora técnica registra que la reconstrucción actual del solver produce un resultado inferior, alrededor de 0,4258.

Esto implica una prioridad previa a cualquier mejora:

> El pipeline completo debe regenerar automáticamente una submission equivalente a la mejor submission archivada, sin selección manual de iteraciones o artefactos.

Para las semillas secretas no existe un artefacto archivado que rescate el resultado. La reproducibilidad es, por tanto, condición necesaria para competir.

### 1.5 La incertidumbre está calibrada en una sola semilla

El suelo global:

\[
\sigma_{\text{declarado}} =
\max(\sigma_{\text{posterior}},\,0.4\,\sigma_{\text{prior}})
\]

se calibró con la semilla 3. Es un punto de partida razonable, pero no garantiza una cobertura honesta ni un interval score óptimo en otras semillas.

Además, el intervalo óptimo para una estimación con error absoluto \(a\) se encuentra aproximadamente en:

\[
\sigma_{\text{óptimo}}\approx \frac{|a|}{2}
\]

Un factor global puede ser demasiado conservador para unos parámetros y demasiado confiado para otros.

### 1.6 Se dispone de una gran parte del presupuesto sin explotarla

El diseño actual utiliza 37 de las 3000 adquisiciones permitidas. Como las adquisiciones solo rompen empates de score, no deben consumirse sin propósito. Pero una vez corregido el estimador, parte de ese presupuesto puede reducir de forma útil:

- el ruido de medición;
- el sesgo del extractor;
- los errores de los observables más débiles;
- la incertidumbre de validación;
- los fallos de calibración en configuraciones concretas.

---

## 2. Objetivo competitivo interno

El leaderboard final no es conocido, por lo que conviene fijar un objetivo interno exigente pero basado en la propia información del reto:

| Métrica | Estado actual | Objetivo |
|---|---:|---:|
| Accuracy media con varias semillas | 0,5203* | 0,85–0,92 |
| Interval score medio | 0,565* | 0,85–0,95 |
| Score total | 0,538* | 0,85–0,94 |
| Score de la peor semilla | desconocido | > 0,65 |
| Adquisiciones | 37 | 100–300 |
| Reproducción desde vacío | no garantizada | obligatoria |
| Semillas de práctica evaluadas | esencialmente 1 | 20–30 |

\* Valores de la semilla 3; no son una estimación del rendimiento medio.

Estos valores no garantizan una posición ganadora, pero requieren un salto desde el estado actual que solo puede provenir de:

1. encontrar la cuenca correcta;
2. reducir el error efectivo de los observables;
3. calibrar las incertidumbres con evidencia de varias semillas.

---

# 3. Trabajo necesario, en orden de prioridad

## Prioridad 0 — Recuperar la reproducibilidad completa

### Acción

1. Identificar qué diferencia existe entre el solver original, que produjo el artefacto 0,538, y la reconstrucción actual.
2. Convertir esa diferencia en una corrección de código, no en un fichero de resultados excepcional.
3. Ejecutar el pipeline desde un directorio vacío.
4. Verificar que produce:
   - el diseño;
   - las 37 adquisiciones;
   - los observables;
   - el ajuste;
   - la submission;
   - el mismo resultado dentro de una tolerancia definida.
5. Eliminar del flujo de producción cualquier selección manual basada en `truth()`.

### Criterio de cierre

- El pipeline limpio de la semilla 3 produce aproximadamente el score archivado.
- El mismo resultado se obtiene al repetir la ejecución.
- No existen ficheros de entrada intermedios con nombres como “best”, “official” o “big” que contengan la respuesta.
- `validate.py` es el único punto autorizado para leer la verdad, y solo para evaluación de semillas de práctica.

### Por qué

Una solución que no puede regenerar su resultado no puede aprovechar de forma fiable las 3000 adquisiciones ni las semillas secretas. Además, una divergencia no comprendida puede indicar que el ajuste está usando accidentalmente información o una trayectoria no reproducible.

---

## Prioridad 1 — Construir un estimador globalmente robusto

### 1.1 Actualización Bayesiana lineal como inicialización

El análisis oficial de Fisher ya construye un Jacobiano local de los observables. Se puede utilizar para obtener una primera actualización MAP:

\[
\Delta\theta =
\left(J^T\Sigma^{-1}J+\Sigma_{\text{prior}}^{-1}\right)^{-1}
J^T\Sigma^{-1}(y-y_0)
\]

Después se puede repetir una o dos veces, recalibrando el modelo y el extractor alrededor de la nueva conjetura.

El objetivo no es convertir esta aproximación en la solución final, sino obtener un punto de partida mucho mejor que el nominal y situarse dentro de la cuenca correcta.

### 1.2 Multistart guiado por el posterior

En lugar de un único arranque:

1. Calcular la distribución lineal posterior alrededor del nominal.
2. Muestrear decenas o cientos de candidatos de esa distribución.
3. Optimizar cada candidato con el modelo público barato.
4. Seleccionar un conjunto reducido de candidatos diversos.
5. Evaluar esos candidatos con el operador de imagen directo.
6. Elegir el final mediante un conjunto de datos reservado.

El modelo público debe hacer el trabajo pesado de búsqueda global. La simulación de imágenes, más cara, se reserva para la clasificación final de candidatos.

### 1.3 Continuación sobre `log M`

La barrera identificada está asociada a un modo común de la magnificación. Una estrategia alternativa es:

1. penalizar fuertemente el residuo de `log M`;
2. buscar globalmente dentro de esa hoja de nivel;
3. reintroducir progresivamente el resto de observables;
4. terminar con el coste completo.

También pueden probarse continuaciones en la magnitud de la desviación respecto al nominal, de modo que el optimizador no tenga que cruzar de una vez una geometría casi degenerada.

### 1.4 Selección robusta y sin sobreajuste

El coste del operador de medida no siempre es un buen indicador de la accuracy. Una solución puede reducir el coste y empeorar la estimación de parámetros.

Por ello se recomienda:

- dividir las configuraciones en ajuste y validación;
- ajustar los candidatos en un subconjunto;
- clasificarlos en otro subconjunto;
- usar error de validación o log-verosimilitud, no solo el coste de entrenamiento;
- aplicar una pérdida robusta para configuraciones aisladas defectuosas;
- reservar replicaciones para medir ruido y no sobreajustarlas.

### Criterio de cierre

- El estimador alcanza la cuenca verdadera en, por ejemplo, al menos 90–95 % de las semillas de prueba.
- La diferencia entre el score por validación y el score final es pequeña.
- No depende de un único punto inicial.
- El número de evaluaciones directas se mantiene dentro del presupuesto computacional.

### Por qué

El CRB favorable indica que la cuenca correcta contiene la solución. El mayor salto de score debe venir de encontrar esa cuenca de manera consistente, no de añadir más observaciones a una búsqueda que permanece en el mínimo local equivocado.

---

## Prioridad 2 — Mejorar los observables y el uso de las imágenes

La extracción actual se concentra en cinco observables principales:

- posición del haz en la cámara;
- magnificación;
- radio del envolvente;
- rotación;
- magnitudes derivadas.

El análisis oficial contempla más magnitudes físicas. No es necesario utilizarlas todas, pero sí conviene recuperar parte de la información que ahora se descarta.

### 2.1 Registro y análisis 2D de la muestra

- Registrar subpíxel mediante correlación de fase o ajuste 2D.
- Ajustar conjuntamente periodo, rotación, fase y anisotropía.
- Usar los picos de primer y segundo orden de forma más robusta.
- Estimar incertidumbre mediante bootstrap sobre la propia imagen o propagar la covarianza del ajuste.

### 2.2 Imágenes sin muestra

Las adquisiciones con la muestra retirada permiten medir directamente:

- posición del spot;
- tamaño;
- forma;
- deriva;
- corrección del centro de cámara.

Estas imágenes no cuestan un conjunto experimental nuevo si se añaden al diseño base.

### 2.3 Series de defocus

Una serie de defocus permite recuperar con mayor robustez la matriz de transferencia, el signo de la rotación y los parámetros de foco asociados a las posiciones de las lentes.

### 2.4 Excitación HT ±20 V

El offset de alta tensión aporta sensibilidad cromática. Puede ayudar a distinguir:

- ganancia de lente;
- posiciones;
- magnificación;
- deriva sistemática de escala.

### 2.5 Respuesta de deflectores

Los deflectores pueden explorarse con:

- una línea central;
- combinaciones con lentes vecinas;
- valores de campo y defocus diferentes.

Esto puede separar mejor la posición, la ganancia y la rotación.

### 2.6 Calibración de discrepancias del modelo

El sesgo del extractor depende de la configuración y de la columna. La calibración actual es útil, pero conviene modelar explícitamente:

- rotación intrínseca de la muestra;
- escala del período;
- offset del centro;
- ruido de fondo;
- asimetría de iluminación;
- discrepancia de magnificación.

### Criterio de cierre

- Cada observable utilizado tiene una incertidumbre empírica validada.
- Los sesgos residuales se reducen o se incorporan explícitamente a la verosimilitud.
- El comportamiento problemático de una configuración concreta no puede dominar el ajuste.

### Por qué

El CRB se calculó con un modelo de ruido ideal. Si nuestro extractor produce errores y saltos mayores que ese modelo, mejorar la inferencia algebraica solo resuelve parcialmente el problema. Medir mejor convierte la información física disponible en información efectivamente utilizable.

---

## Prioridad 3 — Diseñar las adquisiciones de forma adaptativa

### 3.1 Mantener el diseño base

Las 37 configuraciones oficiales siguen siendo una buena base:

- reproducibles;
- identificadas por el organizador;
- baratas;
- informativas.

### 3.2 Añadir replicaciones

Repetir un subconjunto de configuraciones permite:

- estimar la varianza entre disparos;
- detectar valores atípicos;
- estimar el error del extractor;
- construir intervalos de bootstrap;
- distinguir error estadístico de sesgo.

### 3.3 Añadir estados dirigidos

Los nuevos estados deben priorizarse por:

1. impacto en la incertidumbre de los parámetros que hoy fallan;
2. sensibilidad a los modos que crean la barrera;
3. capacidad de distinguir el sesgo del modelo;
4. diversidad respecto al diseño base.

### 3.4 Fase adaptativa

Después de las primeras adquisiciones:

1. ajustar el posterior actual;
2. calcular la covarianza y sus modos lentos;
3. seleccionar nuevas configuraciones que maximicen el determinante de Fisher o reduzcan la incertidumbre esperada;
4. repetir hasta alcanzar el presupuesto deseado.

### 3.5 No gastar el presupuesto por defecto

3000 es un límite, no un objetivo. El objetivo debe ser el mejor score dentro de un tiempo y unas adquisiciones razonables. Como el desempate favorece menos adquisiciones, el pipeline debería detenerse cuando la mejora marginal del score sea despreciable.

### Rango recomendado

100–300 adquisiciones parece un punto de partida equilibrado. El número final debe determinarse mediante la curva score/adquisiciones sobre varias semillas.

### Por qué

No necesitamos más datos para probar que los parámetros son identificables. Sí podemos necesitarlos para reducir el ruido real, medir discrepancias del modelo, validar candidatos y cubrir las dimensiones que el ajuste no está explotando.

---

## Prioridad 4 — Calibrar la incertidumbre correctamente

### 4.1 Evaluar en muchas semillas de práctica

Ejecutar el pipeline completo, sin parámetros especiales, sobre al menos 20–30 semillas. La verdad se utiliza exclusivamente para medir el resultado.

El conjunto debería incluir:

- desviaciones pequeñas;
- desviaciones moderadas;
- casos cercanos al límite de 2,5σ;
- diferentes combinaciones de posiciones, ganancias y rotaciones.

### 4.2 Evaluar por parámetro y por familia

Para cada parámetro, registrar:

- error absoluto;
- error normalizado por `σ_prior`;
- sigma posterior;
- sigma declarado;
- error de predicción;
- cobertura del intervalo;
- coste de la adquisición donde el residuo es mayor.

Los suelos de incertidumbre pueden ajustarse por:

- parámetro;
- familia física;
- observable que lo restringe.

### 4.3 Evaluar directamente el interval score

El factor de sigma debe elegirse por el interval score real, no solo por la cobertura gaussiana. Una estrategia robusta es:

1. dividir las semillas en calibración y conjunto de reserva;
2. optimizar el factor de sigma en calibración;
3. evaluar el factor congelado en el conjunto de reserva;
4. repetir con semillas de práctica distintas para estimar varianza.

### 4.4 Considerar intervalos conformal

Si los errores no son gaussianos o presentan valores atípicos, los intervalos conformal pueden ofrecer una cobertura honesta. El factor de escala puede calibrarse posteriormente con el interval score.

### Criterio de cierre

- El factor de incertidumbre no depende de una única semilla.
- La cobertura se acerca a la nominal en el conjunto de reserva.
- El interval score con varias semillas mejora o iguala al factor global actual.
- La mejora del interval score no procede de ocultar un error mediante intervalos desmesuradamente amplios.

### Por qué

El 40 % de la nota depende de los intervalos, pero una incertidumbre demasiado ancha también penaliza. La solución óptima debe declarar una sigma que refleje el error real de cada parámetro y de cada familia de configuraciones.

---

## Prioridad 5 — Validación experimental y prevención del sobreajuste

### 5.1 Validación por subconjunto de configuraciones

- Ajustar con parte de las 37 configuraciones.
- Validar con el resto.
- Medir el empeoramiento entre entrenamiento y validación.
- Utilizar esa diferencia para penalizar candidatos sobreajustados.

### 5.2 Validación por semillas

- Semillas de desarrollo: selección de hiperparámetros.
- Semillas de validación: selección del modelo y de la calibración.
- Conjunto final de reserva: estimación no sesgada del score esperado.

No se debe ajustar el método final después de observar el conjunto de reserva.

### 5.3 Métricas de robustez del solver

Registrar por semilla:

- número de intentos;
- número de candidatos directos;
- cuenca y coste finalmente seleccionados;
- estado de convergencia;
- fallos de calibración;
- observables ausentes;
- tiempo total;
- reanudaciones del proceso.

### Criterio de cierre

- El pipeline nunca falla silenciosamente.
- Una semilla puede fallar y continuar con una copia de seguridad segura.
- Las métricas de robustez permiten identificar la causa de cada valor atípico.

### Por qué

La diferencia entre una solución de hackathon y una solución que teme el sobreajuste está en que la segunda demuestra que funciona para semillas no vistas. La reproducibilidad y la validación deben estar integradas desde el principio.

---

# 4. Identificación de los parámetros más problemáticos

En la semilla 3, los principales errores son:

| Parámetro | Error | σ prior | Accuracy individual |
|---|---:|---:|---:|
| `diffraction_lens.z_mm` | -2,911 mm | 2,0 mm | 0,000 |
| `intermediate_lens.z_mm` | -2,348 mm | 2,0 mm | 0,000 |
| `intermediate_lens.gain` | -0,110 | 0,05 | 0,000 |
| `projector_lens_2.z_mm` | -4,338 mm | 2,0 mm | 0,000 |
| `intermediate_lens.half_width_mm` | 0,617 mm | 0,75 mm | 0,178 |
| `projector_lens_2.gain` | 0,0268 | 0,05 | 0,465 |

Los deflectores están generalmente mejor condicionados, especialmente sus rotaciones.

### Implicación

No todos los parámetros requieren el mismo tratamiento. Se recomienda:

1. usar la inicialización Bayesiana para identificar grupos de parámetros;
2. estimar primero los grupos bien condicionados;
3. emplearlos como contexto para las posiciones de lentes más difíciles;
4. usar grupos de parámetros físicamente informados en el optimizador directo;
5. reservar diseños de adquisición específicos para los modos peor condicionados.

Esto no debe reemplazar una búsqueda global, pero puede reducir su dimensionalidad efectiva y hacer el solver más estable.

---

# 5. Plan de trabajo por fases

## Fase 1 — Reproducibilidad y evaluación

### Entregables

- Pipeline limpio y determinista.
- Comparación con el artefacto 0,538.
- Evaluador de varias semillas.
- Manifiesto y métricas por semilla.

### Puerta de salida

El pipeline produce automáticamente una submission válida y reproduce el mejor resultado conocido en la semilla 3.

---

## Fase 2 — Estimador robusto

### Entregables

- Inicialización Bayesiana lineal.
- Multistart.
- Búsqueda global con modelo barato.
- Continuación sobre `log M`.
- Selección con validación reservada.

### Puerta de salida

La búsqueda alcanza la cuenca correcta en la mayoría de las semillas de práctica y mejora el score con varias semillas.

---

## Fase 3 — Medición y diseño adaptativo

### Entregables

- Nuevos observables.
- Spot sin muestra.
- Defocus y HT.
- Replicaciones.
- Diseño adaptativo.
- Curva score/adquisiciones.

### Puerta de salida

Las adquisiciones adicionales reducen el error de forma medible y justifican su coste.

---

## Fase 4 — Incertidumbre y validación final

### Entregables

- Sigma por parámetro o familia.
- Calibración con conjunto de reserva.
- Informe con varias semillas.
- Interval score optimizado.

### Puerta de salida

El interval score y la accuracy son estables en semillas no usadas para calibrar.

---

## Fase 5 — Entrega hackathon

### Entregables

- Submissions de evaluación regeneradas.
- Mapa de identificabilidad.
- Informe final.
- Demo.
- Código reproducible.
- Resultados documentados.

### Puerta de salida

Todo el proceso puede ejecutarse desde cero siguiendo el README, sin depender de archivos locales no versionados.

---

# 6. Criterios de calidad para el jurado

Además del score numérico, conviene preparar:

### Mapa de identifiabilidad

Los 18 parámetros deben aparecer como `well`, respaldados por:

- CRB;
- diseño;
- evidencia experimental;
- comportamiento en varias semillas.

### Informe técnico compacto

Debe responder claramente:

1. ¿Qué se busca?
2. ¿Cómo se diseña el experimento?
3. ¿Qué se mide de las imágenes?
4. ¿Cómo se calibra el extractor?
5. ¿Cómo se evita la multimodalidad?
6. ¿Cómo se valida la incertidumbre?
7. ¿Cuántas adquisiciones se necesitan?
8. ¿Qué limita aún la solución?

### Estudio de ablación

Comparar al menos:

- nominal;
- modelo sin calibración;
- ajuste por modelo;
- ajuste directo;
- observables reducidos frente a completos;
- sin replicaciones;
- sin fase adaptativa;
- final.

### Demo

- Una entrada desalineada.
- Ejecución automática.
- Resultado antes/después.
- Repetición sobre una segunda semilla.
- Métricas de convergencia y coste.

La parte operativa del TEM twin es secundaria para el score JSON, pero puede aportar una demostración convincente de alineación automática.

---

# 7. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Sobreajuste a la semilla 3 | Score real inferior | 20–30 semillas, calibración y conjunto de reserva |
| El solver cae en mínimos locales | Accuracy baja | MAP lineal, multistart, continuación y validación |
| El coste directo no representa la accuracy | Mala selección | Separación entrenamiento/validación y clasificación multiobjetivo |
| Extractor con sesgo o saltos | Ruido efectivo alto | Medidor 2D, replicaciones, bootstrap y robustez |
| Solver no reproducible | Submission no defendible | Restaurar pipeline y congelar protocolo |
| Sigma global mal calibrado | Interval score bajo | Sigma por familia o parámetro y conjunto de reserva |
| Demasiadas adquisiciones | Peor desempate | Curva score/adquisiciones y parada temprana |
| Confundir el CRB con un score garantizado | Expectativas erróneas | Evaluación con varias semillas y conjunto de reserva |
| Dependencia de EDMORE local | Repositorio no portable | Bootstrap oficial y CI reproducible |

---

# 8. Lo que no debe hacerse

- **No optimizar primero el número de adquisiciones.** Solo rompe empates.
- **No añadir datos sin corregir la cuenca incorrecta.**
- **No seleccionar candidatos solo por el coste de las imágenes.**
- **No utilizar `truth()` durante la inferencia ni en la producción.**
- **No calibrar incertidumbre solo con la semilla 3.**
- **No presentar 0,538 como si fuera una media obtenida con varias semillas.**
- **No mantener el resultado en artefactos manuales que el pipeline no puede regenerar.**
- **No interpretar el CRB como una garantía de score.** Es un límite local de información, no una predicción del estimador.
- **No añadir complejidad sin un estudio de ablación que demuestre su beneficio.**

---

# 9. Definición de “listo para competir”

La solución estará lista para competir cuando:

1. El pipeline se regenera desde cero.
2. Se evalúan al menos 20 semillas de práctica.
3. La búsqueda alcanza la cuenca correcta de forma consistente.
4. El score medio con varias semillas se aproxima al objetivo interno de 0,85.
5. La incertidumbre se calibra y valida en un conjunto de reserva.
6. El número de adquisiciones permanece muy por debajo de 3000.
7. El mapa de identificabilidad incluye los 18 parámetros con evidencia.
8. El informe, el estudio de ablación y la demo están listos.
9. Las submissions de evaluación se generan sin intervención manual.

---

# Conclusión

La ruta ganadora no consiste en añadir más datos sin propósito: consiste en **explotar correctamente la información que ya demonstramos que existe**.

Las tres palancas principales son:

1. **Encontrar la cuenca correcta** mediante inicialización Bayesiana, búsqueda global y continuación.
2. **Convertir más información física de las imágenes en observables precisos y bien calibrados.**
3. **Validar y calibrar el estimador en muchas semillas**, en lugar de confiar en un único resultado.

La submission archivada de 0,538 demuestra que el enfoque es viable y ya mejora sustancialmente la línea base. Para convertirlo en una solución competitiva hay que corregir primero la reproducibilidad y después cerrar la gran distancia entre la accuracy actual y el límite que el propio diseño experimental demuestra que existe.
