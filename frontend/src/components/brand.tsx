import { useId } from "react";

/** Project emblem: a blue shield with a road in perspective. */
export function ShieldMark({ size = 46 }: { size?: number }) {
  const id = useId();
  return (
    <svg width={size} height={size * 1.1} viewBox="0 0 64 70" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id={`${id}-g`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#5fd3f8" />
          <stop offset="1" stopColor="#1250c0" />
        </linearGradient>
      </defs>
      <path
        d="M32 2 60 12v22c0 17-12 29-28 34C16 63 4 51 4 34V12z"
        fill={`url(#${id}-g)`}
        stroke="#ffffff"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <path d="M13 50C24 40 38 30 54 19" stroke="#ffffff" strokeWidth="5" fill="none" strokeLinecap="round" />
      <path d="M13 58C26 48 40 38 54 29" stroke="#bfe6ff" strokeWidth="3" fill="none" strokeLinecap="round" />
      <path d="M12 30C21 24 33 19 46 17" stroke="#ffffff" strokeWidth="2" fill="none" strokeLinecap="round" opacity=".7" />
    </svg>
  );
}
