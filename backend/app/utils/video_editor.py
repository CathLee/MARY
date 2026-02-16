"""视频编辑工具类 - 基于 FFmpeg"""

import subprocess
import os
import json


class VideoEditor:
    """
    FFmpeg 视频处理工具类。
    提供音频提取、音轨替换、视频信息获取等功能。
    """

    @staticmethod
    def get_duration(video_path: str) -> float:
        """
        获取视频时长（秒）。

        Args:
            video_path: 视频文件路径

        Returns:
            视频时长（浮点数秒）
        """
        try:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v", "quiet",
                    "-print_format", "json",
                    "-show_format",
                    video_path,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            info = json.loads(result.stdout)
            return float(info["format"]["duration"])
        except Exception:
            # Fallback: return default duration
            return 30.0

    @staticmethod
    def extract_audio_segment(
        video_path: str,
        output_path: str,
        start_time: float,
        end_time: float,
    ) -> str:
        """
        从视频中提取指定时间段的音频片段。
        用于音色克隆的参考音频样本。

        Args:
            video_path: 源视频文件路径
            output_path: 输出音频文件路径
            start_time: 开始时间（秒）
            end_time: 结束时间（秒）

        Returns:
            输出文件路径
        """
        duration = end_time - start_time

        cmd = [
            "ffmpeg",
            "-y",                         # Overwrite output
            "-i", video_path,             # Input video
            "-ss", str(start_time),       # Start time
            "-t", str(duration),          # Duration
            "-vn",                        # No video
            "-acodec", "pcm_s16le",       # WAV PCM format
            "-ar", "24000",               # 24kHz sample rate (Qwen3-TTS 要求 ≥24kHz)
            "-ac", "1",                   # Mono channel
            output_path,
        ]

        subprocess.run(cmd, capture_output=True, timeout=60, check=True)
        return output_path

    @staticmethod
    def extract_full_audio(video_path: str, output_path: str) -> str:
        """
        提取视频的完整音轨。

        Args:
            video_path: 源视频路径
            output_path: 输出音频路径

        Returns:
            输出文件路径
        """
        cmd = [
            "ffmpeg",
            "-y",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "44100",
            "-ac", "2",
            output_path,
        ]

        subprocess.run(cmd, capture_output=True, timeout=120, check=True)
        return output_path

    @staticmethod
    def replace_audio(
        video_path: str,
        audio_path: str,
        output_path: str,
    ) -> str:
        """
        将视频的音轨替换为新音频文件。

        命令说明：
        ffmpeg -i video.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -shortest output.mp4
        - -map 0:v  : 使用第一个输入的视频流
        - -map 1:a  : 使用第二个输入的音频流
        - -c:v copy : 视频流直接复制（不重新编码）
        - -shortest : 以较短的流为准截断

        Args:
            video_path: 源视频路径
            audio_path: 新音频路径
            output_path: 输出视频路径

        Returns:
            输出文件路径
        """
        cmd = [
            "ffmpeg",
            "-y",
            "-i", video_path,         # Input video
            "-i", audio_path,          # Input new audio
            "-map", "0:v",             # Use video from first input
            "-map", "1:a",             # Use audio from second input
            "-c:v", "copy",            # Copy video codec (no re-encode)
            "-shortest",               # Cut to shortest stream
            output_path,
        ]

        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
        return output_path

    @staticmethod
    def replace_audio_segment(
        video_path: str,
        audio_path: str,
        output_path: str,
        start_time: float,
        end_time: float,
    ) -> str:
        """
        替换视频中指定时间段的音轨，保留其余部分原始音频。

        使用 FFmpeg 的 amerge + atrim 滤镜实现精确的音频片段替换。

        Args:
            video_path: 源视频路径
            audio_path: 替换音频路径
            output_path: 输出视频路径
            start_time: 替换开始时间
            end_time: 替换结束时间

        Returns:
            输出文件路径
        """
        # Complex filter to splice audio:
        # 1. Take original audio before start_time
        # 2. Insert new audio
        # 3. Take original audio after end_time
        filter_complex = (
            f"[0:a]atrim=0:{start_time},asetpts=PTS-STARTPTS[before];"
            f"[1:a]asetpts=PTS-STARTPTS[new];"
            f"[0:a]atrim={end_time},asetpts=PTS-STARTPTS[after];"
            f"[before][new][after]concat=n=3:v=0:a=1[outa]"
        )

        cmd = [
            "ffmpeg",
            "-y",
            "-i", video_path,
            "-i", audio_path,
            "-filter_complex", filter_complex,
            "-map", "0:v",
            "-map", "[outa]",
            "-c:v", "copy",
            output_path,
        ]

        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
        return output_path
