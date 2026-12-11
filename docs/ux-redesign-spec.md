# Spec UX/UI — Struct My Data

**Estado:** borrador para revisión
**Alcance:** rediseño de la experiencia de extracción y de la gestión de esquemas
**Stack:** FastAPI + Jinja + HTMX + Vanilla JS + CSS propio, sin build step
**Fecha:** 2026-12-11

**Estado de implementación:** Fase 1 (biblioteca de esquemas, navegación, deep links, duplicado propio y validación al guardar) implementada. Fase 2/3 v1 implementada: Estudio dedicado con tabs Visual/Código, dirty state, guardado `PUT`/`POST`, fork de compartidos y Extraer simplificado con preview. Fase 4 v1 implementada: layout de 2 columnas, dropzone con lista de archivos, badge de capacidad del modelo y aviso imagen/modelo solo texto. Fase 5 v1 implementada: endpoints `to-code`/`from-code`/`validate`, soporte de `Optional`, `| None` y `list[...]`, y errores AST con línea. Fase 6 v1 implementada: tokens claro/oscuro, toasts y diálogos nativos para acciones destructivas y de descarte. Validación instantánea implementada: nombres requeridos/patrón, duplicados, bloqueo de acciones, filtro desde 4 campos y `OPCIONAL` sin wrap. Pendiente: migración visual completa.

---

## 0. Resumen ejecutivo

El problema central es el **acoplamiento de tareas**: la pantalla de Extracción mezcla la operación diaria (subir documentos, elegir modelo, extraer) con la autoría y administración de esquemas (crear, editar, guardar, duplicar, exportar, importar, eliminar).

La propuesta separa dos espacios mentales:

- **Extraer**: flujo operativo, corto y repetible.
- **Esquemas**: biblioteca de activos reutilizables y estudio de edición.

La pantalla de Extracción deja de ser un editor. El Estudio de Esquema concentra la creación y edición, con dos vistas del mismo borrador: Constructor visual y Código Python.

La implementación debe ser incremental. Este documento define la experiencia objetivo y los criterios de aceptación; el documento `struct-my-data-cambios-propuestos.md` define la arquitectura técnica y las fases.

---

## 1. Problema y diagnóstico

### 1.1 Síntomas actuales

- La misma pantalla contiene:
  - Carga de documentos.
  - Selección de modelo LLM.
  - Selector de esquemas guardados.
  - Guardar, copiar, exportar, importar y eliminar esquemas.
  - Constructor visual de campos.
  - Editor de código Python (acordeón “Avanzado”).
  - Historial de trabajos.
  - Botón de extracción.
- El esquema es a la vez **activo reutilizable** y **selector operativo**.
- El CRUD de esquemas vive en una fila compacta de botones sin jerarquía.
- El modo visual y el modo código se presentan como artefactos separados, con botones manuales de “Actualizar desde el constructor” e “Importar al constructor”.
- No existe una biblioteca de esquemas para usuarios comunes.
- El estado “guardado / sin guardar” no es explícito.
- Los mensajes de éxito y error usan mecanismos inconsistentes (alerts, banners, cambios de pantalla).
- El Historial compite visualmente con la definición del esquema.

### 1.2 Costo para el usuario

- Un usuario nuevo no sabe si primero debe crear un esquema, elegir uno o subir un documento.
- Un usuario recurrente ve controles de configuración que no necesita en su flujo diario.
- Editar un esquema requiere entender si el cambio está en el formulario, en el código o en el esquema guardado.
- Los errores de guardado o duplicado no tienen un lugar claro donde mostrarse.
- El flujo de “probar un esquema con un documento” no está definido.

---

## 2. Objetivos y no objetivos

### 2.1 Objetivos

1. Reducir la carga cognitiva de la pantalla de Extracción.
2. Separar claramente operación, autoría y administración.
3. Dar a los esquemas un ciclo de vida explícito: nuevo, borrador, guardado, compartido, duplicado.
4. Unificar el constructor visual y el código Python en un solo borrador.
5. Hacer visible el estado de guardado y los errores de validación.
6. Mejorar el CRUD de esquemas: duplicar, exportar, eliminar y compartir sin fricción.
7. Establecer un sistema visual consistente y accesible, con modo claro y oscuro.
8. Mantener el rendimiento y la simplicidad de una app sin build step.

### 2.2 No objetivos de esta spec

- Reescribir todos los templates admin.
- Cambiar el motor de extracción o los proveedores LLM.
- Introducir React, Vue ni un bundler.
- Implementar colaboración en tiempo real.
- Versionado avanzado de esquemas.
- Editor de código con resaltado sintáctico completo en la primera fase.

---

## 3. Personas y trabajos por hacer

### 3.1 Usuario operativo

**Objetivo:** procesar documentos con un esquema ya definido.

- Abre la app.
- Elige o confirma un esquema.
- Sube documentos.
- Elige modelo.
- Extrae.
- Revisa resultados.

**Fricción actual:** tiene que atravesar controles de edición que no necesita.

### 3.2 Autor de esquemas

**Objetivo:** crear o ajustar una estructura reutilizable.

- Crea un esquema desde cero o duplica uno existente.
- Define campos, tipos, opcionales, defaults y descripciones.
- Revisa el código Pydantic.
- Guarda.
- Lo usa en una extracción.

**Fricción actual:** no hay un lugar dedicado; el constructor está dentro del flujo de extracción.

### 3.3 Administrador

**Objetivo:** curar esquemas compartidos y supervisar el sistema.

- Ve todos los esquemas.
- Publica o despublica.
- Elimina esquemas problemáticos.
- Gestiona usuarios y modelos.

**Fricción actual:** la única página de esquemas es la de admin; los usuarios comunes no tienen biblioteca.

### 3.4 Trabajos por hacer

| Trabajo | Pantalla principal |
|---|---|
| “Quiero extraer datos de estos documentos” | Extraer |
| “Quiero reutilizar una estructura existente” | Esquemas / Extraer |
| “Quiero crear o cambiar un esquema” | Estudio de esquema |
| “Quiero ver qué pasó con mis extracciones” | Historial / Lotes |
| “Quiero compartir o duplicar un esquema” | Esquemas |

---

## 4. Principios de diseño y UX

1. **Separar operar de construir.**
   Extraer no configura; elige. El Estudio configura.

2. **Una acción primaria por pantalla.**
   Extraer: “Extraer datos”. Esquemas: “Nuevo esquema”. Estudio: “Guardar”.

3. **Un solo borrador, dos vistas.**
   Constructor visual y Código Python son dos representaciones del mismo esquema.

4. **Estado explícito.**
   El usuario siempre sabe si el esquema está guardado, sin guardar, es compartido o es de solo lectura.

5. **Progressive disclosure.**
   El código y las acciones destructivas se muestran cuando hacen falta, no en la primera capa.

6. **Feedback inmediato y local.**
   Éxito con toast, error contextual con banner inline, decisión destructiva con diálogo.

7. **Nada de pérdida silenciosa.**
   Antes de descartar cambios o reemplazar un esquema, se pide confirmación.

8. **Consistencia visual.**
   Los mismos tokens, botones, badges y mensajes en todas las pantallas.

9. **Accesibilidad desde el inicio.**
   Formularios con labels, foco visible, diálogos nativos y mensajes anunciados.

10. **Mobile no es una tabla comprimida.**
    Las filas de campos se adaptan a tarjetas o a scroll horizontal controlado.

---

## 5. Arquitectura de información

| Área | Ruta propuesta | Propósito |
|---|---|---|
| Extraer | `/` | Ejecutar una extracción |
| Esquemas | `/ui/schemas` | Biblioteca de esquemas propios y compartidos |
| Nuevo esquema | `/ui/schemas/new` | Crear un esquema |
| Estudio | `/ui/schemas/{id}` | Editar un esquema existente |
| Historial | `/ui/history` o `/ui/batches` | Revisar extracciones y lotes |
| Admin | `/admin/*` | Gestión global |

### 5.1 Navegación superior

```text
Extraer   Esquemas   Historial        [Uso] [Admin]   [tema] [idioma] [usuario]
```

- `Esquemas` visible para todos los usuarios autenticados.
- `Admin` visible solo para admins.
- `Historial` puede convivir con `Lotes` o reemplazarlo; decisión pendiente.
- El link de Esquemas no debe apuntar al área admin para usuarios comunes.

---

## 6. Pantalla “Extraer”

### 6.1 Objetivo

Permitir que un usuario complete una extracción sin ver controles de autoría de esquemas.

### 6.2 Layout de escritorio

```text
Extraer datos                                        [Gestionar esquemas]
─────────────────────────────────────────────────────────────────────────
┌ Documentos ───────────────────┐  ┌ Configuración ────────────────────┐
│                               │  │ Esquema                           │
│   Arrastrá tus archivos       │  │ [ movie ▾ ]                       │
│   o hacé clic para elegir     │  │ 4 campos · actualizado hace 2 d   │
│                               │  │ [Ver campos]  [Editar esquema]    │
│   • factura.pdf    120 KB  ×  │  │                                   │
│   • remito.docx     80 KB  ×  │  │ Modelo                            │
│                               │  │ [ qwen3.6:35b ▾ ]                 │
│                               │  │ [Multimodal]                      │
│                               │  │                                   │
│                               │  │ [ Extraer datos ]                 │
└───────────────────────────────┘  └───────────────────────────────────┘

Resultados de la última extracción
─────────────────────────────────────────────────────────────────────────
```

### 6.3 Componentes

- **Dropzone**
  - Área clickeable y operable con teclado.
  - Acepta múltiples archivos.
  - Lista de archivos con nombre, tamaño, tipo y botón de quitar.
  - Badge de extensión: PDF, DOCX, CSV, TXT, IMG.
  - Estado de arrastre activo con borde y fondo `--primary-soft`.
  - Límite de 10 MB por archivo; mostrar error local.

- **Selector de esquema**
  - Solo esquemas guardados.
  - Búsqueda si hay más de 8 esquemas.
  - Agrupación: “Mis esquemas” y “Compartidos”.
  - Preview de solo lectura:
    - Cantidad total de campos.
    - Primeros 5 nombres con tipo.
    - Indicador de esquemas anidados.
  - Link “Editar esquema” que abre el Estudio.
  - Si el esquema es compartido, mostrar owner y no ofrecer edición directa.

- **Modelo**
  - Selector agrupado por conexión.
  - Badge de capacidad: `Multimodal` si `capabilities` incluye `vision`; `Solo texto` en caso contrario.
  - Si hay imágenes seleccionadas y el modelo es solo texto:
    - Banner `.alert-warning`: “El modelo seleccionado no procesa imágenes. Elegí un modelo multimodal o quitá las imágenes.”
    - El botón Extraer puede quedar deshabilitado o mostrar la advertencia; decisión pendiente.

- **Acción principal**
  - Botón ancho completo “Extraer datos”.
  - Deshabilitado con motivo visible si:
    - No hay archivos.
    - No hay esquema.
    - El esquema es inválido.
    - Hay una combinación imagen/modelo no soportada (si se decide bloquear).

- **Resultados**
  - Debajo del formulario, en un panel full-width.
  - No dentro de la tarjeta de configuración.
  - Mantener el comportamiento actual de HTMX y `#result`.

### 6.4 Estados

| Estado | UI |
|---|---|
| Sin esquemas | Empty state con CTA “Crear mi primer esquema” |
| Sin documentos | Dropzone destacada; Extraer deshabilitado |
| Esquema seleccionado | Preview visible; Editar disponible |
| Esquema compartido | Badge de owner; Editar reemplazado por “Duplicar para editar” |
| Documentos cargados | Lista con tamaños y acciones de quitar |
| Imagen + modelo solo texto | Banner de advertencia |
| Esquema inválido | Banner de error con link a editar |
| Extrayendo | Botón en estado loading; no permitir doble submit |
| Resultado listo | Panel de resultados con link a Historial |

### 6.5 Interacciones

- Recordar el último esquema usado.
- Soportar deep link `/` con `?schema={id}`.
- Al cambiar de esquema, actualizar preview y el campo oculto `pydantic_schema`.
- El formulario de extracción sigue enviando `pydantic_schema` como hoy.
- No mostrar constructor, código ni CRUD en esta pantalla.

### 6.6 Responsive

- `>= 960px`: dos columnas.
- `< 960px`: una columna; documentos arriba, configuración abajo.
- `< 640px`: dropzone compacta; acciones de archivo siempre visibles; botón Extraer full width.
- La lista de archivos no debe empujar el botón fuera del viewport.

---

## 7. Pantalla “Esquemas”

### 7.1 Objetivo

Ser la biblioteca de activos reutilizables: encontrar, usar, editar, duplicar y eliminar.

### 7.2 Layout

```text
Esquemas                                      [ Buscar... ]  [ + Nuevo esquema ]
───────────────────────────────────────────────────────────────────────────────
[ Mis esquemas ]  [ Compartidos ]
┌ movie ───────────────────────┐  ┌ factura proveedor ──────────────────────┐
│ 4 campos                     │  │ 12 campos                               │
│ Actualizado hoy              │  │ Público · por Mayra                     │
│ [Usar] [Editar] [⋯]          │  │ [Usar] [Duplicar] [⋯]                   │
└──────────────────────────────┘  └─────────────────────────────────────────┘
```

### 7.3 Componentes

- **Header**
  - Título “Esquemas”.
  - Buscador por nombre.
  - CTA primaria “Nuevo esquema”.

- **Filtros**
  - “Mis esquemas”.
  - “Compartidos”.
  - “Todos” solo para admin.

- **Cards o filas**
  - Nombre.
  - Cantidad de campos.
  - Última actualización.
  - Badges: `Público`, `Compartido`, `Solo lectura`, `Tuyo`.
  - Acciones:
    - `Usar` → Extraer con ese esquema.
    - `Editar` → Estudio.
    - `Duplicar` → diálogo con nombre prellenado.
    - `Exportar .py` → descarga.
    - `Eliminar` → diálogo destructivo.

- **Empty state**
  - “Todavía no tenés esquemas. Creá uno para reutilizarlo en tus extracciones.”
  - CTA “Crear esquema”.

- **Loading**
  - Skeleton de cards o filas, no un texto “Loading...” solitario.

### 7.4 Reglas de negocio visibles

- Un esquema propio se puede editar y eliminar.
- Un esquema compartido se puede usar y duplicar; no editar ni eliminar.
- Al duplicar, el nombre se prellena con `{nombre}_copia` y se resuelven colisiones.
- Al eliminar, se muestra el nombre del esquema y se advierte que la acción es permanente.
- Si el esquema está en uso por extracciones históricas, aclarar que los jobs ya ejecutados conservan su copia.

---

## 8. Estudio de Esquema

### 8.1 Objetivo

Concentrar toda la autoría: crear, editar, validar, guardar, duplicar y exportar.

### 8.2 Layout

```text
← Esquemas
[ factura_proveedor ]  [Sin guardar *]        [Guardar]  [Duplicar]  [⋯]
─────────────────────────────────────────────────────────────────────────
[ Constructor visual ]  [ Código Python ]
┌─────────────────────────────────────────────────────────────────────┐
│ Tabla de campos o editor de código                                   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 8.3 Header

- Link “Volver a Esquemas”.
- Nombre del esquema:
  - Editable inline o mediante diálogo.
  - En esquemas nuevos, placeholder “Esquema sin nombre”.
- Badge de estado:
  - `Guardado`.
  - `Sin guardar *`.
  - `Borrador`.
  - `Solo lectura`.
- Acciones:
  - `Guardar` primario.
  - `Duplicar` secundario.
  - Menú `⋯`: exportar, eliminar, información.
- En esquema compartido:
  - Badge “Compartido por {owner}”.
  - Botón “Guardar copia” en lugar de “Guardar”.
  - No permitir `PUT` sobre el esquema original.

### 8.4 Pestañas

- `[ Constructor visual ]`
- `[ Código Python ]`

Reglas:

- Son dos vistas del mismo borrador.
- Al cambiar de visual a código, se genera el código.
- Al cambiar de código a visual, se parsea y valida.
- No hay botones “Actualizar desde el constructor” ni “Importar al constructor”.
- Un error de código impide el cambio a visual y muestra banner inline.
- El texto editado no se pierde ante un error.

### 8.5 Constructor visual

Mantener el comportamiento actual que funciona:

- Filas alineadas.
- Indentación solo en la columna de nombre.
- Tipos simples y compuestos.
- Opcional, default y descripción.
- Subcampos anidados.
- Drag & drop.
- Filtro desde 4 campos.
- Validación instantánea de nombres.
- Regla de “Valor por defecto” según opcional/tipo.

Mejoras:

- Errores inline por fila.
- Acciones de fila con iconos y tooltips.
- Un solo primario: Guardar.
- “+ Agregar campo” como acción fantasma.
- Estado vacío: “Todavía no hay campos. Agregá el primero.”
- En mobile, tarjetas de campo o scroll horizontal controlado.

### 8.6 Editor de código

- Tipografía monoespaciada.
- Fondo de código y contraste adecuado.
- Validación al perder foco, al cambiar de pestaña y antes de guardar.
- Banner `.alert-danger` con:
  - Motivo.
  - Línea y columna.
  - Texto de ayuda.
- No permitir guardar si el código es inválido.
- Avisar si se van a perder comentarios o formato al volver al constructor.
- No convertir tipos desconocidos silenciosamente: mostrar error o advertencia.

### 8.7 Estados

| Estado | Header | Editor |
|---|---|---|
| Nuevo | “Sin nombre”, badge Borrador | Constructor vacío o seed |
| Guardado | Badge Guardado | Editable |
| Modificado | Badge Sin guardar * | Editable |
| Compartido | Badge Compartido por X | Solo lectura o “Guardar copia” |
| Error de código | Badge Error | Banner de error, no permite guardar |
| Guardando | Botón loading | Inputs deshabilitados |
| Eliminando | Diálogo abierto | Fondo bloqueado |

### 8.8 Interacciones

- Guardar:
  - Existente propio: `PUT`, sin pedir nombre.
  - Nuevo: diálogo de nombre + `POST`.
  - Compartido: diálogo de nombre + `POST` de copia.
- Al guardar con éxito: toast “Esquema guardado”, badge Guardado.
- Al salir con cambios: diálogo “Tenés cambios sin guardar. ¿Salir igual?”
- Al duplicar: diálogo con nombre prellenado y resolución de colisiones.
- Al eliminar: diálogo destructivo.
- Al exportar: descarga `.py` con la clase renombrada y el nombre de archivo sanitizado.

---

## 9. Historial

- Debe dejar de vivir dentro de la sección de esquemas.
- Opciones:
  1. Link “Historial” en la navegación superior.
  2. Integrarlo como pestaña en Lotes.
  3. Drawer de resultados en Extraer.
- Recomendación: ruta propia `/ui/history`, con filtros por estado y acceso al detalle del job.
- Si se mantiene “Lotes”, el Historial puede ser el detalle de jobs individuales.
- No mostrar historial dentro del Estudio.

---

## 10. Sistema de diseño

### 10.1 Tokens

Usar variables CSS en `:root` y `[data-theme="dark"]`.

```css
:root {
  --bg-app: #f8fafc;
  --bg-surface: #ffffff;
  --bg-subtle: #f1f5f9;
  --bg-code: #0f172a;

  --border-default: #e2e8f0;
  --border-strong: #cbd5e1;

  --text-primary: #0f172a;
  --text-secondary: #475569;
  --text-muted: #94a3b8;

  --primary: #2563eb;
  --primary-hover: #1d4ed8;
  --primary-soft: #eff6ff;

  --success: #16a34a;
  --success-bg: #f0fdf4;
  --success-border: #bbf7d0;

  --warning: #d97706;
  --warning-bg: #fffbeb;
  --warning-border: #fde68a;

  --danger: #dc2626;
  --danger-bg: #fef2f2;
  --danger-border: #fecaca;

  --radius-sm: 6px;
  --radius-md: 8px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
}
```

Definir equivalentes oscuros:

```css
[data-theme="dark"] {
  --bg-app: #111827;
  --bg-surface: #1a1a1a;
  --bg-subtle: #232323;
  --border-default: #404040;
  --border-strong: #555555;
  --text-primary: #e5e5e5;
  --text-secondary: #9ca3af;
  --text-muted: #6b7280;
  --primary-soft: #1e3a5f;
  --success-bg: #064e3b;
  --success-border: #065f46;
  --warning-bg: #78350f;
  --warning-border: #92400e;
  --danger-bg: #7f1d1d;
  --danger-border: #991b1b;
}
```

### 10.2 Tipografía y espaciado

- Base: system-ui.
- Título de página: 1.5rem, 600.
- Título de sección: 1rem, 600.
- Texto: 0.875rem.
- Metadatos: 0.75rem.
- Espaciado en múltiplos de 4px: 4, 8, 12, 16, 24, 32.
- Radios: 6px controles, 8–12px tarjetas.

### 10.3 Botones

- `.btn-primary`: acción principal. Fondo `--primary`, texto blanco.
- `.btn-secondary`: fondo superficie, borde `--border-strong`.
- `.btn-ghost`: sin fondo, texto secundario.
- `.btn-danger-ghost`: texto danger, fondo transparente.
- `.btn-danger`: solo confirmación destructiva final.
- `:disabled`: opacidad 0.5, cursor not-allowed, sin pointer events.

Regla: **un solo `.btn-primary` visible por contexto**.

### 10.4 Badges

- `.badge-saved`: Guardado.
- `.badge-dirty`: Sin guardar *.
- `.badge-shared`: Compartido.
- `.badge-neutral`: Multimodal / Solo texto.
- `.badge-danger`: Error.
- No usar color como único indicador; incluir texto.

### 10.5 Banners

- `.alert-warning`: advertencia contextual; borde izquierdo warning.
- `.alert-danger`: error bloqueante; borde izquierdo danger.
- Se colocan dentro de la tarjeta o editor afectado.
- No reemplazan a los toasts de éxito.

### 10.6 Toasts

- Posición fija inferior derecha.
- Autoocultar a los 3000 ms.
- `role="status"` y `aria-live="polite"`.
- Apilables hasta 3; el resto espera.
- Usar para:
  - Esquema guardado.
  - Esquema duplicado.
  - Código sincronizado.
  - Copia creada.
- No usar para errores que requieren acción.

### 10.7 Diálogos

Usar `<dialog>` nativo para:

- Nombrar esquema nuevo.
- Duplicar esquema.
- Descartar cambios.
- Eliminar esquema.

Reglas:

- `showModal()`.
- Foco inicial en el primer control.
- Escape cancela.
- `::backdrop` con overlay.
- Botón destructivo solo en el diálogo de eliminación.

### 10.8 Dropzone y archivos

- Zona clickeable con label accesible.
- Drag & drop con estado visual.
- Lista de archivos con extensión, tamaño y quitar.
- No usar `required` en un input oculto.
- Sincronizar la lista con el input mediante `DataTransfer`.
- Validar tamaño y tipo en cliente y servidor.

### 10.9 Tabla de campos

- Mantener grilla alineada en desktop.
- `Opcional` con `white-space: nowrap`.
- Encabezados con wrap controlado, sin ellipsis.
- Filtro visible desde 4 campos.
- En mobile: tarjetas por campo o scroll horizontal con encabezado sticky.
- No comprimir ocho columnas a menos de 600px.

### 10.10 Modo oscuro

- Todos los tokens deben tener equivalente oscuro.
- Los nuevos componentes deben probarse en ambos temas.
- El editor de código mantiene fondo oscuro en ambos temas.

---

## 11. Accesibilidad

- Labels reales en todos los controles.
- `aria-describedby` para ayudas y errores.
- `aria-live` para toasts y errores de validación.
- Foco visible en botones, inputs, tabs y dropzone.
- Diálogos con foco atrapado por el navegador.
- No depender solo del color.
- Contraste mínimo AA.
- Dropzone operable con Enter/Espacio.
- Tabs con `role="tablist"`, `role="tab"`, `aria-selected`.
- Mensajes de error asociados al campo.

---

## 12. Responsive

| Breakpoint | Comportamiento |
|---|---|
| `>= 1200px` | Extraer en 2 columnas, panel derecho sticky, tablas completas |
| `960–1199px` | 2 columnas con anchos ajustados |
| `< 960px` | Extraer en 1 columna; Estudio full width |
| `< 760px` | Tabla de campos compacta; acciones de fila visibles |
| `< 640px` | Cards de campo; botones full width; dropzone compacta |

---

## 13. Microcopy ES/EN

| Clave | ES | EN |
|---|---|---|
| Extract data | Extraer datos | Extract data |
| Documents | Documentos | Documents |
| Drop files | Arrastrá tus archivos o hacé clic para elegir | Drop your files or click to choose |
| Schema | Esquema | Schema |
| View fields | Ver campos | View fields |
| Edit schema | Editar esquema | Edit schema |
| Model | Modelo | Model |
| Multimodal | Multimodal | Multimodal |
| Text only | Solo texto | Text only |
| Add at least one document | Agregá al menos un documento | Add at least one document |
| Choose a schema | Elegí un esquema | Choose a schema |
| Schemas | Esquemas | Schemas |
| My schemas | Mis esquemas | My schemas |
| Shared | Compartidos | Shared |
| New schema | Nuevo esquema | New schema |
| Use | Usar | Use |
| Duplicate | Duplicar | Duplicate |
| Export .py | Exportar .py | Export .py |
| Delete | Eliminar | Delete |
| Visual builder | Constructor visual | Visual builder |
| Python code | Código Python | Python code |
| Saved | Guardado | Saved |
| Unsaved * | Sin guardar * | Unsaved * |
| Save | Guardar | Save |
| Save copy | Guardar copia | Save copy |
| Shared by {owner} | Compartido por {owner} | Shared by {owner} |
| Delete schema? | ¿Eliminar el esquema “{name}”? | Delete schema “{name}”? |
| Unsaved changes | Tenés cambios sin guardar. ¿Salir igual? | You have unsaved changes. Leave anyway? |
| Schema saved | Esquema guardado | Schema saved |
| Schema duplicated | Esquema duplicado | Schema duplicated |
| Invalid name (use snake_case) | Nombre inválido (usar snake_case) | Invalid name (use snake_case) |
| Syntax error on line {line} | Error de sintaxis en la línea {line} | Syntax error on line {line} |
| No schemas yet | Todavía no tenés esquemas. Creá uno para empezar. | You don't have schemas yet. Create one to start. |

---

## 14. Flujos de usuario

### 14.1 Usuario nuevo

1. Entra a Extraer.
2. Ve empty state “Crear mi primer esquema”.
3. Va a Esquemas → Nuevo.
4. Crea campos en el Constructor visual.
5. Guarda con nombre.
6. Ve toast “Esquema guardado”.
7. Usa “Usar en extracción”.
8. Sube documentos, elige modelo y extrae.

### 14.2 Usuario recurrente

1. Entra a Extraer.
2. El último esquema está preseleccionado.
3. Sube documentos.
4. Elige modelo.
5. Extrae.
6. Revisa resultados.

### 14.3 Editar esquema existente

1. Entra a Esquemas.
2. Busca el esquema.
3. Edita.
4. Cambia campos.
5. Ve badge “Sin guardar *”.
6. Guarda.
7. Ve toast “Esquema guardado”.

### 14.4 Esquema compartido

1. Entra a Esquemas → Compartidos.
2. Ve owner y badge de solo lectura.
3. Duplica para editar.
4. Se abre el Estudio con una copia propia.

### 14.5 Editar código con error

1. Abre Estudio → Código Python.
2. Introduce un error de sintaxis.
3. Intenta cambiar a Visual o Guardar.
4. Ve banner con línea y motivo.
5. Permanece en Código Python.
6. Corrige y continúa.

---

## 15. Criterios de aceptación globales

### 15.1 Extraer

- [ ] No se muestran controles de creación/edición de esquemas.
- [ ] Se puede seleccionar un esquema guardado y ver un preview de solo lectura.
- [ ] El formulario sigue enviando `pydantic_schema`.
- [ ] El botón Extraer se deshabilita con motivo visible.
- [ ] Se recuerda el último esquema.
- [ ] Funciona con deep link `?schema={id}`.
- [ ] Funciona en ES/EN, claro/oscuro y mobile.

### 15.2 Esquemas

- [ ] Usuarios no admin ven el link “Esquemas”.
- [ ] Se listan esquemas propios y compartidos.
- [ ] “Usar” lleva a Extraer con el esquema seleccionado.
- [ ] “Editar” abre el Estudio.
- [ ] “Duplicar” funciona para esquemas propios y compartidos.
- [ ] “Eliminar” pide confirmación.
- [ ] Los esquemas compartidos son de solo lectura.

### 15.3 Estudio

- [ ] Constructor y Código son vistas del mismo borrador.
- [ ] No existen botones manuales de import/refresh.
- [ ] El estado Guardado/Sin guardar es visible.
- [ ] Guardar en un esquema existente no pide nombre.
- [ ] Guardar uno nuevo pide nombre.
- [ ] Un esquema compartido se guarda como copia.
- [ ] Salir con cambios pide confirmación.
- [ ] Los errores de código muestran línea y motivo.
- [ ] No se permite guardar código inválido.
- [ ] El toast confirma el guardado.

### 15.4 Sistema de diseño

- [ ] Un solo botón primario por pantalla.
- [ ] Tokens definidos para claro y oscuro.
- [ ] Toasts con `aria-live`.
- [ ] Diálogos nativos accesibles.
- [ ] Sin alerts nativos para éxito.
- [ ] Contraste AA.
- [ ] Responsive probado en 1280, 960, 720 y 460 px.

---

## 16. Métricas

- Tiempo desde login hasta la primera extracción.
- Porcentaje de extracciones con esquema guardado.
- Tasa de éxito de guardado y duplicado.
- Cantidad de errores 409 por nombres.
- Cantidad de veces que se abre el Estudio por sesión.
- Tasa de abandono del Estudio sin guardar.
- Feedback cualitativo: ¿el usuario entiende la diferencia entre Esquema y Extracción?
- Prueba de usabilidad: pedir “creá un esquema y extraé datos de este PDF” y medir pasos y errores.

---

## 17. Preguntas abiertas

1. ¿El Historial reemplaza a Lotes o convive como ruta separada?
2. ¿Los esquemas compartidos se pueden editar en modo lectura o solo duplicar?
3. ¿El toast reemplaza definitivamente la alerta nativa de guardado?
4. ¿Se bloquea Extraer cuando hay imagen + modelo solo texto, o solo se advierte?
5. ¿El nombre del esquema se edita inline o mediante diálogo?
6. ¿Se permite guardar un esquema sin campos? Recomendación: no.
7. ¿Se conserva `sessionStorage` para el borrador del Estudio, o el borrador vive solo en memoria?
8. ¿Qué pasa al eliminar el esquema actualmente seleccionado en Extraer?

---

## 18. Fuera de alcance

- Versionado de esquemas.
- Historial de cambios por campo.
- Colaboración multiusuario en tiempo real.
- Editor de código con autocompletado.
- Tests E2E automatizados con navegador.
- Rediseño de las páginas admin.
