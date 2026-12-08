# Área de Diseño y Patronaje — Kulpem

Responde siempre en español.

## Estructura de esta carpeta
- `patrones-dxf/`: Archivos de moldería y patrones (DXF).
- `fichas-tecnicas/`: Especificaciones de prendas, tablas de tallas, materiales y costuras en Markdown.
- `../base-marca/`: Identidad de marca (solo lectura desde esta área).

## Convenciones técnicas
- **Unidades:** Trabaja siempre en milímetros (`mm`) o centímetros (`cm`) según indique el patrón original; especifica siempre la unidad al reportar medidas.
- **Nomenclatura de archivos:** Usa minúsculas y guiones sin tildes ni espacios (ejemplo: `chaqueta-termica-talla-m-v1.dxf`).
- **Márgenes y tolerancias:** Verifica el margen de costura y la elasticidad del tejido en `fichas-tecnicas/` antes de escalar o ajustar piezas.

## Verificación y resguardo
- **Carpeta de solo lectura (`patrones-dxf/originales/`):** Toma de aquí el patrón base a trabajar, pero **nunca** modifiques ni sobrescribas archivos dentro de esta carpeta.
- **Carpeta de trabajo (`patrones-dxf/modificados/`):** Antes de editar en CADCraft o Python, crea siempre una copia del diseño dentro de `patrones-dxf/modificados/` con sufijo de versión incremental (`-v1`, `-v2`, ..., `-vn`), verificando qué versiones ya existen para no pisar trabajo previo (salvo que se pida explícitamente sobrescribir una versión puntual).
- Al terminar una edición en CADCraft, indica el nombre y ruta del nuevo archivo generado, lista las piezas modificadas, las medidas finales clave y cualquier advertencia de calce o confección.