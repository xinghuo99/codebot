"""线条小狗桌面宠物 - Line Dog Desktop Pet.

使用 Pygame 实现桌面宠物，以简洁线条风格绘制小狗。
支持行走、坐下、跳跃、摇尾巴等动画，可拖拽移动。
"""

import sys
import random
import math
from typing import Optional, Callable

import pygame

# ─── 常量 ───────────────────────────────────────────────────────
WINDOW_WIDTH: int = 200
WINDOW_HEIGHT: int = 200
FPS: int = 30
TRANSPARENT_COLOR: tuple[int, int, int] = (0, 0, 0)

# 颜色
COLORS: dict[str, tuple[int, int, int]] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "dog_body": (210, 180, 140),
    "dog_dark": (160, 130, 100),
    "dog_eye": (40, 30, 20),
    "dog_nose": (40, 30, 20),
    "dog_tongue": (255, 100, 120),
    "collar": (255, 60, 60),
    "heart": (255, 100, 150),
}


class AnimationState:
    """动画状态枚举。"""

    IDLE: str = "idle"
    WALKING: str = "walking"
    SITTING: str = "sitting"
    JUMPING: str = "jumping"
    SLEEPING: str = "sleeping"
    WAGGING: str = "wagging"


class LineDog:
    """线条小狗类，管理宠物的状态、动画和渲染。"""

    def __init__(self, x: int = 100, y: int = 100) -> None:
        """初始化线条小狗。

        Args:
            x: 初始 X 坐标。
            y: 初始 Y 坐标。
        """
        self.x: float = float(x)
        self.y: float = float(y)
        self.vx: float = 0.0
        self.vy: float = 0.0
        self.state: str = AnimationState.IDLE
        self.anim_frame: int = 0
        self.anim_timer: int = 0
        self.anim_speed: int = 10
        self.facing_right: bool = True
        self.dragging: bool = False
        self.drag_offset_x: float = 0.0
        self.drag_offset_y: float = 0.0
        self.idle_timer: int = 0
        self.idle_action_time: int = random.randint(120, 300)
        self.auto_walk: bool = True
        self.walk_timer: int = 0
        self.walk_duration: int = random.randint(60, 180)
        self.bounce_offset: float = 0.0
        self.tail_wag: float = 0.0
        self.ear_wiggle: float = 0.0
        self.eye_blink: int = 0
        self.heart_particles: list[tuple[float, float, float, float]] = []

    def update(self) -> None:
        """更新小狗状态和动画。"""
        self.anim_timer += 1
        self.idle_timer += 1

        # 更新眨眼
        if self.eye_blink > 0:
            self.eye_blink -= 1
        elif random.random() < 0.005:
            self.eye_blink = 5

        # 更新尾巴
        self.tail_wag = math.sin(self.anim_timer * 0.3) * 15

        # 更新耳朵
        self.ear_wiggle = math.sin(self.anim_timer * 0.2) * 3

        # 更新爱心粒子
        self.heart_particles = [
            (px, py - 1.5, pvx, pt - 1)
            for px, py, pvx, pt in self.heart_particles
            if pt > 0
        ]

        # 随机生成爱心
        if random.random() < 0.01:
            self.heart_particles.append((
                self.x + random.randint(-20, 20),
                self.y - 40,
                random.uniform(-0.5, 0.5),
                60,
            ))

        if self.dragging:
            return

        # 状态机更新
        if self.state == AnimationState.IDLE:
            self._update_idle()
        elif self.state == AnimationState.WALKING:
            self._update_walking()
        elif self.state == AnimationState.SITTING:
            self._update_sitting()
        elif self.state == AnimationState.JUMPING:
            self._update_jumping()
        elif self.state == AnimationState.WAGGING:
            self._update_wagging()

        # 更新动画帧
        if self.anim_timer % self.anim_speed == 0:
            self.anim_frame = (self.anim_frame + 1) % 4

        # 边界限制
        screen = pygame.display.get_surface()
        if screen:
            self.x = max(20, min(self.x, screen.get_width() - 20))
            self.y = max(20, min(self.y, screen.get_height() - 20))

    def _update_idle(self) -> None:
        """更新待机状态。"""
        self.bounce_offset = math.sin(self.anim_timer * 0.05) * 2

        if self.idle_timer > self.idle_action_time:
            self.idle_timer = 0
            self.idle_action_time = random.randint(120, 300)
            choice = random.random()
            if choice < 0.3:
                self.state = AnimationState.SITTING
            elif choice < 0.5:
                self.state = AnimationState.WAGGING
            elif choice < 0.7:
                self.state = AnimationState.WALKING
                self.walk_timer = 0
                self.walk_duration = random.randint(60, 180)
                self.vx = random.choice([-2, 2]) if self.auto_walk else 0

    def _update_walking(self) -> None:
        """更新行走状态。"""
        self.walk_timer += 1
        self.bounce_offset = abs(math.sin(self.anim_timer * 0.3)) * 5

        if self.vx > 0:
            self.facing_right = True
        elif self.vx < 0:
            self.facing_right = False

        self.x += self.vx

        if self.walk_timer > self.walk_duration:
            self.state = AnimationState.IDLE
            self.vx = 0
            self.idle_timer = 0

    def _update_sitting(self) -> None:
        """更新坐下状态。"""
        if self.idle_timer > 120:
            self.state = AnimationState.IDLE
            self.idle_timer = 0

    def _update_jumping(self) -> None:
        """更新跳跃状态。"""
        self.vy += 0.5  # 重力
        self.y += self.vy

        if self.y >= 100:  # 落地
            self.y = 100
            self.vy = 0
            self.state = AnimationState.IDLE

    def _update_wagging(self) -> None:
        """更新摇尾巴状态。"""
        self.tail_wag = math.sin(self.anim_timer * 0.6) * 25
        if self.idle_timer > 60:
            self.state = AnimationState.IDLE
            self.idle_timer = 0

    def walk_to(self, target_x: float, target_y: float) -> None:
        """走向目标位置。

        Args:
            target_x: 目标 X 坐标。
            target_y: 目标 Y 坐标。
        """
        self.state = AnimationState.WALKING
        self.vx = 2 if target_x > self.x else -2
        self.facing_right = self.vx > 0
        self.walk_timer = 0
        self.walk_duration = int(abs(target_x - self.x) / 2)

    def jump(self) -> None:
        """跳跃。"""
        if self.state != AnimationState.JUMPING:
            self.state = AnimationState.JUMPING
            self.vy = -8

    def sit(self) -> None:
        """坐下。"""
        self.state = AnimationState.SITTING
        self.idle_timer = 0

    def start_drag(self, mouse_x: int, mouse_y: int) -> None:
        """开始拖拽。

        Args:
            mouse_x: 鼠标 X 坐标。
            mouse_y: 鼠标 Y 坐标。
        """
        self.dragging = True
        self.drag_offset_x = self.x - mouse_x
        self.drag_offset_y = self.y - mouse_y

    def update_drag(self, mouse_x: int, mouse_y: int) -> None:
        """更新拖拽位置。

        Args:
            mouse_x: 鼠标 X 坐标。
            mouse_y: 鼠标 Y 坐标。
        """
        if self.dragging:
            self.x = mouse_x + self.drag_offset_x
            self.y = mouse_y + self.drag_offset_y

    def end_drag(self) -> None:
        """结束拖拽。"""
        self.dragging = False
        self.state = AnimationState.IDLE

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0) -> None:
        """绘制小狗到指定表面。

        Args:
            surface: 目标表面。
            offset_x: X 偏移。
            offset_y: Y 偏移。
        """
        cx = int(self.x) + offset_x
        cy = int(self.y) + offset_y + int(self.bounce_offset)
        face_dir = 1 if self.facing_right else -1

        self._draw_body(surface, cx, cy, face_dir)
        self._draw_head(surface, cx, cy, face_dir)
        self._draw_ears(surface, cx, cy, face_dir)
        self._draw_eyes(surface, cx, cy, face_dir)
        self._draw_nose_mouth(surface, cx, cy, face_dir)
        self._draw_tail(surface, cx, cy, face_dir)
        self._draw_legs(surface, cx, cy, face_dir)
        self._draw_collar(surface, cx, cy, face_dir)

        # 绘制爱心粒子
        for px, py, pvx, pt in self.heart_particles:
            alpha = int(255 * pt / 60)
            self._draw_heart(surface, int(px + offset_x), int(py + offset_y), 0.3)

    def _draw_body(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制身体。"""
        # 身体椭圆
        body_rect = pygame.Rect(cx - 25, cy - 15, 50, 30)
        pygame.draw.ellipse(surface, COLORS["dog_body"], body_rect)
        pygame.draw.ellipse(surface, COLORS["dog_dark"], body_rect, 2)

        # 肚子
        belly_rect = pygame.Rect(cx - 15, cy - 8, 30, 18)
        pygame.draw.ellipse(surface, (240, 220, 190), belly_rect)

    def _draw_head(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制头部。"""
        head_x = cx + face_dir * 20
        head_y = cy - 20

        # 头部圆
        pygame.draw.circle(surface, COLORS["dog_body"], (head_x, head_y), 16)
        pygame.draw.circle(surface, COLORS["dog_dark"], (head_x, head_y), 16, 2)

        # 脸颊
        cheek_x = head_x + face_dir * 8
        pygame.draw.circle(surface, (240, 210, 170), (cheek_x, head_y + 5), 8)

    def _draw_ears(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制耳朵。"""
        head_x = cx + face_dir * 20
        head_y = cy - 20

        # 垂耳
        ear_points = [
            (head_x - face_dir * 5, head_y - 14),
            (head_x - face_dir * 12, head_y - 20 + self.ear_wiggle),
            (head_x - face_dir * 8, head_y - 4),
        ]
        pygame.draw.polygon(surface, COLORS["dog_dark"], ear_points)
        pygame.draw.polygon(surface, COLORS["dog_body"], ear_points, 1)

    def _draw_eyes(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制眼睛。"""
        head_x = cx + face_dir * 20
        head_y = cy - 20

        eye_y = head_y - 3
        if self.eye_blink > 0:
            # 眨眼：画一条线
            for ex in [head_x + face_dir * 4, head_x + face_dir * 10]:
                pygame.draw.line(surface, COLORS["dog_eye"],
                                 (ex - 2, eye_y), (ex + 2, eye_y), 2)
        else:
            for ex in [head_x + face_dir * 4, head_x + face_dir * 10]:
                pygame.draw.circle(surface, COLORS["white"], (ex, eye_y), 4)
                pygame.draw.circle(surface, COLORS["dog_eye"], (ex, eye_y), 2)

    def _draw_nose_mouth(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制鼻子和嘴巴。"""
        head_x = cx + face_dir * 20
        head_y = cy - 20

        # 鼻子
        nose_x = head_x + face_dir * 12
        nose_y = head_y + 2
        pygame.draw.ellipse(surface, COLORS["dog_nose"],
                            (nose_x - 3, nose_y - 2, 6, 4))

        # 嘴巴
        mouth_y = nose_y + 5
        if self.state == AnimationState.SITTING:
            # 吐舌头
            pygame.draw.arc(surface, COLORS["dog_dark"],
                            (nose_x - 5, mouth_y - 5, 10, 10), 0, math.pi, 2)
            pygame.draw.ellipse(surface, COLORS["dog_tongue"],
                                (nose_x - 3, mouth_y + 2, 6, 8))
        else:
            pygame.draw.arc(surface, COLORS["dog_dark"],
                            (nose_x - 5, mouth_y - 5, 10, 10), 0, math.pi, 2)

    def _draw_tail(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制尾巴。"""
        tail_base_x = cx - face_dir * 25
        tail_base_y = cy - 10

        if self.state == AnimationState.WAGGING:
            wag = self.tail_wag
        else:
            wag = self.tail_wag * 0.3

        tail_points = [
            (tail_base_x, tail_base_y),
            (tail_base_x - face_dir * 8, tail_base_y - 8 + wag),
            (tail_base_x - face_dir * 12, tail_base_y - 15 + wag * 1.5),
            (tail_base_x - face_dir * 8, tail_base_y - 20 + wag),
        ]
        pygame.draw.lines(surface, COLORS["dog_dark"], False, tail_points, 3)

    def _draw_legs(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制四肢。"""
        if self.state == AnimationState.SITTING:
            # 坐着时前腿伸直
            leg_positions = [
                (cx + 15, cy + 5, 0),
                (cx - 15, cy + 5, 0),
            ]
        elif self.state == AnimationState.WALKING:
            walk_offset = math.sin(self.anim_timer * 0.5) * 8
            leg_positions = [
                (cx + 15, cy + 10, walk_offset),
                (cx - 15, cy + 10, -walk_offset),
                (cx + 10, cy + 10, -walk_offset),
                (cx - 10, cy + 10, walk_offset),
            ]
        else:
            leg_positions = [
                (cx + 15, cy + 10, 0),
                (cx - 15, cy + 10, 0),
                (cx + 10, cy + 10, 0),
                (cx - 10, cy + 10, 0),
            ]

        for lx, ly, offset in leg_positions:
            pygame.draw.line(surface, COLORS["dog_dark"],
                             (lx, ly), (lx + offset, ly + 15), 4)

    def _draw_collar(self, surface: pygame.Surface, cx: int, cy: int, face_dir: int) -> None:
        """绘制项圈。"""
        collar_x = cx + face_dir * 5
        collar_y = cy - 5
        pygame.draw.line(surface, COLORS["collar"],
                         (collar_x - 8, collar_y), (collar_x + 8, collar_y), 3)

    def _draw_heart(self, surface: pygame.Surface, x: int, y: int, scale: float) -> None:
        """绘制爱心。

        Args:
            surface: 目标表面。
            x: 中心 X。
            y: 中心 Y。
            scale: 缩放比例。
        """
        s = int(6 * scale)
        points = [
            (x, y + s),
            (x - s, y),
            (x - s, y - s),
            (x, y - s),
            (x + s, y - s),
            (x + s, y),
        ]
        for i in range(len(points)):
            pygame.draw.circle(surface, COLORS["heart"],
                               (points[i][0], points[i][1] + 2), s // 2, 0)


class DesktopPet:
    """桌面宠物主控制器。"""

    def __init__(self) -> None:
        """初始化桌面宠物。"""
        pygame.init()

        # 获取屏幕尺寸
        info = pygame.display.Info()
        self.screen_w: int = info.current_w
        self.screen_h: int = info.current_h

        # 创建无边框透明窗口
        self.screen: pygame.Surface = pygame.display.set_mode(
            (WINDOW_WIDTH, WINDOW_HEIGHT),
            pygame.NOFRAME | pygame.SRCALPHA,
        )
        pygame.display.set_caption("线条小狗 - Line Dog")

        # 设置窗口置顶
        self._set_window_topmost()

        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.dog: LineDog = LineDog(100, 150)
        self.running: bool = True
        self.win_x: int = 100
        self.win_y: int = self.screen_h - 300

        # 设置窗口位置
        import os
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{self.win_x},{self.win_y}"

    def _set_window_topmost(self) -> None:
        """设置窗口置顶（Windows 特定）。"""
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.SetWindowPos(
                hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002
            )
        except Exception:
            pass

    def handle_events(self) -> None:
        """处理事件。"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mx, my = event.pos
                    # 检查是否点击到小狗
                    dx = mx - 100
                    dy = my - self.dog.y + 100
                    if abs(dx) < 30 and abs(dy) < 35:
                        self.dog.start_drag(mx, my)
                    elif event.pos[1] < 40:
                        # 双击标题栏区域关闭
                        self.running = False

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1 and self.dog.dragging:
                    self.dog.end_drag()

            elif event.type == pygame.MOUSEMOTION:
                if self.dog.dragging:
                    self.dog.update_drag(*event.pos)

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.dog.jump()
                elif event.key == pygame.K_s:
                    self.dog.sit()
                elif event.key == pygame.K_w:
                    self.dog.state = AnimationState.WAGGING
                    self.dog.idle_timer = 0

    def update(self) -> None:
        """更新游戏状态。"""
        self.dog.update()

    def render(self) -> None:
        """渲染画面。"""
        # 透明背景
        self.screen.fill((0, 0, 0, 0))

        # 绘制小狗
        self.dog.draw(self.screen)

        # 绘制标题
        font = pygame.font.Font(None, 16)
        title = font.render("Line Dog | ESC:Quit Space:Jump", True, (150, 150, 150))
        self.screen.blit(title, (5, 5))

        pygame.display.flip()

    def run(self) -> None:
        """运行主循环。"""
        while self.running:
            self.handle_events()
            self.update()
            self.render()
            self.clock.tick(FPS)

        pygame.quit()


def main() -> None:
    """程序入口。"""
    pet = DesktopPet()
    pet.run()


if __name__ == "__main__":
    main()