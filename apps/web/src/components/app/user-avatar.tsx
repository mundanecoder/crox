import Image from "next/image";

import { cn } from "@/lib/utils";

const sizeClasses = {
  sm: "size-7 rounded-md text-[10px]",
  md: "size-9 rounded-lg text-xs",
  lg: "size-16 rounded-xl text-lg",
  xl: "size-20 rounded-2xl text-2xl",
};

export function UserAvatar({
  imageUrl,
  name,
  className,
  size = "md",
}: {
  imageUrl?: string | null;
  name?: string | null;
  className?: string;
  size?: keyof typeof sizeClasses;
}) {
  const label = name?.trim() || "Croxz user";
  const initials = label
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <span
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden bg-brand text-center font-black text-primary-foreground",
        sizeClasses[size],
        className,
      )}
    >
      {imageUrl ? (
        <Image
          src={imageUrl}
          alt={label}
          fill
          sizes="80px"
          className="object-cover"
          referrerPolicy="no-referrer"
        />
      ) : (
        initials || "C"
      )}
    </span>
  );
}
