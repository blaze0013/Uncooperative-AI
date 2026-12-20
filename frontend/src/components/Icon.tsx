const paths = {
  arrow: ["M5 12h14", "m13 6 6 6-6 6"],
  play: ["m8 5 11 7-11 7V5Z"],
  check: ["m5 12 4 4L19 6"],
  lock: ["M7 11V7a5 5 0 0 1 10 0v4", "M5 11h14v10H5z"],
  code: ["m8 7-5 5 5 5", "m16 7 5 5-5 5", "m14 4-4 16"],
  spark: ["m12 3 2.2 6.3L20.5 12l-6.3 2.7L12 21l-2.2-6.3L3.5 12l6.3-2.7L12 3Z"],
  send: ["m3 3 18 9-18 9 4-9-4-9Z", "m7 12 14 0"],
  book: ["M4 4h6l2 2 2-2h6v15h-6l-2 2-2-2H4V4Z"],
  reset: ["M3 10a9 9 0 1 1 2 8", "M3 3v7h7"],
  shield: ["m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"],
  shieldMagnifier: [
    "m12 3 7.5 2.8v5.5c0 4.6-7.5 8.7-7.5 8.7s-7.5-4.1-7.5-8.7V5.8L12 3Z",
    "M11.2 12.8a2.6 2.6 0 1 0 0-5.2 2.6 2.6 0 0 0 0 5.2Z",
    "m13.2 12.2 2.3 2.3",
  ],
  search: [
    "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z",
    "m21 21-4.3-4.3",
  ],
  plus: ["M12 5v14", "M5 12h14"],
  more: [
    "M12 12h.01",
    "M12 5h.01",
    "M12 19h.01",
  ],
  sidebar: ["M3 5h18v14H3z", "M9 5v14"],
  trash: ["M4 7h16", "M10 11v6", "M14 11v6", "M6 7l1 13h10l1-13", "M9 7V4h6v3"],
  edit: ["m16.5 3.5 4 4L7 21H3v-4L16.5 3.5Z"],
  terminal: ["m5 7 5 5-5 5", "M12 17h7"],
};

export type IconName = keyof typeof paths;

export default function Icon({
  name,
  size = 18,
  className = "",
}: {
  name: IconName;
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`inq-icon ${className}`.trim()}
      aria-hidden="true"
    >
      {paths[name].map((d, i) => (
        <path key={i} d={d} />
      ))}
    </svg>
  );
}
