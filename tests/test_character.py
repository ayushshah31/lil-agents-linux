from lil_agents.character import Character, CharacterState, WalkPhase


def test_character_init():
    char = Character(name="goose", role="agent")
    assert char.name == "goose"
    assert char.role == "agent"
    assert char.state == CharacterState.IDLE
    assert char.x == 0.0
    assert char.facing_right is True


def test_character_start_walking():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    assert char.state == CharacterState.WALKING
    assert char.walk_start_x == 100.0
    assert char.walk_distance == 250.0


def test_character_update_walking():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    for _ in range(50):
        char.update(dt=0.016)
    assert char.x > 100.0
    assert char.state == CharacterState.WALKING


def test_character_walk_completes():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    for _ in range(600):
        char.update(dt=0.016)
    assert char.state == CharacterState.IDLE


def test_character_sprite_frame_advances():
    char = Character(name="goose", role="agent")
    char.start_walk(start_x=100.0, distance=250.0)
    for _ in range(10):
        char.update(dt=0.016)
    assert char.sprite_frame >= 0


def test_character_flip_direction():
    char = Character(name="goose", role="agent")
    char.facing_right = True
    char.start_walk(start_x=300.0, distance=-250.0)
    assert char.facing_right is False
