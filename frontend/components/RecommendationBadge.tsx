import clsx from "clsx";

export default function RecommendationBadge({ action }: { action?: string }) {
  if (!action) return <span className="text-muted text-xs">—</span>;
  const styles: Record<string, string> = {
    BUY: "bg-green-950 text-up border border-up/30",
    SELL: "bg-red-950 text-down border border-down/30",
    HOLD: "bg-yellow-950 text-caution border border-caution/30",
  };
  return (
    <span className={clsx("px-2 py-0.5 rounded text-xs font-semibold", styles[action] || "bg-panel2 text-muted")}>
      {action}
    </span>
  );
}
