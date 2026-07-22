"use client";

export default function LiveIndicator({ secondsAgo }: { secondsAgo: number }) {
  return (
    <div className="flex items-center gap-1.5 text-xs text-muted">
      <span className="relative flex h-2 w-2">
        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-up opacity-75" />
        <span className="relative inline-flex rounded-full h-2 w-2 bg-up" />
      </span>
      Live · updated {secondsAgo < 2 ? "just now" : `${secondsAgo}s ago`}
    </div>
  );
}
