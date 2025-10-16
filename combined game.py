import pygame
import sys
import math
import random

pygame.init()

# Constants
WIDTH, HEIGHT = 960, 540
FPS = 50
GRAVITY = 1
JUMP_POWER = 18
PLAYER_SPEED = 7
GROUND_LEVEL = HEIGHT - 100
DASH_SPEED = 20
DASH_COOLDOWN = 60  # frames

# Colors
BLACK = (0, 0, 0)
SKY = (30, 30, 60)
WHITE = (255, 255, 255)
RED = (200, 50, 50)
GRAY = (120, 120, 120)
YELLOW = (240, 220, 50)
GREEN = (50, 220, 100)
ORANGE = (255, 140, 0)

# Setup window
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Boss Fight Prototype")
clock = pygame.time.Clock()

# Player setup
player_width, player_height = 50, 70


class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((player_width, player_height))
        self.image.fill(WHITE)
        self.rect = self.image.get_rect(midbottom=(200, GROUND_LEVEL))
        self.vel_y = 0
        self.on_ground = True
        self.facing_right = True
        self.attacking = False
        self.attack_timer = 0
        self.health = 5
        self.dashing = False
        self.dash_timer = 0
        self.dash_cooldown = 0

    def handle_input(self, keys, mouse_buttons):
        if not self.dashing:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.rect.x -= PLAYER_SPEED
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.rect.x += PLAYER_SPEED
            if keys[pygame.K_SPACE] and self.on_ground:
                self.vel_y = -JUMP_POWER
                self.on_ground = False
            if mouse_buttons[0] and not self.attacking:
                self.attack()
            if keys[pygame.K_LSHIFT] and self.dash_cooldown == 0:
                self.start_dash()

    def start_dash(self):
        self.dashing = True
        self.dash_timer = 10
        self.dash_cooldown = DASH_COOLDOWN

    def attack(self):
        self.attacking = True
        self.attack_timer = 10

    def apply_gravity(self):
        self.rect.y += self.vel_y
        self.vel_y += GRAVITY
        if self.rect.bottom >= GROUND_LEVEL:
            self.rect.bottom = GROUND_LEVEL
            self.vel_y = 0
            self.on_ground = True

    def dash(self):
        if self.dash_timer > 0:
            dash_direction = 1 if self.facing_right else -1
            self.rect.x += dash_direction * DASH_SPEED
            self.dash_timer -= 1
        else:
            self.dashing = False

    def update(self, enemy):
        keys = pygame.key.get_pressed()
        mouse_buttons = pygame.mouse.get_pressed()

        # Always face the enemy
        self.facing_right = enemy.rect.centerx > self.rect.centerx

        if self.dash_cooldown > 0:
            self.dash_cooldown -= 1

        if self.dashing:
            self.dash()
        else:
            self.handle_input(keys, mouse_buttons)

        self.apply_gravity()

        if self.attacking:
            self.attack_timer -= 1
            if self.attack_timer <= 0:
                self.attacking = False

    def get_attack_rect(self):
        if not self.attacking:
            return None
        offset = 40 if self.facing_right else -60
        return pygame.Rect(self.rect.centerx + offset, self.rect.centery - 20, 40, 40)


class Projectile(pygame.sprite.Sprite):
    def __init__(self, x, y, target_pos):
        super().__init__()
        self.image = pygame.Surface((10, 10))
        self.image.fill(ORANGE)
        self.rect = self.image.get_rect(center=(x, y))
        angle = math.atan2(target_pos[1] - y, target_pos[0] - x)
        self.speed = 7
        self.vel_x = math.cos(angle) * self.speed
        self.vel_y = math.sin(angle) * self.speed

    def update(self):
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y
        if not (0 < self.rect.x < WIDTH and 0 < self.rect.y < HEIGHT):
            self.kill()


class Enemy(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((60, 60))
        self.image.fill(RED)
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.max_health = 100
        self.health = self.max_health
        self.shoot_timer = 0
        self.follow_speed = 3
        self.jump_timer = random.randint(90, 150)
        self.vel_y = 0
        self.on_ground = True
        self.phase_timer = 0
        self.stunned = False
        self.stun_duration = 0
        self.alive = True

    def follow_player(self, player):
        distance = abs(self.rect.centerx - player.rect.centerx)
        if distance > 60:
            speed = self.follow_speed if distance > 150 else self.follow_speed + 1.5
            if player.rect.centerx < self.rect.centerx:
                self.rect.x -= speed
            else:
                self.rect.x += speed

    def apply_gravity(self):
        self.rect.y += self.vel_y
        self.vel_y += GRAVITY
        if self.rect.bottom >= GROUND_LEVEL:
            self.rect.bottom = GROUND_LEVEL
            self.vel_y = 0
            self.on_ground = True

    def jump_toward_player(self, player):
        if self.on_ground and self.jump_timer <= 0:
            self.vel_y = -15
            self.on_ground = False
            self.jump_timer = random.randint(90, 150)
        else:
            self.jump_timer -= 1

    def shoot_projectile(self, player, projectiles_group):
        if self.shoot_timer % 30 == 0:
            bullet = Projectile(self.rect.centerx, self.rect.centery, player.rect.center)
            projectiles_group.add(bullet)

    def update(self, player, projectiles_group):
        if self.health <= 0:
            self.alive = False
            return

        if not self.stunned:
            self.phase_timer += 1
            if self.phase_timer >= 1200:  # 20 seconds
                self.stunned = True
                self.stun_duration = 300  # 5 seconds
                self.image.fill(GRAY)
                print("Boss STUNNED! Attack now!")
                return

            self.follow_player(player)
            self.jump_toward_player(player)
            self.apply_gravity()
            self.shoot_timer += 1
            self.shoot_projectile(player, projectiles_group)

        else:
            self.stun_duration -= 1
            if self.stun_duration <= 0:
                self.stunned = False
                self.phase_timer = 0
                self.image.fill(RED)
                print("Boss recovered!")


class Sun(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = pygame.Surface((100, 100))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect(center=(WIDTH // 2, 100))
        self.shoot_timer = 0
        self.wave_interval = 90
        self.flare_count = 8

    def shoot_solar_flares(self, projectiles_group):
        for i in range(self.flare_count):
            x = random.randint(50, WIDTH - 50)
            target_y = HEIGHT
            bullet = Projectile(x, self.rect.bottom, (x, target_y))
            bullet.image.fill(ORANGE)
            bullet.speed = 10
            bullet.vel_x = 0
            bullet.vel_y = bullet.speed
            projectiles_group.add(bullet)
        print("Solar flare wave launched!")

    def update(self, player, projectiles_group):
        self.shoot_timer += 1
        if self.shoot_timer % self.wave_interval == 0:
            self.shoot_solar_flares(projectiles_group)


# Groups
player = Player()
enemy = Enemy(700, GROUND_LEVEL)
projectiles = pygame.sprite.Group()
all_sprites = pygame.sprite.Group(player, enemy)

sun = None  # Sun placeholder
font = pygame.font.SysFont("consolas", 64)
small_font = pygame.font.SysFont("consolas", 32)

game_over = False

# Game loop
while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    keys = pygame.key.get_pressed()

    if not game_over and enemy.alive:
        player.update(enemy)
        enemy.update(player, projectiles)
        projectiles.update()

        if enemy.stunned and sun is None:
            sun = Sun()
            all_sprites.add(sun)
            print("Sun appeared!")

        if enemy.stunned and sun:
            sun.update(player, projectiles)

        if not enemy.stunned and sun:
            sun.kill()
            sun = None

    attack_rect = player.get_attack_rect()
    if attack_rect and enemy.rect.colliderect(attack_rect) and enemy.alive:
        enemy.health -= enemy.max_health * 0.01
        print(f"Enemy hit! Health = {enemy.health:.1f}")
        if enemy.health <= 0:
            print("You Win!")
            enemy.image.fill(GREEN)
            projectiles.empty()

    for proj in projectiles:
        if player.rect.colliderect(proj.rect):
            player.health -= 1
            proj.kill()
            print(f"Player hit! Health = {player.health}")
            if player.health <= 0:
                print("YOU DIED")
                game_over = True

    screen.fill(SKY)
    pygame.draw.rect(screen, (50, 40, 80), (0, GROUND_LEVEL, WIDTH, 100))
    all_sprites.draw(screen)
    projectiles.draw(screen)

    if attack_rect:
        pygame.draw.rect(screen, YELLOW, attack_rect, 2)

    pygame.draw.rect(screen, RED, (30, 30, 100, 15))
    pygame.draw.rect(screen, GREEN, (30, 30, 20 * player.health, 15))

    pygame.draw.rect(screen, RED, (WIDTH // 2 - 200, 40, 400, 20))
    boss_health_width = int((enemy.health / enemy.max_health) * 400)
    pygame.draw.rect(screen, GREEN, (WIDTH // 2 - 200, 40, boss_health_width, 20))
    boss_name = small_font.render("BOSS", True, WHITE)
    screen.blit(boss_name, (WIDTH // 2 - 30, 10))

    if game_over:
        lose_text = font.render("YOU DIED", True, RED)
        restart_text = small_font.render("Press R to Restart", True, WHITE)
        screen.blit(lose_text, (WIDTH // 2 - 150, HEIGHT // 2 - 80))
        screen.blit(restart_text, (WIDTH // 2 - 150, HEIGHT // 2))
        if keys[pygame.K_r]:
            game_over = False
            player.health = 5
            player.rect.midbottom = (200, GROUND_LEVEL)
            enemy.health = enemy.max_health
            enemy.image.fill(RED)
            enemy.alive = True
            projectiles.empty()
            if sun:
                sun.kill()
                sun = None

    if not enemy.alive:
        win_text = font.render("YOU WIN!", True, YELLOW)
        sub_text = small_font.render("Press R to Restart", True, WHITE)
        screen.blit(win_text, (WIDTH // 2 - 160, HEIGHT // 2 - 80))
        screen.blit(sub_text, (WIDTH // 2 - 150, HEIGHT // 2))
        if keys[pygame.K_r]:
            enemy.health = enemy.max_health
            enemy.alive = True
            enemy.image.fill(RED)
            player.health = 5
            player.rect.midbottom = (200, GROUND_LEVEL)
            projectiles.empty()
            if sun:
                sun.kill()
                sun = None

    pygame.display.flip()
    clock.tick(FPS)
    