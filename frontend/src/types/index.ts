export interface VideoInfo {
  id: string;
  filename: string;
  duration: number;
  url: string;
}

export interface TimeRange {
  start: number;
  end: number;
}

export interface CharacterSample {
  label: string;
  timeRange: TimeRange;
  color: string;
}

export type ProcessStage =
  | "idle"
  | "uploading"
  | "extracting"
  | "cloning"
  | "synthesizing"
  | "complete"
  | "error";

export interface ProcessStatus {
  stage: ProcessStage;
  progress: number;
  message: string;
}

export interface DubRequest {
  videoId: string;
  startTime: number;
  endTime: number;
  text: string;
}

export interface DubResponse {
  taskId: string;
  status: string;
  outputUrl?: string;
  message?: string;
}

export interface TaskStatus {
  taskId: string;
  status: "pending" | "processing" | "completed" | "failed";
  stage: ProcessStage;
  progress: number;
  message: string;
  outputUrl?: string;
}
