import { cn } from "@/lib/utils";

export function MacWindowControls({ className }: { className?: string }) {
  return (
    <div className={cn("mac-window-controls", className)} aria-hidden="true">
      <span className="mac-window-dot mac-window-dot-close" />
      <span className="mac-window-dot mac-window-dot-minimize" />
      <span className="mac-window-dot mac-window-dot-expand" />
    </div>
  );
}
