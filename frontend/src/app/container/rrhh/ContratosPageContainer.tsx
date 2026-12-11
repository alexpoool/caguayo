import { ContratosPage } from '../../../features/rrhh/ui/ContratosPage';
import { casosUsoRrhh } from './casos-uso';
import { ConCasosUso } from './ConCasosUso';

export function ContratosPageContainer() {
  return <ConCasosUso><ContratosPage casosUso={casosUsoRrhh} /></ConCasosUso>;
}
