import type { Challenge } from "../api/types";

export default function ChallengePicker({
  challenges,
  selected,
  onChange,
  disabled,
}: {
  challenges: Challenge[];
  selected: string;
  onChange: (id: string) => void;
  disabled: boolean;
}) {
  return (
    <label className="challenge-picker">
      <span className="eyebrow">YOUR CHALLENGE</span>
      <select
        data-testid="challenge-select"
        aria-label="Choose a challenge"
        value={selected}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
      >
        {challenges.map((c) => (
          <option value={c.id} key={c.id}>
            {c.title}
          </option>
        ))}
      </select>
    </label>
  );
}
