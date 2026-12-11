# Malfoi — Espacio de trabajo Kulpem

Repositorio central de **Kulpem** (vestuario técnico canino). Organiza las distintas áreas del proyecto en subcarpetas independientes bajo un mismo monorepo Git, trabajando con **OpenCode CLI (V2)**, **Python** y **CADCraft MCP**.

---

## Estructura de carpetas

| Carpeta | Área | Estado | Rol principal |
| :--- | :--- | :--- | :--- |
| `base-marca/` | Base técnica | Solo lectura | Definiciones de morfotipos, ratios (`def_morfo_ratios.md`), dataset morfométrico (+300 perros en `.csv`) y tablas de tallas. |
| `Antito-patronaje/` | Diseño y patronaje | Activa | Fichas técnicas textiles, patrones `.dxf` (`originales/` y `modificados/`), reportes de tallas, scripts Python y agentes CAD. |
| `Thomas-SEO/` | SEO y e-commerce | Planificada | Optimización de catálogo, fichas de producto y análisis de reseñas/competencia. |
| `Rhode-rrss/` | RRSS y marketing | Planificada | Planificación y generación de contenido para redes sociales. |
| `Susan-informes/` | Informes y admin | Planificada | Plantillas de experimentos (método científico), reportes ejecutivos y presentaciones. |
| `Billy-finanzas/` | Finanzas y conta | Planificada | Registro de movimientos en `.csv` (sin RUTs, cuentas bancarias ni datos sensibles) y resúmenes de flujo. |

---

## Planes y hoja de ruta

1. **Urgente (`Antito-patronaje/`):**
   - Reducir la clasificación de 4 a 3 morfotipos (redistribuyendo endomórficos en condrodistróficos y mesomórficos grandes).
   - Recalcular la tabla bivariada (< 16 tallas) mostrando la medida definitoria y los rangos esperados de cuello, lomo, pecho y altura según ratios.
   - Adaptar el patrón base (`00-capa-impermeable.dxf`) a las nuevas tallas usando **CADCraft MCP**, estimando área neta, consumo de tela (`HIPORA® Elegance Stretch`, `170 g/m²`, `148 cm ±5%` ancho útil) y resistencia estimada.
2. **Alta prioridad (`Thomas-SEO/` / Investigación):**
   - Limpiar y estandarizar `.csv` multilingües de reseñas al inglés y extraer reseñas de competidores.
3. **Media prioridad (`Susan-informes/`):**
   - Redactar plantillas de experimentos con método científico respaldadas por literatura técnica en PDF.
4. **Etapa siguiente:**
   - Desplegar agentes dedicados en `Thomas-SEO/`, `Rhode-rrss/`, `Susan-informes/` y `Billy-finanzas/`.

---

## Cómo funciona el flujo de trabajo

### 1. OpenCode CLI por subcarpeta
Al usar un monorepo con `.git` en `Malfoi/`, **abre siempre OpenCode desde la CLI dentro de la carpeta del área** (por ejemplo `cd Malfoi/Antito-patronaje` → `opencode`). De esa forma OpenCode carga el `.opencode/` y el `AGENTS.md` específicos de esa área.

### 2. Reglas operativas clave
- **Solo `.csv` para datos tabulares:** no se usan archivos `.xlsx` para ahorrar tokens. Los agentes inspeccionan encabezados (`limit: 5`) y procesan los datos mediante scripts en Python (`pandas`, `numpy`).
- **Archivos base protegidos:** `base-marca/` y `Antito-patronaje/patrones-dxf/originales/` son de **solo lectura**. Toda modificación de moldes se guarda en `patrones-dxf/modificados/` con sufijo incremental (`-v1`, `-v2`, ...).
- **Sin datos sensibles:** ni los repositorios ni `Billy-finanzas/` deben almacenar claves, API keys, RUTs o información bancaria.

### 3. Sincronización diaria con Git y GitHub
Repositorio remoto: `https://github.com/youngjoven007/Malfoi.git` (privado).

```bash
# Al comenzar a trabajar en un PC:
git pull

# Al terminar cambios y antes de cerrar:
git add -A
git commit -m "Descripción clara del avance"
git push
```

---

## Agentes configurados

Actualmente los agentes están desplegados en **`Antito-patronaje/.opencode/`**:

| Agente | Modo | Modelo | Función y permisos |
| :--- | :--- | :--- | :--- |
| `patronista` | Primario (`default`) | `deepseek/deepseek-v4-pro` | Coordina diseño, patronaje y escalado; único con acceso a herramientas `cadcraft_*`. |
| `analista-morfometria` | Subagente | `deepseek/deepseek-v4-pro` | Ejecuta scripts Python (`pandas`/`numpy`) sobre el dataset y escribe en `reportes/` y `scripts/`. |
| `lector-fichas` | Subagente | `opencode/subq-savant-1.4-free` | Lee fichas técnicas en PDF e imágenes (permite delegar lectura multimodal sin gastar tokens de texto). |
| `compaction` | Override interno | `opencode/deepseek-v4.1-flash-free` | Resume sesiones largas cuando se acercan al límite de contexto. |

*(En `Malfoi/opencode.jsonc` viven reglas globales como pedir confirmación en `external_directory` y autorizar la carpeta temporal de OpenCode).*

---

## Requisitos para instalar en otro PC (Windows)

### 1. Programas base
- **Git for Windows:** configurar identidad una sola vez:
  ```bash
  git config --global user.name "Andrés"
  git config --global user.email "bonitoandres9@gmail.com"
  ```
- **Python 3.15 (64-bit):** instalar desde python.org *(desactivar alias duplicados de Microsoft Store en Configuración → Alias de ejecución de aplicaciones)*.
- **OpenCode CLI (V2, v2.4.5+):** autenticar proveedor DeepSeek con `opencode auth login`.
- **CADCraft MCP (v0.21.0+):** necesario para que `patronista` abra, inspeccione y edite `.dxf`.
- **Recomendados:** **Windows Terminal** (pestañas por área con `Ctrl+Shift+T`) y **VS Code** con la extensión **Rainbow CSV**.

### 2. Librerías de Python
Instalar en el Python principal:

```powershell
pip install pandas numpy ezdxf shapely
```

### 3. Clonar y verificar en el PC nuevo
1. Autenticarse en GitHub (navegador o Personal Access Token con permiso `repo`).
2. Clonar el proyecto y verificar agentes/MCP dentro de `Antito-patronaje/`:

```bash
git clone https://github.com/youngjoven007/Malfoi.git
cd Malfoi/Antito-patronaje
opencode debug agents
opencode mcp list
```
