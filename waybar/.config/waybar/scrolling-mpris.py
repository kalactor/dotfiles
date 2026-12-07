import subprocess
import time
import json
import sys

# Customization settings (easy to modify)
GLYPH_FONT_FAMILY="Symbols Nerd Font Mono" # Set to your desired symbols font
# Those are glyphs that will be always visible at left side of module.
GLYPHS = {
    "paused": "",
    "playing": "",
    "stopped": ""
}
DEFAULT_GLYPH = ""  # Glyph when status is unknown or default
EMPTY_GLYPH = ""  # Dimmed play glyph when no player is active
EMPTY_TOOLTIP = "Nothing playing"
SCROLL_TEXT_LENGTH = 25  # Length of the song title part (excludes glyph and space)
REFRESH_INTERVAL = 0.4  # How often the script updates (in seconds)
PLAYERCTL_PATH = "/usr/bin/playerctl" # Path to playerctl, use which playerctl to find yours.

# Function to get player status using playerctl
def get_player_status():
    try:
        result = subprocess.run([PLAYERCTL_PATH, 'status'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        status = result.stdout.decode('utf-8').strip().lower()
        if result.returncode != 0 or not status:
            return "stopped"  # Default to stopped if no status
        return status
    except Exception as e:
        return "stopped"

# Function to get currently playing song using playerctl
def get_current_song():
    try:
        result = subprocess.run([PLAYERCTL_PATH, 'metadata', 'title'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        song_title = result.stdout.decode('utf-8').strip()
        if result.returncode != 0 or not song_title:
            return None  # Return None if no song is playing or an error occurred
        return song_title
    except Exception as e:
        return None

# Function to generate scrolling text with fixed length
def scroll_text(text, length=SCROLL_TEXT_LENGTH):
    text = text.ljust(length)  # Ensure the text is padded to the desired length
    scrolling_text = text + ' ' + text[:length]  # Add space and repeat start for scrolling effect
    
    for i in range(len(scrolling_text) - length):
        yield scrolling_text[i:i + length]  # Use a generator to yield scrolling parts


def empty_output():
    """A dimmed play glyph keeps the module visible when nothing is playing."""
    return {
        "text": f"<span font_family='{GLYPH_FONT_FAMILY}'>{EMPTY_GLYPH}</span>",
        "tooltip": EMPTY_TOOLTIP,
        "class": "empty",
    }


if __name__ == "__main__":
    scroll_generator = None
    
    while True:
        output = {}
        
        try:
            # Get the player status and song title
            status = get_player_status()
            song = get_current_song()

            # Get the glyph based on player status
            glyph = GLYPHS.get(status, DEFAULT_GLYPH)

            if song:
                if len(song) > SCROLL_TEXT_LENGTH:  # Adjusted for fixed glyph space
                    if scroll_generator is None:
                        scroll_generator = scroll_text(song)  # Initialize the generator
                    try:
                        song_text = next(scroll_generator)
                    except StopIteration:
                        scroll_generator = scroll_text(song)
                        song_text = next(scroll_generator)
                else:
                    song_text = song.ljust(SCROLL_TEXT_LENGTH)  # Ensure the song title is padded
                    scroll_generator = None
                # Combine glyph and song text with a fixed space
                output['text'] = f"<span font_family='{GLYPH_FONT_FAMILY}'>{glyph}</span> {song_text}"
                output['tooltip'] = f"{status.title()}: {song}"
            else:
                # No player, or a player with no title: keep a dimmed play
                # glyph in the bar so the music controls never vanish.
                output = empty_output()

        except Exception as e:
            output['text'] = f" Error: {str(e)}".ljust(SCROLL_TEXT_LENGTH + 2)  # Show error with stop symbol
            output['tooltip'] = str(e)
            output['class'] = "error"

        # Print the JSON-like output
        print(json.dumps(output), end='\n')

        time.sleep(REFRESH_INTERVAL)

