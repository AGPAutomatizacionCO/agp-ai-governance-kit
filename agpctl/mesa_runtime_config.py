"""Parte de runtime_config de la Mesa que usan los espejos `mesa_datos_*` (NO es un espejo: lo mantiene el kit).

La Mesa valida el contrato completo de `.agp/runtime.yaml`; aquí solo se leen las capacidades declaradas, que es lo único que el preflight de datos consulta.
`agpctl runtime check` valida el resto del contrato.
"""


def capacidades_de(leer_archivo):
    """Capacidades declaradas en `.agp/runtime.yaml` (conjunto vacío si falta, está mal formado o no se puede leer)."""
    import yaml
    try:
        archivo = leer_archivo(".agp/runtime.yaml")
        contrato = yaml.safe_load(archivo["content"]) if archivo else None
        return set(contrato.get("capacidades") or []) if isinstance(contrato, dict) else set()
    except Exception:
        return set()
