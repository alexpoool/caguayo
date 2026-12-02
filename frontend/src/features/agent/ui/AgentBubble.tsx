import { useEffect, useRef, useState } from 'react';
import type { KeyboardEvent, PointerEvent, RefObject } from 'react';
import { Bot } from 'lucide-react';

const SIZE = 58;
const MARGIN = 8;
const DRAG_THRESHOLD = 6;
const KEY_STEP = 24;
type Position = { x: number; y: number };

export function clampBubblePosition(position: Position, width: number, height: number): Position {
  const clamp = (value: number, dimension: number) => {
    const margin = Math.min(MARGIN, Math.max(0, (dimension - SIZE) / 2));
    return Math.max(margin, Math.min(value, Math.max(margin, dimension - SIZE - margin)));
  };
  return { x: clamp(position.x, width), y: clamp(position.y, height) };
}

export function AgentBubble({ buttonRef, open, onOpen }: {
  buttonRef: RefObject<HTMLButtonElement>;
  open: boolean;
  onOpen: () => void;
}) {
  const [position, setPosition] = useState<Position | null>(null);
  const [dragging, setDragging] = useState(false);
  const gesture = useRef<{ id: number; x: number; y: number; origin: Position; moved: boolean } | null>(null);
  const suppressClick = useRef(false);

  const clamp = (value: Position) => clampBubblePosition(value, window.innerWidth, window.innerHeight);

  useEffect(() => {
    function resize() {
      setPosition(previous => previous && clampBubblePosition(previous, window.innerWidth, window.innerHeight));
    }
    window.addEventListener('resize', resize);
    return () => window.removeEventListener('resize', resize);
  }, []);

  function start(event: PointerEvent<HTMLButtonElement>) {
    if (!event.isPrimary || event.button !== 0) return;
    const rect = event.currentTarget.getBoundingClientRect();
    gesture.current = { id: event.pointerId, x: event.clientX, y: event.clientY,
      origin: { x: rect.left, y: rect.top }, moved: false };
    suppressClick.current = false;
    event.currentTarget.setPointerCapture?.(event.pointerId);
  }

  function move(event: PointerEvent<HTMLButtonElement>) {
    const current = gesture.current;
    if (!current || current.id !== event.pointerId) return;
    const dx = event.clientX - current.x;
    const dy = event.clientY - current.y;
    if (!current.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
    current.moved = true;
    suppressClick.current = true;
    setDragging(true);
    setPosition(clamp({ x: current.origin.x + dx, y: current.origin.y + dy }));
  }

  function finish(event: PointerEvent<HTMLButtonElement>) {
    if (gesture.current?.id !== event.pointerId) return;
    gesture.current = null;
    setDragging(false);
  }

  function moveWithKeyboard(event: KeyboardEvent<HTMLButtonElement>) {
    const delta: Record<string, Position> = {
      ArrowLeft: { x: -KEY_STEP, y: 0 }, ArrowRight: { x: KEY_STEP, y: 0 },
      ArrowUp: { x: 0, y: -KEY_STEP }, ArrowDown: { x: 0, y: KEY_STEP },
    };
    if (event.key === 'Home') {
      event.preventDefault();
      setPosition(null);
      return;
    }
    if (!Object.prototype.hasOwnProperty.call(delta, event.key)) return;
    event.preventDefault();
    const rect = event.currentTarget.getBoundingClientRect();
    const step = delta[event.key];
    setPosition(clamp({ x: rect.left + step.x, y: rect.top + step.y }));
  }

  return (
    <button type="button" ref={buttonRef} aria-label="Abrir asistente empresarial"
      aria-expanded={open} aria-describedby="agent-bubble-help"
      title="Abrir asistente · Arrastra para mover"
      onPointerDown={start} onPointerMove={move} onPointerUp={finish}
      onPointerCancel={finish} onLostPointerCapture={finish}
      onKeyDown={moveWithKeyboard}
      onClick={event => {
        const moved = suppressClick.current;
        suppressClick.current = false;
        if (moved && event.detail !== 0) { event.preventDefault(); return; }
        onOpen();
      }}
      style={position ? { left: position.x, top: position.y, right: 'auto', bottom: 'auto' } : undefined}
      className={'fixed bottom-6 right-6 z-40 h-[58px] w-[58px] touch-none select-none items-center justify-center rounded-full bg-brand-600 text-white shadow-lg hover:bg-brand-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 '
        + (dragging ? 'cursor-grabbing ' : 'cursor-grab ') + (open ? 'hidden' : 'flex')}>
      <Bot size={26} aria-hidden="true" />
      <span id="agent-bubble-help" className="sr-only">Arrastra para mover o usa las flechas del teclado. Inicio restaura la posición. Enter abre el asistente.</span>
    </button>
  );
}
