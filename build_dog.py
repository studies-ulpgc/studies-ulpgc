import io
import requests
from PIL import Image, ImageOps, ImageSequence

BASE_URL = "https://raw.githubusercontent.com/tonybaloney/vscode-pets/master/media/dog"

CANVAS_WIDTH = 1040
CANVAS_HEIGHT = 110
DEFAULT_HEIGHT = 64

# Tweak individual sprite heights here if any animation looks slightly bigger/smaller than the rest:
CUSTOM_HEIGHTS = {
    "white_run_8fps.gif":   64,
    "white_walk_8fps.gif":  55,
    "white_idle_8fps.gif":  60,
    "white_swipe_8fps.gif": 64,
    "white_lie_8fps.gif":   45,  # Example: slightly smaller so lying down matches standing proportions
}


def load_normalized_frames(filename):
    resp = requests.get(f"{BASE_URL}/{filename}")
    resp.raise_for_status()
    gif = Image.open(io.BytesIO(resp.content))

    target_h = CUSTOM_HEIGHTS.get(filename, DEFAULT_HEIGHT)
    scale_ratio = target_h / gif.height
    target_w = round(gif.width * scale_ratio)

    composed_frames = []
    base = Image.new("RGBA", gif.size, (0, 0, 0, 0))

    for frame in ImageSequence.Iterator(gif):
        disposal = frame.info.get("disposal", 2)
        rgba_frame = frame.convert("RGBA")
        composed = Image.alpha_composite(base, rgba_frame)
        scaled = composed.resize((target_w, target_h), Image.Resampling.NEAREST)
        composed_frames.append(scaled)

        if disposal == 2:
            base = Image.new("RGBA", gif.size, (0, 0, 0, 0))
        else:
            base = composed
    return composed_frames


sprites = {
    name: load_normalized_frames(name)
    for name in [
        "white_run_8fps.gif",
        "white_walk_8fps.gif",
        "white_idle_8fps.gif",
        "white_swipe_8fps.gif",
        "white_lie_8fps.gif",
    ]
}

sprite_w = sprites["white_run_8fps.gif"][0].width

# Exact target positions along the 1040px footer:
# Starts off-screen left -> runs to ~72% (third quarter) -> plays & naps -> runs off right -> flips & runs straight back left!
CHOREOGRAPHY = [
    # --- PHASE 1: Going Left -> Right (facing right) ---
    ("white_run_8fps.gif",   68,  10, False),  # Runs fast from off-screen left (+680 px)
    ("white_walk_8fps.gif",  24,   3, False),  # Slows to a gentle walk to stop at ~72% (+72 px)

    # --- PHASE 2: Stops at third quarter, plays & rests ---
    ("white_idle_8fps.gif",  14,   0, False),  # Stands and looks around
    ("white_swipe_8fps.gif", 16,   0, False),  # Playful paw swipe
    ("white_lie_8fps.gif",   28,   0, False),  # Lies down there to rest
    ("white_idle_8fps.gif",  12,   0, False),  # Stands up again

    # --- PHASE 3: Accelerates off the right edge ---
    ("white_walk_8fps.gif",  14,   3, False),  # Starts walking (+42 px)
    ("white_run_8fps.gif",   38,  10, False),  # Runs off-screen right (+380 px)

    # --- PHASE 4: Comes back from the right (mirrored, strictly running!) ---
    ("white_run_8fps.gif",  118, -10, True),   # Runs straight back all the way off-screen left (-1180 px)
]

frames = []
x_pos = -sprite_w  # Start hidden just outside the left edge

for name, total_frames, dx, flip in CHOREOGRAPHY:
    anim = sprites[name]
    for i in range(total_frames):
        sprite = anim[i % len(anim)]
        if flip:
            sprite = ImageOps.mirror(sprite)

        canvas = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0, 0))
        y_pos = CANVAS_HEIGHT - sprite.height
        canvas.paste(sprite, (int(x_pos), y_pos), sprite)
        frames.append(canvas)
        x_pos += dx

frames[0].save(
    "white_dog.gif",
    save_all=True,
    append_images=frames[1:],
    duration=105,
    loop=0,
    disposal=2,
)
print(f"Saved seamless round-trip white_dog.gif ({len(frames)} frames)!")