"""Catálogo oficial de funcionalidades de Caguayo.

Los códigos son identificadores estables compartidos con frontend/src/config/rutas.ts.
No deben usarse etiquetas visibles como permisos: los nombres son claves técnicas.
"""

from types import MappingProxyType


FUNCIONALIDADES_POR_MODULO = MappingProxyType({
    "inventario": (
        "movimientos",
        "pendientes",
        "productos",
        "reporte_existencias",
        "reporte_movimientos_dependencia",
        "reporte_movimientos_producto",
    ),
    "terceros": (
        "clientes",
        "clientes.movimientos.ver",
        "clientes.movimientos.crear",
        "clientes.movimientos.editar",
        "clientes.movimientos.confirmar",
        "clientes.movimientos.rechazar",
        "clientes.movimientos.anular",
        "clientes.movimientos.revertir",
        "clientes.movimientos.auditoria",
        "clientes.movimientos.exportar",
        "contratos",
        "proveedores",
        "convenios",
        "reporte_clientes",
        "reporte_proveedores",
        "reporte_creadores",
        "reporte_desempeno",
    ),
    "compra": (
        "anexos",
        "liquidaciones",
        "productos_liquidacion",
        "reporte_liquidaciones",
    ),
    "venta": (
        "venta_efectivo",
        "ofertas_tienda",
        "pre_facturas_tienda",
        "facturas",
    ),
    "proyecto": (
        "servicios",
        "proyectos",
        "solicitudes",
        "liquidaciones_servicio",
        "ofertas",
        "pre_facturas",
        "facturas_servicio",
        "reporte_proyectos",
        "reporte_creadores",
        "pagos_registrar",
        "pagos_consultar",
        "pagos_devolver",
        "pagos_anular",
    ),
    "reportes": (
        "reporte_existencias",
        "reporte_movimientos_dependencia",
        "reporte_movimientos_producto",
        "reporte_proveedores",
        "reporte_clientes",
        "reporte_proyectos",
        "reporte_creadores",
        "reporte_desempeno",
        "reporte_liquidaciones",
        "reporte_onat",
        "reporte_mincult",
    ),
    "administracion": (
        "configuracion",
        "backups",
        "monedas",
        "usuarios",
        "grupos",
        "dependencias",
        "cuentas",
        "rrhh_catalogos",
    ),
    "rrhh": (
        "rrhh_empleados",
        "rrhh_departamentos",
        "rrhh_puestos",
        "rrhh_competencias",
        "rrhh_cursos",
        "rrhh_cursos_admin",
        "rrhh_capacitacion",
        "rrhh_capacitacion_admin",
        "rrhh_capacitacion_aprobar",
        "rrhh_capacitacion_impartir",
        "rrhh_pdi",
        "rrhh_pdi_admin",
        "rrhh_certificaciones",
        "rrhh_certificaciones_admin",
        "rrhh_asistencia",
        "rrhh_solicitudes",
        "rrhh_deducciones",
        "rrhh_bonificaciones",
        "rrhh_nomina",
        "rrhh_pagos",
        "rrhh_evaluaciones",
        "rrhh_reportes",
        "rrhh_auditoria",
    ),
})

FUNCIONALIDADES_CATALOGO = frozenset(
    nombre
    for funcionalidades in FUNCIONALIDADES_POR_MODULO.values()
    for nombre in funcionalidades
)
