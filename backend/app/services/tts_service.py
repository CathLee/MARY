"""Qwen3-TTS 语音服务 - 语音克隆与合成

基于阿里云百炼平台 Qwen3-TTS 模型，通过 HTTP REST API 调用。
API 文档: https://help.aliyun.com/zh/model-studio/qwen-tts
"""

import base64
import os
import pathlib
import uuid
from pathlib import Path

import requests

# 阿里云百炼平台 API 端点
BAILIAN_API_BASE = "https://dashscope.aliyuncs.com/api/v1"

# 声音复刻（注册音色）端点
VOICE_ENROLLMENT_URL = f"{BAILIAN_API_BASE}/services/audio/tts/customization"

# Qwen-TTS 语音合成端点
TTS_GENERATION_URL = f"{BAILIAN_API_BASE}/services/aigc/multimodal-generation/generation"


class QwenTTSService:
    """
    基于阿里云百炼平台 Qwen3-TTS 的语音克隆服务。

    使用 Qwen3-TTS-VC（Voice Cloning）模式：
    - 上传 10-20 秒的参考音频样本
    - 通过 REST API 注册自定义音色
    - 使用克隆后的音色合成目标文本

    API Key 从环境变量 QWEN_API_KEY 读取。
    """

    # 声音复刻专用模型（复刻和合成必须使用同一模型）
    VOICE_CLONE_MODEL = "qwen3-tts-vc-2026-01-22"
    # 通用 TTS 模型（预置音色）
    SIMPLE_TTS_MODEL = "qwen3-tts-flash"
    # 声音注册固定模型名
    ENROLLMENT_MODEL = "qwen-voice-enrollment"

    def __init__(self):
        self.api_key = os.getenv("QWEN_API_KEY", "")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def synthesize_with_voice_clone(
        self,
        sample_audio_path: str,
        target_text: str,
        output_path: str,
    ) -> str:
        """
        使用参考音频进行音色克隆并合成目标文本。

        Args:
            sample_audio_path: 参考音频文件路径（10-20秒，用于音色克隆）
            target_text: 要合成的目标文本
            output_path: 输出音频文件路径

        Returns:
            合成音频的文件路径
        """
        if not self.api_key:
            raise RuntimeError(
                "未配置 QWEN_API_KEY，请在 .env 文件中设置"
            )

        if not os.path.exists(sample_audio_path):
            raise FileNotFoundError(f"参考音频文件不存在: {sample_audio_path}")

        # Step 1: 注册（克隆）音色
        voice_id = self._register_voice(sample_audio_path)

        # Step 2: 使用克隆音色合成目标文本
        audio_data = self._synthesize(
            text=target_text,
            voice=voice_id,
            model=self.VOICE_CLONE_MODEL,
        )

        # Step 3: 保存音频文件
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(audio_data)

        return output_path

    def _register_voice(self, sample_audio_path: str) -> str:
        """
        使用参考音频在 Qwen3-TTS 中注册（克隆）音色。

        通过 REST API 上传 Base64 编码的音频数据，
        返回可用于后续合成的 voice 参数。

        参考文档: https://help.aliyun.com/zh/model-studio/qwen-tts-voice-cloning

        Args:
            sample_audio_path: 参考音频路径

        Returns:
            注册后的 voice 参数值
        """
        file_path = pathlib.Path(sample_audio_path)
        base64_str = base64.b64encode(file_path.read_bytes()).decode()

        # 根据文件扩展名确定 MIME 类型
        ext = file_path.suffix.lower()
        mime_map = {
            ".wav": "audio/wav",
            ".mp3": "audio/mpeg",
            ".m4a": "audio/mp4",
            ".flac": "audio/flac",
        }
        mime_type = mime_map.get(ext, "audio/wav")
        data_uri = f"data:{mime_type};base64,{base64_str}"

        # preferred_name 是必填参数，使用随机名称
        preferred_name = f"voice_{uuid.uuid4().hex[:8]}"

        payload = {
            "model": self.ENROLLMENT_MODEL,
            "input": {
                "action": "create",
                "target_model": self.VOICE_CLONE_MODEL,
                "preferred_name": preferred_name,
                "audio": {"data": data_uri},
            },
        }

        resp = requests.post(
            VOICE_ENROLLMENT_URL,
            json=payload,
            headers=self._headers(),
            timeout=60,
        )

        if resp.status_code != 200:
            raise RuntimeError(
                f"声音复刻注册失败 (HTTP {resp.status_code}): {resp.text}"
            )

        result = resp.json()
        voice_id = result.get("output", {}).get("voice", "")
        if not voice_id:
            raise RuntimeError(f"声音复刻未返回有效 voice: {result}")

        return voice_id

    def _synthesize(self, text: str, voice: str, model: str) -> bytes:
        """
        调用 Qwen-TTS HTTP REST API 合成语音（非流式）。

        参考文档: https://help.aliyun.com/zh/model-studio/qwen-tts

        POST /api/v1/services/aigc/multimodal-generation/generation

        Args:
            text: 要合成的文本（最长 600 字符）
            voice: 音色标识（克隆音色 ID 或预置音色名如 Cherry）
            model: TTS 模型名称

        Returns:
            音频数据 bytes (WAV 格式)
        """
        payload = {
            "model": model,
            "input": {
                "text": text,
                "voice": voice,
            },
        }

        resp = requests.post(
            TTS_GENERATION_URL,
            json=payload,
            headers=self._headers(),
            timeout=120,
        )

        if resp.status_code != 200:
            raise RuntimeError(
                f"语音合成失败 (HTTP {resp.status_code}): {resp.text}"
            )

        result = resp.json()

        # 非流式返回：response.output.audio.url 包含 24 小时有效的音频下载链接
        output = result.get("output", {})
        audio_info = output.get("audio", {})

        # 尝试音频 URL（官方文档标准返回格式）
        audio_url = audio_info.get("url", "")
        if audio_url:
            audio_resp = requests.get(audio_url, timeout=60)
            audio_resp.raise_for_status()
            return audio_resp.content

        # 备用：base64 编码的音频数据
        audio_data_b64 = audio_info.get("data", "")
        if audio_data_b64:
            # 移除可能的 data URI 前缀
            if "," in audio_data_b64:
                audio_data_b64 = audio_data_b64.split(",", 1)[1]
            return base64.b64decode(audio_data_b64)

        raise RuntimeError(f"语音合成返回空数据: {result}")

    def synthesize_simple(self, text: str, voice: str = "Cherry") -> bytes:
        """
        简单 TTS 合成（不使用音色克隆，使用预置音色）。

        Qwen3-TTS 预置音色: Cherry, Serena, Ethan 等

        Args:
            text: 要合成的文本
            voice: 预置音色名称

        Returns:
            音频数据 bytes
        """
        return self._synthesize(
            text=text,
            voice=voice,
            model=self.SIMPLE_TTS_MODEL,
        )
