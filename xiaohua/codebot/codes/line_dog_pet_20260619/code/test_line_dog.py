"""线条小狗桌面宠物测试用例。"""

import sys
import pytest

# Mock pygame
from unittest.mock import MagicMock
sys.modules["pygame"] = MagicMock()


class TestLineDog:
    """线条小狗测试。"""

    def test_initialization(self) -> None:
        """测试小狗初始化。"""
        from main import LineDog
        dog = LineDog(100, 100)
        assert dog.x == 100
        assert dog.y == 100
        assert dog.state == "idle"
        assert not dog.dragging

    def test_state_transition_to_sitting(self) -> None:
        """测试坐下状态转换。"""
        from main import LineDog
        dog = LineDog()
        dog.sit()
        assert dog.state == "sitting"

    def test_state_transition_to_jumping(self) -> None:
        """测试跳跃状态转换。"""
        from main import LineDog
        dog = LineDog()
        dog.jump()
        assert dog.state == "jumping"
        assert dog.vy < 0  # 向上速度

    def test_drag_start(self) -> None:
        """测试开始拖拽。"""
        from main import LineDog
        dog = LineDog(100, 100)
        dog.start_drag(80, 90)
        assert dog.dragging
        assert dog.drag_offset_x == 20
        assert dog.drag_offset_y == 10

    def test_drag_update(self) -> None:
        """测试拖拽更新。"""
        from main import LineDog
        dog = LineDog(100, 100)
        dog.start_drag(80, 90)
        dog.update_drag(150, 120)
        assert dog.x == 170
        assert dog.y == 130

    def test_drag_end(self) -> None:
        """测试拖拽结束。"""
        from main import LineDog
        dog = LineDog()
        dog.start_drag(0, 0)
        dog.end_drag()
        assert not dog.dragging
        assert dog.state == "idle"

    def test_walk_to(self) -> None:
        """测试走向目标。"""
        from main import LineDog
        dog = LineDog(0, 100)
        dog.walk_to(200, 100)
        assert dog.state == "walking"
        assert dog.vx > 0

    def test_update_idle(self) -> None:
        """测试待机更新。"""
        from unittest.mock import patch
        import pygame
        mock_screen = MagicMock()
        mock_screen.get_width.return_value = 800
        mock_screen.get_height.return_value = 600
        with patch("random.random", return_value=0.5), \
             patch("pygame.display.get_surface", return_value=mock_screen):
            from main import LineDog
            dog = LineDog()
            dog.update()
        # 基本状态应保持不变
        assert dog.state in ["idle", "sitting", "walking", "wagging", "sleeping"]

    def test_facing_direction(self) -> None:
        """测试朝向。"""
        from main import LineDog
        dog = LineDog()
        dog.walk_to(200, 100)
        assert dog.facing_right is True
        dog.walk_to(0, 100)
        assert dog.facing_right is False


class TestAnimationState:
    """动画状态测试。"""

    def test_state_constants(self) -> None:
        """测试状态常量。"""
        from main import AnimationState
        assert AnimationState.IDLE == "idle"
        assert AnimationState.WALKING == "walking"
        assert AnimationState.SITTING == "sitting"
        assert AnimationState.JUMPING == "jumping"
        assert AnimationState.SLEEPING == "sleeping"
        assert AnimationState.WAGGING == "wagging"