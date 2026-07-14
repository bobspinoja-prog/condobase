import { Slot } from "@radix-ui/react-slot";
import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

type ButtonVariant = "primary" | "secondary" | "danger" | "ghost" | "success";

const variants: Record<ButtonVariant, string> = {
  primary:
    "border-white/70 bg-[var(--color-accent)] text-white shadow-[0_18px_36px_rgba(0,122,255,0.22)] hover:bg-[var(--color-accent-hover)]",
  secondary: "glass-control text-text hover:bg-[var(--glass-control-bg-hover)]",
  danger: "border-danger/25 bg-[var(--glass-danger-bg)] text-danger hover:bg-danger/15",
  ghost: "border-transparent bg-transparent text-muted hover:border-white/60 hover:bg-[var(--glass-control-bg)] hover:text-text",
  success: "border-success/30 bg-[var(--glass-success-bg)] text-success hover:bg-success/20",
};

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  asChild?: boolean;
};

export function Button({ className, variant = "secondary", asChild = false, ...props }: ButtonProps) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      className={cn(
        "focus-ring liquid-motion inline-flex h-11 items-center justify-center gap-2 rounded-control border px-5 text-sm font-semibold backdrop-blur-xl active:scale-[0.985] disabled:cursor-not-allowed disabled:opacity-45",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}
