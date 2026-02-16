"""通义千问 CosyVoice TTS 服务 - 语音克隆与合成"""

import os
from pathlib import Path

import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer


class QwenTTSService:
    """
    基于阿里云 DashScope CosyVoice 的语音克隆服务。

    使用 CosyVoice 的 speech_copy（音色复刻）模式：
    - 上传 1-3 秒的参考音频样本
    - 即时克隆音色，无需训练
    - 使用克隆后的音色合成目标文本
    """

    def __init__(self):
        self.api_key = os.getenv("DASHSCOPE_API_KEY", "")
        if self.api_key:
            dashscope.api_key = self.api_key

        # CosyVoice model for voice cloning
        self.model = "cosyvoice-v1"

    def synthesize_with_voice_clone(
        self,
        sample_audio_path: str,
        target_text: str,
        output_path: str,
    ) -> str:
        """
        使用参考音频进行音色克隆并合成目标文本。

        Args:
            sample_audio_path: 参考音频文件路径（1-5秒，用于音色克隆）
            target_text: 要合成的目标文本
            output_path: 输出音频文件路径

        Returns:
            合成音频的文件路径
        """
        if not self.api_key:
            raise RuntimeError(
                "未配置 DASHSCOPE_API_KEY，请在 .env 文件中设置"
            )

        # Validate sample audio exists
        if not os.path.exists(sample_audio_path):
            raise FileNotFoundError(f"参考音频文件不存在: {sample_audio_path}")

        # ---- 调用 DashScope CosyVoice API ----
        # 使用 speech_copy 模式进行即时音色克隆
        #
        # CosyVoice API 调用流程:
        # 1. 上传参考音频注册音色
        # 2. 使用注册的音色合成目标文本

        # Step 1: Register voice from sample audio
        # 使用文件 URL 或本地文件上传
        voice_id = self._register_voice(sample_audio_path)

        # Step 2: Synthesize speech with cloned voice
        synthesizer = SpeechSynthesizer(
            model=self.model,
            voice=voice_id,
        )

        # Call the synthesis API
        audio_data = synthesizer.call(target_text)

        # Save the synthesized audio
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        if hasattr(audio_data, "get_audio_data"):
            raw_audio = audio_data.get_audio_data()
        else:
            raw_audio = audio_data

        if raw_audio:
            with open(output_path, "wb") as f:
                f.write(raw_audio)
        else:
            raise RuntimeError("语音合成返回空数据，请检查 API 配置")

        return output_path

    def _register_voice(self, sample_audio_path: str) -> str:
        """
        使用参考音频在 CosyVoice 中注册（克隆）音色。

        CosyVoice 支持 'instant voice cloning'（即时音色克隆），
        只需 1-3 秒的参考音频即可完成音色注册。

        Args:
            sample_audio_path: 参考音频路径

        Returns:
            注册后的 voice_id，用于后续合成
        """
        # 使用 DashScope voice enrollment API
        # 参考文档: https://help.aliyun.com/document_detail/2712195.html
        from dashscope.audio.tts_v2 import VoiceEnrollmentService

        enrollment = VoiceEnrollmentService()

        # Upload the sample audio for voice cloning
        result = enrollment.call(
            audio_file=sample_audio_path,
            target_model=self.model,
        )

        if result and hasattr(result, "output") and result.output:
            voice_id = result.output.get("voice_id", "")
            if voice_id:
                return voice_id

        # Fallback: use the 'refer' mode with inline audio
        # This mode passes the reference audio directly during synthesis
        return f"file://{os.path.abspath(sample_audio_path)}"

    def synthesize_simple(self, text: str, voice: str = "longxiaochun") -> bytes:
        """
        简单 TTS 合成（不使用音色克隆，使用预置音色）。

        Args:
            text: 要合成的文本
            voice: 预置音色名称

        Returns:
            音频数据 bytes
        """
        synthesizer = SpeechSynthesizer(
            model=self.model,
            voice=voice,
        )

        audio_data = synthesizer.call(text)

        if hasattr(audio_data, "get_audio_data"):
            return audio_data.get_audio_data()
        return audio_data
