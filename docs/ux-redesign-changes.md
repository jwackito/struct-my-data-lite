# Documento de cambios propuestos — Struct My Data

**Estado:** borrador para revisión
**Objetivo:** convertir la spec UX/UI en una arquitectura técnica implementable por fases
**Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0 async, PostgreSQL 16, Jinja, HTMX, Vanilla JS, CSS propio
**Restricciones:** sin build step, sin React/Vue, sin migración de base de datos para esta iniciativa
**Fecha:** 2026-12-11

---

## Estado de implementación

- **Fase 1 implementada:** biblioteca de esquemas en `/ui/schemas`, link de navegación para todos los usuarios, aliases `/api/schemas`, metadata de ownership (`can_edit`, `owner_name`), validación al guardar, duplicado propio con nombre único y deep links `?schema=` / `?new=1` en Extraer.
- **Fase 2/3 implementada (v1):** Estudio dedicado en `/ui/schemas/new` y `/ui/schemas/{id}`, tabs Constructor visual / Código Python, badge Guardado/Sin guardar, guardado `PUT`/`POST`, fork de compartidos como copia, duplicar/eliminar/exportar, y Extraer simplificado con preview de esquema y constructor oculto.
- **Fase 4 implementada (v1):** layout de dos columnas en Extraer, dropzone con lista de archivos y eliminación, badge de capacidad del modelo, aviso imagen/modelo solo texto, botón Extraer deshabilitado con motivo, y navegación responsive.
- **Fase 5 implementada (v1):** endpoints `to-code`, `from-code` y `validate`; parser con soporte de `Optional`, `| None` y `list[...]`; validador AST que acepta uniones con `None`; errores estructurados con línea; el Estudio usa `from-code` estricto al volver de Código a Visual.
- **Fase 6 implementada (v1):** tokens de diseño en `app.css` con modo claro/oscuro, sistema de toasts en `ui.js`, diálogos nativos `<dialog>` para duplicar, eliminar y descartar cambios; biblioteca y Estudio usan toasts/diálogos en lugar de `alert`/`prompt`/`confirm` nativos (con fallback).
- **Validación instantánea implementada:** `required`/`pattern` en nombres, borde y mensaje de error, detección de duplicados, bloqueo de Guardar/Extraer, filtro visible desde 4 campos y `OPCIONAL` sin wrap.
- **Pendiente:** migración visual completa de todas las páginas y consolidación del builder en archivos compartidos.
- Los documentos de esta carpeta son la especificación objetivo; las secciones de “estado actual” se actualizan a medida que avanzan las fases.

---

## 0. Resumen

Se propone separar la operación de extracción de la autoría de esquemas, crear una biblioteca de esquemas para todos los usuarios y unificar el constructor visual con el editor de código en un único borrador.

La implementación recomendada es **híbrida**:

- HTMX para navegación, carga de esquema, guardado, tabs y partials de código.
- El constructor de campos sigue siendo client-side en la primera etapa, para no reescribir de una vez las ~1.950 líneas de `app/templates/index.html`.
- El backend centraliza la validación, la generación de código y el parseo AST.

No se requieren migraciones de base de datos. `SavedSchema` ya tiene `user_id`, `name`, `pydantic_schema` e `is_public`.

---

## 1. Estado actual relevante

### 1.1 Frontend

- `app/templates/index.html` contiene:
  - La pantalla de Extracción.
  - El selector de esquemas y todo el CRUD.
  - El constructor visual.
  - El editor de código en el acordeón “Avanzado”.
  - La pestaña Historial.
  - ~1.950 líneas de HTML + CSS inline + JS inline.
- `app/static/app.css` tiene solo 33 líneas y no usa variables CSS.
- `app/static/i18n.js` provee `window.t()` y traducción por `data-i18n`.
- HTMX se carga desde `https://unpkg.com/htmx.org@2` sin versión fija.
- SortableJS está vendorizado en `app/static/vendor/sortable.min.js`.

### 1.2 Backend

- `GET /schemas` devuelve JSON con los esquemas propios.
- `GET /schemas/shared` devuelve esquemas públicos de otros usuarios.
- `POST /schemas`, `PUT /schemas/{id}`, `DELETE /schemas/{id}` existen.
- `POST /schemas/{id}/duplicate` acepta un nombre opcional y genera nombres únicos (`_copia`, `_copia_2`) cuando se duplica un esquema propio. La duplicación de esquemas compartidos conserva el nombre si está libre y devuelve 409 si ya existe.
- `GET /schemas/{id}/export` devuelve el código guardado; el renombrado de clase y la sanitización del filename siguen pendientes.
- `POST /schemas/parse` valida con `validate_schema` y parsea con `parse_schema`.
- `POST /schemas/import` valida y crea.
- `create_schema` y `update_schema` validan el código Pydantic con la allowlist AST antes de persistir.
- La extracción usa `safe_exec()` en `app/extraction.py` para construir la clase Pydantic que Instructor necesita.
- `validate_schema()` es una allowlist AST; `safe_exec()` ejecuta con `exec(compile(...))` después de validar.
- El parser no soporta PEP 604 (`str | None`) ni genéricos built-in (`list[str]`); convierte tipos desconocidos a `str`.
- El validador rechaza `ast.BinOp`, por lo que `str | None` no pasa la validación actual.

### 1.3 Navegación y permisos

- `_nav.html` muestra “Esquemas” para todos los usuarios autenticados, apuntando a `/ui/schemas`.
- El bloque admin conserva “Todos los esquemas”, apuntando a `/admin/schemas`.
- La biblioteca de esquemas ya existe para usuarios comunes.
- Los usuarios pueden crear/editar/eliminar sus propios esquemas vía API.
- Los admins pueden editar/eliminar esquemas de cualquier usuario desde la API admin.
- `GET /schemas` y `GET /api/schemas` filtran por `user_id == current_user.id`.

### 1.4 Tests

- `tests/test_builder_ui.py` tiene ~94 tests string-based sobre `index.html`.
- `tests/test_schemas.py` prueba CRUD, ownership, import, export y duplicate de compartidos.
- `tests/test_template.py` y otros tests verifican markup/estructura.
- Cambiar IDs, mover CSS o eliminar el acordeón Avanzado rompe tests que hay que migrar deliberadamente.

---

## 2. Decisiones requeridas antes de implementar

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| 1 | Política de `exec` | Mantener sandbox / migrar a `create_model` | Mantener `safe_exec` solo para extracción; usar AST para el editor. Migrar a `create_model` como proyecto separado. |
| 2 | Rutas | `/schemas` HTML + `/api/schemas` JSON / mantener JSON y crear `/ui/schemas` | Mantener `/schemas` JSON por compatibilidad, agregar aliases `/api/schemas` y crear `/ui/schemas`. |
| 3 | Nivel de HTMX | Híbrido / render completo server-side | Híbrido en la primera etapa. |
| 4 | Esquemas compartidos | Editar / forkear siempre | Forkear: `source_id = null` y “Guardar copia”. |
| 5 | Feedback de guardado | Toast / alert nativa | Toast; retirar el `alert` recién agregado. |
| 6 | Historial | Nav propia / dentro de Lotes / drawer | Ruta propia `/ui/history` o integración en Lotes; no dentro del Estudio. |
| 7 | Admin | Mantener override / restringir a propios | Mantener override solo en endpoints admin; la UI de usuario solo muestra propios y compartidos. |
| 8 | Validación de código | Solo al extraer / también al guardar | Validar al guardar en `POST` y `PUT`. |

---

## 3. Arquitectura propuesta

### 3.1 Rutas de UI

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Pantalla de Extracción simplificada |
| GET | `/ui/schemas` | Biblioteca de esquemas |
| GET | `/ui/schemas/new` | Estudio para esquema nuevo |
| GET | `/ui/schemas/{id}` | Estudio para esquema existente |
| GET | `/ui/history` | Historial (o redirección a Lotes) |
| GET | `/admin/schemas` | Sin cambios: gestión global admin |

### 3.2 Endpoints de API

Mantener los endpoints actuales como compatibilidad y agregar los nuevos con prefijo `/api`.

#### Esquemas

| Método | Ruta nueva | Ruta legacy | Notas |
|---|---|---|---|
| GET | `/api/schemas` | `/schemas` | Propios; opcionalmente incluir públicos con metadata |
| GET | `/api/schemas/shared` | `/schemas/shared` | Públicos de otros |
| POST | `/api/schemas` | `/schemas` | Validar código; 409 por nombre duplicado |
| GET | `/api/schemas/{id}` | `/schemas/{id}` | Incluir `can_edit`, `owner_name`, `is_public` |
| PUT | `/api/schemas/{id}` | `/schemas/{id}` | Solo propios (o admin); validar código |
| DELETE | `/api/schemas/{id}` | `/schemas/{id}` | Solo propios (o admin) |
| POST | `/api/schemas/{id}/duplicate` | `/schemas/{id}/duplicate` | Aceptar `{name}` opcional; generar nombre único |
| GET | `/api/schemas/{id}/export` | `/schemas/{id}/export` | Renombrar clase raíz y sanitizar filename |

#### Editor y sincronización

| Método | Ruta | Payload | Respuesta |
|---|---|---|---|
| GET | `/api/schemas/{id}/editor?mode=visual` | — | Partial HTML de campos o JSON `{fields}` |
| GET | `/api/schemas/{id}/editor?mode=code` | — | Partial HTML del editor de código |
| POST | `/api/schemas/to-code` | `{model_name, fields}` | `{code}` |
| POST | `/api/schemas/from-code` | `{pydantic_schema}` | `{model_name, fields}` o 422 estructurado |
| POST | `/api/schemas/validate` | `{pydantic_schema}` | `{valid, errors:[{line, column, message}]}` |
| POST | `/api/schemas/parse` | Legacy | Mantener para compatibilidad |

#### Extracción

No cambiar el endpoint `/ui/batch-extract`. El formulario sigue enviando `pydantic_schema` como campo oculto, tomado del esquema seleccionado.

### 3.3 Estrategia de compatibilidad de rutas

Opciones:

1. **Aliases:** declarar los mismos handlers con decoradores `/schemas` y `/api/schemas`. Simple, pero duplica rutas.
2. **Router con prefijo:** crear un `APIRouter` y montarlo dos veces (`/api/schemas` y `/schemas`). Requiere cuidado con `name` y documentación OpenAPI.
3. **Redirect:** `/schemas` sigue siendo JSON y la UI usa `/api/schemas`; no se redirige.

Recomendación: opción 1 o 2, manteniendo `/schemas` funcionando al menos una versión. Actualizar el JS interno a `/api/schemas`.

### 3.4 Frontend: separación de archivos

Actual:

- `index.html` monolítico.

Propuesto:

```text
app/templates/
  index.html                  # Extracción
  schemas.html                # Biblioteca
  schema_studio.html          # Estudio
  partials/
    schema_fields.html        # Tabla de campos (si se server-renderiza)
    schema_code.html          # Editor de código
    schema_list.html          # Lista/cards de esquemas
app/static/
  app.css                     # Tokens + componentes base
  ui.js                       # Toasts, diálogos, helpers
  extraction.js               # Dropzone, preview de esquema, modelo
  schema-studio.js            # Builder, tabs, dirty, guardado
```

Migrar el JS del builder a `schema-studio.js`. Los tests actuales que leen el script inline deben migrarse a leer el archivo externo o a testear endpoints.

### 3.5 HTMX: alcance de la primera etapa

Incluido:

- Carga de la biblioteca de esquemas.
- Selección de esquema en Extraer y preview.
- Tabs del Estudio.
- Guardado con partial de respuesta.
- Validación de código.

No incluido en la primera etapa:

- Render completo server-side de la tabla de campos.
- CRUD de filas por HTMX.
- Reemplazo total del JS del builder.

Motivo: reducir riesgo y evitar reescribir el builder completo antes de validar la nueva IA.

### 3.6 HTMX: consideraciones

- HTMX no swapea 4xx por defecto. Para mostrar errores 422 en el editor, agregar:

```js
document.body.addEventListener("htmx:beforeSwap", function (evt) {
  if (evt.detail.xhr.status === 422 && evt.detail.target.id === "schema-editor-body") {
    evt.detail.shouldSwap = true;
    evt.detail.isError = false;
  }
});
```

- `htmx:confirm` puede usarse para el diálogo de descarte:

```js
document.body.addEventListener("htmx:confirm", function (evt) {
  if (evt.detail.elt.id !== "template-select") return;
  if (!window.schemaHasChanges()) return;
  evt.preventDefault();
  openDiscardDialog().then(function (ok) {
    if (ok) evt.detail.issueRequest(true);
    else revertSchemaSelect();
  });
});
```

- Vendorizar HTMX en `app/static/vendor/htmx.min.js` para evitar dependencia de unpkg y fijar la versión.

---

## 4. Modelo de estado

### 4.1 Backend

No se requieren nuevas columnas. `SavedSchema` sigue siendo:

```text
id, user_id, name, pydantic_schema, is_public, created_at, updated_at
```

Respuestas de API enriquecidas:

```json
{
  "id": "...",
  "name": "movie",
  "pydantic_schema": "...",
  "is_public": false,
  "owner_name": "Mayra",
  "can_edit": true,
  "created_at": "...",
  "updated_at": "..."
}
```

`can_edit` se calcula como:

```python
can_edit = user.role == "admin" or schema.user_id == user.id
```

Para la UI de usuario, un esquema compartido tiene `can_edit = false`.

### 4.2 Frontend: Extraer

```text
selectedSchemaId
selectedSchemaCode
lastUsedSchemaId (sessionStorage)
```

Reglas:

- Solo se listan esquemas guardados.
- Al cambiar el selector, fetch del esquema y actualizar preview + hidden `pydantic_schema`.
- No hay borradores en Extraer.

### 4.3 Frontend: Estudio

```text
draft = {
  sourceId: string | null,
  name: string,
  fields: Field[],
  code: string,
  mode: "visual" | "code",
  canEdit: boolean,
  dirty: boolean
}
```

Reglas:

- `sourceId` es `null` para nuevo y para compartido fork.
- `canEdit` es `false` si el esquema es compartido.
- `dirty` se calcula con firma de campos + texto de código.
- Al guardar: `PUT` si `sourceId` y `canEdit`; `POST` si nuevo o fork.
- Al cargar: se resetea `dirty`.
- Al importar desde código: se marca `dirty`.
- Al salir con `dirty`: diálogo de confirmación.

### 4.4 Dirty basado en firma

Mantener el enfoque actual, no un booleano simple:

```js
function builderFieldSnapshot(container) { ... }
function builderSignature() { return JSON.stringify(builderFieldSnapshot(fieldList)); }
function markBuilderClean() { cleanBuilderSignature = builderSignature(); forceBuilderDirty = false; }
function builderHasChanges() { ... }
```

Ventaja: editar y deshacer no dispara confirmación.

En el Estudio, además del snapshot de campos, comparar el texto del editor de código contra el último código limpio.

---

## 5. Flujo de guardado

### 5.1 Esquema existente propio

1. Usuario está en Estudio con `sourceId`.
2. Click en Guardar.
3. Frontend envía `PUT /api/schemas/{id}` con `{name?, pydantic_schema}`.
4. Backend valida `pydantic_schema` con `validate_schema`.
5. Si es válido, actualiza y responde `{id, name, is_public}`.
6. Frontend resetea dirty, actualiza badge y muestra toast.

No se pide nombre.

### 5.2 Esquema nuevo

1. `sourceId = null`.
2. Click en Guardar.
3. Diálogo de nombre.
4. `POST /api/schemas` con `{name, pydantic_schema}`.
5. Backend valida y crea.
6. Frontend setea `sourceId`, resetea dirty, toast.

### 5.3 Esquema compartido

1. Se carga con `canEdit = false`.
2. Botón “Guardar copia”.
3. Diálogo de nombre con `{nombre}_copia`.
4. `POST /api/schemas`.
5. La copia pasa a ser el esquema activo.

### 5.4 Duplicar

- `POST /api/schemas/{id}/duplicate` con `{name}` opcional.
- Si no se envía nombre, el backend genera `{name}_copia`, `{name}_copia_2`, etc.
- Al crear la copia, el frontend la selecciona.
- Esto corrige el 409 actual al duplicar esquemas propios.

### 5.5 Eliminar

- `DELETE /api/schemas/{id}` solo si `can_edit`.
- Diálogo destructivo con nombre.
- Si se elimina el esquema activo en Extraer, limpiar selección y mostrar empty state.

---

## 6. Sincronización Constructor ↔ Código

### 6.1 Visual → Código

- Al cambiar a la pestaña Código, serializar los campos (`collectFields`) y llamar a `POST /api/schemas/to-code`.
- El backend usa `app/schema_codegen.build_code`.
- Respuesta: `{code}`.
- El editor muestra el código generado.
- No se pierde el estado visual.

### 6.2 Código → Visual

- Al cambiar a la pestaña Visual, enviar el contenido a `POST /api/schemas/from-code`.
- El backend:
  1. `validate_schema(code)`.
  2. `parse_schema(code)`.
  3. Devuelve `{model_name, fields}`.
- Si hay error:
  - 422 con `{detail, line, column}`.
  - El frontend permanece en Código.
  - Muestra banner `.alert-danger`.

### 6.3 Serialización de campos

Los inputs del builder no tienen `name`. Para `to-code`:

- Opción A: serializar con JS y enviar JSON con `fetch`/`htmx.ajax`.
- Opción B: mantener un input oculto con JSON actualizado en cada cambio.
- Opción C: agregar `name` estructurados a los inputs y parsear en el servidor.

Recomendación: Opción A o B. Evita acoplar el DOM a nombres de formulario y funciona con anidamiento.

### 6.4 Campo `pydantic_schema` del formulario de extracción

- Mantener un `<input type="hidden" name="pydantic_schema">` en el formulario de Extraer.
- Actualizarlo al seleccionar un esquema.
- Si se usa la pestaña Código en el Estudio, no afecta al formulario de Extraer.
- Nunca eliminar el campo del DOM.

---

## 7. Validación y seguridad

### 7.1 Validación al guardar

Agregar a `create_schema` y `update_schema`:

```python
try:
    validate_schema(pydantic_schema)
except (SyntaxError, ValueError) as e:
    raise HTTPException(status_code=422, detail=t_req("Invalid Pydantic schema: {error}", error=e))
```

Esto evita guardar esquemas que luego fallarán al extraer.

### 7.2 `exec` y `safe_exec`

- `safe_exec` sigue siendo necesario para que Instructor reciba una clase Pydantic real.
- La validación AST ya restringe imports, clases, asignaciones y valores.
- El editor y los endpoints `to-code`/`from-code` usan solo `ast`.
- Si se decide eliminar `exec` por completo:
  - Implementar `pydantic.create_model` recursivo desde `parse_schema`.
  - Cubrir tipos simples, listas, opcionales, anidados, defaults y descripciones.
  - Reemplazar tests de sandbox por tests de `create_model`.
  - Es una fase separada, no un cambio incidental.

### 7.3 XSS

- Los partials server-side deben usar autoescape de Jinja.
- No usar `|safe` con nombres, descripciones ni código de usuario.
- El editor de código debe escapar el contenido dentro de `<textarea>`.
- Los errores deben escaparse.

### 7.4 Ownership

- `GET /api/schemas` solo propios.
- `GET /api/schemas/shared` públicos de otros.
- `PUT`/`DELETE` solo propios, salvo endpoints admin.
- La UI muestra `can_edit` y no ofrece acciones no permitidas.

### 7.5 Archivos

- No usar `required` en el input oculto.
- Validar tamaño/tipo en JS y en el servidor.
- Sincronizar `input.files` con `DataTransfer`.
- Si `DataTransfer` no está disponible, fallback a mantener el input nativo visible.

---

## 8. Parser y codegen

### 8.1 Parser

Extender `app/schema_parser.py`:

- Soportar `Optional[T]`.
- Soportar PEP 604: `T | None`.
- Soportar genéricos built-in: `list[T]`, `dict` si se decide.
- Tipos no soportados:
  - En modo estricto (`from-code`): devolver error 422.
  - En modo legacy (`parse`): mantener comportamiento actual o advertir.
- Mantener `_find_root_class`.

### 8.2 Validador

Extender `app/schema_sandbox.py`:

- Permitir `ast.BinOp` con `BitOr` para uniones.
- Validar que la unión sea con `None` o tipos permitidos.
- No permitir uniones arbitrarias si el builder no las soporta.

### 8.3 Codegen

- Mantener `app/schema_codegen.build_code`.
- Usar el nombre de esquema en PascalCase o `EsquemaExtraccion` si no hay nombre.
- Evitar duplicar la lógica de generación en el frontend a largo plazo.
- En la primera etapa se puede seguir usando el codegen JS actual, pero a mediano plazo conviene consolidar en el backend.

### 8.4 Export

- Parsear el código para encontrar la clase raíz.
- Renombrar solo la clase raíz:

```python
new_code = re.sub(
    rf"(?m)^class {re.escape(root_name)}\(",
    f"class {safe_class_name}(",
    code,
)
```

- Sanitizar filename:
  - ASCII, sin barras, sin comillas.
  - Usar `filename*=UTF-8''...` si se quiere conservar el nombre original.

---

## 9. CRUD de esquemas

### 9.1 Listado

`GET /api/schemas`:

- Propios.
- Incluir `field_count` si se calcula en el backend (opcional).
- Incluir `updated_at`.
- Incluir `can_edit`.

`GET /api/schemas/shared`:

- Públicos de otros.
- Incluir `owner_name`.
- `can_edit = false`.

### 9.2 Duplicado

`POST /api/schemas/{id}/duplicate`:

```json
{ "name": "factura_proveedor_copia" }
```

Backend:

1. Verifica acceso (propio o público).
2. Resuelve nombre único si no se envía.
3. Crea copia con `user_id = current_user.id`, `is_public = False`.
4. Devuelve `{id, name}`.

### 9.3 Eliminación

- Solo propios.
- Confirmación en UI.
- Si el esquema está en uso, no hay FK desde jobs (los jobs guardan el código), así que se puede eliminar sin romper historial.

### 9.4 Publicación

- La UI de usuario no necesita publicar.
- El admin sigue publicando desde `/admin/schemas`.
- Si se quiere permitir publicar a usuarios, agregar un toggle en el Estudio con confirmación.

---

## 10. Extracción

### 10.1 Cambios de frontend

- Eliminar el builder y el CRUD de `index.html`.
- Mantener:
  - Dropzone.
  - Selector de esquema.
  - Selector de modelo.
  - Hidden `pydantic_schema`.
  - Botón Extraer.
  - `#result`.
- Agregar preview de esquema.
- Agregar badge de capacidad del modelo.
- Agregar advertencia imagen/modelo solo texto.
- Recordar último esquema.

### 10.2 Backend

No cambiar `/ui/batch-extract` en la primera fase. Sigue recibiendo `pydantic_schema`, `model_id` y archivos.

### 10.3 Formulario y archivos

- El input de archivo puede seguir siendo nativo.
- Para la lista personalizada, usar `DataTransfer`.
- No poner `required` en el input oculto.
- Si se elimina un archivo de la lista, actualizar `input.files`.

---

## 11. Compatibilidad y migración

### 11.1 API

- Mantener `/schemas` como alias de `/api/schemas` durante al menos una versión.
- Actualizar el JS interno a `/api/schemas`.
- Actualizar tests gradualmente.
- Documentar deprecación si se decide eliminar `/schemas` JSON.

### 11.2 Navegación

- Agregar “Esquemas” a todos los usuarios.
- Mantener “Schemas” admin o renombrarlo “Todos los esquemas” para evitar duplicidad.
- Agregar “Historial” si se decide ruta propia.

### 11.3 Templates

- `index.html` se reduce a Extracción.
- Nuevos templates para biblioteca y estudio.
- Mover CSS a `app.css` o a un archivo de diseño.
- Mover JS a archivos estáticos.
- Actualizar tests que leen `index.html`.

### 11.4 Base de datos

- Sin migraciones.
- No se agregan columnas.
- No se cambian claves.

---

## 12. Plan de tests

### 12.1 Backend

- `POST/PUT` rechazan código inválido.
- `POST` rechaza nombre duplicado.
- `PUT` solo permite propios.
- `DELETE` solo permite propios.
- `GET` devuelve `can_edit` correcto.
- `duplicate` funciona para esquema propio y compartido.
- `duplicate` resuelve colisiones de nombre.
- `export` renombra la clase raíz y sanitiza el filename.
- `to-code` genera código desde fields.
- `from-code` parsea `Optional`, `| None` y `list[...]`.
- `from-code` devuelve 422 con línea para código inválido.
- `validate` devuelve errores estructurados.
- Esquema compartido no se puede `PUT`/`DELETE`.

### 12.2 Frontend string-based

Migrar tests de `index.html` a:

- `schemas.html`
- `schema_studio.html`
- `app/static/schema-studio.js`
- `app/static/extraction.js`

Tests nuevos:

- Extraer no contiene `field-list`, `template-save`, `advanced-toggle`.
- Biblioteca contiene búsqueda, filtros, acciones.
- Estudio contiene tabs, badge, guardar, diálogo.
- No existen botones “Actualizar desde el constructor” ni “Importar al constructor”.
- El formulario de Extraer conserva `name="pydantic_schema"`.

### 12.3 Navegador / manual

- ES/EN.
- Claro/oscuro.
- 1280, 960, 720, 460 px.
- Usuario común y admin.
- Crear esquema, guardarlo, usarlo, editarlo.
- Editar con cambios y salir.
- Descartar cambios.
- Duplicar propio y compartido.
- Eliminar con confirmación.
- Error de sintaxis en código.
- Imagen con modelo solo texto.
- Subir y quitar archivos.

---

## 13. Roadmap por fases

### Fase 0 — Decisiones y prototipo

- Resolver las 8 decisiones de la sección 2.
- Prototipar Extraer, Esquemas y Estudio.
- Validar con 2–3 usuarios.
- Definir si el Historial va a nav o Lotes.

**Salida:** decisiones cerradas y wireframes aprobados.

### Fase 1 — Biblioteca de esquemas

- Crear `/ui/schemas` y `schemas.html`.
- Agregar link en `_nav.html` para todos.
- Listar propios y compartidos.
- Acciones “Usar”, “Editar”, “Duplicar”, “Exportar”, “Eliminar”.
- Implementar duplicado con nombre y colisiones.
- Agregar `can_edit` y `owner_name` a las respuestas.

**Salida:** los usuarios gestionan esquemas sin entrar a Extraer.

### Fase 2 — Extraer simplificado

- Reducir `index.html` a Extracción.
- Selector de esquema con preview.
- Hidden `pydantic_schema`.
- Deep link `?schema={id}`.
- Recordar último esquema.
- Empty state.
- Badge de modelo y warning imagen/texto.

**Salida:** Extraer deja de ser un editor.

### Fase 3 — Estudio de esquema

- Crear `schema_studio.html` y `schema-studio.js`.
- Tabs Visual/Código.
- Mover el builder actual.
- Guardado `PUT`/`POST`.
- Dirty por firma.
- Diálogos de nombre, descarte y eliminación.
- Toasts.
- Fork de compartidos.

**Salida:** autoría centralizada y estado explícito.

### Fase 4 — Sistema de diseño

- Tokens en `app.css`, incluyendo dark mode.
- Botones, badges, banners, toasts y diálogos.
- Dropzone.
- Responsive y accesibilidad.
- Migrar visualmente Extraer, Esquemas y Estudio.

**Salida:** consistencia visual y componentes reutilizables.

### Fase 5 — Sincronización AST avanzada

- `to-code` y `from-code`.
- Extender parser y validador para `Optional`, `| None`, `list[...]`.
- Errores con línea/columna.
- HTMX 422 swap.
- Consolidar codegen en backend.

**Salida:** constructor y código sincronizados sin botones manuales.

### Fase 6 — Cierre

- Validaciones instantáneas y bloqueo de acciones.
- Filtro desde 4 campos.
- `white-space: nowrap` en Opcional.
- Tests, i18n, docs.
- Métricas y ajustes.

**Salida:** release candidate.

---

## 14. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Reescritura excesiva del builder | Alto | Híbrido; mover el builder a un archivo JS sin reescribir su lógica. |
| Más navegación | Medio | Deep links, “Usar en extracción”, último esquema recordado. |
| Tests string-based frágiles | Medio | Migrar tests junto con cada fase; no borrar cobertura. |
| Pérdida de formato en round-trip | Medio | Avisar, validar y limitar a un subconjunto soportado. |
| Esquemas compartidos editables por error | Alto | `can_edit` y fork al guardar. |
| Duplicado con 409 | Alto | Corregir endpoint y tests. |
| Código inválido guardado | Alto | Validar en `POST`/`PUT`. |
| Input oculto required | Medio | No usar `required`; validar en JS/servidor. |
| Tokens rompen dark mode | Medio | Definir variables oscuras y probar ambos temas. |
| HTMX 422 no swapea | Medio | `htmx:beforeSwap` o 200 con partial de error. |
| Admin pierde acceso global | Medio | Mantener endpoints admin separados. |

---

## 15. Definición de terminado

- [ ] Extraer no contiene controles de autoría de esquemas.
- [ ] Existe una biblioteca de esquemas accesible para todos.
- [ ] Existe un Estudio con tabs Visual/Código y un solo borrador.
- [ ] Guardar funciona para nuevo, existente y compartido.
- [ ] Duplicar funciona para propios y compartidos.
- [ ] Eliminar pide confirmación y respeta ownership.
- [ ] El estado Guardado/Sin guardar es visible.
- [ ] No hay alerts nativos para éxito.
- [ ] Los errores de código muestran línea y motivo.
- [ ] El esquema seleccionado en Extraer llega al formulario como `pydantic_schema`.
- [ ] Funciona en ES/EN, claro/oscuro y mobile.
- [ ] Tests backend y frontend actualizados.
- [ ] Sin migraciones de base de datos.
- [ ] Documentación de usuario y contributor actualizada.
