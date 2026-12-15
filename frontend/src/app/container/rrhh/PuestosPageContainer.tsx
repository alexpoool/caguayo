import { PuestosPage } from '@/features/rrhh/ui/PuestosPage';
import { ConCasosUso } from './ConCasosUso';
import { casosUsoRrhh } from './casos-uso';

export function PuestosPageContainer() {
  return <ConCasosUso><PuestosPage casosUso={casosUsoRrhh} /></ConCasosUso>;
}
