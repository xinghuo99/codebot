"""俄罗斯方块游戏 - Tetris Game.

使用 Pygame 实现经典俄罗斯方块游戏。
支持键盘控制、分数统计、等级提升、暂停/继续等功能。
"""

import sys
import random
from typing import Optional

import pygame

# ─── 常量定义 ───────────────────────────────────────────────────
SCREEN_WIDTH: int = 400
SCREEN_HEIGHT: int = 600
GRID_WIDTH: int = 10
GRID_HEIGHT: int = 20
CELL_SIZE: int = 28
GRID_OFFSET_X: int = (SCREEN_WIDTH - GRID_WIDTH * CELL_SIZE) // 2
GRID_OFFSET_Y: int = 40
FPS: int = 60
INITIAL_DROP_INTERVAL: int = 800  # ms
SPEED_UP_FACTOR: float = 0.95

# 颜色定义
COLORS: dict[str, tuple[int, int, int]] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "gray": (128, 128, 128),
    "cyan": (0, 255, 255),
    "blue": (0, 0, 255),
    "orange": (255, 165, 0),
    "yellow": (255, 255, 0),
    "green": (0, 255, 0),
    "purple": (128, 0, 128),
    "red": (255, 0, 0),
}

# 七种标准方块形状
SHAPES: list[list[list[list[int]]]] = [
    [[[1, 1, 1, 1]]],  # I
    [[[1, 1], [1, 1]]],  # O
    [[[0, 1, 0], [1, 1, 1]]],  # T
    [[[1, 0, 0], [1, 1, 1]]],  # J
    [[[0, 0, 1], [1, 1, 1]]],  # L
    [[[0, 1, 1], [1, 1, 0]]],  # S
    [[[1, 1, 0], [0, 1, 1]]],  # Z
]

SHAPE_COLORS: list[str] = ["cyan", "yellow", "purple", "blue", "orange", "green", "red"]


class Tetromino:
    """俄罗斯方块（四格骨牌）类。"""

    def __init__(self, shape_idx: int | None = None) -> None:
        """初始化方块。

        Args:
            shape_idx: 方块形状索引，None 则随机选择。
        """
        self.shape_idx: int = shape_idx if shape_idx is not None else random.randint(0, len(SHAPES) - 1)
        self.shape: list[list[list[int]]] = SHAPES[self.shape_idx]
        self.rotation: int = 0
        self.color: str = SHAPE_COLORS[self.shape_idx]
        self.x: int = GRID_WIDTH // 2 - len(self.current_shape()[0]) // 2
        self.y: int = 0

    def current_shape(self) -> list[list[int]]:
        """获取当前旋转状态下的形状矩阵。"""
        return self.shape[self.rotation]

    def rotate(self, clockwise: bool = True) -> None:
        """旋转方块。

        Args:
            clockwise: True 为顺时针旋转，False 为逆时针。
        """
        if clockwise:
            self.rotation = (self.rotation + 1) % len(self.shape)
        else:
            self.rotation = (self.rotation - 1) % len(self.shape)


class Board:
    """游戏面板类。"""

    def __init__(self) -> None:
        """初始化空面板。"""
        self.grid: list[list[str]] = [
            ["" for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)
        ]
        self.score: int = 0
        self.level: int = 1
        self.lines_cleared: int = 0
        self.game_over: bool = False
        self.paused: bool = False

    def is_valid_position(self, shape: list[list[int]], x: int, y: int) -> bool:
        """检查方块在指定位置是否合法。

        Args:
            shape: 方块形状矩阵。
            x: 左上角 X 坐标。
            y: 左上角 Y 坐标。

        Returns:
            位置是否合法。
        """
        for row_idx, row in enumerate(shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    grid_x = x + col_idx
                    grid_y = y + row_idx
                    if grid_x < 0 or grid_x >= GRID_WIDTH or grid_y >= GRID_HEIGHT:
                        return False
                    if grid_y >= 0 and self.grid[grid_y][grid_x]:
                        return False
        return True

    def place_piece(self, piece: Tetromino) -> None:
        """将方块固定到面板上。

        Args:
            piece: 要放置的方块。
        """
        shape = piece.current_shape()
        for row_idx, row in enumerate(shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    grid_x = piece.x + col_idx
                    grid_y = piece.y + row_idx
                    if 0 <= grid_y < GRID_HEIGHT and 0 <= grid_x < GRID_WIDTH:
                        self.grid[grid_y][grid_x] = piece.color

    def clear_lines(self) -> int:
        """清除已满的行并更新分数。

        Returns:
            清除的行数。
        """
        cleared = 0
        y = GRID_HEIGHT - 1
        while y >= 0:
            if all(self.grid[y]):
                del self.grid[y]
                self.grid.insert(0, ["" for _ in range(GRID_WIDTH)])
                cleared += 1
            else:
                y -= 1

        if cleared:
            self.lines_cleared += cleared
            # 分数计算：1行100，2行300，3行500，4行800
            scores = {1: 100, 2: 300, 3: 500, 4: 800}
            self.score += scores.get(cleared, cleared * 200)
            self.level = self.lines_cleared // 10 + 1

        return cleared

    def is_game_over(self, piece: Tetromino) -> bool:
        """检查游戏是否结束（新方块无法放置）。

        Args:
            piece: 新生成的方块。

        Returns:
            是否游戏结束。
        """
        return not self.is_valid_position(piece.current_shape(), piece.x, piece.y)


class Renderer:
    """游戏渲染器类。"""

    def __init__(self, screen: pygame.Surface) -> None:
        """初始化渲染器。

        Args:
            screen: Pygame 屏幕表面。
        """
        self.screen: pygame.Surface = screen
        self.font: pygame.font.Font = pygame.font.Font(None, 28)
        self.small_font: pygame.font.Font = pygame.font.Font(None, 20)

    def draw_grid(self) -> None:
        """绘制游戏网格背景。"""
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                rect = pygame.Rect(
                    GRID_OFFSET_X + x * CELL_SIZE,
                    GRID_OFFSET_Y + y * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                pygame.draw.rect(self.screen, COLORS["gray"], rect, 1)

    def draw_board(self, board: Board) -> None:
        """绘制面板上的已固定方块。

        Args:
            board: 游戏面板。
        """
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                if board.grid[y][x]:
                    color = COLORS.get(board.grid[y][x], COLORS["white"])
                    rect = pygame.Rect(
                        GRID_OFFSET_X + x * CELL_SIZE + 1,
                        GRID_OFFSET_Y + y * CELL_SIZE + 1,
                        CELL_SIZE - 2,
                        CELL_SIZE - 2,
                    )
                    pygame.draw.rect(self.screen, color, rect)
                    pygame.draw.rect(self.screen, COLORS["white"], rect, 1)

    def draw_piece(self, piece: Tetromino) -> None:
        """绘制当前下落中的方块。

        Args:
            piece: 当前方块。
        """
        shape = piece.current_shape()
        color = COLORS.get(piece.color, COLORS["white"])
        for row_idx, row in enumerate(shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    grid_x = piece.x + col_idx
                    grid_y = piece.y + row_idx
                    if grid_y >= 0:
                        rect = pygame.Rect(
                            GRID_OFFSET_X + grid_x * CELL_SIZE + 1,
                            GRID_OFFSET_Y + grid_y * CELL_SIZE + 1,
                            CELL_SIZE - 2,
                            CELL_SIZE - 2,
                        )
                        pygame.draw.rect(self.screen, color, rect)
                        pygame.draw.rect(self.screen, COLORS["white"], rect, 1)

    def draw_ghost(self, piece: Tetromino, board: Board) -> None:
        """绘制方块落点预览（幽灵方块）。

        Args:
            piece: 当前方块。
            board: 游戏面板。
        """
        ghost_y = piece.y
        while board.is_valid_position(piece.current_shape(), piece.x, ghost_y + 1):
            ghost_y += 1

        if ghost_y != piece.y:
            shape = piece.current_shape()
            color = COLORS.get(piece.color, COLORS["white"])
            for row_idx, row in enumerate(shape):
                for col_idx, cell in enumerate(row):
                    if cell:
                        grid_x = piece.x + col_idx
                        grid_y = ghost_y + row_idx
                        if grid_y >= 0:
                            rect = pygame.Rect(
                                GRID_OFFSET_X + grid_x * CELL_SIZE + 1,
                                GRID_OFFSET_Y + grid_y * CELL_SIZE + 1,
                                CELL_SIZE - 2,
                                CELL_SIZE - 2,
                            )
                            pygame.draw.rect(self.screen, color, rect, 1)

    def draw_sidebar(self, board: Board) -> None:
        """绘制侧边栏信息（分数、等级等）。

        Args:
            board: 游戏面板。
        """
        x = GRID_OFFSET_X + GRID_WIDTH * CELL_SIZE + 20
        y = GRID_OFFSET_Y

        texts = [
            ("SCORE", str(board.score)),
            ("LEVEL", str(board.level)),
            ("LINES", str(board.lines_cleared)),
        ]

        for label, value in texts:
            label_surf = self.small_font.render(label, True, COLORS["gray"])
            self.screen.blit(label_surf, (x, y))
            y += 22
            value_surf = self.font.render(value, True, COLORS["white"])
            self.screen.blit(value_surf, (x, y))
            y += 40

        # 控制提示
        y += 20
        controls = [
            "← → : Move",
            "↑ : Rotate",
            "↓ : Soft Drop",
            "Space : Hard Drop",
            "P : Pause",
            "R : Restart",
            "ESC : Quit",
        ]
        for control in controls:
            ctrl_surf = self.small_font.render(control, True, COLORS["gray"])
            self.screen.blit(ctrl_surf, (x, y))
            y += 22

    def draw_pause_overlay(self) -> None:
        """绘制暂停覆盖层。"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(COLORS["black"])
        self.screen.blit(overlay, (0, 0))

        text = self.font.render("PAUSED", True, COLORS["white"])
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        self.screen.blit(text, text_rect)

    def draw_game_over(self, board: Board) -> None:
        """绘制游戏结束画面。

        Args:
            board: 游戏面板。
        """
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(COLORS["black"])
        self.screen.blit(overlay, (0, 0))

        texts = [
            ("GAME OVER", self.font, COLORS["red"]),
            (f"Score: {board.score}", self.small_font, COLORS["white"]),
            ("Press R to Restart", self.small_font, COLORS["gray"]),
        ]

        y = SCREEN_HEIGHT // 2 - 60
        for text, font, color in texts:
            surf = font.render(text, True, color)
            rect = surf.get_rect(center=(SCREEN_WIDTH // 2, y))
            self.screen.blit(surf, rect)
            y += 40


class TetrisGame:
    """俄罗斯方块游戏主控制器。"""

    def __init__(self) -> None:
        """初始化游戏。"""
        pygame.init()
        self.screen: pygame.Surface = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Tetris - 俄罗斯方块")
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.renderer: Renderer = Renderer(self.screen)
        self.board: Board = Board()
        self.current_piece: Tetromino = Tetromino()
        self.next_piece: Tetromino = Tetromino()
        self.drop_interval: int = INITIAL_DROP_INTERVAL
        self.last_drop_time: int = 0
        self.running: bool = True

    def handle_events(self) -> None:
        """处理键盘事件。"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.KEYDOWN:
                if self.board.game_over:
                    if event.key == pygame.K_r:
                        self.restart()
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                    continue

                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_p:
                    self.board.paused = not self.board.paused
                elif event.key == pygame.K_r:
                    self.restart()

                if self.board.paused:
                    continue

                if event.key == pygame.K_LEFT:
                    self._move_piece(-1, 0)
                elif event.key == pygame.K_RIGHT:
                    self._move_piece(1, 0)
                elif event.key == pygame.K_DOWN:
                    self._move_piece(0, 1)
                elif event.key == pygame.K_UP:
                    self._rotate_piece()
                elif event.key == pygame.K_SPACE:
                    self._hard_drop()

    def _move_piece(self, dx: int, dy: int) -> None:
        """移动当前方块。

        Args:
            dx: X 方向移动量。
            dy: Y 方向移动量。
        """
        if self.board.is_valid_position(
            self.current_piece.current_shape(),
            self.current_piece.x + dx,
            self.current_piece.y + dy,
        ):
            self.current_piece.x += dx
            self.current_piece.y += dy

    def _rotate_piece(self) -> None:
        """旋转当前方块（带墙踢检测）。"""
        original_rotation = self.current_piece.rotation
        self.current_piece.rotate()

        # 尝试旋转，如果无效则尝试左右偏移（墙踢）
        offsets = [0, -1, 1, -2, 2]
        for offset in offsets:
            if self.board.is_valid_position(
                self.current_piece.current_shape(),
                self.current_piece.x + offset,
                self.current_piece.y,
            ):
                self.current_piece.x += offset
                return

        # 所有偏移都无效，恢复旋转
        self.current_piece.rotation = original_rotation

    def _hard_drop(self) -> None:
        """硬降：直接将方块落到底部。"""
        while self.board.is_valid_position(
            self.current_piece.current_shape(),
            self.current_piece.x,
            self.current_piece.y + 1,
        ):
            self.current_piece.y += 1
        self._lock_piece()

    def _lock_piece(self) -> None:
        """锁定当前方块并生成新方块。"""
        self.board.place_piece(self.current_piece)
        self.board.clear_lines()

        # 更新下落速度
        self.drop_interval = max(50, int(INITIAL_DROP_INTERVAL * (SPEED_UP_FACTOR ** (self.board.level - 1))))

        # 生成新方块
        self.current_piece = self.next_piece
        self.next_piece = Tetromino()

        if self.board.is_game_over(self.current_piece):
            self.board.game_over = True

    def update(self) -> None:
        """更新游戏逻辑（自动下落）。"""
        if self.board.paused or self.board.game_over:
            return

        current_time = pygame.time.get_ticks()
        if current_time - self.last_drop_time >= self.drop_interval:
            if self.board.is_valid_position(
                self.current_piece.current_shape(),
                self.current_piece.x,
                self.current_piece.y + 1,
            ):
                self.current_piece.y += 1
            else:
                self._lock_piece()
            self.last_drop_time = current_time

    def render(self) -> None:
        """渲染游戏画面。"""
        self.screen.fill(COLORS["black"])
        self.renderer.draw_grid()
        self.renderer.draw_board(self.board)
        self.renderer.draw_ghost(self.current_piece, self.board)
        self.renderer.draw_piece(self.current_piece)
        self.renderer.draw_sidebar(self.board)

        if self.board.paused:
            self.renderer.draw_pause_overlay()
        elif self.board.game_over:
            self.renderer.draw_game_over(self.board)

        pygame.display.flip()

    def restart(self) -> None:
        """重新开始游戏。"""
        self.board = Board()
        self.current_piece = Tetromino()
        self.next_piece = Tetromino()
        self.drop_interval = INITIAL_DROP_INTERVAL
        self.last_drop_time = 0

    def run(self) -> None:
        """运行游戏主循环。"""
        self.last_drop_time = pygame.time.get_ticks()

        while self.running:
            self.handle_events()
            self.update()
            self.render()
            self.clock.tick(FPS)

        pygame.quit()


def main() -> None:
    """程序入口。"""
    game = TetrisGame()
    game.run()


if __name__ == "__main__":
    main()