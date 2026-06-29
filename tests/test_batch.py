"""批量处理 + 任务看板测试。"""
import unittest, glob, os
from src.batch import run_batch, run_one
from src import workbench

PDFS = sorted(glob.glob("samples/*.pdf"))


class BatchRun(unittest.TestCase):
    def setUp(self):
        self.skip = not PDFS

    def test_mixed_statuses(self):
        if self.skip: self.skipTest("无样本")
        b = run_batch(PDFS, "volkswagen")
        s = b.summary()
        self.assertEqual(s["total"], len(PDFS))
        self.assertGreaterEqual(s["review"], 1)     # 正常件待审
        self.assertGreaterEqual(s["error"], 1)      # 损坏件异常

    def test_error_isolated(self):
        # 损坏文件不应中断整个批次
        if self.skip: self.skipTest("无样本")
        bad = [p for p in PDFS if "BAD" in p][0]
        t = run_one(bad, "volkswagen", "T1")
        self.assertEqual(t.status, "error")
        self.assertTrue(t.error and "\n" not in t.error)  # 错误信息已清理

    def test_board_renders(self):
        if self.skip: self.skipTest("无样本")
        b = run_batch(PDFS, "volkswagen")
        h = workbench.render_board(b)
        self.assertIn("批量处理看板", h)
        self.assertIn("待审核", h)
        self.assertIn("异常", h)


if __name__ == "__main__": unittest.main(verbosity=2)
