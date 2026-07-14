import { cn } from "@/lib/utils";
import { MacWindowControls } from "./mac-window-controls";

type CardProps = React.HTMLAttributes<HTMLDivElement> & {
  chrome?: boolean;
};

export function Card({ className, chrome = false, children, ...props }: CardProps) {
  return (
    <div className={cn("surface liquid-motion", className)} {...props}>
      {chrome && <MacWindowControls className="px-5 pt-4" />}
      {children}
    </div>
  );
}

export function CardHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("border-b border-border px-5 py-4", className)} {...props} />;
}

export function CardTitle({ className, ...props }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h2 className={cn("text-base font-semibold tracking-normal text-text", className)} {...props} />;
}
