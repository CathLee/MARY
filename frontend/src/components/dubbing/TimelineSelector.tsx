"use client";

import React, { useCallback } from "react";
import { Slider } from "@/components/ui/slider";
import { formatTime } from "@/lib/utils";
import { Scissors, User, Users } from "lucide-react";
import type { TimeRange } from "@/types";

interface TimelineSelectorProps {
  duration: number;
  value: TimeRange;
  onChange: (range: TimeRange) => void;
  label?: string;
}

export function TimelineSelector({
  duration,
  value,
  onChange,
  label = "角色",
}: TimelineSelectorProps) {
  const handleChange = useCallback(
    (vals: number[]) => {
      const start = vals[0];
      let end = vals[1];
      // Clamp to max 30 seconds for voice cloning sample
      if (end - start > 30) {
        end = start + 30;
      }
      if (end - start < 1) {
        end = start + 1;
      }
      onChange({ start, end });
    },
    [onChange]
  );

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Scissors className="h-4 w-4 text-primary" />
          <span>选择 {label} 说话片段</span>
        </div>
        <span className="text-xs text-muted-foreground">
          建议 1-30 秒（用于音色克隆）
        </span>
      </div>

      <Slider
        min={0}
        max={Math.floor(duration)}
        step={0.1}
        value={[value.start, value.end]}
        onValueChange={handleChange}
        className="py-2"
      />

      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{formatTime(value.start)}</span>
        <span className="rounded bg-primary/20 px-2 py-0.5 text-primary">
          片段时长: {(value.end - value.start).toFixed(1)}s
        </span>
        <span>{formatTime(value.end)}</span>
      </div>

      {/* Visual timeline bar */}
      <div className="relative h-8 w-full overflow-hidden rounded bg-secondary">
        {/* Full duration bar */}
        <div className="absolute inset-0 flex items-center px-2">
          <div className="h-1 w-full rounded-full bg-muted" />
        </div>
        {/* Selected range highlight */}
        <div
          className="absolute top-0 h-full rounded bg-primary/20 border border-primary/40"
          style={{
            left: `${(value.start / duration) * 100}%`,
            width: `${((value.end - value.start) / duration) * 100}%`,
          }}
        >
          <div className="flex h-full items-center justify-center">
            <span className="text-[10px] font-medium text-primary">
              克隆样本
            </span>
          </div>
        </div>
      </div>

      {/* Quick presets */}
      <div className="flex gap-2">
        <button
          onClick={() => onChange({ start: 0, end: Math.min(3, duration) })}
          className="flex items-center gap-1 rounded-md border border-border px-3 py-1.5 text-xs hover:bg-secondary transition-colors"
        >
          <User className="h-3 w-3" />
          开头 3s
        </button>
        <button
          onClick={() => {
            const mid = duration / 2;
            onChange({
              start: Math.max(0, mid - 1.5),
              end: Math.min(duration, mid + 1.5),
            });
          }}
          className="flex items-center gap-1 rounded-md border border-border px-3 py-1.5 text-xs hover:bg-secondary transition-colors"
        >
          <Users className="h-3 w-3" />
          中间 3s
        </button>
      </div>
    </div>
  );
}
