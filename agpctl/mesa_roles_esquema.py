"""Parte de roles_esquema de la Mesa que tocan los espejos `mesa_datos_*` (NO es un espejo: lo mantiene el kit).

Las tablas de la pantalla «roles de esquema» las expande y valida la Mesa al generar el plan; agpctl no las conoce.
"""


def con_tablas_de_roles(mapeo, roles_esquema):
    raise ValueError("los roles de esquema los valida la Mesa al generar el plan; agpctl no los comprueba")
