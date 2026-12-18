# ESPEJO de la Mesa de Requerimientos (backend/src/helpers/datos_plan.py), copiado sin cambios de lógica: solo se adaptan los imports.
# La Mesa es la fuente de verdad: son las mismas reglas con las que valida el plan antes de que IT apruebe.
# Si la Mesa cambia una regla, se regenera con `python scripts/sincronizar_espejos_mesa.py --mesa <repo de la Mesa>`; no se edita a mano.
# ESPEJO-COMMIT: 4920a98d9e7004394a5b55c8d3bdfbcfa42812a8
# ESPEJO-SHA256: 026e44e93ee7cbe6b822d74a7dbd72b1c75cec856165415a3797c36f06813533
# ===== ESPEJO DE LA MESA: inicio del código (no editar a mano; regenerar con scripts/sincronizar_espejos_mesa.py) =====
"""Parte de DATOS del plan de despliegue: qué esquema y tablas propias se crean, dónde, y con qué script (por hash).

Es lógica pura (sin red ni base): la usan el preflight de la Mesa, que mete estos campos en el plan que aprueba IT, y el worker, que
vuelve a calcularlos del commit aprobado y se niega a ejecutar si el hash no coincide. Norma de nombres: NOMENCLATURA-DATOS.md del kit.

Campos del plan (todos entran al hash que aprueba IT, así que IT ve dónde se van a crear las tablas):
  datosServidor, datosBase, datosEsquema, datosTablas (nombres), datosLecturas (tablas preexistentes que se comparten, solo SELECT), datosRol, datosUsuario,
  datosScriptSha256, datosRolesEsquema (solo si las tablas de roles del desarrollo van en su esquema: spec 025 §4.1)
"""
import re

from agpctl import mesa_datos_ddl as datos_ddl
from agpctl.mesa_datos_permisos import OPERACIONES, _texto_corto

RUTA_MANIFIESTO = "ai/outputs/data-access-manifest.json"
AREAS_RRHH = ("rrhh", "people")   # esquema app_<área>_<desarrollo>: RRHH y People son la misma área y tienen su propia base
BASE_RRHH_POR_DEFECTO = "AGP_RRHH"


def area_rrhh(mapeo):
    """True si las tablas propias del manifiesto van en un esquema de RRHH/People (`app_rrhh_*` o `app_people_*`)."""
    tablas = datos_ddl.tablas_a_crear(mapeo) if isinstance(mapeo, dict) else []
    partes = str(tablas[0][0]).lower().split('_') if tablas else []
    return len(partes) >= 3 and partes[0] == 'app' and partes[1] in AREAS_RRHH


def destino_de_datos(mapeo, settings):
    """(servidor, base, area_rrhh) donde se crean las tablas propias. Un desarrollo de RRHH/People las crea en su base propia (AGP_DATOS_RRHH_SQL_DATABASE, por defecto
    AGP_RRHH, en el mismo servidor salvo AGP_DATOS_RRHH_SQL_SERVER); los demás usan AGP_DATOS_SQL_SERVER / AGP_DATOS_SQL_DATABASE. Lo usan la Mesa y el worker con su propia
    configuración, así que ambos llegan al mismo destino."""
    servidor, base = settings.get("AGP_DATOS_SQL_SERVER"), settings.get("AGP_DATOS_SQL_DATABASE")
    if not area_rrhh(mapeo):
        return servidor, base, False
    return (settings.get("AGP_DATOS_RRHH_SQL_SERVER") or servidor), (settings.get("AGP_DATOS_RRHH_SQL_DATABASE") or BASE_RRHH_POR_DEFECTO), True
_SERVIDOR = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}\.database\.windows\.net$")
_BASE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
CAMPOS_DEL_PLAN = ("datosArea", "datosServidor", "datosBase", "datosEsquema", "datosTablas", "datosLecturas", "datosRol", "datosUsuario", "datosScriptSha256", "datosRolesEsquema", "datosPrefijoSecretos")


def _prefijo_corresponde(prefijo, desarrollo):
    """El prefijo de los secretos corresponde al desarrollo del esquema si, quitando guiones, es ese desarrollo (`tickets-planta` ↔ `ticketsplanta`) o termina en él
    por segmentos (`co-supply-chain-portal-supply-chain` ↔ `portalsupplychain`: los desarrollos con secretos anteriores al esquema conservan su prefijo largo, con el país y el área
    delante). Un prefijo de otro desarrollo no pasa."""
    solo = str(desarrollo).replace('_', '')
    segmentos = prefijo.split('-')
    return any(''.join(segmentos[i:]) == solo for i in range(len(segmentos)))


def nombres(esquema, prefijo_secretos=None):
    """Usuario, rol y secretos que corresponden a un esquema `app_<area>_<desarrollo>` (NOMENCLATURA-DATOS.md)."""
    partes = str(esquema or "").split("_", 2)
    if len(partes) != 3 or partes[0] != "app" or not all(partes[1:]):
        raise ValueError("Esquema fuera de la norma app_<area>_<desarrollo>")
    desarrollo = partes[2]
    if prefijo_secretos is not None:
        if (not isinstance(prefijo_secretos, str)
                or not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,62}', prefijo_secretos)
                or not _prefijo_corresponde(prefijo_secretos, desarrollo)):
            raise ValueError('El prefijo de secretos debe corresponder al mismo desarrollo del esquema, admitiendo guiones')
        desarrollo = prefijo_secretos
    return {"esquema": esquema, "usuario": f"{esquema}_app", "rol": f"{esquema}_crud",
            "secretos": {"user": f"{desarrollo}-db-user", "pwd": f"{desarrollo}-db-pwd", "server": f"{desarrollo}-db-server"}}


def _fila_de_tabla(esquema, tabla, origen):
    """Una fila del documento que ve IT (mismo formato que las tablas de bases existentes): objeto, permisos, sensibilidad, motivo y columnas sensibles."""
    operaciones = set(tabla.get("operaciones_permitidas") or [])
    fila = {"objeto": f"{esquema}.{tabla.get('table')}", "origen": origen, "permisos": [o for o in OPERACIONES if o in operaciones],
            "sensibilidad": str(tabla.get("sensibilidad") or ""), "motivo": _texto_corto(tabla.get("descripcion")),
            "columnasSensibles": sorted(str(c.get("name")) for c in tabla.get("columnas") or [] if c.get("sensible") is True),
            "borrado": "DELETE" in operaciones}
    desde = tabla.get("migracion_desde")
    if isinstance(desde, dict) and desde.get("tabla"):
        fila["desde"] = f"SQLite · {desde['tabla']}"   # informativo: de dónde venía; la tabla nace vacía
    return fila


def detalle_de_tablas(mapeo, servidor, base):
    """Tablas propias que se crean (permisos de su manifiesto) y tablas existentes que solo se leen, para MOSTRARLAS. No entra a CAMPOS_DEL_PLAN: lo que se
    aprueba y se compara sigue siendo el script por hash; esto es la misma información legible."""
    filas = ([_fila_de_tabla(e, t, "propia") for e, t in datos_ddl.tablas_a_crear(mapeo)]
             + [_fila_de_tabla(e, t, "existente") for e, t in datos_ddl.tablas_a_leer(mapeo, servidor, base)])
    return sorted(filas, key=lambda f: not f["borrado"])   # las que conceden DELETE primero (orden estable: el resto no cambia)


def plan_de_datos(mapeo, servidor, base, habilitado, roles_esquema=None, prefijo_secretos=None):
    """(info, bloqueos). `info` es None si el manifiesto no crea tablas; si las crea, trae los campos del plan.

    `servidor` y `base` salen de la configuración de la Mesa (AGP_DATOS_SQL_SERVER / AGP_DATOS_SQL_DATABASE).
    `roles_esquema`: el esquema donde van las tres tablas de roles del desarrollo (roles_esquema.esquema_del_plan); con él se suman a las tablas del manifiesto (o van solas)
    y entran al script y al hash. None (por defecto): el plan queda exactamente como antes."""
    locales = datos_ddl.revisar_datos_locales(mapeo)
    if locales:
        return None, [f"Datos: {p}" for p in locales]   # SQLite como origen de despliegue: se declara su tabla propia (bloquea con o sin AGP_DATOS_ENABLED)
    if roles_esquema:
        from agpctl import mesa_roles_esquema as re_

        try:
            mapeo = re_.con_tablas_de_roles(mapeo, roles_esquema)
        except ValueError as exc:
            return None, [f"Datos: {exc}"]
    if not datos_ddl.tablas_a_crear(mapeo):
        return None, []
    if not habilitado:
        return None, ["Datos: el manifiesto pide crear tablas en el despliegue (crear_en_despliegue) pero la creación automática de tablas "
                      "no está habilitada (AGP_DATOS_ENABLED=true): la variable debe estar en la Mesa (App Service) Y en el Job del worker, que repite esta "
                      "validación con su propio entorno"]
    bloqueos = []
    if not _SERVIDOR.fullmatch(str(servidor or "")) or not _BASE.fullmatch(str(base or "")):
        bloqueos.append("Datos: falta o es inválida la configuración del destino de las tablas (AGP_DATOS_SQL_SERVER / AGP_DATOS_SQL_DATABASE)")
    bloqueos += [f"Datos: {p}" for p in datos_ddl.revisar_tablas_a_crear(mapeo) + datos_ddl.revisar_lecturas(mapeo, servidor, base)]
    if bloqueos:
        return None, bloqueos
    esquema = datos_ddl.tablas_a_crear(mapeo)[0][0]
    try:
        n = nombres(esquema, prefijo_secretos)
    except ValueError as exc:
        return None, [f'Datos: {exc}']
    resultado = datos_ddl.generar_script(mapeo, n["rol"], servidor, base)
    info = {"datosServidor": servidor, "datosBase": base, "datosEsquema": esquema, "datosTablas": resultado["tablas"], "datosLecturas": resultado["lecturas"],
            "datosRol": n["rol"], "datosUsuario": n["usuario"], "datosScriptSha256": resultado["sha256"],
            "datosSecretos": sorted(n["secretos"].values()), "datosTablasDetalle": detalle_de_tablas(mapeo, servidor, base)}
    if prefijo_secretos is not None and prefijo_secretos != esquema.split('_', 2)[2]:
        info['datosPrefijoSecretos'] = prefijo_secretos
    if roles_esquema:
        info["datosRolesEsquema"] = roles_esquema
    if area_rrhh(mapeo):
        info["datosArea"] = "rrhh"
        info["datosAviso"] = (f"Desarrollo de RRHH/People identificado: sus esquemas y tablas propias se crean en la base de RRHH ({base}), no en la base general. "
                              "IT: validar este plan contra las tablas propias en esa base antes de aprobar.")
    return info, []


def documento_de_datos_propios(info):
    """Markdown de lo que el worker crea en la base propia (mismo formato que el documento de permisos de bases existentes), para el documento que IT aprueba."""
    lineas = [f"## Base «{info['datosBase']}» · {info['datosServidor']} (esquema propio, lo crea el worker)", "",
              f"- Esquema: `{info['datosEsquema']}` · cuenta del desarrollo: `{info['datosUsuario']}` (rol `{info['datosRol']}`)",
              "- Nombres según la norma del kit: esquema `app_<área>_<desarrollo>` y tabla `App_<Área>_<Desarrollo>_<tabla>`", "",
              "| Tabla | Permisos | Sensibilidad | Motivo |", "|---|---|---|---|"]
    for t in info.get("datosTablasDetalle") or []:
        marca = "" if t["origen"] == "propia" else " (tabla existente, solo lectura)"
        origen = f" ← {t['desde']} (nace vacía)" if t.get("desde") else ""
        lineas.append(f"| {t['objeto']}{origen} | {', '.join(t['permisos'])}{marca} | {t['sensibilidad']} | {t['motivo'] or '—'} |")
    return "\n".join(lineas + ["", f"Hash del script: `{info['datosScriptSha256']}`", ""]) + "\n"


def secretos_sin_declarar(secretos_declarados, esquema, prefijo_secretos=None):
    """Secretos de conexión que `.agp/runtime.yaml` debe declarar (usuario, contraseña y servidor) y no declara."""
    return [s for s in nombres(esquema, prefijo_secretos)["secretos"].values() if s not in set(secretos_declarados or [])]
