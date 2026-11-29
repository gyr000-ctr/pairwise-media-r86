"""imgquilting 核心 API（初始未实现，仅标准库）。"""


class Quilting:
    def __init__(self, block, overlap, seed):
        """构造"""
        raise NotImplementedError

    def seam(self, a, b):
        """接缝路径"""
        raise NotImplementedError

    def apply(self, patch, w, h):
        """拼接"""
        raise NotImplementedError
