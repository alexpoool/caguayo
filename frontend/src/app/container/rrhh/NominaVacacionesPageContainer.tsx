import { NominaVacacionesPage } from '../../../features/rrhh/ui/NominaVacacionesPage';
import { casosUsoRrhh } from './casos-uso';
import { rrhhNominaVacacionesService } from '../../../services/rrhhNominaVacaciones';

export function NominaVacacionesPageContainer() {
  return <NominaVacacionesPage casosUso={{...casosUsoRrhh,...rrhhNominaVacacionesService}}/>;
}
