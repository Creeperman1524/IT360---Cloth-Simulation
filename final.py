# Final Project - Cloth Simulation using PBD
# Adapted From: https://editor.p5js.org/Anthony114/sketches/m7iHwql_6
# Author: Anthony Margiotto

import math
import time
from typing import List

import glfw
from OpenGL.GL import *

SUB_TICKS = 6  # How many physics steps per rendered frame

ROWS = 35  #
COLS = 25
SPACING = 25

K = 1000  # Strength of the springs

WIDTH = 640 * 2  # The width of the screen
HEIGHT = 480 * 2  # The height of the screen

GRAB_RADIUS = 20

BREAK_THRESHOLD = 6.0  # 600% length will break the spring


class Circle:

    def __init__(self, x: float, y: float, pinned=False) -> None:
        """Initializes a circle in a random place moving in a random direction"""

        # Position
        self.x = x
        self.y = y

        # Velocity
        self.dx: float = 0
        self.dy: float = 0

        # Force/Acceleration (they are the same if we consider all particles the same mass)
        self.ddx: float = 0
        self.ddy: float = 0

        # Pinned point
        self.pinned = pinned

        # If the point is grabbed by the cursor
        self.grabbed = False

    def tick(self, dt: float = 1) -> None:
        """Tick the circle by calculating its forces and updating its position and velocity"""

        # Don't move pinned or grabbed points using forces
        if self.pinned or self.grabbed:
            self.ddx = 0
            self.ddy = 0
            self.dx = 0
            self.dy = 0
            return

        # Gravity
        self.ddy += -50

        # Add the acceleration to the velocity each frame
        self.dx += self.ddx * dt
        self.dy += self.ddy * dt

        # Introduce some friction
        self.dx *= 0.99
        self.dy *= 0.99

        # Add the velocity to the position each frame
        self.x += self.dx * dt
        self.y += self.dy * dt

        # Reset the force so we don't accumulate it
        self.ddx = 0
        self.ddy = 0

    def constrain(self) -> None:
        """Constraint the circle to the boundary, bouncing off the floor and staying without the walls"""
        # Hit the wall on either side
        if self.x > WIDTH:
            self.x = WIDTH
        elif self.x < -WIDTH:
            self.x = -WIDTH

        # Bounce off the floor
        if self.y < -HEIGHT:
            self.y = -HEIGHT
            self.dy *= -1


class Spring:
    def __init__(self, k: float, rest_length: float, a: Circle, b: Circle) -> None:
        """Creates a spring between two circles with strength `k` and length `rest_length`"""
        self.k = k
        self.rest_length = rest_length
        self.a = a
        self.b = b

        # Marks whether the spring has been broken
        self.broken = False

    def tick(self):
        """Tick the spring by applying the forces to the circles it connects based on how far its stretches"""

        forceX = self.b.x - self.a.x
        forceY = self.b.y - self.a.y

        d = distance(self.a.x, self.a.y, self.b.x, self.b.y)

        # Break the spring if it gets too long
        if d > self.rest_length * BREAK_THRESHOLD:
            self.broken = True
            return

        delta = d - self.rest_length

        # No divide by 0 errors
        if d == 0:
            return

        forceXNorm = forceX / d
        forceYNorm = forceY / d

        forceXNorm *= self.k * delta
        forceYNorm *= self.k * delta

        # Apply the forces to both particles, in equal and opposite directions
        self.a.ddx += forceXNorm
        self.a.ddy += forceYNorm

        self.b.ddx += forceXNorm * -1
        self.b.ddy += forceYNorm * -1


def distance(x1, y1, x2, y2) -> float:
    """Calculates the distance between two points (x1, y1), (x2, y2)"""
    return math.hypot(x1 - x2, y1 - y2)


grabbed_circle = None


def mouse_button_callback(window, button, action, mods):
    """Allows for clicking and dragging parts of the cloth"""
    global grabbed_circle

    if button != glfw.MOUSE_BUTTON_LEFT:
        return

    if action == glfw.PRESS:
        # Get mouse position
        mouse_x, mouse_y = glfw.get_cursor_pos(window)

        # Convert screen coordinates to simulation coordinates
        world_x = mouse_x * 2 - WIDTH
        world_y = HEIGHT - mouse_y * 2

        # Find the closest particle
        closest = None
        closest_distance = GRAB_RADIUS

        for c in circles:
            # Don't grab permanently pinned particles
            if c.pinned:
                continue

            d = distance(world_x, world_y, c.x, c.y)

            if d < closest_distance:
                closest = c
                closest_distance = d

        if closest is not None:
            grabbed_circle = closest
            grabbed_circle.grabbed = True

    elif action == glfw.RELEASE:
        if grabbed_circle is not None:
            grabbed_circle.grabbed = False
            grabbed_circle = None


def draw_cloth():
    """Draw cloth polygons on the springs that exist"""

    # Build a lookup of all intact spring connections
    connected = {frozenset((id(s.a), id(s.b))) for s in springs if not s.broken}

    glBegin(GL_QUADS)

    for j in range(ROWS - 1):
        for i in range(COLS - 1):

            top_left = circles[j * COLS + i]
            top_right = circles[j * COLS + i + 1]
            bottom_left = circles[(j + 1) * COLS + i]
            bottom_right = circles[(j + 1) * COLS + i + 1]

            # Check all four edges of this square
            edges = [
                frozenset((id(top_left), id(top_right))),
                frozenset((id(top_right), id(bottom_right))),
                frozenset((id(bottom_right), id(bottom_left))),
                frozenset((id(bottom_left), id(top_left))),
            ]

            # Checks if all of the edges are in the "connected" set
            # If not, don't draw the square
            if not all(edge in connected for edge in edges):
                continue

            # Alternate colors
            if (i + j) % 2 == 0:
                glColor3f(0.15, 0.45, 0.75)
            else:
                glColor3f(0.12, 0.40, 0.68)

            # Add the verticies to the polygon
            glVertex2f(top_left.x / WIDTH, top_left.y / HEIGHT)
            glVertex2f(top_right.x / WIDTH, top_right.y / HEIGHT)
            glVertex2f(bottom_right.x / WIDTH, bottom_right.y / HEIGHT)
            glVertex2f(bottom_left.x / WIDTH, bottom_left.y / HEIGHT)

    glEnd()


# Initialize the library
if not glfw.init():
    exit()

# Create a windowed mode window and its OpenGL context
window = glfw.create_window(WIDTH, HEIGHT, "Final Project", None, None)
if not window:
    glfw.terminate()
    exit()

# Make the window's context current
glfw.make_context_current(window)

# Set callbacks
glfw.set_mouse_button_callback(window, mouse_button_callback)

circles: List[Circle] = []
springs: List[Spring] = []

startX = -(SPACING * (COLS - 1)) / 2
startY = HEIGHT

# Create the cloth using circles and springs
for j in range(ROWS):
    for i in range(COLS):
        circles.append(Circle(startX + i * SPACING, startY - j * SPACING, j == 0))

        if i > 0 and j > 0:
            a = circles[i + j * COLS]
            b = circles[i - 1 + j * COLS]
            c = circles[i + (j - 1) * COLS]
            springs.append(Spring(K, SPACING, a, b))
            springs.append(Spring(K, SPACING, a, c))

            # Diagonal
            # Top-left to bottom-right
            d = circles[i - 1 + (j - 1) * COLS]
            springs.append(Spring(K, SPACING * math.sqrt(2), a, d))

            # Top-right to bottom-left
            e = circles[i + (j - 1) * COLS]
            f = circles[i - 1 + j * COLS]
            springs.append(Spring(K, SPACING * math.sqrt(2), e, f))

        # Edge cases
        if i == 0 and j > 0:
            a = circles[i + j * COLS]
            b = circles[i + (j - 1) * COLS]
            springs.append(Spring(K, SPACING, a, b))

        if i > 0 and j == 0:
            a = circles[i + j * COLS]
            b = circles[i - 1 + j * COLS]
            springs.append(Spring(K, SPACING, a, b))

last_time: float = time.time()
fps: float = 0
fps_avg: float = 0
total_time: float = 0
frames: int = 0
update_time: float = 0
update_frames: int = 0

# Main loop
while not glfw.window_should_close(window):
    # Clear the screen with black color
    glClearColor(0.87, 0.905, 0.937, 1.0)  # Background white
    glClear(GL_COLOR_BUFFER_BIT)

    t = time.time()
    dt = t - last_time
    last_time = t

    total_time += dt
    frames += 1

    update_time += dt
    update_frames += 1

    if update_time > 1:
        fps = update_frames / update_time
        fps_avg = frames / total_time
        update_time = 0
        update_frames = 0

        print(f"FPS: {fps:.2f}\nAverage FPS: {fps_avg:.2f}", end="")
        print(f"\033[2F\033[J", end="")  # Clears the line so it can rewrite the numbers

    # Update grabbed particle position
    if grabbed_circle is not None:
        mouse_x, mouse_y = glfw.get_cursor_pos(window)

        grabbed_circle.x = mouse_x * 2 - WIDTH
        grabbed_circle.y = HEIGHT - mouse_y * 2

        # Prevent accumulated forces from affecting the particle
        grabbed_circle.dx = 0
        grabbed_circle.dy = 0

    # Loop through the physics multiple times per frame for more accuracy
    # and prevent the simulation from blowing up
    for _ in range(SUB_TICKS):
        # Apply the constraints
        for s in springs:
            # Apply the force to the attached circles
            s.tick()

        # Permanently remove broken springs
        springs[:] = [s for s in springs if not s.broken]

        for c in circles:
            # Moves the circles
            c.tick(dt / SUB_TICKS)

            # Constrains the circle
            c.constrain()

    # Render the cloth based on the circles
    draw_cloth()

    # Swap front and back buffers
    glfw.swap_buffers(window)

    # Poll for and process events
    glfw.poll_events()

# Terminate GLFW
glfw.terminate()
