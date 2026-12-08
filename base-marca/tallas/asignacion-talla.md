# Regla de asignación de talla

## Abreviaturas
- M: Mesomorfo
- O: Endomorfo
- E: Ectomorfo
- C: Condodistrófico

## Entrada
- `morfo`: M, O, E o C
- `medida`: pecho (cm) para M, O y E; lomo (cm) para C
- Si el morfo es C, usa el lomo. En los demás, usa el pecho.

## Procedimiento
1. Filtra `tallas.csv` por `morfo` y `medida`.
2. Ordena las filas por `desde_cm` de menor a mayor.
3. Elige la última fila cuyo `desde_cm` sea menor o igual a la medida del perro.
4. Si la medida es menor que el primer `desde_cm` (que es 0), usa la primera fila.
5. Si la medida es mayor que el último `desde_cm`, usa la última fila. No hay límite superior.

## Salida
Devuelve solo el código de talla (por ejemplo, `M72`).