import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Bot } from 'lucide-react';
import { useAuth } from '@/shared/ui/auth';
import { authHelpers } from '@/shared/infrastructure/http/api';
import { createAgentApi } from '../infrastructure/agent-api';
import { createAgentDemoApi } from '../infrastructure/agent-demo-api';
import { AgentPanel } from './AgentPanel';

function AgentSession({ token, demo }: { token: string; demo: boolean }) {
  const api = useMemo(() => demo ? createAgentDemoApi() : createAgentApi(token), [token, demo]);
  const [enabled, setEnabled] = useState(false);
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const disable = useCallback(() => { setOpen(false); setEnabled(false); }, []);
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function check() {
      try {
        const status = await api.status(controller.signal);
        if (controller.signal.aborted) return;
        if (status.enabled) setEnabled(true);
        else disable();
      } catch {
        if (!controller.signal.aborted) disable();
      }
      if (!controller.signal.aborted) timer = setTimeout(check, 15000);
    }
    void check();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [api, disable]);

  if (!enabled) return null;
  return <>
    <button type="button" ref={trigger} aria-label="Abrir asistente empresarial" aria-expanded={open}
      onClick={() => setOpen(true)}
      className={'fixed bottom-6 right-6 z-40 rounded-full bg-brand-600 p-4 text-white shadow-lg hover:bg-brand-700 ' + (open ? 'hidden' : '')}>
      <Bot size={26} />
    </button>
    {open && <AgentPanel api={api} demo={demo} onAccessLost={disable}
      onClose={() => { setOpen(false); requestAnimationFrame(() => trigger.current?.focus()); }} />}
  </>;
}

export function AgentLauncher() {
  const { user, baseDatos, isAuthenticated, isLoading, hasFuncionalidad } = useAuth();
  const { pathname } = useLocation();
  const token = isAuthenticated ? authHelpers.getToken() : null;
  // El token no se usa como React key ni se guarda en la caché de consultas.
  // Un cambio de sesión desmonta completamente el panel y cancela sus peticiones.
  const session = useRef({ token, epoch: 0 });
  if (session.current.token !== token) session.current = { token, epoch: session.current.epoch + 1 };
  // Opt-in exclusivo del servidor de desarrollo Vite. Nunca habilita la API real.
  const demo = import.meta.env.DEV && import.meta.env.VITE_AGENT_DEMO === 'true';
  if (isLoading || !isAuthenticated || !user || !baseDatos || !token ||
      (!demo && !hasFuncionalidad('agente')) || pathname === '/login' || pathname === '/register') return null;
  return <AgentSession key={baseDatos + ':' + user.id_usuario + ':' + session.current.epoch + ':' + demo}
    token={token} demo={demo} />;
}
