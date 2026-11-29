"""imgpatchmatch 核心 API（初始未实现，仅标准库）。"""


class PatchMatch:
    def __init__(self, patch, iters, seed):
        """构造"""
        raise NotImplementedError

    def field(self, a, b):
        """最近邻场"""
        raise NotImplementedError

    def energy(self, a, b):
        """匹配能量"""
        raise NotImplementedError
