import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full text-sm font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#36D6E7]/70 focus-visible:ring-offset-2 focus-visible:ring-offset-[#080A0F] disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
  {
    variants: {
      variant: {
        default:
          "bg-[#F5F5F7] text-[#080A0F] hover:bg-white shadow-[0_0_25px_rgba(245,245,247,0.16)]",
        cyan:
          "bg-[#36D6E7] text-[#080A0F] font-semibold hover:bg-[#5ce1ef] shadow-[0_0_28px_rgba(54,214,231,0.28)]",
        glass:
          "bg-[#151B26]/70 text-[#F5F5F7] border border-white/12 hover:bg-[#151B26] hover:border-white/25 backdrop-blur-xl",
        ghost:
          "text-[#F5F5F7]/80 hover:text-[#F5F5F7] hover:bg-white/6",
      },
      size: {
        default: "h-11 px-6",
        sm: "h-9 px-4 text-xs",
        lg: "h-12 px-8 text-base",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  ),
);
Button.displayName = "Button";
