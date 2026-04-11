from enum import Enum


class CharacterState(Enum):
    IDLE = "idle"
    WALKING = "walking"
    PAUSED = "paused"


class WalkPhase(Enum):
    ACCELERATING = "accelerating"
    FULL_SPEED = "full_speed"
    DECELERATING = "decelerating"


class Character:
    # Timing constants (in seconds)
    ACCEL_DURATION = 0.75
    FULL_SPEED_DURATION = 3.75
    DECEL_DURATION = 0.75
    WALK_DURATION = 5.25  # Total walking duration
    PAUSE_DURATION = 2.0

    # Sprite animation constants
    SPRITE_FPS = 15
    TOTAL_FRAMES = 8
    SPRITE_FRAME_DURATION = 1.0 / SPRITE_FPS  # Time per frame

    def __init__(self, name: str, role: str):
        # Character identity
        self.name = name
        self.role = role

        # Position and orientation
        self.x = 0.0
        self.y = 0.0
        self.facing_right = True
        self.visible = True

        # State management
        self.state = CharacterState.IDLE

        # Walking state variables
        self.walk_start_x = 0.0
        self.walk_distance = 0.0
        self.walk_elapsed = 0.0
        self.walk_phase = WalkPhase.ACCELERATING

        # Sprite animation
        self.sprite_frame = 0
        self.sprite_frame_timer = 0.0

        # Idle timing
        self.idle_elapsed = 0.0

    def start_walk(self, start_x: float, distance: float) -> None:
        """
        Start a walking action.

        Args:
            start_x: Initial x position
            distance: Distance to walk (positive = right, negative = left)
        """
        self.state = CharacterState.WALKING
        self.walk_start_x = start_x
        self.walk_distance = distance
        self.walk_elapsed = 0.0
        self.walk_phase = WalkPhase.ACCELERATING
        self.sprite_frame = 0
        self.sprite_frame_timer = 0.0

        # Set facing direction based on distance
        self.facing_right = distance >= 0

    def _get_walk_progress(self) -> float:
        """
        Calculate walking progress (0.0 to 1.0) and determine current phase.

        Returns:
            Progress from 0.0 to 1.0
        """
        if self.walk_elapsed <= self.ACCEL_DURATION:
            # Accelerating phase
            self.walk_phase = WalkPhase.ACCELERATING
            return (self.walk_elapsed / self.ACCEL_DURATION) * (self.walk_elapsed / self.ACCEL_DURATION)
        elif self.walk_elapsed <= self.ACCEL_DURATION + self.FULL_SPEED_DURATION:
            # Full speed phase
            self.walk_phase = WalkPhase.FULL_SPEED
            accel_progress = 1.0
            full_speed_elapsed = self.walk_elapsed - self.ACCEL_DURATION
            full_speed_progress = full_speed_elapsed / self.FULL_SPEED_DURATION
            return accel_progress + (full_speed_progress * (1.0 - accel_progress))
        else:
            # Decelerating phase
            self.walk_phase = WalkPhase.DECELERATING
            decel_start = self.ACCEL_DURATION + self.FULL_SPEED_DURATION
            decel_elapsed = self.walk_elapsed - decel_start
            decel_progress = decel_elapsed / self.DECEL_DURATION
            # Deceleration: start at 1.0 (almost complete) and end at 1.0
            return 1.0 - ((1.0 - decel_progress) * (1.0 - decel_progress))

    def update(self, dt: float) -> None:
        """
        Update character state for one frame.

        Args:
            dt: Delta time in seconds
        """
        if self.state == CharacterState.WALKING:
            self.walk_elapsed += dt

            if self.walk_elapsed >= self.WALK_DURATION:
                # Walking complete
                self.state = CharacterState.IDLE
                self.x = self.walk_start_x + self.walk_distance
                self.walk_elapsed = 0.0
                self.idle_elapsed = 0.0
            else:
                # Update position based on progress
                progress = self._get_walk_progress()
                self.x = self.walk_start_x + (self.walk_distance * progress)

        elif self.state == CharacterState.IDLE:
            self.idle_elapsed += dt

        # Update sprite animation frame
        self.sprite_frame_timer += dt
        if self.sprite_frame_timer >= self.SPRITE_FRAME_DURATION:
            self.sprite_frame_timer -= self.SPRITE_FRAME_DURATION
            self.sprite_frame = (self.sprite_frame + 1) % self.TOTAL_FRAMES

    @property
    def is_idle_and_ready(self) -> bool:
        """
        Check if character is idle and pause duration has elapsed.

        Returns:
            True if idle and pause duration has elapsed
        """
        return self.state == CharacterState.IDLE and self.idle_elapsed >= self.PAUSE_DURATION
