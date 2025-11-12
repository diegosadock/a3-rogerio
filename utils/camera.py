"""Câmera em primeira pessoa com controles de movimentação"""
import numpy as np
import glfw
from math import cos, sin, radians


def perspective(fov, aspect, near, far):
    """Cria matriz de projeção perspectiva."""
    f = 1.0 / np.tan(radians(fov) / 2.0)
    return np.array([
        [f / aspect, 0, 0, 0],
        [0, f, 0, 0],
        [0, 0, (far + near) / (near - far), (2 * far * near) / (near - far)],
        [0, 0, -1, 0]
    ], dtype=np.float32)


class FirstPersonCamera:
    """Câmera em primeira pessoa com controles WASD + mouse + corrida + pulo."""
    
    def __init__(self, position=None, yaw=0.0, pitch=0.0):
        self.position = position if position is not None else np.array([0.0, 2.0, 0.0], dtype=np.float32)
        self.yaw = yaw  # Ângulo horizontal (graus)
        self.pitch = pitch  # Ângulo vertical (graus)
        self.front = np.array([0.0, 0.0, -1.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.right = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        self.world_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        
        # Velocidades
        self.move_speed = 15.0  # m/s
        self.sprint_speed = 30.0  # m/s (correndo)
        self.mouse_sensitivity = 0.1
        
        # Estado do pulo
        self.velocity_y = 0.0
        self.is_jumping = False
        self.jump_strength = 10.0
        self.gravity = -25.0
        
        # Mouse
        self.last_x = 640
        self.last_y = 360
        self.first_mouse = True
        
        self.update_vectors()
    
    def update_vectors(self):
        """Atualiza vetores da câmera baseado em yaw e pitch."""
        front = np.array([
            cos(radians(self.yaw)) * cos(radians(self.pitch)),
            sin(radians(self.pitch)),
            sin(radians(self.yaw)) * cos(radians(self.pitch))
        ], dtype=np.float32)
        self.front = front / np.linalg.norm(front)
        self.right = np.cross(self.front, self.world_up)
        self.right = self.right / np.linalg.norm(self.right)
        self.up = np.cross(self.right, self.front)
        self.up = self.up / np.linalg.norm(self.up)
    
    def get_forward(self):
        """Retorna vetor forward para movimento (sem componente Y)."""
        return self.front
    
    def process_mouse(self, xpos, ypos):
        """Processa movimento do mouse."""
        if self.first_mouse:
            self.last_x = xpos
            self.last_y = ypos
            self.first_mouse = False
        
        xoffset = xpos - self.last_x
        yoffset = self.last_y - ypos  # Invertido pois Y vai de baixo pra cima
        self.last_x = xpos
        self.last_y = ypos
        
        xoffset *= self.mouse_sensitivity
        yoffset *= self.mouse_sensitivity
        
        self.yaw += xoffset
        self.pitch += yoffset
        
        # Limita pitch para não virar a câmera
        if self.pitch > 89.0:
            self.pitch = 89.0
        if self.pitch < -89.0:
            self.pitch = -89.0
        
        self.update_vectors()
    
    def update(self, window, dt, terrain_height_func, controls=None, obstacles=None, speed_multiplier=1.0):
        """Atualiza posição da câmera baseado em input.
        controls: dict com mapeamento de ações para teclas glfw (e.g., {'forward': glfw.KEY_W, ...})
        """
        if controls is None:
            controls = {
                'forward': glfw.KEY_W,
                'back': glfw.KEY_S,
                'left': glfw.KEY_A,
                'right': glfw.KEY_D,
                'jump': glfw.KEY_SPACE,
                'sprint': glfw.KEY_LEFT_SHIFT,
            }

        # Mouse
        xpos, ypos = glfw.get_cursor_pos(window)
        self.process_mouse(xpos, ypos)

        # Velocidade (normal ou correndo)
        sprint_key = controls.get('sprint', glfw.KEY_LEFT_SHIFT)
        base_speed = self.sprint_speed if glfw.get_key(window, sprint_key) == glfw.PRESS else self.move_speed
        speed = base_speed * max(0.1, speed_multiplier)
        velocity = speed * dt

        # Movimento horizontal
        move_dir = np.zeros(3, dtype=np.float32)
        if glfw.get_key(window, controls.get('forward', glfw.KEY_W)) == glfw.PRESS:
            forward = np.array([self.front[0], 0.0, self.front[2]], dtype=np.float32)
            if np.linalg.norm(forward) > 0:
                forward /= np.linalg.norm(forward)
            move_dir += forward
        if glfw.get_key(window, controls.get('back', glfw.KEY_S)) == glfw.PRESS:
            forward = np.array([self.front[0], 0.0, self.front[2]], dtype=np.float32)
            if np.linalg.norm(forward) > 0:
                forward /= np.linalg.norm(forward)
            move_dir -= forward
        if glfw.get_key(window, controls.get('left', glfw.KEY_A)) == glfw.PRESS:
            move_dir -= self.right
        if glfw.get_key(window, controls.get('right', glfw.KEY_D)) == glfw.PRESS:
            move_dir += self.right
        
        # Normaliza direção se houver movimento
        if np.linalg.norm(move_dir) > 0:
            move_dir = move_dir / np.linalg.norm(move_dir)
            new_pos = self.position + move_dir * velocity
            
            # BORDA DO MUNDO: Limita movimento para não sair do terreno (300m x 300m)
            world_limit = 145.0  # 150m - 5m de margem
            
            # Verifica colisão com bordas antes de aplicar
            hit_border = False
            if new_pos[0] < -world_limit or new_pos[0] > world_limit:
                hit_border = True
                new_pos[0] = np.clip(new_pos[0], -world_limit, world_limit)
            if new_pos[2] < -world_limit or new_pos[2] > world_limit:
                hit_border = True
                new_pos[2] = np.clip(new_pos[2], -world_limit, world_limit)
            
            # Colisão simples com obstáculos (círculos 2D): obstacles = [(x,z,radius), ...]
            if obstacles:
                player_radius = 0.4
                # Itera e empurra para fora se penetrar
                for ox, oz, orad in obstacles:
                    dx = new_pos[0] - ox
                    dz = new_pos[2] - oz
                    dist = np.sqrt(dx*dx + dz*dz)
                    min_dist = orad + player_radius
                    if dist < min_dist and dist > 1e-5:
                        push = (min_dist - dist)
                        nx = dx / dist
                        nz = dz / dist
                        new_pos[0] += nx * push
                        new_pos[2] += nz * push
                    elif dist < min_dist and dist <= 1e-5:
                        # Se exatamente em cima, empurra arbitrário
                        new_pos[0] += min_dist
                # Segunda passada rápida para garantir não encavalado
                for ox, oz, orad in obstacles:
                    dx = new_pos[0] - ox
                    dz = new_pos[2] - oz
                    dist = np.sqrt(dx*dx + dz*dz)
                    min_dist = orad + player_radius
                    if dist < min_dist and dist > 1e-5:
                        push = (min_dist - dist)
                        nx = dx / dist
                        nz = dz / dist
                        new_pos[0] += nx * push
                        new_pos[2] += nz * push
            self.position = new_pos
        
        # Pulo (Espaço)
        ground_height = terrain_height_func(self.position[0], self.position[2]) + 2.0
        if glfw.get_key(window, controls.get('jump', glfw.KEY_SPACE)) == glfw.PRESS and not self.is_jumping:
            if abs(self.position[1] - ground_height) < 0.5:
                self.velocity_y = self.jump_strength
                self.is_jumping = True
        
        # Aplica gravidade
        self.velocity_y += self.gravity * dt
        self.position[1] += self.velocity_y * dt
        
        # Colisão com o chão
        if self.position[1] <= ground_height:
            self.position[1] = ground_height
            self.velocity_y = 0.0
            self.is_jumping = False
        
        # Garantir que sempre esteja dentro dos limites (segurança extra)
        world_limit = 145.0
        self.position[0] = np.clip(self.position[0], -world_limit, world_limit)
        self.position[2] = np.clip(self.position[2], -world_limit, world_limit)
    
    def get_view_matrix(self):
        """Retorna matriz view."""
        return self.look_at(self.position, self.position + self.front, self.up)
    
    @staticmethod
    def look_at(eye, center, up):
        """Cria matriz view look-at."""
        f = center - eye
        f = f / np.linalg.norm(f)
        s = np.cross(f, up)
        s = s / np.linalg.norm(s)
        u = np.cross(s, f)
        
        result = np.identity(4, dtype=np.float32)
        result[0, 0] = s[0]
        result[1, 0] = s[1]
        result[2, 0] = s[2]
        result[0, 1] = u[0]
        result[1, 1] = u[1]
        result[2, 1] = u[2]
        result[0, 2] = -f[0]
        result[1, 2] = -f[1]
        result[2, 2] = -f[2]
        result[3, 0] = -np.dot(s, eye)
        result[3, 1] = -np.dot(u, eye)
        result[3, 2] = np.dot(f, eye)
        
        return result
