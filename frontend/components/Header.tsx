// Signature hero header (gradient card with white adesso logo).

interface HeaderProps {
  title: string;
  description: string;
  toolstack?: string[];
  links?: { label: string; href: string }[];
  children?: React.ReactNode;
}

export function Header({ title, description, toolstack, links, children }: HeaderProps) {
  return (
    <header className="bg-gradient-to-r from-slate-800 to-blue-600 rounded-xl p-6 shadow-lg mb-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">{title}</h1>
          <p className="text-blue-100 text-sm mt-1">{description}</p>
        </div>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/adesso-logo.svg" alt="adesso" className="h-12 brightness-0 invert" />
      </div>
      {children && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          {children}
        </div>
      )}
      {(toolstack?.length || links?.length) ? (
        <div className="mt-3 flex flex-wrap items-center gap-4 text-blue-200 text-xs">
          {toolstack?.map((t) => (
            <span key={t}>{t}</span>
          ))}
          {links?.map((l) => (
            <a
              key={l.href}
              href={l.href}
              target="_blank"
              rel="noopener noreferrer"
              className="underline hover:text-white"
            >
              {l.label}
            </a>
          ))}
        </div>
      ) : null}
    </header>
  );
}
