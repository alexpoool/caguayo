import { Navigate } from 'react-router-dom';
import type { CasosUsoProyectos } from '../application/casos-uso';

/**
 * La gestión de pagos de facturas de servicios se centraliza en el módulo
 * de pagos de clientes. Se conserva esta ruta por compatibilidad con enlaces
 * antiguos, pero ya no registra ni elimina pagos por factura.
 */
export function PagosFacturaServicioPage(_props: { casosUso: CasosUsoProyectos }) {
  return <Navigate to="/proyectos/proyectos?vista=pagos" replace />;
}
