import math
import random
import sys
import pygame

from config import WIDTH, HEIGHT, FPS, PLAYER_SCALE, BOSS_SCALE
from audio import RetroAudioEngine
from sprites import load_boss_animations
from effects import FloatingDamage, ShockwaveEffect, ComboCounter
from fighter import Fighter
from ui import draw_hud, draw_arena, draw_end_overlay

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Beat 'Em Up Arena — Charged Uppercut & Super")
    clock = pygame.time.Clock()

    font_huge = pygame.font.SysFont("arial", 42, bold=True)
    font_title = pygame.font.SysFont("arial", 22, bold=True)
    font_small = pygame.font.SysFont("arial", 16, bold=True)
    font_dmg = pygame.font.SysFont("arial", 22, bold=True)
    font_dmg_big = pygame.font.SysFont("arial", 30, bold=True)

    audio = RetroAudioEngine()
    player_anims = load_boss_animations(PLAYER_SCALE, enemy_tint=False)
    enemy_anims = load_boss_animations(BOSS_SCALE, enemy_tint=True)

    def reset_match():
        p = Fighter(240, 430, player_anims, is_player=True, max_hp=180)
        e = Fighter(720, 430, enemy_anims, is_player=False, max_hp=260)
        return p, e, ComboCounter(), [], [], None

    player, enemy, combo, dmg_popups, shockwaves, match_result = reset_match()
    ai_timer = 0.6
    shake_timer = 0.0
    show_hitboxes = False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    player, enemy, combo, dmg_popups, shockwaves, match_result = reset_match()
                elif event.key == pygame.K_h:
                    show_hitboxes = not show_hitboxes
                elif event.key == pygame.K_m:
                    audio.toggle_all()
                elif event.key == pygame.K_b:
                    audio.toggle_music()
                elif match_result is None:
                    if event.key in (pygame.K_SPACE, pygame.K_z, pygame.K_j):
                        player.trigger_attack("punch", audio)
                        player.is_charging = True
                        player.charge_timer = 0.0
                    elif event.key == pygame.K_u:
                        player.trigger_attack("uppercut", audio)
                    elif event.key in (pygame.K_x, pygame.K_k):
                        player.trigger_attack("slam", audio)
                    elif event.key == pygame.K_c:
                        player.trigger_attack("high_super", audio)
                    elif event.key == pygame.K_v:
                        player.trigger_attack("belly", audio)

            elif event.type == pygame.KEYUP and match_result is None:
                if event.key in (pygame.K_SPACE, pygame.K_z, pygame.K_j):
                    if player.is_charging and player.charge_timer >= 0.35:
                        player.trigger_attack("uppercut", audio)
                    player.is_charging = False
                    player.charge_timer = 0.0

        keys = pygame.key.get_pressed()
        if match_result is None:
            if player.is_charging and (keys[pygame.K_SPACE] or keys[pygame.K_z] or keys[pygame.K_j]):
                player.charge_timer += dt
                if player.charge_timer >= 0.45:
                    player.is_charging = False
                    player.charge_timer = 0.0
                    player.trigger_attack("uppercut", audio)

            if player.hp > 0 and player.state in ("idle", "walk"):
                dx, dy = 0, 0
                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    dx = -1
                    player.facing_right = False
                elif keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    dx = 1
                    player.facing_right = True

                if keys[pygame.K_UP] or keys[pygame.K_w]:
                    dy = -1
                elif keys[pygame.K_DOWN] or keys[pygame.K_s]:
                    dy = 1

                if dx != 0 or dy != 0:
                    if dx != 0 and dy != 0:
                        dx *= 0.7071
                        dy *= 0.7071
                    player.pos_x += dx * player.speed * dt
                    player.pos_y += dy * player.speed * dt
                    player.set_state("walk")
                else:
                    player.set_state("idle")

            if enemy.hp > 0 and player.hp > 0 and enemy.state in ("idle", "walk"):
                dist_x = player.pos_x - enemy.pos_x
                dist_y = player.pos_y - enemy.pos_y
                enemy.facing_right = dist_x >= 0

                ai_timer -= dt
                if abs(dist_x) < 105 and abs(dist_y) < 26:
                    enemy.set_state("idle")
                    if ai_timer <= 0:
                        choice = random.choice(["punch", "punch", "slam", "uppercut"])
                        enemy.trigger_attack(choice, audio)
                        ai_timer = random.uniform(0.65, 1.15)
                elif 230 < abs(dist_x) < 360 and abs(dist_y) < 32 and ai_timer <= 0:
                    enemy.trigger_attack("belly", audio)
                    ai_timer = 1.5
                else:
                    mv_x = 1 if dist_x > 85 else (-1 if dist_x < -85 else 0)
                    mv_y = 1 if dist_y > 12 else (-1 if dist_y < -12 else 0)
                    if mv_x != 0 or mv_y != 0:
                        enemy.pos_x += mv_x * enemy.speed * dt
                        enemy.pos_y += mv_y * enemy.speed * 0.85 * dt
                        enemy.set_state("walk")
                    else:
                        enemy.set_state("idle")

        player.update_physics_and_anim(dt, audio)
        enemy.update_physics_and_anim(dt, audio)
        combo.update(dt)

        for f in (player, enemy):
            if f.just_landed_super:
                shockwaves.append(ShockwaveEffect(f.pos_x, f.pos_y))
                shake_timer = 0.25

        p_atk = player.get_attack_info()
        if p_atk and enemy.hp > 0 and match_result is None:
            atk_box, dmg, kd, heavy = p_atk
            enemy_hurtbox = pygame.Rect(
                int(enemy.pos_x) - 38, int(enemy.pos_y - enemy.jump_z) - 115, 76, 115
            )
            if atk_box.colliderect(enemy_hurtbox) and abs(player.pos_y - enemy.pos_y) < 34:
                if enemy.take_hit(dmg, kd, player.pos_x, audio):
                    player.hit_registered_this_swing = True
                    player.total_damage_dealt += dmg
                    combo.register_hit(dmg)
                    dmg_popups.append(
                        FloatingDamage(enemy.pos_x, enemy.pos_y - enemy.jump_z - 125, dmg, heavy)
                    )
                    if player.state != "high_super":
                        player.add_super(24 if heavy else 15, audio)
                    audio.play("hit_heavy" if heavy else "hit_light")
                    if heavy:
                        shake_timer = 0.18

        e_atk = enemy.get_attack_info()
        if e_atk and player.hp > 0 and match_result is None:
            atk_box, dmg, kd, heavy = e_atk
            player_hurtbox = pygame.Rect(
                int(player.pos_x) - 34, int(player.pos_y - player.jump_z) - 105, 68, 105
            )
            if atk_box.colliderect(player_hurtbox) and abs(player.pos_y - enemy.pos_y) < 34:
                if player.take_hit(dmg, kd, enemy.pos_x, audio):
                    enemy.hit_registered_this_swing = True
                    combo.reset()
                    player.add_super(8, audio)
                    dmg_popups.append(
                        FloatingDamage(player.pos_x, player.pos_y - player.jump_z - 115, dmg, heavy)
                    )
                    audio.play("hit_heavy" if heavy else "hit_light")
                    if heavy:
                        shake_timer = 0.16

        if match_result is None:
            if enemy.hp <= 0:
                match_result = "win"
                audio.play("win")
            elif player.hp <= 0:
                match_result = "lose"
                audio.play("lose")

        off_x, off_y = 0, 0
        if shake_timer > 0:
            shake_timer = max(0.0, shake_timer - dt)
            off_x = random.randint(-5, 5)
            off_y = random.randint(-5, 5)

        draw_arena(screen, off_x, off_y)

        for sw in shockwaves[:]:
            sw.update(dt)
            sw.draw(screen, off_x, off_y)
            if sw.timer <= 0:
                shockwaves.remove(sw)

        fighters = sorted([player, enemy], key=lambda f: f.pos_y)
        for f in fighters:
            for aura_surf, ax, ay, _ in f.afterimages:
                screen.blit(aura_surf, (ax + off_x, ay + off_y))

            if f.is_charging and f.charge_timer > 0.12:
                rad = int(28 + 18 * math.sin(pygame.time.get_ticks() * 0.03))
                pygame.draw.circle(
                    screen,
                    (255, 220, 60),
                    (int(f.pos_x) + off_x, int(f.pos_y - f.jump_z) - 65 + off_y),
                    rad,
                    3,
                )

            screen.blit(f.image, (f.rect.x + off_x, f.rect.y + off_y))

            if show_hitboxes:
                atk = f.get_attack_info()
                if atk:
                    pygame.draw.rect(screen, (255, 60, 60), atk[0], 2)

        for pop in dmg_popups[:]:
            pop.update(dt)
            pop.draw(screen, font_dmg, font_dmg_big)
            if pop.timer <= 0:
                dmg_popups.remove(pop)

        draw_hud(screen, player, enemy, combo, font_small)
        combo.draw(screen, font_title, font_small)

        help_txt = "[WASD/Arrows] Move   [Space/Z] Combo   [Hold Space/U] Uppercut   [C] Super   [X] Slam   [V] Belly   [R] Restart"
        h_lbl = font_small.render(help_txt, True, (185, 195, 210))
        screen.blit(h_lbl, (WIDTH // 2 - h_lbl.get_width() // 2, HEIGHT - 24))

        if match_result is not None:
            draw_end_overlay(screen, match_result == "win", player, combo, font_huge, font_title, font_small)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
