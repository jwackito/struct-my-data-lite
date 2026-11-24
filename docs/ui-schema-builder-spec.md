# Especificación de Rediseño UX/UI: Constructor de Campos (Schema Tree Builder)

## Objetivo
Rediseñar la sección "Campos a extraer" para soportar esquemas grandes (20-50+ campos) y estructuras anidadas (`object` / `list of object`) en escritorio, eliminando el scroll infinito y mejorando la velocidad de carga manual.

## 1. Layout y Jerarquía General
- **Diferenciación de términos:** Renombrar "Nombre del modelo" a "Nombre del esquema" para evitar confusión con el selector superior de "Modelo" (LLM).
- **Sticky Header del Constructor:** Agrupar en una barra superior fija dentro del panel:
  - Input `Nombre del esquema` + Selector de `Esquemas guardados` con acciones inline (`Cargar`, `Guardar`, `Exportar`, `Importar .py`, `Eliminar`).
  - Barra de herramientas secundaria: Input de búsqueda (`Filtrar campos...`), contador total de campos (incluyendo anidados), y botones `Colapsar todo` / `Expandir todo`.
- **Contenedor de scroll interno:** La lista/árbol de campos debe vivir en un área con `max-height` adaptable al viewport (ej. `calc(100vh - 340px)`) y encabezados de columna fijos (`sticky top-0`).
- **Footer fijo:** Mantener el acordeón `Avanzado` y el botón primario `Extraer` siempre visibles por debajo del contenedor scrolleable.

## 2. Estructura de Árbol (Anidamiento)
- **Modelo de datos recursivo:** Cada nodo de campo debe soportar `children: Field[]` cuando su tipo sea `object` o `list of object`.
- **Visualización:**
  - Indentación progresiva por nivel (`24px` por nivel de profundidad) con líneas guía verticales conectoras.
  - Botón chevron (`▼` / `▶`) a la izquierda para colapsar/expandir hijos en campos compuestos.
  - Fila de acción contextual al final de cada contenedor expandido: `+ Agregar subcampo en "{nombre_padre}"`.

## 3. Anatomía de Fila y Atajos de Teclado
- **Grilla alineada (CSS Grid):** Columnas estrictas para `Drag handle (⋮⋮)`, `Expandir`, `Nombre del campo`, `Tipo`, `Opcional (checkbox)`, `Valor por defecto`, `Descripción` y `Acciones`.
- **Estado inteligente de "Valor por defecto":** Deshabilitar y atenuar visualmente este input cuando `Opcional` esté desmarcado o cuando el tipo sea compuesto (`object` / `list of object`).
- **Acciones por fila:** Eliminar las flechas `↑` `↓` (redundantes con el drag & drop) y reemplazarlas por un botón `Duplicar` (que clone el campo y sus hijos recursivamente) junto al botón `Eliminar`.
- **Flujo de teclado:** Presionar `Enter` dentro del input `Descripción` debe crear inmediatamente un campo hermano debajo y enfocar su input `Nombre del campo`.
- **Filtrado inteligente:** Al buscar por texto, mostrar los nodos que coincidan y expandir automáticamente sus nodos ancestros para mantener el contexto jerárquico.