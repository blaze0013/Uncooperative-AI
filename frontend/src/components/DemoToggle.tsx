import Icon from "./Icon";

export default function DemoToggle({
  enabled,
  onToggle,
  onNext,
  step,
  disabled,
}: {
  enabled: boolean;
  onToggle: () => void;
  onNext: () => void;
  step: number;
  disabled: boolean;
}) {
  return (
    <div className="demo-controls">
      <button
        role="switch"
        data-testid="demo-toggle"
        aria-checked={enabled}
        className="demo-switch"
        onClick={onToggle}
        disabled={disabled}
      >
        <span className={enabled ? "switch on" : "switch"}>
          <i />
        </span>
        Demo mode
      </button>
      {enabled && (
        <button
          className="button demo-next"
          data-testid="demo-next"
          onClick={onNext}
          disabled={disabled || step >= 7}
        >
          <Icon name="play" size={12} />
          {step < 6
            ? `Play next step (${step + 1}/7)`
            : step === 6
              ? "Your turn: repair the code"
              : "Demo steps complete"}
        </button>
      )}
    </div>
  );
}
