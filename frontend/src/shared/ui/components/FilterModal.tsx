import type { ReactNode } from 'react';
import { SlidersHorizontal } from 'lucide-react';
import { Modal } from './Modal';

interface FilterButtonProps {
  onClick: () => void;
  active?: boolean;
  label?: string;
}

export function FilterButton({ onClick, active = false, label = 'Filtros' }: FilterButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-haspopup="dialog"
      title={label}
      className={`relative inline-flex h-10 w-10 items-center justify-center rounded-lg border transition-colors focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-1 ${
        active
          ? 'border-brand-300 bg-brand-50 text-brand-700'
          : 'border-gray-200 bg-white text-gray-500 hover:border-gray-300 hover:bg-gray-50 hover:text-gray-700'
      }`}
    >
      <SlidersHorizontal className="h-4 w-4" />
      {active && <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-brand-600" />}
    </button>
  );
}

interface FilterModalProps {
  isOpen: boolean;
  onClose: () => void;
  onApply: () => void;
  onClear?: () => void;
  title?: string;
  children: ReactNode;
}

export function FilterModal({
  isOpen,
  onClose,
  onApply,
  onClear,
  title = 'Filtros',
  children,
}: FilterModalProps) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} ariaLabel={title} className="max-w-xl">
      <div className="flex min-h-full flex-col">
        <div className="border-b border-gray-100 px-5 py-4 pr-14 sm:px-6">
          <h2 className="text-base font-semibold text-gray-900">{title}</h2>
          <p className="mt-1 text-sm text-gray-500">Ajusta los criterios y aplica los cambios.</p>
        </div>
        <div className="flex-1 space-y-4 px-5 py-5 sm:px-6">{children}</div>
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-gray-100 bg-gray-50 px-5 py-4 sm:px-6">
          {onClear ? (
            <button type="button" onClick={onClear} className="rounded-lg px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-200">
              Limpiar
            </button>
          ) : <span />}
          <div className="ml-auto flex items-center gap-2">
            <button type="button" onClick={onClose} className="rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50">
              Cancelar
            </button>
            <button type="button" onClick={onApply} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2">
              Aplicar
            </button>
          </div>
        </div>
      </div>
    </Modal>
  );
}
