import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { FilterButton, FilterModal } from './FilterModal';

describe('FilterButton', () => {
  it('abre la acción de filtros y señala filtros activos', async () => {
    const onClick = vi.fn();
    render(<FilterButton onClick={onClick} active />);

    const button = screen.getByRole('button', { name: 'Filtros' });
    expect(button.className).toContain('bg-brand-50');
    await userEvent.click(button);
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});

describe('FilterModal', () => {
  it('mantiene el modal cerrado hasta que se solicita abrirlo', () => {
    render(
      <FilterModal isOpen={false} onClose={vi.fn()} onApply={vi.fn()} title="Filtros de clientes">
        <label>Tipo</label>
      </FilterModal>,
    );

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('permite aplicar, cancelar y limpiar los filtros', async () => {
    const onClose = vi.fn();
    const onApply = vi.fn();
    const onClear = vi.fn();
    render(
      <FilterModal isOpen onClose={onClose} onApply={onApply} onClear={onClear} title="Filtros de clientes">
        <label>Tipo</label>
      </FilterModal>,
    );

    expect(screen.getByRole('heading', { name: 'Filtros de clientes' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Limpiar' }));
    expect(onClear).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
    expect(onApply).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
