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
        "contratos",
        "proveedores",
        "convenios",
        "reporte_clientes",
        "reporte_proveedores",
        "reporte_creadores",
        "reporte_desempeno",
    ),
    "compra": (
        "proveedores",
        "anexos",
        "liquidaciones",
        "productos_liquidacion",
        "reporte_proveedores",
        "reporte_liquidaciones",
    ),
    "venta": (
        "clientes",
        "venta_efectivo",
        "ofertas_tienda",
        "pre_facturas_tienda",
        "facturas",
        "reporte_clientes",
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
        "monedas",
        "usuarios",
        "grupos",
        "dependencias",
        "cuentas",
    ),
    "rrhh": (
        "rrhh_empleados",
        "rrhh_departamentos",
        "rrhh_puestos",
        "rrhh_asistencia",
        "rrhh_solicitudes",
        "rrhh_deducciones",
        "rrhh_bonificaciones",
        "rrhh_nomina",
        "rrhh_pagos",
        "rrhh_evaluaciones",
        "rrhh_catalogos",
        "rrhh_reportes",
        "rrhh_auditoria",
    ),
})

FUNCIONALIDADES_CATALOGO = frozenset(
    nombre
    for funcionalidades in FUNCIONALIDADES_POR_MODULO.values()
    for nombre in funcionalidades
)
