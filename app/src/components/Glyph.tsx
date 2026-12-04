import { useId } from "react";
import { GLYPH, GLYPH_SMALL } from "../glyph";

/** The Engram glyph: one line that thins and fades at one end. Colour comes from
 * the text colour (`text-trace` for the signature ember). `small` is the heavier
 * cut used at 24 px and below. */
export default function Glyph({ className = "", small = false }: { className?: string; small?: boolean }) {
  const g = small ? GLYPH_SMALL : GLYPH;
  const id = useId();
  return (
    <svg viewBox="0 0 100 100" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={id} gradientUnits="userSpaceOnUse" x1={g.fadeFrom} y1="0" x2={g.fadeTo} y2="0">
          <stop offset="0" stopColor="currentColor" />
          <stop offset={g.fadeAt} stopColor="currentColor" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0.04" />
        </linearGradient>
      </defs>
      <path d={g.path} fill={`url(#${id})`} />
    </svg>
  );
}
