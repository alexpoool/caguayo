import { NominaVacacionesPage } from '../../../features/rrhh/ui/NominaVacacionesPage';
import { casosUsoRrhh } from './casos-uso';
import { ConCasosUso } from './ConCasosUso';
import { rrhhNominaVacacionesService } from '../../../services/rrhhNominaVacaciones';

export function NominaVacacionesPageContainer() {
  return <ConCasosUso><NominaVacacionesPage casosUso={{...casosUsoRrhh,...rrhhNominaVacacionesService}}/></ConCasosUso>;
}
