"""imgtileable 核心 API（初始未实现，仅标准库）。"""


class Tileable:
    def __init__(self, band):
        """构造"""
        raise NotImplementedError

    def weights(self, n):
        """混合权重"""
        raise NotImplementedError

    def apply(self, image):
        """平铺化"""
        raise NotImplementedError
