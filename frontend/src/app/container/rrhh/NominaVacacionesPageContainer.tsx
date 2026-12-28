import { NominaVacacionesPage } from '../../../features/rrhh/ui/NominaVacacionesPage';
import { casosUsoRrhh } from './casos-uso';
import { ConCasosUso } from './ConCasosUso';

export function NominaVacacionesPageContainer() {
  return <ConCasosUso><NominaVacacionesPage casosUso={casosUsoRrhh}/></ConCasosUso>;
}
