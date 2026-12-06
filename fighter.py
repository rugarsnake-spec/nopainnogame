import pygame
from config import ARENA_LEFT, ARENA_RIGHT, ARENA_TOP, ARENA_BOTTOM
from sprites import make_golden_aura


class Fighter(pygame.sprite.Sprite):

    def __init__(self, x, y, anims_right, is_player=True, max_hp=180):
        super().__init__()
        self.is_player = is_player
        self.anims_right = anims_right
        self.anims_left = {
            k: [pygame.transform.flip(f, True, False) for f in v]
            for k, v in anims_right.items()
        }

        self.facing_right = True if is_player else False
        self.state = "idle"
        self.frame_idx = 0
        self.anim_timer = 0.0

        self.pos_x = float(x)
        self.pos_y = float(y)
        self.vel_x = 0.0
        self.speed = 235.0 if is_player else 145.0

        self.jump_z = 0.0
        self.vel_z = 0.0
        self.gravity = 1650.0

        self.max_hp = max_hp
        self.hp = max_hp

        self.super_meter = 100 if is_player else 0
        self.max_super = 100

        self.total_damage_dealt = 0
        self.supers_used = 0

        self.queued_next_hit = False
        self.hit_registered_this_swing = False
        self.charge_timer = 0.0
        self.is_charging = False

        self.afterimages = []
        self.afterimage_timer = 0.0
        self.just_landed_super = False

        self.stagger_hits = 0
        self.juggle_hits = 0
        self.max_juggle_hits = 4
        self.invuln_timer = 0.0

        self.image = self._get_frame()
        self.rect = self.image.get_rect(midbottom=(int(self.pos_x), int(self.pos_y)))

    def _get_frame(self):
        bank = self.anims_right if self.facing_right else self.anims_left
        frames = bank.get(self.state, bank["idle"])
        idx = min(self.frame_idx, len(frames) - 1)
        return frames[idx]

    def set_state(self, new_state):
        if self.state != new_state:
            self.state = new_state
            self.frame_idx = 0
            self.anim_timer = 0.0
            self.hit_registered_this_swing = False

    def add_super(self, amount, audio=None):
        was_ready = self.super_meter >= self.max_super
        self.super_meter = min(self.max_super, self.super_meter + amount)
        if not was_ready and self.super_meter >= self.max_super and audio:
            audio.play("super_ready")

    def trigger_attack(self, kind, audio):
        if self.state in ("hurt", "knockdown", "launched", "slam", "super", "belly", "high_super", "uppercut"):
            return

        if kind == "punch":
            if self.state in ("punch1", "punch2", "punch3"):
                self.queued_next_hit = True
                return
            self.set_state("punch1")
            self.vel_x = 65.0 if self.facing_right else -65.0
            audio.play("whoosh")

        elif kind == "uppercut":
            self.queued_next_hit = False
            self.is_charging = False
            self.charge_timer = 0.0
            self.set_state("uppercut")
            self.vel_x = 45.0 if self.facing_right else -45.0
            audio.play("whoosh")

        elif kind == "slam":
            if self.state not in ("punch1", "punch2", "punch3"):
                self.set_state("slam")
                audio.play("whoosh")

        elif kind == "high_super":
            if self.is_player and self.super_meter < self.max_super:
                return
            if self.is_player:
                self.super_meter = 0
            self.supers_used += 1
            self.set_state("high_super")
            self.jump_z = 2.0
            self.vel_z = 690.0
            self.vel_x = 390.0 if self.facing_right else -390.0
            audio.play("super_cast")
            audio.play("jump")

        elif kind == "belly":
            if self.state not in ("punch1", "punch2", "punch3"):
                self.set_state("belly")
                self.jump_z = 2.0
                self.vel_z = 460.0
                self.vel_x = 340.0 if self.facing_right else -340.0
                audio.play("jump")

    def get_attack_info(self):
        if self.hit_registered_this_swing:
            return None

        dir_sign = 1 if self.facing_right else -1
        cx = int(self.pos_x)
        cy = int(self.pos_y - self.jump_z)

        if self.state == "punch1" and 1 <= self.frame_idx <= 2:
            box = pygame.Rect(cx + (15 if dir_sign > 0 else -85), cy - 135, 70, 90)
            return box, 12, False, False

        if self.state == "punch2" and 1 <= self.frame_idx <= 2:
            box = pygame.Rect(cx + (15 if dir_sign > 0 else -95), cy - 135, 80, 90)
            return box, 16, False, False

        if self.state == "punch3" and 1 <= self.frame_idx <= 3:
            box = pygame.Rect(cx + (10 if dir_sign > 0 else -105), cy - 150, 95, 110)
            return box, 25, True, True

        if self.state == "uppercut" and 2 <= self.frame_idx <= 4:
            box = pygame.Rect(cx + (10 if dir_sign > 0 else -100), cy - 155, 90, 120)
            return box, 28, True, True

        if self.state == "slam" and 3 <= self.frame_idx <= 5:
            box = pygame.Rect(cx - 95, cy - 85, 190, 85)
            return box, 26, True, True

        if self.state == "high_super" and 1 <= self.frame_idx <= 6:
            box = pygame.Rect(cx - 75, cy - 110, 150, 110)
            return box, 46, True, True

        if self.state == "belly" and 1 <= self.frame_idx <= 6:
            box = pygame.Rect(cx + (-30 if dir_sign > 0 else -95), cy - 95, 125, 90)
            return box, 28, True, True

        return None

    def take_hit(self, damage, force_knockdown, attacker_x, audio, is_launch=False):
        if self.invuln_timer > 0 or self.state == "knockdown":
            return False

        self.hp = max(0, self.hp - damage)
        self.is_charging = False
        self.charge_timer = 0.0
        knock_dir = 1 if self.pos_x >= attacker_x else -1

        if self.state == "launched" and self.jump_z > 8 and self.hp > 0:
            self.juggle_hits += 1
            if self.juggle_hits <= self.max_juggle_hits:
                self.vel_z = 450.0 if is_launch else 290.0
                self.vel_x = knock_dir * 75.0
                self.frame_idx = 3
                self.anim_timer = 0.0
                audio.play("hurt")
                return True
            else:
                self.juggle_hits = 0
                self.stagger_hits = 0
                self.set_state("knockdown")
                self.vel_x = knock_dir * 260.0
                self.invuln_timer = 0.85
                audio.play("knockdown")
                return True

        if is_launch:
            self.stagger_hits = 0
            self.juggle_hits = 0
            self.set_state("launched")
            self.jump_z = max(self.jump_z, 8.0)
            self.vel_z = 730.0
            self.vel_x = knock_dir * 135.0
            audio.play("knockdown")
            return True

        self.stagger_hits += 1
        if force_knockdown or self.stagger_hits >= 3 or self.hp == 0:
            self.stagger_hits = 0
            self.juggle_hits = 0
            self.set_state("knockdown")
            self.vel_x = knock_dir * 230.0
            self.invuln_timer = 0.85
            audio.play("knockdown")
        else:
            self.set_state("hurt")
            self.vel_x = knock_dir * 95.0
            audio.play("hurt")

        return True

    def update_physics_and_anim(self, dt, audio):
        self.just_landed_super = False

        if self.invuln_timer > 0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        if self.jump_z > 0 or self.vel_z != 0:
            self.jump_z += self.vel_z * dt
            self.vel_z -= self.gravity * dt

            if self.jump_z <= 0:
                self.jump_z = 0.0
                self.vel_z = 0.0
                self.vel_x *= 0.25
                if self.state == "high_super":
                    self.just_landed_super = True
                    audio.play("slam")
                elif self.state == "belly":
                    audio.play("slam")
                elif self.state == "launched":
                    self.juggle_hits = 0
                    self.invuln_timer = 0.65
                    audio.play("slam")

        if abs(self.vel_x) > 1.0:
            self.pos_x += self.vel_x * dt
            drag = 0.985 if self.jump_z > 0 else 0.86
            self.vel_x *= drag
        else:
            self.vel_x = 0.0

        self.pos_x = max(ARENA_LEFT, min(ARENA_RIGHT, self.pos_x))
        self.pos_y = max(ARENA_TOP, min(ARENA_BOTTOM, self.pos_y))

        for item in self.afterimages[:]:
            item[3] -= dt
            if item[3] <= 0:
                self.afterimages.remove(item)

        if self.state == "high_super" and self.jump_z > 10:
            self.afterimage_timer -= dt
            if self.afterimage_timer <= 0:
                self.afterimage_timer = 0.035
                aura = make_golden_aura(self.image)
                self.afterimages.append([aura, self.rect.x, self.rect.y, 0.22])

        frame_durations = {
            "idle": 0.16,
            "walk": 0.09,
            "punch1": 0.06,
            "punch2": 0.06,
            "punch3": 0.075,
            "uppercut": 0.055,
            "slam": 0.085,
            "super": 0.075,
            "high_super": 0.095,
            "belly": 0.085,
            "hurt": 0.07,
            "knockdown": 0.11,
            "launched": 0.09,
        }
        step_time = frame_durations.get(self.state, 0.09)
        self.anim_timer += dt

        bank = self.anims_right if self.facing_right else self.anims_left
        frames = bank.get(self.state, bank["idle"])

        if self.anim_timer >= step_time:
            self.anim_timer = 0.0
            self.frame_idx += 1

            if self.state == "uppercut" and self.frame_idx == 2:
                self.jump_z = max(self.jump_z, 4.0)
                self.vel_z = 360.0
                self.vel_x = 145.0 if self.facing_right else -145.0
                audio.play("jump")

            if self.state in ("high_super", "belly") and self.jump_z > 12:
                max_air_idx = max(1, len(frames) - 3)
                if self.frame_idx > max_air_idx:
                    self.frame_idx = max_air_idx

            if self.state == "launched" and self.jump_z > 10:
                air_hold_idx = min(4, len(frames) - 1)
                if self.frame_idx > air_hold_idx:
                    self.frame_idx = air_hold_idx

            if self.state == "walk" and self.frame_idx in (2, 6):
                audio.play("step")
            elif self.state == "slam" and self.frame_idx == 4:
                audio.play("slam")

            if self.frame_idx >= len(frames):
                if self.state == "walk":
                    self.frame_idx = 1 if len(frames) > 1 else 0
                elif self.state == "punch1" and self.queued_next_hit:
                    self.queued_next_hit = False
                    self.set_state("punch2")
                    self.vel_x = 85.0 if self.facing_right else -85.0
                    audio.play("whoosh")
                elif self.state == "punch2" and self.queued_next_hit:
                    self.queued_next_hit = False
                    self.set_state("punch3")
                    self.vel_x = 120.0 if self.facing_right else -120.0
                    audio.play("whoosh")
                else:
                    self.queued_next_hit = False
                    self.set_state("idle")

        self.image = self._get_frame()
        if self.invuln_timer > 0 and int(self.invuln_timer * 18) % 2 == 0:
            ghost = self.image.copy()
            ghost.set_alpha(120)
            self.image = ghost

        self.rect = self.image.get_rect(
            midbottom=(int(self.pos_x), int(self.pos_y - self.jump_z))
        )
