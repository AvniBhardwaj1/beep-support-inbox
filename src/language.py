import re

HINGLISH_MARKERS = re.compile(
    r"\b(kya|nahi|nahin|ka|ke|ki|kab|paisa|bhai|milega|milegi|bhejo|liye|mat|"
    r"liya|gaya|gayi|chahiye|hai|ho|se|mein|mera|meri|mujhe|aap|kar|kiya|ya|"
    r"batayiye|bhejiye|karegi|karega|kijiye|dijiye|din|andar)\b",
    re.I,
)

def is_hinglish(text):
    return bool(HINGLISH_MARKERS.search(text))
