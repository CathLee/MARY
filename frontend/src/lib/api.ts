import type { VideoInfo, DubResponse, TaskStatus } from "@/types";

const API_BASE = "/api";

export async function uploadVideo(file: File): Promise<VideoInfo> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/process_video`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "上传失败" }));
    throw new Error(err.detail || "视频上传失败");
  }

  return res.json();
}

export async function startDubbing(
  videoId: string,
  startTime: number,
  endTime: number,
  text: string
): Promise<DubResponse> {
  const res = await fetch(`${API_BASE}/clone_and_dub`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      video_id: videoId,
      start_time: startTime,
      end_time: endTime,
      text,
    }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "配音失败" }));
    throw new Error(err.detail || "配音请求失败");
  }

  return res.json();
}

export async function pollTaskStatus(taskId: string): Promise<TaskStatus> {
  const res = await fetch(`${API_BASE}/task_status/${taskId}`);

  if (!res.ok) {
    throw new Error("获取任务状态失败");
  }

  return res.json();
}

export function pollUntilComplete(
  taskId: string,
  onUpdate: (status: TaskStatus) => void,
  interval = 2000
): () => void {
  let stopped = false;

  const poll = async () => {
    while (!stopped) {
      try {
        const status = await pollTaskStatus(taskId);
        onUpdate(status);

        if (status.status === "completed" || status.status === "failed") {
          break;
        }
      } catch {
        onUpdate({
          taskId,
          status: "failed",
          stage: "error",
          progress: 0,
          message: "轮询失败，请检查网络连接",
        });
        break;
      }

      await new Promise((resolve) => setTimeout(resolve, interval));
    }
  };

  poll();

  return () => {
    stopped = true;
  };
}
