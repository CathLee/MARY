"use client";

import React from "react";
import { Progress } from "@/components/ui/progress";
import {
  Upload,
  AudioLines,
  Mic2,
  Film,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { ProcessStage } from "@/types";

interface ProgressTrackerProps {
  stage: ProcessStage;
  progress: number;
  message: string;
}

const stages: {
  key: ProcessStage;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  { key: "uploading", label: "视频上传", icon: Upload },
  { key: "extracting", label: "音轨提取", icon: AudioLines },
  { key: "cloning", label: "语音克隆", icon: Mic2 },
  { key: "synthesizing", label: "视频合成", icon: Film },
  { key: "complete", label: "完成", icon: CheckCircle2 },
];

function getStageIndex(stage: ProcessStage): number {
  const idx = stages.findIndex((s) => s.key === stage);
  return idx === -1 ? -1 : idx;
}

export function ProgressTracker({
  stage,
  progress,
  message,
}: ProgressTrackerProps) {
  if (stage === "idle") return null;

  const currentIdx = getStageIndex(stage);
  const isError = stage === "error";

  return (
    <div className="space-y-4 rounded-lg border border-border bg-card p-4">
      {/* Stage indicators */}
      <div className="flex items-center justify-between">
        {stages.map((s, idx) => {
          const Icon = s.icon;
          const isActive = idx === currentIdx;
          const isCompleted = currentIdx > idx;
          const isFailed = isError && idx === currentIdx;

          return (
            <React.Fragment key={s.key}>
              <div className="flex flex-col items-center gap-1.5">
                <div
                  className={cn(
                    "flex h-9 w-9 items-center justify-center rounded-full border-2 transition-all duration-300",
                    isCompleted &&
                      "border-green-500 bg-green-500/20 text-green-400",
                    isActive &&
                      !isFailed &&
                      "border-primary bg-primary/20 text-primary animate-pulse",
                    isFailed &&
                      "border-red-500 bg-red-500/20 text-red-400",
                    !isActive &&
                      !isCompleted &&
                      !isFailed &&
                      "border-muted text-muted-foreground"
                  )}
                >
                  {isActive && !isCompleted && !isFailed ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : isFailed ? (
                    <AlertCircle className="h-4 w-4" />
                  ) : (
                    <Icon className="h-4 w-4" />
                  )}
                </div>
                <span
                  className={cn(
                    "text-[10px] font-medium",
                    isActive || isCompleted
                      ? "text-foreground"
                      : "text-muted-foreground"
                  )}
                >
                  {s.label}
                </span>
              </div>
              {idx < stages.length - 1 && (
                <div
                  className={cn(
                    "mb-5 h-0.5 flex-1 mx-1 rounded-full transition-all duration-500",
                    isCompleted ? "bg-green-500" : "bg-muted"
                  )}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>

      {/* Progress bar */}
      <Progress value={progress} className="h-1.5" />

      {/* Status message */}
      <p
        className={cn(
          "text-center text-sm",
          isError ? "text-red-400" : "text-muted-foreground"
        )}
      >
        {message}
      </p>
    </div>
  );
}
