import { Component, ReactNode } from 'react';
import { apiClient } from '@/shared/infrastructure/http/api';

interface Props {
  children: ReactNode;
  fallback?: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  componentDidMount() {
    // Los errores de eventos y promesas no siempre llegan al ErrorBoundary de React.
    // Capturarlos aquí permite mostrar el diagnóstico sin herramientas externas.
    window.addEventListener('error', this.handleWindowError);
    window.addEventListener('unhandledrejection', this.handleUnhandledRejection);
  }

  componentWillUnmount() {
    window.removeEventListener('error', this.handleWindowError);
    window.removeEventListener('unhandledrejection', this.handleUnhandledRejection);
  }

  private reportError(error: Error, source: string) {
    console.error(`Frontend ${source}:`, error);
    this.setState({ hasError: true, error });

    apiClient.post('/logs', {
      nivel: 'ERROR',
      tipo: 'FRONTEND',
      mensaje: `${source}: ${error.message}`,
      detalle: (error.stack || error.message || String(error)).substring(0, 4000),
      navegador: navigator.userAgent.substring(0, 200),
    }).catch((logError) => console.error('No se pudo registrar el error frontend:', logError));
  }

  private handleWindowError = (event: ErrorEvent) => {
    this.reportError(
      event.error instanceof Error
        ? event.error
        : new Error(event.message || 'Error JavaScript sin detalle'),
      'Error JavaScript',
    );
  };

  private handleUnhandledRejection = (event: PromiseRejectionEvent) => {
    const reason = event.reason;
    const error = reason instanceof Error
      ? reason
      : new Error(typeof reason === 'string' ? reason : JSON.stringify(reason) || 'Promesa rechazada');
    this.reportError(error, 'Promesa no controlada');
  };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: any) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    const errorDetails = `${error.stack || error.message || String(error)}\n\nComponente:\n${errorInfo?.componentStack || 'No disponible'}`;

    apiClient.post('/logs', {
      nivel: 'ERROR',
      tipo: 'FRONTEND',
      mensaje: `React Error: ${error.message}`,
      detalle: errorDetails.substring(0, 4000),
      navegador: navigator.userAgent.substring(0, 200),
    }).catch(console.error);
  }

  render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback;
      }

      return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
          <div className="bg-white rounded-lg shadow-lg p-6 max-w-lg w-full">
            <div className="text-red-600 font-semibold text-lg mb-2">
              Se produjo un error en la aplicación
            </div>
            <p className="text-gray-600 text-sm mb-3">
              El error se ha registrado para poder corregirlo. Copia el mensaje siguiente o envía una captura.
            </p>
            <pre className="max-h-64 overflow-auto whitespace-pre-wrap break-words rounded bg-gray-100 p-3 text-xs text-gray-800">
              {this.state.error?.message || 'Error sin mensaje'}
            </pre>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 bg-brand-600 text-white px-4 py-2 rounded-md hover:bg-brand-700"
            >
              Recargar página
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
