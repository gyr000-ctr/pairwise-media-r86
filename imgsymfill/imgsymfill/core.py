"""imgsymfill 核心 API（初始未实现，仅标准库）。"""


class SymFill:
    def __init__(self, axes):
        """构造"""
        raise NotImplementedError

    def mirror(self, i, n):
        """镜像索引"""
        raise NotImplementedError

    def fill(self, image, rect):
        """填充"""
        raise NotImplementedError
