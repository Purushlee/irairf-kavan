import * as React from "react"

import { cn } from "@/lib/utils"

export interface InputProps extends React.ComponentProps<"input"> {
  error?: boolean;
}

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, type, error, ...props }, ref) => {
    return (
      <input
        type={type}
        className={cn(
          "flex h-10 w-full rounded-xl border border-slate-950/40 bg-[#0B0F14] px-3 py-1.5 text-sm text-slate-200 shadow-neu-inset transition-all placeholder:text-slate-600 focus-visible:outline-none focus-visible:border-amber-500/30 disabled:cursor-not-allowed disabled:opacity-50",
          error && "border-red-500/50 focus-visible:border-red-500",
          className
        )}
        ref={ref}
        {...props}
      />
    )
  }
)
Input.displayName = "Input"

export { Input }
