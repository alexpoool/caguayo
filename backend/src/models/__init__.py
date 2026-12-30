from sqlmodel import SQLModel

from .moneda import Moneda
from .mensajeria import Conversacion, ConversacionParticipante, Mensaje
from .mensajeria_outbox import MensajeriaOutbox
from .categoria import Categorias, Subcategorias
from .producto import Productos
from .cliente import Cliente
from .cliente_natural import ClienteNatural
from .cliente_juridica import ClienteJuridica
from .cliente_tcp import ClienteTCP
from .venta import Ventas, EstadoVenta
from .detalle_venta import DetalleVenta
from .compra import Compra, EstadoCompra
from .detalle_compra import DetalleCompra
from .movimiento import TipoMovimiento, Movimiento
from .saldo import Saldo
from .stock import Stock
from .dependencia import TipoDependencia, Dependencia, Provincia, Municipio
from .anexo import Anexo
from .liquidacion import Liquidacion
from .transaccion import Transaccion
from .tipo_convenio import TipoConvenio
from .tipo_cliente import TipoCliente
from .tipo_proveedor import TipoProveedor
from .convenio import Convenio
from .contrato import (
    TipoContrato,
    EstadoContrato,
    Contrato,
    Suplemento,
    Factura,
    VentaEfectivo,
)
from .cuenta import Cuenta
from .tipo_entidad import TipoEntidad
from .tipo_cuenta import TipoCuenta
from .usuarios import Grupo, Usuario
from .funcionalidades import Funcionalidad, GrupoFuncionalidad
from .sesion import Sesion
from .conexion_database import ConexionDatabase
from .especialidades_artisticas import EspecialidadesArtisticas
from .productos_en_liquidacion import ProductosEnLiquidacion, TipoCompra
from .item_anexo import ItemAnexo
from .precio_item_anexo import PrecioItemAnexo
from .item_factura import ItemFactura
from .oferta_tienda import OfertaTienda, ItemOfertaTienda
from .item_venta_efectivo import ItemVentaEfectivo
from .cuenta_dependencia import CuentaDependencia
from .log import LogEntry
from .pago import Pago
from .rrhh_catalogos import (
    RrhhTipoContrato,
    RrhhTipoDeduccion,
    RrhhTipoBonificacion,
    RrhhTipoEvaluacion,
    RrhhPeriodoEvaluacion,
    RrhhCalificacion,
    RrhhTipoPago,
)
from .rrhh_empleado import RrhhEmpleado, RrhhDepartamento, RrhhPuesto
from .rrhh_deducciones import RrhhDeduccion, RrhhBonificacion
from .rrhh_asistencia import RrhhAsistencia
from .rrhh_ausencias import RrhhTipoAusencia, RrhhAusencia, RrhhAusenciaEmpleado, RrhhAusenciaNominaEmpleado
from .rrhh_evaluacion import RrhhEvaluacion, RrhhObjetivo, RrhhEvaluacionObjetivo
from .rrhh_solicitud import RrhhSolicitud
from .rrhh_nomina import (
    RrhhNomina, RrhhNominaEmpleado, RrhhCondicionExtra,
    RrhhNominaEmpleadoCondicionExtra, StockVacaciones, StockSalarios,
    RrhhNominaVacaciones, RrhhNominaVacacionesEmpleado, RrhhNominaVacacionesSolicitud,
    RrhhNominaVacacionesEmpleadoCondicionExtra,
)
from .rrhh_pago_resultado import RrhhPagoResultado, RrhhPagoResultadoEmpleado
from .rrhh_capacitacion import (
    RrhhCurso, RrhhCursoCompetencia, RrhhInstructor, RrhhConvocatoria,
    RrhhConvocatoriaInstructor, RrhhSesionCapacitacion, RrhhInscripcionCapacitacion,
    RrhhAsistenciaCapacitacion, RrhhAsistenciaConvocatoria, RrhhResultadoCapacitacion, RrhhCertificacionEmpleado,
    RrhhPlanDesarrollo, RrhhAccionDesarrollo,
)
from .rrhh_acreditacion import RrhhTipoAcreditacion, RrhhAcreditacionEmpleado
from .rrhh_competencias import (
    RrhhCompetencia, RrhhEscalaCompetencia, RrhhNivelEscala,
    RrhhPerfilPuesto, RrhhPerfilPuestoCompetencia,
    RrhhCompetenciaEmpleado, RrhhEvidenciaCompetencia, RrhhHistorialCompetencia,
)
from .servicio import (
    Servicio,
    ProyectoServicio,
    Etapa,
    TareaEtapa,
    PersonaEtapa,
    FacturaServicio,
    Certificacion,
    ItemFacturaServicio,
    PagoFacturaServicio,
    PersonaLiquidacion,
    Oferta,
    ItemOferta,
)
from .datos_generales_dependencia import DatosGeneralesDependencia
from .ficha_costo import FichaCosto, FichaInsumo, FichaManoObra
from .ficha_tarifa import FichaTarifa
from .dj08 import (
    ActividadEconomica,
    Tributo,
    DeclaracionJurada,
    DeclaracionActividad,
    DeclaracionTributo,
)

__all__ = [
    "SQLModel",
    "Moneda",
    "Categorias",
    "Subcategorias",
    "Productos",
    "Cliente",
    "ClienteNatural",
    "ClienteJuridica",
    "ClienteTCP",
    "Ventas",
    "EstadoVenta",
    "DetalleVenta",
    "Compra",
    "EstadoCompra",
    "DetalleCompra",
    "TipoMovimiento",
    "Movimiento",
    "Saldo",
    "Stock",
    "TipoDependencia",
    "Dependencia",
    "Provincia",
    "Municipio",
    "Anexo",
    "Liquidacion",
    "Transaccion",
    "TipoConvenio",
    "TipoCliente",
    "TipoProveedor",
    "Convenio",
    "TipoContrato",
    "EstadoContrato",
    "Contrato",
    "Suplemento",
    "Factura",
    "VentaEfectivo",
    "Cuenta",
    "TipoEntidad",
    "TipoCuenta",
    "Grupo",
    "Usuario",
    "Funcionalidad",
    "GrupoFuncionalidad",
    "Sesion",
    "ConexionDatabase",
    "EspecialidadesArtisticas",
    "ProductosEnLiquidacion",
    "TipoCompra",
    "ItemAnexo",
    "PrecioItemAnexo",
    "ItemFactura",
    "OfertaTienda",
    "ItemOfertaTienda",
    "ItemVentaEfectivo",
    "CuentaDependencia",
    "LogEntry",
    "Pago",
    "Servicio",
    "ProyectoServicio",
    "Etapa",
    "TareaEtapa",
    "PersonaEtapa",
    "FacturaServicio",
    "Certificacion",
    "ItemFacturaServicio",
    "PagoFacturaServicio",
    "PersonaLiquidacion",
    "DatosGeneralesDependencia",
    "FichaCosto",
    "FichaTarifa",
    "FichaInsumo",
    "FichaManoObra",
    "ActividadEconomica",
    "Tributo",
    "DeclaracionJurada",
    "DeclaracionActividad",
    "DeclaracionTributo",
    "RrhhTipoContrato",
    "RrhhTipoDeduccion",
    "RrhhTipoBonificacion",
    "RrhhTipoEvaluacion",
    "RrhhCalificacion",
    "RrhhTipoPago",
    "RrhhEmpleado",
    "RrhhContrato",
    "RrhhDepartamento",
    "RrhhPuesto",
    "RrhhDeduccion",
    "RrhhBonificacion",
    "RrhhAsistencia",
    "RrhhTipoAusencia",
    "RrhhAusencia",
    "RrhhAusenciaEmpleado",
    "RrhhAusenciaNominaEmpleado",
    "RrhhEvaluacion",
    "RrhhObjetivo",
    "RrhhEvaluacionObjetivo",
    "RrhhSolicitud",
    "RrhhNomina",
    "RrhhNominaEmpleado",
    "RrhhCondicionExtra",
    "RrhhNominaEmpleadoCondicionExtra",
    "StockVacaciones",
    "StockSalarios",
    "RrhhNominaVacaciones",
    "RrhhNominaVacacionesEmpleado",
    "RrhhNominaVacacionesSolicitud",
    "RrhhNominaVacacionesEmpleadoCondicionExtra",
    "RrhhCurso", "RrhhCursoCompetencia", "RrhhInstructor", "RrhhConvocatoria",
    "RrhhConvocatoriaInstructor", "RrhhSesionCapacitacion", "RrhhInscripcionCapacitacion",
    "RrhhAsistenciaCapacitacion", "RrhhAsistenciaConvocatoria", "RrhhResultadoCapacitacion", "RrhhCertificacionEmpleado",
    "RrhhPlanDesarrollo", "RrhhAccionDesarrollo",
]

from .rrhh_contrato import RrhhContrato
