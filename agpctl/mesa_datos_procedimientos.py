# ESPEJO de la Mesa de Requerimientos (backend/src/helpers/datos_procedimientos.py), copiado sin cambios de lógica: solo se adaptan los imports.
# La Mesa es la fuente de verdad: son las mismas reglas con las que valida el plan antes de que IT apruebe.
# Si la Mesa cambia una regla, se regenera con `python scripts/sincronizar_espejos_mesa.py --mesa <repo de la Mesa>`; no se edita a mano.
# ESPEJO-COMMIT: 4920a98d9e7004394a5b55c8d3bdfbcfa42812a8
# ESPEJO-SHA256: 3eb74fc2bc1d790643b0a349a49bebead8dc943fa3042b29657c8a61cfeba214
# ===== ESPEJO DE LA MESA: inicio del código (no editar a mano; regenerar con scripts/sincronizar_espejos_mesa.py) =====
"""Contrato cerrado de EXECUTE por objeto. No instala ni ejecuta módulos SQL."""
import hashlib
import re

IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,127}$")
SHA = re.compile(r"^[a-f0-9]{64}$")
PATH = re.compile(r"^backend/sql/[A-Za-z0-9_-]+\.sql$")


def digest(definition):
    """HASHBYTES sobre NVARCHAR: UTF-16LE, normalizando únicamente CRLF."""
    return hashlib.sha256(definition.replace("\r\n", "\n").encode("utf-16le")).hexdigest()


def installed_digest(definition):
    """SQL Server almacena CREATE OR ALTER como CREATE/ALTER con espacios.

    Solo canoniza ese prefijo DDL; el nombre, parámetros y cuerpo son exactos.
    El hash del archivo del repositorio nunca se canoniza así.
    """
    return digest(re.sub(r"\A(?:CREATE OR ALTER|CREATE|ALTER)\s+PROCEDURE ",
                         "CREATE OR ALTER PROCEDURE ", definition, count=1))


def _words(sql):
    # A lexer, not a SQL execution engine. Quoted text/comments don't become
    # SQL tokens; unclosed quotes/comments fail closed. Nested comments work.
    i, words = 0, []
    while i < len(sql):
        if sql.startswith("--", i):
            end = sql.find("\n", i)
            i = len(sql) if end < 0 else end + 1
        elif sql.startswith("/*", i):
            depth, i = 1, i + 2
            while depth and i < len(sql):
                if sql.startswith("/*", i):
                    depth, i = depth + 1, i + 2
                elif sql.startswith("*/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            if depth:
                raise ValueError("Comentario SQL incompleto")
        elif sql[i] in "'[\"":
            closing = "]" if sql[i] == "[" else sql[i]
            i += 1
            while i < len(sql):
                if sql[i] == closing:
                    if i + 1 < len(sql) and sql[i + 1] == closing:
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    i += 1
            else:
                raise ValueError("Texto SQL incompleto")
        elif sql[i].isalpha() or sql[i] == "_":
            match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", sql[i:])
            if not match:
                raise ValueError("Token SQL fuera de contrato")
            words.append(match[0].upper())
            i += len(match[0])
        else:
            i += 1
    return words


def validate_source(source, schema, name):
    if len(source.encode("utf-8")) > 100_000 or "\x00" in source:
        raise ValueError("Definición SQL fuera de límites")
    header = re.match(r"\ACREATE OR ALTER PROCEDURE \[([A-Za-z][A-Za-z0-9_]*)\]\.\[([A-Za-z][A-Za-z0-9_]*)\]\s", source)
    if not header or (header[1], header[2]) != (schema, name):
        raise ValueError("La definición debe comenzar con CREATE OR ALTER PROCEDURE del objeto declarado")
    forbidden = {"CREATE", "ALTER", "DROP", "TRUNCATE", "GRANT", "DENY", "REVOKE", "EXEC", "EXECUTE", "USE", "GO",
                 "OPENROWSET", "OPENDATASOURCE", "OPENQUERY", "DBCC", "BACKUP", "RESTORE", "BULK", "WAITFOR"}
    if forbidden.intersection(_words(source[header.end():])):
        raise ValueError("La definición contiene SQL dinámico, DDL o ejecución no admitida")


def read(schema, declaration, reader):
    if not isinstance(declaration, dict) or set(declaration) != {"procedure", "definition_file", "definition_sha256", "descripcion", "operaciones_permitidas", "tablas"}:
        raise ValueError("Procedimiento: contrato incompleto o campos no admitidos")
    name, path, expected = declaration["procedure"], declaration["definition_file"], declaration["definition_sha256"]
    if not IDENT.fullmatch(str(schema)) or schema.lower() in {"sys", "information_schema", "guest"} or schema.lower().startswith("app_") or not IDENT.fullmatch(str(name)):
        raise ValueError("Procedimiento: esquema u objeto fuera de contrato")
    if declaration["operaciones_permitidas"] != ["EXECUTE"] or not PATH.fullmatch(str(path)) or not SHA.fullmatch(str(expected)):
        raise ValueError("Procedimiento: solo EXECUTE por objeto, archivo backend/sql y SHA-256 explícitos")
    if not isinstance(declaration["descripcion"], str) or not declaration["descripcion"].strip():
        raise ValueError("Procedimiento: falta el motivo que IT debe revisar")
    tables = declaration["tablas"]
    if not isinstance(tables, list) or not 1 <= len(tables) <= 20 or any(not isinstance(t, str) or not re.fullmatch(r"dbo\.[A-Za-z][A-Za-z0-9_]{0,127}", t) for t in tables) or len(set(tables)) != len(tables):
        raise ValueError("Procedimiento: declare 1 a 20 tablas dbo concretas, sin comodines ni duplicados")
    if reader is None:
        raise ValueError("Procedimiento: falta lector del commit para verificar la definición")
    try:
        file = reader(path)
    except Exception:
        raise ValueError("Procedimiento: no se pudo leer la definición del commit") from None
    source = (file or {}).get("content")
    if not isinstance(source, str):
        raise ValueError("Procedimiento: falta la definición SQL en el commit")
    validate_source(source, schema, name)
    if digest(source) != expected:
        raise ValueError("Procedimiento: el hash no coincide con la definición del commit")
    return {"objeto": f"{schema}.{name}", "esquema": schema, "procedimiento": name, "permisos": ["EXECUTE"],
            "definitionFile": path, "definitionSha256": expected, "tablas": sorted(tables), "motivo": declaration["descripcion"].strip()[:500]}


def validate_plan(p):
    if not isinstance(p, dict):
        raise ValueError("Procedimiento del plan fuera de contrato")
    if (not IDENT.fullmatch(str(p.get("esquema"))) or not IDENT.fullmatch(str(p.get("procedimiento")))
            or not SHA.fullmatch(str(p.get("definitionSha256"))) or not PATH.fullmatch(str(p.get("definitionFile")))
            or not isinstance(p.get("tablas"), list) or not p["tablas"]
            or any(not isinstance(t,str) or not re.fullmatch(r"dbo\.[A-Za-z][A-Za-z0-9_]{0,127}", t) for t in p["tablas"])
            or len(set(p["tablas"])) != len(p["tablas"])
            or p.get("permisos") != ["EXECUTE"] or p.get("objeto") != f"{p.get('esquema')}.{p.get('procedimiento')}"):
        raise ValueError("Procedimiento del plan fuera de contrato")


def verification_sql(p):
    validate_plan(p)
    obj, sha = p["objeto"], p["definitionSha256"]
    allowed = ",".join(f"OBJECT_ID(N'{t}',N'U')" for t in p["tablas"])
    return [
        f"IF OBJECT_ID(N'{obj}', N'P') IS NULL THROW 50020, N'Falta el procedimiento aprobado {obj}; lo instala IT.', 1;",
        f"IF NOT EXISTS (SELECT 1 FROM sys.sql_modules WHERE object_id=OBJECT_ID(N'{obj}',N'P') AND definition IS NOT NULL AND execute_as_principal_id IS NULL "
        f"AND LTRIM(RTRIM(LEFT(definition,CASE WHEN CHARINDEX(N'PROCEDURE ',definition)>0 THEN CHARINDEX(N'PROCEDURE ',definition)-1 ELSE 0 END))) IN (N'CREATE',N'ALTER',N'CREATE OR ALTER') "
        f"AND LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',REPLACE(STUFF(definition,1,CHARINDEX(N'PROCEDURE ',definition)-1,N'CREATE OR ALTER '),CHAR(13)+CHAR(10),CHAR(10))),2))='{sha}') "
        f"THROW 50021, N'Definición alterada, no visible, cifrada o con contexto elevado: {obj}.', 1;",
        f"IF EXISTS (SELECT 1 FROM sys.dm_sql_referenced_entities(N'{obj}',N'OBJECT') d LEFT JOIN sys.objects o ON o.object_id=d.referenced_id "
        f"WHERE d.referenced_class=1 "
        f"AND (d.referenced_server_name IS NOT NULL OR d.referenced_database_name IS NOT NULL OR d.referenced_id IS NULL OR o.object_id IS NULL OR o.type <> 'U' OR d.referenced_id NOT IN ({allowed}))) "
        f"THROW 50022, N'Dependencia externa, anidada o no resuelta: {obj}.', 1;",
        *[f"IF NOT EXISTS (SELECT 1 FROM sys.dm_sql_referenced_entities(N'{obj}',N'OBJECT') WHERE referenced_id=OBJECT_ID(N'{table}',N'U')) "
          f"THROW 50022, N'La dependencia declarada no coincide con el módulo: {obj}.', 1;" for table in p["tablas"]],
        f"IF EXISTS (SELECT 1 FROM sys.objects o JOIN sys.schemas s ON s.schema_id=o.schema_id "
        f"WHERE (o.object_id=OBJECT_ID(N'{obj}',N'P') OR o.object_id IN "
        f"(SELECT referenced_id FROM sys.dm_sql_referenced_entities(N'{obj}',N'OBJECT'))) "
        f"AND COALESCE(o.principal_id,s.principal_id) <> USER_ID(N'dbo')) "
        f"THROW 50023, N'Cadena de propiedad no admitida: {obj}.', 1;",
    ]


def role_security_sql(destino):
    # Include inherited roles and PUBLIC. A valid object GRANT must not hide a
    # database/schema EXECUTE or an elevated fixed role on the application user.
    role, user = destino["rol"], destino["cuenta"]
    allowed = ",".join(f"OBJECT_ID(N'{p['objeto']}',N'P')" for p in destino.get("procedimientos", []))
    return [f"""DECLARE @exec_principales TABLE (id int PRIMARY KEY);
IF DATABASE_PRINCIPAL_ID(N'{user}') IS NULL THROW 50025, N'Falta la cuenta acotada que prepara la Mesa.', 1;
INSERT INTO @exec_principales SELECT DISTINCT id FROM (VALUES (DATABASE_PRINCIPAL_ID(N'{role}')),(DATABASE_PRINCIPAL_ID(N'{user}')),(USER_ID(N'public'))) v(id) WHERE id IS NOT NULL;
WHILE 1=1
BEGIN
  INSERT INTO @exec_principales SELECT DISTINCT r.role_principal_id FROM sys.database_role_members r JOIN @exec_principales p ON p.id=r.member_principal_id
  WHERE NOT EXISTS (SELECT 1 FROM @exec_principales x WHERE x.id=r.role_principal_id);
  IF @@ROWCOUNT=0 BREAK;
END;
IF EXISTS (SELECT 1 FROM sys.database_principals r JOIN @exec_principales p ON p.id=r.principal_id WHERE r.is_fixed_role=1 AND r.principal_id<>USER_ID(N'public'))
  THROW 50024, N'La cuenta hereda un rol fijo; requiere revisión de IT.', 1;
IF EXISTS (SELECT 1 FROM sys.database_permissions p JOIN @exec_principales x ON x.id=p.grantee_principal_id
 WHERE p.state IN ('G','W') AND ((p.class IN (0,3) AND p.permission_name IN ('EXECUTE','DELETE','CONTROL','ALTER','ALTER ANY ROLE','ALTER ANY USER','IMPERSONATE ANY USER'))
 OR (p.class=1 AND p.major_id IN ({allowed}) AND (p.state='W' OR p.permission_name IN ('CONTROL','ALTER','TAKE OWNERSHIP')))
 OR (p.class=1 AND p.grantee_principal_id<>DATABASE_PRINCIPAL_ID(N'{role}') AND p.permission_name IN ('DELETE','EXECUTE','CONTROL','ALTER')
     AND p.major_id NOT IN ({allowed}) AND EXISTS (SELECT 1 FROM sys.objects o WHERE o.object_id=p.major_id AND o.is_ms_shipped=0))))
  THROW 50024, N'La cuenta tiene permisos amplios, delegables o heredados fuera del contrato; requiere revisión de IT.', 1;"""]
