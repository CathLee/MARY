"use client";

import React, { useState, useRef, useCallback } from "react";
import {
  Mic2,
  Sparkles,
  Play,
  Pause,
  Volume2,
  Download,
  RotateCcw,
  Wand2,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { VideoUploader } from "@/components/dubbing/VideoUploader";
import { TimelineSelector } from "@/components/dubbing/TimelineSelector";
import { ProgressTracker } from "@/components/dubbing/ProgressTracker";
import { uploadVideo, startDubbing, pollUntilComplete } from "@/lib/api";
import type {
  VideoInfo,
  TimeRange,
  ProcessStage,
  ProcessStatus,
} from "@/types";

export default function DubbingStudioPage() {
  // Video state
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [videoInfo, setVideoInfo] = useState<VideoInfo | null>(null);
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [videoDuration, setVideoDuration] = useState(30);
  const [isPlaying, setIsPlaying] = useState(false);
  const videoRef = useRef<HTMLVideoElement>(null);

  // Dubbing state
  const [timeRange, setTimeRange] = useState<TimeRange>({ start: 0, end: 3 });
  const [scriptText, setScriptText] = useState("");
  const [processStatus, setProcessStatus] = useState<ProcessStatus>({
    stage: "idle",
    progress: 0,
    message: "",
  });
  const [resultUrl, setResultUrl] = useState<string | null>(null);

  const stopPollingRef = useRef<(() => void) | null>(null);

  // Handle video file selection
  const handleFileSelect = useCallback((file: File) => {
    setVideoFile(file);
    const url = URL.createObjectURL(file);
    setVideoUrl(url);
    setResultUrl(null);
    setProcessStatus({ stage: "idle", progress: 0, message: "" });
  }, []);

  // Handle video metadata loaded
  const handleVideoLoaded = useCallback(() => {
    if (videoRef.current) {
      const dur = videoRef.current.duration;
      setVideoDuration(dur);
      setTimeRange({ start: 0, end: Math.min(3, dur) });
    }
  }, []);

  // Toggle video playback
  const togglePlay = useCallback(() => {
    if (!videoRef.current) return;
    if (isPlaying) {
      videoRef.current.pause();
    } else {
      videoRef.current.play();
    }
    setIsPlaying(!isPlaying);
  }, [isPlaying]);

  // Upload & start dubbing process
  const handleStartDubbing = useCallback(async () => {
    if (!videoFile || !scriptText.trim()) return;

    try {
      // Step 1: Upload video
      setProcessStatus({
        stage: "uploading",
        progress: 20,
        message: "正在上传视频...",
      });

      const info = await uploadVideo(videoFile);
      setVideoInfo(info);

      // Step 2: Start dubbing
      setProcessStatus({
        stage: "extracting",
        progress: 40,
        message: "正在提取音轨样本...",
      });

      const dubResult = await startDubbing(
        info.id,
        timeRange.start,
        timeRange.end,
        scriptText
      );

      // Step 3: Poll for progress
      setProcessStatus({
        stage: "cloning",
        progress: 60,
        message: "正在克隆音色并合成语音...",
      });

      stopPollingRef.current = pollUntilComplete(
        dubResult.taskId,
        (status) => {
          setProcessStatus({
            stage: status.stage,
            progress: status.progress,
            message: status.message,
          });

          if (status.status === "completed" && status.outputUrl) {
            setResultUrl(status.outputUrl);
          }
        }
      );
    } catch (err) {
      setProcessStatus({
        stage: "error",
        progress: 0,
        message: err instanceof Error ? err.message : "处理失败，请重试",
      });
    }
  }, [videoFile, scriptText, timeRange]);

  // Reset everything
  const handleReset = useCallback(() => {
    stopPollingRef.current?.();
    setVideoFile(null);
    setVideoInfo(null);
    if (videoUrl) URL.revokeObjectURL(videoUrl);
    setVideoUrl(null);
    setResultUrl(null);
    setScriptText("");
    setProcessStatus({ stage: "idle", progress: 0, message: "" });
    setIsPlaying(false);
  }, [videoUrl]);

  const isProcessing =
    processStatus.stage !== "idle" &&
    processStatus.stage !== "complete" &&
    processStatus.stage !== "error";

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <Mic2 className="h-5 w-5 text-primary" />
            <h1 className="text-lg font-bold">AI 视频配音秀</h1>
            <span className="rounded-full bg-primary/20 px-2 py-0.5 text-[10px] font-medium text-primary">
              Qwen3-TTS
            </span>
          </div>
          {videoUrl && (
            <Button variant="ghost" size="sm" onClick={handleReset}>
              <RotateCcw className="mr-1 h-3 w-3" />
              重新开始
            </Button>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl p-4">
        {/* Upload state */}
        {!videoUrl && (
          <div className="flex min-h-[70vh] items-center justify-center">
            <div className="w-full max-w-2xl space-y-6">
              <div className="text-center space-y-2">
                <h2 className="text-3xl font-bold">
                  <Sparkles className="mr-2 inline h-7 w-7 text-primary" />
                  AI 视频配音秀
                </h2>
                <p className="text-muted-foreground">
                  上传视频，选择角色音色片段，输入新台词，一键生成 AI 配音视频
                </p>
              </div>
              <VideoUploader onFileSelect={handleFileSelect} />
            </div>
          </div>
        )}

        {/* Studio workspace */}
        {videoUrl && (
          <div className="mt-4 grid gap-6 lg:grid-cols-5">
            {/* Left: Video Preview - 3 cols */}
            <div className="space-y-4 lg:col-span-3">
              {/* Original Video */}
              <div className="overflow-hidden rounded-xl border border-border bg-card">
                <div className="flex items-center justify-between border-b border-border px-4 py-2">
                  <span className="text-sm font-medium">
                    {resultUrl ? "配音结果" : "原始视频"}
                  </span>
                  <div className="flex items-center gap-1">
                    <Volume2 className="h-3 w-3 text-muted-foreground" />
                  </div>
                </div>
                <div className="relative aspect-video bg-black">
                  <video
                    ref={videoRef}
                    src={resultUrl || videoUrl}
                    className="h-full w-full object-contain"
                    onLoadedMetadata={handleVideoLoaded}
                    onPlay={() => setIsPlaying(true)}
                    onPause={() => setIsPlaying(false)}
                    onEnded={() => setIsPlaying(false)}
                    controls={false}
                  />
                  {/* Play overlay */}
                  <button
                    onClick={togglePlay}
                    className="absolute inset-0 flex items-center justify-center bg-black/20 opacity-0 hover:opacity-100 transition-opacity"
                  >
                    {isPlaying ? (
                      <Pause className="h-12 w-12 text-white drop-shadow-lg" />
                    ) : (
                      <Play className="h-12 w-12 text-white drop-shadow-lg" />
                    )}
                  </button>
                </div>
                {/* Video controls */}
                <div className="flex items-center gap-2 px-4 py-2">
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8"
                    onClick={togglePlay}
                  >
                    {isPlaying ? (
                      <Pause className="h-4 w-4" />
                    ) : (
                      <Play className="h-4 w-4" />
                    )}
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    {videoFile?.name}
                  </span>
                  {resultUrl && (
                    <a
                      href={resultUrl}
                      download
                      className="ml-auto"
                    >
                      <Button variant="outline" size="sm">
                        <Download className="mr-1 h-3 w-3" />
                        下载
                      </Button>
                    </a>
                  )}
                </div>
              </div>

              {/* Progress Tracker */}
              {processStatus.stage !== "idle" && (
                <ProgressTracker
                  stage={processStatus.stage}
                  progress={processStatus.progress}
                  message={processStatus.message}
                />
              )}
            </div>

            {/* Right: Dubbing Console - 2 cols */}
            <div className="space-y-4 lg:col-span-2">
              {/* Timeline Selector */}
              <div className="rounded-xl border border-border bg-card p-4">
                <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold">
                  <Mic2 className="h-4 w-4 text-primary" />
                  音色采样
                </h3>
                <TimelineSelector
                  duration={videoDuration}
                  value={timeRange}
                  onChange={setTimeRange}
                  label="目标角色"
                />
              </div>

              {/* Script Input */}
              <div className="rounded-xl border border-border bg-card p-4">
                <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold">
                  <Wand2 className="h-4 w-4 text-primary" />
                  新台词
                </h3>
                <textarea
                  value={scriptText}
                  onChange={(e) => setScriptText(e.target.value)}
                  placeholder="请输入你想让角色说的新台词..."
                  className="min-h-[160px] w-full resize-none rounded-lg border border-border bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                  disabled={isProcessing}
                />
                <div className="mt-2 flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">
                    {scriptText.length} 字
                  </span>
                  <span className="text-xs text-muted-foreground">
                    建议 10-200 字
                  </span>
                </div>
              </div>

              {/* Action Button */}
              <Button
                className="w-full h-12 text-base font-semibold"
                size="lg"
                disabled={!scriptText.trim() || isProcessing}
                onClick={handleStartDubbing}
              >
                {isProcessing ? (
                  <>
                    <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                    处理中...
                  </>
                ) : (
                  <>
                    <Sparkles className="mr-2 h-5 w-5" />
                    立即生成配音视频
                  </>
                )}
              </Button>

              {/* Tips */}
              <div className="rounded-lg bg-secondary/50 px-4 py-3 text-xs text-muted-foreground space-y-1">
                <p className="font-medium text-foreground">使用提示：</p>
                <p>1. 在时间轴上选择角色说话的 1-30 秒片段作为音色样本</p>
                <p>2. 输入你想让角色说的新台词</p>
                <p>3. 点击「立即生成」，系统将克隆音色并合成新视频</p>
                <p>4. Qwen3-TTS 即时克隆，无需漫长训练</p>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
