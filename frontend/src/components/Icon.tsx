const paths = {
  arrow: "M5 12h14m-6-6 6 6-6 6",
  play: "m9 5 10 7-10 7V5Z",
  check: "m5 12 4 4L19 6",
  lock: "M7 10V7a5 5 0 0 1 10 0v3M5 10h14v11H5z",
  code: "m8 7-5 5 5 5m8-10 5 5-5 5m-3-14-2 18",
  spark: "m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z",
  send: "m3 3 18 9-18 9 4-9-4-9Zm4 9h14",
  book: "M4 4h6l2 2 2-2h6v15h-6l-2 2-2-2H4V4Z",
  reset: "M3 10a9 9 0 1 1 2 8M3 3v7h7",
  shield: "m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z",
};
export default function Icon({
  name,
  size = 18,
}: {
  name: keyof typeof paths;
  size?: number;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name]} />
    </svg>
  );
}
