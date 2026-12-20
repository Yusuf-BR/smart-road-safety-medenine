/** Line drawing of Médenine's skyline (arches, dome, minaret, palm) for the footer bar. */
export function Skyline() {
  return (
    <svg className="skyline" viewBox="0 0 320 58" fill="none" stroke="currentColor" strokeWidth="1.4" aria-hidden="true" focusable="false">
      <path d="M0 57h320" />
      <path d="M20 57V36h70v21M30 57V45a6 6 0 0 1 12 0v12M50 57V45a6 6 0 0 1 12 0v12M70 57V45a6 6 0 0 1 12 0v12" />
      <path d="M120 57V40h60v17M125 40a25 25 0 0 1 50 0M150 15V8M146.5 8h7" />
      <path d="M192 57V20l4-7 4 7v37M192 32h8" />
      <path d="M232 57V42h30v15M236 42a11 11 0 0 1 22 0" />
      <path d="M288 57c0-11 2-21 6-31M294 26c-8-5-15-3-19 3M294 26c8-5 15-3 19 3M294 26c-6-9-12-9-17-7M294 26c6-9 12-9 17-7M294 26v-9" />
    </svg>
  );
}
