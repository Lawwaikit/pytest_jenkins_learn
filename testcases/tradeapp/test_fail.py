import allure
import pytest



class TestFail:
    @allure.title("测试失败")
    @pytest.mark.smoke
    @pytest.mark.regression
    def test_fail(self):
        """模拟失败。"""
        assert False, "Intentional failure for CI validation"