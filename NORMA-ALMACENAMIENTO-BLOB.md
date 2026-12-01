# Norma: almacenamiento de archivos en Azure Blob Storage

**Propuesta de IT del 2026-12-01 (fase 1).** Aplica a todo desarrollo que guarde archivos (evidencias, adjuntos, audios, reportes generados) y a IT, que crea y configura el
almacenamiento. Un desarrollo **no** crea cuentas de almacenamiento ni se da permisos a sí mismo: declara qué necesita y usa lo que IT le asigna.

La norma fija **qué cuenta, qué contenedor y qué permisos** tiene cada desarrollo, para que el acceso sea controlado y un desarrollo nunca comprometa los archivos de otro.
Hoy IT lo crea a mano siguiendo la lista del apartado 6; la Mesa de Requerimientos todavía no lo automatiza (apartado 8).

## 1. Cuándo se usa Blob y cuándo no

- **Sí:** archivos que el usuario sube o que la app genera y que deben **sobrevivir a un reinicio o a un despliegue**. El disco del contenedor se borra en cada despliegue o reinicio
  (`NOMENCLATURA-DATOS.md`, `ARQUITECTURA-DESPLIEGUE.md`).
- **No:** datos que son filas (van en SQL, con su esquema propio) ni archivos que solo se procesan en memoria y se descargan al instante. Un desarrollo que no guarda archivos no pide
  almacenamiento.
- Nunca se guarda en Blob un secreto ni una credencial: van en el vault (`PERMISOS-Y-SECRETOS-DEL-WORKER.md`).

## 2. Cuenta de almacenamiento: una por área

| Qué | Regla | Ejemplo |
|---|---|---|
| Cuenta | `agpblob<area>`, en minúsculas, sin guiones (límite de Azure: 3 a 24 letras y dígitos, único en todo Azure) | `agpblobpeople` |
| Área del desarrollo | La misma `<Área>` de `NOMENCLATURA-DATOS.md`: el departamento del responsable en Entra ID. Sale del esquema del desarrollo (`app_<area>_<desarrollo>`) | `app_people_compensaciones` → área `people` |

- **People tiene cuenta propia desde ya** (`agpblobpeople`): sus archivos incluyen datos disciplinarios y de personas.
- Las demás áreas siguen en la cuenta compartida `agpblobdesarrollos` hasta que IT cree la suya. **La regla del contenedor y los permisos (apartados 3 y 4) aplica igual en ambas.**
- Una cuenta por área da a cada área sus propias reglas de red, cifrado, retención y registros, y evita que una clave filtrada o un error en un área alcance a otra.
- Se pasa a una cuenta propia por **desarrollo** solo si Legal o IT piden retención o cifrado distintos para ese desarrollo.

## 3. Contenedor: uno por desarrollo

| Qué | Regla | Ejemplo |
|---|---|---|
| Contenedor | El esquema del desarrollo (`app_<area>_<desarrollo>`, ver `NOMENCLATURA-DATOS.md`) con guiones en lugar de guiones bajos, porque Azure no admite `_` en el nombre. Privado. 3 a 63 caracteres | `app_people_compensaciones` → `app-people-compensaciones` |
| Subdivisión por módulo o tipo | Carpetas virtuales (prefijo del nombre del archivo) dentro del contenedor, no más contenedores | `disciplinarios/evidencias/2026/12/<id>` |

El esquema ya es el nombre que identifica el área y el desarrollo en SQL (`NOMENCLATURA-DATOS.md`). Usarlo también para el contenedor deja **un solo nombre** para el desarrollo en SQL y en Blob, y de él sale el área de la cuenta (apartado 2). Si un desarrollo guarda archivos pero no tiene tablas, igual se le asigna el nombre de esquema `app_<area>_<desarrollo>` para nombrar su contenedor.

- El **contenedor es el límite de seguridad**: el rol de acceso (apartado 4) se asigna sobre él. Por eso es uno por desarrollo y no uno por módulo: si dos módulos necesitaran
  permisos distintos, serían dos desarrollos.
- Acceso anónimo desactivado: ningún contenedor es público ni tiene enlaces permanentes.

## 4. Permisos

1. **Identidad administrada.** Cada Web App entra con su identidad administrada (la asignada por el usuario que ya usa la Mesa para el despliegue). **Sin claves ni cadenas de
   conexión** en el repositorio, en el vault ni en variables.
2. **El rol va sobre el contenedor, nunca sobre la cuenta ni el grupo de recursos.** *Storage Blob Data Contributor* si la app sube y lee; *Storage Blob Data Reader* si solo lee. Cada
   desarrollo recibe el rol solo sobre su contenedor.
3. **Claves de cuenta y SAS de cuenta desactivados** (acceso con clave compartida deshabilitado). Solo se entra por Microsoft Entra ID.
4. **Descargas con enlaces temporales** que genera la aplicación (delegación de usuario, de minutos y de un solo archivo), solo para quien tiene permiso en la aplicación. Nunca un SAS general
   ni un enlace sin vencimiento.
5. **Personas.** Nadie navega los archivos a mano. Quien necesita ver una evidencia la ve **en la aplicación**, con los roles de la aplicación (`ACCESO-Y-ROLES-DEL-DESARROLLO.md`). Para
   auditoría o emergencia, un grupo de Entra solo de IT con rol de lectura sobre la cuenta, con acceso por tiempo limitado y registrado.

## 5. Protección de los datos

| Control | Regla |
|---|---|
| Red | Cerrada con punto de conexión privado si el desarrollo tiene red virtual. Si no la tiene, **abierta solo con Entra ID**: sin claves compartidas ni acceso público y con los controles del apartado 5.1. No se usan reglas de IP (no sirven, ver 5.1) |
| Cifrado | En reposo (el de Azure) y TLS 1.2 como mínimo, solo HTTPS |
| Borrado y cambios | Versiones y recuperación de borrados (*soft delete*) activadas |
| Retención | La define IT con Legal por desarrollo y tipo de archivo; se aplica con una política de la cuenta, no con código de la app. Mientras tanto: versiones sin vencimiento y recuperación de borrados a 30 días (nada se borra solo; los 30 días son la ventana para recuperar lo que alguien borró) |
| Malware | Análisis con Defender for Storage |
| Registros | Registro de lecturas y escrituras de datos hacia Log Analytics, con alerta por accesos fuera de lo normal |
| Validación en la app | Tamaño máximo, tipos permitidos y nombre del archivo se validan **antes** de guardar |

### 5.1 Cuando el desarrollo no tiene red virtual

La integración a una red virtual no es obligatoria. Sin ella, la cuenta queda abierta a Internet, pero **solo se entra con una credencial de Entra ID que tenga rol de datos sobre el contenedor**. Eso es suficiente si se cumple todo lo siguiente:

1. **Sin claves compartidas ni SAS de cuenta, y sin acceso público** (apartado 4). Sin eso, la cuenta abierta no es aceptable.
2. **Roles de datos solo para la identidad administrada del desarrollo**, sobre su contenedor. Nadie más, ni personas. IT revisa quién puede dar roles sobre la cuenta (Owner y User Access Administrator del grupo de recursos), porque desde ahí se pueden otorgar permisos.
3. **Registros de acceso a Log Analytics y alerta** por lecturas fuera de lo normal: es lo que permite enterarse de un uso indebido.
4. **Bloqueo contra eliminación** (`CanNotDelete`) en la cuenta.
5. **Los controles de la aplicación**: permiso por rol, auditoría de cada vista y ninguna dirección de Azure entregada al navegador.
6. Recomendado: Defender for Storage.

**No se usan reglas de IP** para limitar la cuenta a la Web App: cuando la Web App y la cuenta están en la misma región, Azure no aplica las reglas de IP a ese tráfico (usa direcciones internas), así que la regla parecería proteger y no lo haría. Solo protegen de verdad la red virtual con punto de conexión de servicio o privado.

**Valores que fija IT** (esta norma no los inventa; se completan una sola vez y se anotan aquí):

| Parámetro | Valor |
|---|---|
| Región de las cuentas | `brazilsouth`, la misma de las demás cuentas de archivos (2026-12-01) |
| Tamaño máximo por archivo (hay videos) | Por definir por IT |
| Tipos permitidos | Por definir por IT |
| Retención por tipo de archivo | Provisional: versiones sin vencimiento y recuperación de borrados a 30 días; la definitiva, con Legal |
| Red | Sin red virtual por ahora: abierta solo con Entra ID y los controles del apartado 5.1 (decisión de IT, 2026-12-01) |
| Grupo de Entra de auditoría | Por definir por IT |

## 6. Cómo se pide y qué hace IT (mientras sea manual)

**El desarrollo** declara en su `.agp/runtime.yaml`, como variables (no son secretos), y lo pide a IT en su solicitud:

```yaml
env:
  - {name: BLOB_ACCOUNT_URL, value: "https://agpblob<area>.blob.core.windows.net"}
  - {name: BLOB_CONTAINER, value: "app-<area>-<desarrollo>"}
```

`BLOB_IDENTITY_CLIENT_ID` (el client id de la identidad) es un *App Setting* de la Web App que fija IT; no se escribe en el repositorio. Si falta `BLOB_ACCOUNT_URL`, la app local usa disco, y en Azure
no debe arrancar guardando archivos en el disco del contenedor.

**IT**, por cada desarrollo:

1. Confirma el área (esquema `app_<area>_<desarrollo>`) y la cuenta `agpblob<area>`. Si no existe, la crea con los controles del apartado 5.
2. Crea el contenedor con el nombre del apartado 3, privado.
3. Asigna a la identidad de la Web App el rol del apartado 4 **sobre ese contenedor**.
4. Fija `BLOB_IDENTITY_CLIENT_ID` en la Web App.
5. Anota en el expediente del desarrollo: cuenta, contenedor, rol, fecha y quién lo hizo.

## 7. Desarrollos que ya usan Blob

La norma **no es retroactiva**: se ajustan cuando cambien, sin urgencia, salvo que IT decida otra cosa. Estado según sus `.agp/runtime.yaml` (no verificado en Azure):

| Desarrollo | Cuenta | Contenedor | Rol | Diferencia con la norma |
|---|---|---|---|---|
| SOLPED Smart Suite | `agpblobdesarrollos` | `co-supply-chain-solped-smart-suite` | Contributor sobre el contenedor | Cuenta compartida; contenedor con el nombre del repositorio: se ajusta cuando cambie |
| Plataforma RPC | `rpcarchivos31482` | `rpc-archivos` | Contributor sobre la cuenta | Cuenta propia del desarrollo y rol sobre toda la cuenta: no sirve para compartirla |
| Compensaciones (Disciplinarios) | `agpblobpeople` | `app-people-compensaciones` | Contributor sobre el contenedor | Primer caso de esta norma; creada el 2026-12-01 con claves compartidas y acceso público desactivados, versiones, recuperación de borrados a 30 días y bloqueo contra eliminación. Faltan los registros de acceso con su alerta y Defender (IT) |

Nombres de variables: SOLPED usa `BLOB_ACCOUNT_URL` y `BLOB_CONTAINER`; RPC usa `RPC_BLOB_ACCOUNT_URL` y `RPC_BLOB_CONTAINER`. Los desarrollos nuevos usan los de esta norma.

## 8. Automatización (fase 3, pendiente)

La Mesa no crea hoy cuentas ni contenedores. La intención es una acción de IT, junto a la de datos, que cree la cuenta del área si falta, el contenedor del desarrollo, el rol sobre el
contenedor y el App Setting, con las reglas de esta norma, y deje constancia en la auditoría. Falta decidir **dónde declara el desarrollo que necesita almacenamiento** (hoy sale de las variables
`BLOB_*` del `runtime.yaml`; el manifiesto de datos no tiene un lugar para eso). Hasta entonces, el apartado 6 se hace a mano.
