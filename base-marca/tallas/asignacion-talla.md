# Regla de asignación de talla (3 morfotipos, 4 líneas operativas)

> **Estado:** Vigente. Reemplaza la regla anterior (`M/O/E/C` con `desde_cm`) y la antigua entrada única por medidas. Opera sobre `tallas.csv` (14 tallas, 4 líneas operativas) y sobre las definiciones anatómicas de `../morfos/def_morfo_ratios.md`.
>
> **Naturaleza:** documento interno. Este archivo regula solo la asignación de talla; **no define el catálogo** que se muestra después al cliente.

## 1. Caja negra para el cliente

El cliente no participa en la clasificación morfológica ni ve los cálculos internos. Solo entrega datos operativos y recibe la talla final.

| El cliente entrega / recibe | Tratamiento interno (no visible) |
|---|---|
| Sube una **foto de costado** | El clasificador por imágenes asigna internamente 1 de 4 grupos operativos: `C`, `E`, `M` o `MA`. |
| Ingresa la **medida primaria** que se le solicita (`cm`) | Se interpreta como `lomo` si la foto clasificó `C`, o como `pecho` si clasificó `E`, `M` o `MA`. |
| Ingresa el **peso aproximado** (`kg`) | Sirve solo para validación interna no bloqueante; por sí solo no cambia la talla. |
| Si el sistema lo solicita, ingresa **altura/alzada** (`cm`) | Medida extra de confirmación. No se le explica la anomalía, el ratio calculado ni la clasificación puesta en duda. |
| Recibe únicamente el **código de talla final** | Internamente se registran grupo, rangos, comparaciones, reclasificaciones, alertas y estados del proceso. |
| Solo en el caso inseguro recibe el aviso final de que no fue posible clasificar a su mascota con seguridad y de que la talla recomendada no calzará perfectamente, aunque no le hará daño | Este aviso no incluye grupo probable, ratios, rangos ni el cálculo de la talla de seguridad. |

### Qué ve el cliente

- La solicitud de la foto de costado.
- La solicitud de la medida primaria correspondiente.
- La solicitud del peso aproximado.
- La eventual solicitud de altura/alzada, sin justificación técnica.
- El código de talla asignado.
- En el caso inseguro, el mensaje final de no concordancia/riesgo de calce imperfecto descrito en el paso 7.

### Qué no ve el cliente

- Su clasificación morfológica o línea (`C`, `E`, `M`, `MA`).
- La comparación de su foto contra otros ejemplares.
- Ratios, umbrales ni proporciones calculadas.
- Rangos de `tallas.csv` ni de `medidas.csv`.
- Si su medida quedó fuera de rango, si fue reclasificado o si existe un ejemplar comparable.
- La discrepancia detectada en el peso.
- El grupo probable ni la talla provisional usados en el caso inseguro.
- Ninguna alerta, bandera o estado interno del proceso.

## 2. Códigos de línea

Son 3 morfotipos anatómicos y 4 líneas operativas de talla:

- `C`: Condrodistrófico (`morfotipo = Condrodistrófico`, `linea = ""`)
- `E`: Ectomórfico (`morfotipo = Ectomórfico`, `linea = ""`)
- `M`: Mesomórfico regular (`morfotipo = Mesomórfico`, `linea = regular`)
- `MA`: Mesomórfico ancho (`morfotipo = Mesomórfico`, `linea = ancho`)

La subdivisión `M`/`MA` es interna y operativa para patronaje. En `medidas.csv`, los registros etiquetados solo como Mesomórfico se subdividen para esta comparación según su propio `RPA`: `RPA >= 1.34` corresponde a `MA`; `RPA < 1.34` corresponde a `M`.

## 3. Entrada según escenario

### 3.1 Mascota ya registrada en una cuenta del ecommerce

Si la mascota ya está registrada con una talla guardada, se omite todo el flujo de foto y medidas:

1. Se recupera directamente el **código de talla guardado** de la mascota.
2. No se vuelve a pedir foto, medida primaria, peso ni altura.
3. No se recalcula la talla en esta instancia.

Si solo existe la cuenta, pero la mascota no tiene una talla guardada utilizable, se trata como mascota no registrada y se aplica el flujo del apartado 3.2.

### 3.2 Mascota no registrada: entrada inicial

El cliente entrega solo tres datos:

1. `foto_costado`: imagen de perfil/costado del perro.
2. `medida_primaria_cm`: `lomo` para `C`; `pecho` para `E`, `M` y `MA`.
3. `peso_kg_aprox`: peso aproximado del perro.

En la entrada inicial **no** se piden sistemáticamente `altura`, `lomo` y `pecho` en conjunto, `cuello` solo se ingresa opcionalmente desde el perfil **no al momento de la compra**.

### 3.3 Entrada condicional

- `altura_cm` (alzada a la cruz): solo se solicita si la medida primaria queda fuera de los rangos de su clasificación y no se encuentra un ejemplar comparable por proporciones, según los pasos 4 y 5.

## 4. Procedimiento

### Paso 0. Revisar si la mascota ya está registrada

Si existe una talla guardada para la mascota, devolver esa talla fija y terminar el proceso. Esta reutilización es interna; el cliente solo ve la talla resultante.

### Paso 1. Clasificar desde la foto de costado

El algoritmo compara la foto de costado con imágenes de los 4 grupos operativos y determina internamente la clasificación corporal inicial:

- `C`, `E`, `M` o `MA`.

Ese resultado:

- Determina qué medida primaria se debe pedir.
- No se muestra al cliente.
- Puede ser confirmado o corregido internamente por proporciones cuando la medida primaria no concuerda con los rangos estándar.

### Paso 2. Pedir medida primaria y peso aproximado

Según la clasificación inicial de la foto:

- `C` → pedir `lomo` (cm).
- `E`, `M`, `MA` → pedir `pecho` (cm).

Además, pedir siempre el `peso_kg_aprox`.

El cliente no elige su clasificación ni ve el grupo asignado. Solo recibe la solicitud de la medida que corresponde ingresar.

### Paso 3. Buscar primero la talla por rango en `tallas.csv`

Esta revisión tiene prioridad sobre la comparación por proporciones:

1. Filtrar `tallas.csv` por el `morfotipo` y la `linea` del grupo inicial.
2. Ordenar las filas por `medida1_min` de menor a mayor.
3. Buscar la fila donde `medida1_min <= medida_primaria_cm < medida1_max`, usando la columna `medida1` correspondiente (`lomo` para `C`; `pecho` para `E`, `M`, `MA`).
4. Si la medida cae en una talla, asignar ese `codigo` como talla final en rango.

Si la medida está dentro de rango, no se solicita altura por este motivo y no se reclasifica por proporciones. La validación del peso se realiza internamente en el paso 8.

### Paso 4. Si está fuera de rango, comprobar proporciones comparables

Si la medida primaria queda bajo el primer `medida1_min` o sobre el último `medida1_max` de su línea, no se asigna todavía la talla del borde. Primero se comprueba si la clasificación de la foto puede mantenerse con ejemplares de proporciones similares.

La comparación se hace contra `medidas.csv`, dentro de la misma clasificación corporal operativa, y compara **proporciones (ratios), no medidas absolutas**:

- Para `C`: proporción inicial `Peso / Lomo` (`RP1`, según `def_morfo_ratios.md`).
- Para `E`, `M`, `MA`: proporción inicial `Peso / Pecho` (`RP2`, según `def_morfo_ratios.md`).

Se considera que existe un ejemplar comparable cuando el ejemplar más cercano de la misma clasificación presenta proporciones cercanas en las razones disponibles para esta etapa.

#### 4.1 Si hay un ejemplar comparable en la clasificación inicial

Se determina que la mascota sí corresponde a esa clasificación, aunque su medida absoluta quede fuera de los intervalos de `tallas.csv`. Se asigna la talla del borde de esa línea:

- Bajo el mínimo: primera talla de la línea.
- Sobre el máximo: última talla de la línea.

Internamente se marca la condición `fuera_de_rango_comparable`. El cliente solo recibe el código de talla; no ve la marca ni la explicación.

#### 4.2 Si no hay un ejemplar comparable

Se pasa al paso 5 y se solicita la medida extra. Internamente puede registrarse una alerta de posible no concordancia, pero no se muestra ningún detalle al cliente.

### Paso 5. Pedir altura/alzada y recalcular proporciones

Solicitar `altura_cm` sin revelar el motivo técnico. Con la medida primaria, el peso y la altura, recalcular y contrastar internamente las proporciones disponibles:

- **Candidato `C`:** `Lomo / Altura > 1.3`.
- **Subdivisión Mesomórfico:** `RPA = Pecho / Altura`; `RPA >= 1.34` → `MA`, y `RPA < 1.34` → `M`, salvo que corresponda primero otra clasificación según las definiciones de `def_morfo_ratios.md`.
- **Candidato `E`:** correspondencia proporcional y morfológica con ejemplares `E` y con la definición de tórax profundo, cintura retraída y extremidades largas de `def_morfo_ratios.md`; no se inventa un umbral numérico nuevo en esta guía.
- En todos los grupos, contrastar también la proporción disponible `Peso / medida_primaria` contra ejemplares de cada clasificación operativa.

Las definiciones anatómicas completas están en `../morfos/def_morfo_ratios.md`. Esta guía solo usa los ratios para confirmar o corregir la clasificación inicial.

### Paso 6. Confirmar o reclasificar y asignar en el grupo resultante

Después del paso 5:

1. Si la clasificación inicial queda confirmada por rango o por proporciones comparables, mantenerla.
2. Si otro grupo concuerda por medidas y/o proporciones comparables, **reclasificar internamente** a ese grupo.
3. En el grupo final confirmado o reclasificado:
   - Si la medida primaria cae en un intervalo, asignar la talla correspondiente.
   - Si cae fuera de todos los intervalos pero la clasificación quedó confirmada por proporciones comparables, asignar la talla del borde y marcar internamente `fuera_de_rango_comparable`.
4. El cliente no ve la reclasificación, el grupo final ni la condición de borde; solo ve la talla resultante.

### Paso 7. Caso sin clasificación segura: grupo probable y talla de seguridad

Si después de la medida extra ningún grupo queda confirmado con seguridad:

1. Determinar el **grupo probable** como el de mejor correspondencia combinada entre la clasificación inicial de la foto y las proporciones recalculadas con la altura. Este grupo es interno y no se muestra al cliente.
2. Calcular una talla provisional en ese grupo probable a partir de la medida primaria: intervalo correspondiente o, si está fuera de rango, la talla del borde más cercano.
3. Recomendar **la siguiente talla inmediatamente superior** del mismo grupo probable, ordenada por `medida1_min` en `tallas.csv`.
4. Si la talla provisional ya es la última de ese grupo, mantener la última talla y dejar internamente la advertencia correspondiente; no se cambia de línea para forzar una talla mayor.
5. Marcar internamente el estado `no_seguro_talla_superior`.
6. Al cliente se le comunica únicamente que no fue posible clasificar a su mascota con seguridad y que la talla recomendada no le hará daño, pero no le quedará perfectamente como corresponde.

Si el cliente no entrega la altura solicitada, no puede completarse la confirmación/reclasificación del paso 5 y se aplica este mismo caso inseguro usando la mejor correspondencia disponible de la foto.

### Paso 8. Validación interna del peso

El peso aproximado se contrasta internamente contra la fila de la talla asignada en `tallas.csv` (`peso_min` / `peso_max`) y contra las proporciones de ejemplares comparables cuando corresponda.

- Una discrepancia de peso solo genera advertencia interna.
- El peso por sí solo **no bloquea**, **no cambia el código de talla** y, si la medida primaria estaba dentro de rango, **no gatilla por sí solo la solicitud de altura**.
- Cuando la medida primaria ya está fuera de rango, la proporción `Peso / medida_primaria` puede usarse como parte de la comparación por proporciones de los pasos 4 y 5.

## 5. Salida

### Al cliente

- El `codigo` de talla final, por ejemplo `C55`, `M70`, `MA95` o `E40`.
- Solo en el estado `no_seguro_talla_superior`, el aviso final en lenguaje simple indicado en el paso 7.

El catálogo disponible para esa talla se define fuera de esta guía.

### Interna

Además del código entregado, el sistema debe poder registrar, sin exponerlo al cliente:

- Fuente de la talla: `registrada_reutilizada`, `asignada_en_rango`, `fuera_de_rango_comparable`, `reclasificada` o `no_seguro_talla_superior`.
- Clasificación inicial de la foto y, si aplica, clasificación final o grupo probable.
- Medida primaria, peso aproximado y altura extra cuando exista.
- Advertencias de borde, comparación por proporciones y discrepancia de peso.