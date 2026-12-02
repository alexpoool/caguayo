import { createRef } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AgentBubble, clampBubblePosition } from './AgentBubble';

function mockRect(button: HTMLElement) {
  vi.spyOn(button, 'getBoundingClientRect').mockReturnValue({
    x: 100, y: 100, left: 100, top: 100, right: 158, bottom: 158, width: 58, height: 58, toJSON: () => ({}),
  });
}

function pointer(button: HTMLElement, type: string, x: number, y: number) {
  const event = new MouseEvent(type, { bubbles: true, cancelable: true, button: 0, clientX: x, clientY: y });
  Object.defineProperties(event, { pointerId: { value: 1 }, isPrimary: { value: true } });
  fireEvent(button, event);
}

describe('AgentBubble', () => {
  it('limita la burbuja al viewport', () => {
    expect(clampBubblePosition({ x: -100, y: 1000 }, 390, 844)).toEqual({ x: 8, y: 778 });
    expect(clampBubblePosition({ x: 100, y: 100 }, 40, 40)).toEqual({ x: 0, y: 0 });
  });

  it('un clic abre y arrastrar cambia la posición sin abrir', () => {
    const onOpen = vi.fn();
    render(<AgentBubble buttonRef={createRef<HTMLButtonElement>()} open={false} onOpen={onOpen} />);
    const button = screen.getByRole('button', { name: 'Abrir asistente empresarial' });
    mockRect(button);
    fireEvent.click(button, { detail: 1 });
    expect(onOpen).toHaveBeenCalledTimes(1);
    pointer(button, 'pointerdown', 120, 120);
    pointer(button, 'pointermove', 200, 170);
    pointer(button, 'pointerup', 200, 170);
    fireEvent.click(button, { detail: 1 });
    expect(button.style.left).toBe('180px');
    expect(button.style.top).toBe('150px');
    expect(onOpen).toHaveBeenCalledTimes(1);
    fireEvent.click(button, { detail: 0 });
    expect(onOpen).toHaveBeenCalledTimes(2);
  });

  it('permite mover por teclado y restaurar la posición', () => {
    render(<AgentBubble buttonRef={createRef<HTMLButtonElement>()} open={false} onOpen={vi.fn()} />);
    const button = screen.getByRole('button', { name: 'Abrir asistente empresarial' });
    mockRect(button);
    fireEvent.keyDown(button, { key: 'ArrowLeft' });
    expect(button.style.left).toBe('76px');
    fireEvent.keyDown(button, { key: 'Home' });
    expect(button.style.left).toBe('');
  });

  it('conserva la posición al cerrar y volver a abrir el panel', () => {
    const ref = createRef<HTMLButtonElement>();
    const onOpen = vi.fn();
    const { rerender } = render(<AgentBubble buttonRef={ref} open={false} onOpen={onOpen} />);
    const button = screen.getByRole('button', { name: 'Abrir asistente empresarial' });
    mockRect(button);
    fireEvent.keyDown(button, { key: 'ArrowRight' });
    rerender(<AgentBubble buttonRef={ref} open onOpen={onOpen} />);
    expect(button).toHaveClass('hidden');
    rerender(<AgentBubble buttonRef={ref} open={false} onOpen={onOpen} />);
    expect(button.style.left).toBe('124px');
  });
});
