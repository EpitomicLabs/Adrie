import type { ReactNode } from "react"
import { Radio } from "@base-ui/react/radio"
import { RadioGroup } from "@base-ui/react/radio-group"

import { cn } from "@/lib/utils"

/** One choice out of a few, in the look of the tabs list. It is a radio group: arrow keys move it. */
export function Segmented<T extends string>({ items, value, onValueChange, disabled, "aria-busy": busy, className, "aria-label": label }: {
  items: { value: T; label: ReactNode }[]
  value: T
  onValueChange: (value: T) => void
  disabled?: boolean
  "aria-busy"?: boolean
  className?: string
  "aria-label": string
}) {
  return (
    <RadioGroup<T>
      aria-label={label}
      aria-busy={busy || undefined}
      value={value}
      onValueChange={onValueChange}
      disabled={disabled}
      data-slot="segmented"
      className={cn("flex w-fit max-w-full flex-wrap gap-0.5 rounded-lg bg-muted p-[3px] data-disabled:opacity-50", className)}
    >
      {items.map((item) => (
        <Radio.Root<T>
          key={item.value}
          value={item.value}
          className="inline-flex min-h-[26px] cursor-default items-center justify-center rounded-md border border-transparent px-2 text-sm font-medium whitespace-nowrap text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:outline-copper data-checked:border-border data-checked:bg-ink/10 data-checked:text-foreground data-disabled:cursor-not-allowed pointer-coarse:min-h-11 pointer-coarse:px-3"
        >
          {item.label}
        </Radio.Root>
      ))}
    </RadioGroup>
  )
}
