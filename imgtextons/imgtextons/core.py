"""imgtextons 核心 API（初始未实现，仅标准库）。"""


class Textons:
    def __init__(self, k, iters, seed):
        """构造"""
        raise NotImplementedError

    def centroids(self, image):
        """质心"""
        raise NotImplementedError

    def histogram(self, image):
        """直方图"""
        raise NotImplementedError
