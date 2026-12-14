# Especificación de Rediseño UX/UI: Constructor de Campos (Schema Tree Builder)

## Objetivo
Rediseñar la sección "Campos a extraer" para soportar esquemas grandes (20-50+ campos) y estructuras anidadas (`object` / `list of object`) en escritorio, eliminando el scroll infinito y mejorando la velocidad de carga manual.

## 1. Layout y Jerarquía General
- **Sin input de nombre de esquema:** Se elimina el input `Nombre del esquema`. El nombre de la clase Pydantic se deriva automáticamente del nombre visible del esquema guardado (sanitizado a PascalCase, sin diacríticos, con prefijo `Schema` si empieza con dígito y fallback `ExtractedData`). Se recalcula al guardar y al cargar; el import desde `Avanzado` respeta el `model_name` del código hasta el próximo guardado o carga.
- **Sticky Header del Constructor:** Agrupar en una barra superior fija dentro del panel:
  - A la izquierda, el grupo `Esquemas guardados`: selector + botón `Cargar`, uno al lado del otro.
  - A la derecha, las acciones inline (`Guardar`, `Copiar`, `Exportar`, `Importar .py`, `Eliminar`).
  - Al elegir un esquema en el selector, sus campos se cargan automáticamente en la lista. Solo se pide confirmación nativa antes de reemplazarlos si el usuario modificó los campos visibles (nombre, tipo, opcional, default, descripción, agregar/quitar/duplicar o reordenar); al cancelar, el selector vuelve al valor anterior. Cargar un esquema, restaurar la sesión o guardar reinicia el estado limpio; la importación desde `Avanzado` cuenta como cambio y pedirá confirmación.
  - Jerarquía de acciones: `Cargar` es el botón primario (azul sólido) y `Eliminar` el destructivo (rojo sólido con ícono blanco); el resto son secundarios outlined. Al guardar correctamente se muestra una confirmación con el nombre del esquema.
  - El selector de esquemas guardados necesita `min-width: 260px` (hasta `max-width: 340px`) para no recortar el placeholder ni los nombres y mantener la fila en una sola línea en escritorio.
  - Barra de herramientas secundaria: Input de búsqueda (`Filtrar campos...`), contador total de campos (incluyendo anidados), y botones `Colapsar todo` / `Expandir todo`.
- **Contenedor de scroll interno:** La lista/árbol de campos debe vivir en un área con `max-height: 55vh` y `overflow-y: auto`, con encabezados de columna fijos (`sticky top-0`).
- **Footer fijo:** Mantener el acordeón `Avanzado` y el botón primario `Extraer` siempre visibles por debajo del contenedor scrolleable. El panel `Avanzado` vive **fuera** de la tarjeta del constructor.
- **Tarjeta y caption:** El constructor se agrupa en una tarjeta (`border-radius: 12px`, borde suave, sombra mínima) y el texto de ayuda ("Describe los datos que quieres extraer...") se muestra como caption **arriba** de la tarjeta, no dentro de ella.

## 2. Estructura de Árbol (Anidamiento)
- **Modelo de datos recursivo:** Cada nodo de campo debe soportar `children: Field[]` cuando su tipo sea `object` o `list of object`.
- **Visualización:**
  - Indentación progresiva por nivel **solo dentro de la columna `Nombre del campo`** (padding interno del input, ~12px por nivel), de modo que `Tipo`, `Opcional`, `Valor por defecto` y `Descripción` de los subcampos queden alineados verticalmente con sus encabezados.
  - Cada nivel anidado se agrupa con un fondo sutil; no se desplaza la grilla completa del contenedor anidado.
  - Las filas anidadas **comparten la misma plantilla de grilla** que las raíces y el encabezado (no definen `grid-template-columns` propio), para que `Tipo` y el resto de columnas queden en la misma coordenada X en todos los niveles.
  - Botón chevron (`▼` / `▶`) a la izquierda para colapsar/expandir hijos en campos compuestos.
  - Fila de acción contextual al final de cada contenedor expandido: `+ Agregar subcampo en "{nombre_padre}"`.

## 3. Anatomía de Fila y Atajos de Teclado
- **Grilla alineada (CSS Grid):** Columnas estrictas para `Drag handle (⋮⋮)`, `Expandir`, `Nombre del campo`, `Tipo`, `Opcional (checkbox)`, `Valor por defecto`, `Descripción` y `Acciones`. La columna de `Opcional` debe medir al menos `64px` para que la palabra completa no se superponga con `Valor por defecto` (`min-width: 130px`); los encabezados pueden ocupar dos líneas antes que truncarse.
- **Estado inteligente de "Valor por defecto":** Mostrar una raya (`—`) en lugar del input cuando el campo es compuesto (`object` / `list of object`) o cuando está vacío y `Opcional` está desmarcado. Si hay un valor (por ejemplo, importado desde un esquema existente) el input debe seguir visible y editable para no perder ese default, aunque `Opcional` esté desmarcado.
- **Acciones por fila:** Eliminar las flechas `↑` `↓` (redundantes con el drag & drop) y reemplazarlas por un botón `Duplicar` (que clone el campo y sus hijos recursivamente) junto al botón `Eliminar`.
- **Flujo de teclado:** Presionar `Enter` dentro del input `Descripción` debe crear inmediatamente un campo hermano debajo y enfocar su input `Nombre del campo`.
- **Filtrado inteligente:** Al buscar por texto, mostrar los nodos que coincidan y expandir automáticamente sus nodos ancestros para mantener el contexto jerárquico.