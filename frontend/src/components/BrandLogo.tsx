export function BrandLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <div className="relative flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 via-blue-500 to-indigo-600 p-[1px] shadow-[0_0_24px_rgba(6,182,212,0.35)]">
        <div className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#070D1A]">
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none">
            <path
              d="M12 2.5L20.5 7.25V16.75L12 21.5L3.5 16.75V7.25L12 2.5Z"
              stroke="url(#fm_grad)"
              strokeWidth="1.75"
              strokeLinejoin="round"
            />
            <path
              d="M12 7V12M12 12L16.5 14.5M12 12L7.5 14.5"
              stroke="#38BDF8"
              strokeWidth="1.75"
              strokeLinecap="round"
            />
            <circle cx="12" cy="12" r="1.75" fill="#22D3EE" />
            <defs>
              <linearGradient id="fm_grad" x1="3.5" y1="2.5" x2="20.5" y2="21.5" gradientUnits="userSpaceOnUse">
                <stop stopColor="#22D3EE" />
                <stop offset="1" stopColor="#6366F1" />
              </linearGradient>
            </defs>
          </svg>
        </div>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className="flex items-center gap-1.5 text-[15px] font-bold tracking-tight text-white">
            <span>ForgeMind</span>
            <span className="bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
              AI
            </span>
          </div>
          <div className="text-[10px] font-medium uppercase tracking-[0.18em] text-slate-400">
            Industrial OS
          </div>
        </div>
      )}
    </div>
  );
}
