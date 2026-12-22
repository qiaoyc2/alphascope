"use client";

import type { ComponentProps } from "react";
import { Dialog as Primitive } from "radix-ui";
import { X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const Dialog = Primitive.Root;
export const DialogTrigger = Primitive.Trigger;
export const DialogClose = Primitive.Close;
export const DialogTitle = Primitive.Title;
export const DialogDescription = Primitive.Description;

export function DialogContent({ children, className, ...props }: ComponentProps<typeof Primitive.Content>) {
  return <Primitive.Portal>
    <Primitive.Overlay className="fixed inset-0 z-40 bg-black/70" />
    <Primitive.Content className={cn(
      "fixed top-1/2 left-1/2 z-50 max-h-[90dvh] w-[min(92vw,440px)] -translate-x-1/2 -translate-y-1/2 overflow-auto rounded-xl border border-border bg-surface p-6 shadow-2xl",
      className,
    )} {...props}>
      {children}
      <Primitive.Close asChild><Button type="button" variant="ghost" size="icon" className="absolute top-2 right-2" aria-label="Close dialog"><X /></Button></Primitive.Close>
    </Primitive.Content>
  </Primitive.Portal>;
}
