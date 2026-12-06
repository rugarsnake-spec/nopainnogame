import random
import pygame


class FloatingDamage:

    def __init__(self, x, y, amount, is_heavy=False):
        self.x = x + random.randint(-12, 12)
        self.y = y
        self.amount = amount
        self.is_heavy = is_heavy
        self.timer = 0.85
        self.vy = -85.0

    def update(self, dt):
        self.timer -= dt
        self.y += self.vy * dt
        self.vy *= 0.94

    def draw(self, screen, font_norm, font_big):
        if self.timer <= 0:
            return
        font = font_big if self.is_heavy else font_norm
        color = (255, 215, 40) if self.is_heavy else (255, 255, 255)
        txt = f"-{self.amount}!" if self.is_heavy else f"-{self.amount}"

        shadow = font.render(txt, True, (20, 20, 25))
        surf = font.render(txt, True, color)
        screen.blit(shadow, (int(self.x) + 2, int(self.y) + 2))
        screen.blit(surf, (int(self.x), int(self.y)))


class ShockwaveEffect:

    def __init__(self, x, y):
        self.x = int(x)
        self.y = int(y)
        self.timer = 0.35
        self.max_timer = 0.35

    def update(self, dt):
        self.timer -= dt

    def draw(self, screen, off_x, off_y):
        if self.timer <= 0:
            return
        progress = 1.0 - (self.timer / self.max_timer)
        rx = int(35 + progress * 130)
        ry = int(12 + progress * 42)
        alpha = int(220 * (1.0 - progress))
        surf = pygame.Surface((rx * 2 + 10, ry * 2 + 10), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (255, 220, 75, alpha), (5, 5, rx * 2, ry * 2), 4)
        screen.blit(surf, (self.x - rx - 5 + off_x, self.y - ry - 5 + off_y))


class ComboCounter:

    def __init__(self):
        self.hits = 0
        self.total_damage = 0
        self.max_combo = 0
        self.timer = 0.0
        self.max_time = 2.6
        self.pop_scale = 0.0

    def register_hit(self, damage):
        self.hits += 1
        self.total_damage += damage
        self.max_combo = max(self.max_combo, self.hits)
        self.timer = self.max_time
        self.pop_scale = 1.0

    def reset(self):
        self.hits = 0
        self.total_damage = 0
        self.timer = 0.0

    def update(self, dt):
        if self.hits > 0:
            self.timer -= dt
            if self.timer <= 0:
                self.reset()
        if self.pop_scale > 0:
            self.pop_scale = max(0.0, self.pop_scale - dt * 5.0)

    def draw(self, screen, font_big, font_small):
        if self.hits < 2:
            return

        if self.hits >= 8:
            rank, col = "UNSTOPPABLE!", (255, 70, 70)
        elif self.hits >= 5:
            rank, col = "BRUTAL!", (255, 155, 40)
        elif self.hits >= 3:
            rank, col = "GREAT!", (255, 225, 65)
        else:
            rank, col = "NICE!", (110, 235, 255)

        bounce = int(self.pop_scale * 8)
        x, y = 32, 118 - bounce

        label = f"{self.hits} HITS!"
        s_sh = font_big.render(label, True, (15, 15, 20))
        s_fg = font_big.render(label, True, col)
        screen.blit(s_sh, (x + 2, y + 2))
        screen.blit(s_fg, (x, y))

        sub = font_small.render(f"{rank}  ({self.total_damage} DMG)", True, (240, 240, 245))
        screen.blit(sub, (x, y + 36))

        bar_w = 150
        ratio = max(0.0, self.timer / self.max_time)
        pygame.draw.rect(screen, (35, 40, 50), (x, y + 60, bar_w, 6), border_radius=3)
        pygame.draw.rect(screen, col, (x, y + 60, int(bar_w * ratio), 6), border_radius=3)
