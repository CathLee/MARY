"""AI 视频配音秀 - FastAPI 后端服务"""

import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from app.services.tts_service import QwenTTSService
from app.utils.video_editor import VideoEditor

load_dotenv()

# Storage paths
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

# In-memory task store (production: use Redis/DB)
tasks: Dict[str, dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    yield


app = FastAPI(
    title="AI 视频配音秀",
    description="基于 Qwen3-TTS 的 AI 视频配音 API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve output files
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


# ---------- Request / Response Models ----------


class CloneAndDubRequest(BaseModel):
    video_id: str
    start_time: float
    end_time: float
    text: str


class VideoInfoResponse(BaseModel):
    id: str
    filename: str
    duration: float
    url: str


class DubResponse(BaseModel):
    taskId: str
    status: str
    message: str


class TaskStatusResponse(BaseModel):
    taskId: str
    status: str  # pending | processing | completed | failed
    stage: str
    progress: int
    message: str
    outputUrl: Optional[str] = None


# ---------- API Endpoints ----------


@app.post("/api/process_video", response_model=VideoInfoResponse)
async def process_video(file: UploadFile = File(...)):
    """接收并处理上传的视频文件"""
    if not file.content_type or not file.content_type.startswith("video/"):
        raise HTTPException(status_code=400, detail="请上传有效的视频文件")

    video_id = str(uuid.uuid4())
    ext = os.path.splitext(file.filename or "video.mp4")[1]
    save_path = os.path.join(UPLOAD_DIR, f"{video_id}{ext}")

    # Save uploaded file
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)

    # Get video duration via FFmpeg
    duration = VideoEditor.get_duration(save_path)

    return VideoInfoResponse(
        id=video_id,
        filename=file.filename or "video.mp4",
        duration=duration,
        url=f"/outputs/{video_id}{ext}",
    )


@app.post("/api/clone_and_dub", response_model=DubResponse)
async def clone_and_dub(req: CloneAndDubRequest):
    """
    核心配音接口:
    1. 从视频中提取指定时间段的音频样本（用于音色克隆）
    2. 调用通义千问 CosyVoice API 进行语音克隆合成
    3. 使用 FFmpeg 将合成音频替换回原视频
    """
    # Validate
    video_files = [
        f
        for f in os.listdir(UPLOAD_DIR)
        if f.startswith(req.video_id)
    ]
    if not video_files:
        raise HTTPException(status_code=404, detail="视频文件未找到")

    video_path = os.path.join(UPLOAD_DIR, video_files[0])
    task_id = str(uuid.uuid4())

    # Initialize task status
    tasks[task_id] = {
        "status": "processing",
        "stage": "extracting",
        "progress": 20,
        "message": "正在提取音频样本...",
        "outputUrl": None,
    }

    # Run processing in background (simplified: synchronous for skeleton)
    import asyncio
    asyncio.create_task(
        _process_dubbing(task_id, video_path, req.start_time, req.end_time, req.text)
    )

    return DubResponse(
        taskId=task_id,
        status="processing",
        message="配音任务已开始处理",
    )


async def _process_dubbing(
    task_id: str,
    video_path: str,
    start_time: float,
    end_time: float,
    text: str,
):
    """后台处理配音任务的完整流程"""
    import asyncio

    try:
        # Step 1: Extract audio sample for voice cloning
        tasks[task_id].update(
            stage="extracting", progress=30, message="正在提取音色样本..."
        )

        sample_audio_path = os.path.join(
            UPLOAD_DIR, f"{task_id}_sample.wav"
        )
        VideoEditor.extract_audio_segment(
            video_path, sample_audio_path, start_time, end_time
        )

        await asyncio.sleep(0.5)  # Simulate processing time

        # Step 2: Call Qwen CosyVoice API for voice cloning + TTS
        tasks[task_id].update(
            stage="cloning", progress=50, message="正在克隆音色并合成语音..."
        )

        tts_service = QwenTTSService()
        synthesized_audio_path = os.path.join(
            OUTPUT_DIR, f"{task_id}_dubbed.wav"
        )
        tts_service.synthesize_with_voice_clone(
            sample_audio_path=sample_audio_path,
            target_text=text,
            output_path=synthesized_audio_path,
        )

        await asyncio.sleep(0.5)

        # Step 3: Replace audio track in video
        tasks[task_id].update(
            stage="synthesizing", progress=80, message="正在合成最终视频..."
        )

        output_video_path = os.path.join(
            OUTPUT_DIR, f"{task_id}_output.mp4"
        )
        VideoEditor.replace_audio(
            video_path, synthesized_audio_path, output_video_path
        )

        # Done
        tasks[task_id].update(
            status="completed",
            stage="complete",
            progress=100,
            message="配音视频生成完成！",
            outputUrl=f"/outputs/{task_id}_output.mp4",
        )

    except Exception as e:
        tasks[task_id].update(
            status="failed",
            stage="error",
            progress=0,
            message=f"处理失败: {str(e)}",
        )


@app.get("/api/task_status/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """轮询获取配音任务状态"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务未找到")

    task = tasks[task_id]
    return TaskStatusResponse(
        taskId=task_id,
        status=task["status"],
        stage=task["stage"],
        progress=task["progress"],
        message=task["message"],
        outputUrl=task.get("outputUrl"),
    )


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "AI 视频配音秀"}
