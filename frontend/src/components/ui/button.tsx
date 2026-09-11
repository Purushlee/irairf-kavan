import * as React from "react"
import { Slot } from "@radix-ui/react-slot"
import { Loader2 } from "lucide-react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        default:
          "bg-[#111821] border border-slate-900/60 shadow-neu-button text-amber-500 hover:text-amber-400 hover:bg-[#0b0f14] hover:shadow-neu-pressed active:shadow-neu-inset active:translate-y-[0px] hover:translate-y-[-1px]",
        destructive:
          "bg-red-950/20 text-red-500 border border-red-900/20 hover:bg-red-950/40 hover:text-red-400 shadow-sm",
        outline:
          "border border-slate-900/60 bg-[#0B0F14] shadow-neu-inset hover:bg-[#111821] hover:shadow-neu-button text-slate-300 hover:text-slate-100 hover:translate-y-[-1px]",
        secondary:
          "bg-[#111821] border border-slate-900/60 shadow-neu-button text-slate-300 hover:bg-[#0b0f14] hover:shadow-neu-pressed active:shadow-neu-inset hover:translate-y-[-1px]",
        ghost: "hover:bg-[#111821] hover:text-slate-100",
        link: "text-amber-500 underline-offset-4 hover:underline",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-8 rounded-lg px-3 text-xs",
        lg: "h-12 rounded-xl px-8",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
  isLoading?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, isLoading = false, children, ...props }, ref) => {
    const Comp = asChild ? Slot : "button"
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        disabled={isLoading || props.disabled}
        {...props}
      >
        {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
        {children}
      </Comp>
    )
  }
)
Button.displayName = "Button"

export { Button, buttonVariants }
