export function HollowLogo({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={Math.round(size * 0.9)}
      viewBox="0 0 100 90"
      fill="#f1ead9"
      aria-hidden="true"
    >
      <path d="M6 4L30 14V42L66 44L30 48V78L6 84L16 74V14Z" />
      <path d="M94 16L76 30V88L62 76V30Z" />
    </svg>
  );
}

export function EclipseOrb({ compact = false }: { compact?: boolean }) {
  return (
    <div className="eclipse" style={compact ? { width: 122 } : undefined}>
      <HollowLogo size={compact ? 52 : 112} />
    </div>
  );
}
