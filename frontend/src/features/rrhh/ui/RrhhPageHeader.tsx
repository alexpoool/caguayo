import type { ReactNode } from 'react';

type RrhhPageHeaderProps = {
  icon: ReactNode;
  title: string;
  subtitle: string;
  action?: ReactNode;
};

export function RrhhPageHeader({ icon, title, subtitle, action }: RrhhPageHeaderProps) {
  return (
    <header className="flex flex-wrap items-center gap-3">
      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700">
        {icon}
      </div>
      <div className="min-w-0 flex-1">
        <h1 className="text-xl font-semibold text-gray-900">{title}</h1>
        <p className="mt-0.5 text-sm text-gray-500">{subtitle}</p>
      </div>
      {action}
    </header>
  );
}
