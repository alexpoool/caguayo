import { crearCasosUsoMensajeria } from '../../features/mensajeria/application/casos-uso';
import { mensajeriaApiRepositorio } from '../../features/mensajeria/infrastructure/mensajeria-api-repositorio';
import { MensajeriaPage } from '../../features/mensajeria/ui/MensajeriaPage';

const casosUsoMensajeria = crearCasosUsoMensajeria(mensajeriaApiRepositorio);

export function MensajeriaPageContainer() {
  return <MensajeriaPage casosUso={casosUsoMensajeria} />;
}
