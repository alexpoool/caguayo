import { DepartamentosPage } from '@/features/rrhh/ui/DepartamentosPage';
import { ConCasosUso } from './ConCasosUso';
import { casosUsoRrhh } from './casos-uso';

export function DepartamentosPageContainer() {
  return <ConCasosUso><DepartamentosPage casosUso={casosUsoRrhh} /></ConCasosUso>;
}
