"use client";

import Link from "next/link";
import { cn } from "@/lib/utils";

export type LogoVariant = "horizontal" | "vertical" | "icon";
export type LogoSize = "small" | "medium" | "large" | "proportional";

interface LogoProps {
  variant?: LogoVariant;
  size?: LogoSize;
  className?: string;
  clickable?: boolean;
  href?: string;
  showText?: boolean; // new
  textLayout?: "vertical" | "horizontal"; // new
  textAlign?: "center" | "left"; // new
}

const sizeConfig = {
  small: {
    horizontal: { width: 140, height: 38 },
    vertical: { width: 80, height: 80 },
    icon: { width: 32, height: 32 }
  },
  medium: {
    horizontal: { width: 200, height: 54 },
    vertical: { width: 120, height: 120 },
    icon: { width: 48, height: 48 }
  },
  large: {
    horizontal: { width: 280, height: 75 },
    vertical: { width: 160, height: 160 },
    icon: { width: 64, height: 64 }
  },
  proportional: { width: 50, height: 40 } // updated for 40px height
};

const Logo = ({
  variant = "horizontal",
  size = "medium",
  className,
  clickable = true,
  href = "/dashboard",
  showText = false,
  textLayout = "horizontal",
  textAlign = "left"
}: LogoProps) => {
  // Use proportional size for sidebar/login
  const { width, height } = size === "proportional" ? sizeConfig.proportional : sizeConfig[size][variant];
  // Temporary fallback while logo images are being created
  const imageElement = (
    <div
      className={cn(
        "flex items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold",
        clickable && "transition-opacity hover:opacity-80",
        className
      )}
      style={{ width: `${width}px`, height: `${height}px`, fontSize: variant === "icon" ? "12px" : "16px" }}
      aria-label="DataTrack KMRL Logo"
    >
      {variant === "icon" ? "DT" : "DataTrack"}
    </div>
  );

  // Add text layout
  if (showText) {
    return (
      <div
        className={cn(
          textLayout === "vertical"
            ? `flex flex-col items-${textAlign} justify-center gap-1`
            : `flex items-center gap-2`,
          "w-fit"
        )}
      >
        {imageElement}
        <div className={cn(textLayout === "vertical" ? `mt-2` : "")}>
          <div className={cn(
            "font-bold text-lg md:text-xl",
            textAlign === "center" ? "text-center" : "text-left"
          )}>
            DataTrack
          </div>
          <div className={cn(
            "text-xs text-muted-foreground font-medium",
            textAlign === "center" ? "text-center" : "text-left"
          )}>
            KMRL
          </div>
        </div>
      </div>
    );
  }

  if (clickable) {
    return (
      <Link href={href} className="inline-block">
        {imageElement}
      </Link>
    );
  }

  return imageElement;
};

export { Logo };
