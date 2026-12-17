import { PagosFacturaServicioPage } from '../../../features/proyectos/ui/PagosFacturaServicioPage';
import { casosUsoProyectos } from './casos-uso';

export function PagosFacturaServicioLegacyContainer() {
  return <PagosFacturaServicioPage casosUso={casosUsoProyectos} />;
}
