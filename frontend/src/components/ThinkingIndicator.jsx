// Animated "X 思考中…" indicator. Used inline on player cards and elsewhere.
export default function ThinkingIndicator({ name, compact = false }) {
  return (
    <span className={`thinking ${compact ? 'thinking--compact' : ''}`}>
      {!compact && name && <span className="thinking__name">{name}</span>}
      <span className="thinking__label">思考中</span>
      <span className="thinking__dots" aria-hidden="true">
        <i /><i /><i />
      </span>
    </span>
  );
}
