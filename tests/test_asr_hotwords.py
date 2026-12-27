#!/usr/bin/env python3
"""test_asr_hotwords.py — v5.4（P2）：faster-whisper 热词 / 初始提示词注入。"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

_ROOT = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, _ROOT)
sys.path.insert(0, str(Path(_ROOT) / "scripts"))

import asr_faster_whisper as asr  # noqa: E402

SCRIPTS = Path(_ROOT) / "scripts"


class TestHotwordsHelpers(unittest.TestCase):
    def test_parse_hotwords_text_dedup_and_comments(self):
        text = "# 注释\n万相点睛，控投产比\n万相台、万相点睛\n- 全站推广\n"
        self.assertEqual(
            asr.parse_hotwords_text(text),
            ["万相点睛", "控投产比", "万相台", "全站推广"],
        )

    def test_build_hotwords_text_respects_budget(self):
        terms = ["甲乙丙丁", "戊己庚辛", "壬癸子丑"]
        self.assertEqual(asr.build_hotwords_text(terms, max_chars=10), "甲乙丙丁、戊己庚辛")
        self.assertEqual(asr.build_hotwords_text(terms, max_chars=4), "甲乙丙丁")
        self.assertEqual(asr.build_hotwords_text([], max_chars=200), "")

    def test_load_hotwords_merges_inline_and_files_and_raises_missing(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "hw.txt"
            f.write_text("万象点睛\n# 注释\n控投产比\n", encoding="utf-8")
            terms = asr.load_hotwords(inline_items=["万相台, 万象点睛"], files=[str(f)])
            self.assertEqual(terms, ["万相台", "万象点睛", "控投产比"])
            with self.assertRaises(FileNotFoundError):
                asr.load_hotwords(files=[str(Path(td) / "missing.txt")])


class TestTranscribeInjection(unittest.TestCase):
    def test_hotwords_and_initial_prompt_reach_model(self):
        calls: list[dict] = []

        class FakeModel:
            def __init__(self, model_size, device=None, compute_type=None):
                self.model_size = model_size

            def transcribe(self, chunk, **kwargs):
                calls.append(kwargs)
                seg = types.SimpleNamespace(text="万相台投放测试。", start=0.0)
                info = types.SimpleNamespace(language_probability=0.99)
                return [seg], info

        fake_fw = types.ModuleType("faster_whisper")
        fake_audio = types.ModuleType("faster_whisper.audio")
        fake_fw.WhisperModel = FakeModel
        fake_audio.decode_audio = lambda path, sampling_rate=16000: [0.0] * 16000
        fake_fw.audio = fake_audio

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            out = tmp / "t.md"
            with mock.patch.dict(
                sys.modules, {"faster_whisper": fake_fw, "faster_whisper.audio": fake_audio}
            ), mock.patch.dict(os.environ, {"LDP_MEM_LIMIT_MB": "1024"}):
                asr.transcribe_segment(
                    tmp / "a.mp3",
                    out,
                    split_seconds=600,
                    hotwords="万相点睛、控投产比",
                    initial_prompt="术语：万相台",
                )
                self.assertEqual(calls[0].get("hotwords"), "万相点睛、控投产比")
                self.assertEqual(calls[0].get("initial_prompt"), "术语：万相台")
                self.assertIn(
                    "## [00:00:00.00] 万相台投放测试。", out.read_text(encoding="utf-8")
                )
                # 缺省：不传 hotwords / initial_prompt，旧行为不变
                out2 = tmp / "t2.md"
                asr.transcribe_segment(tmp / "a.mp3", out2)
                self.assertNotIn("hotwords", calls[1])
                self.assertNotIn("initial_prompt", calls[1])

    def test_cli_missing_hotwords_file_exits_1(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            mp3 = tmp / "a.mp3"
            mp3.write_bytes(b"")
            out = tmp / "o.md"
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "asr_faster_whisper.py"),
                    "--input",
                    str(mp3),
                    "--output",
                    str(out),
                    "--hotwords-file",
                    str(tmp / "missing.txt"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(_ROOT),
            )
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("热词文件不存在", r.stderr)


if __name__ == "__main__":
    unittest.main()
