"""Closed per-session tool sets shared by the CLI config and its pre-execution hook."""
TOOLS = {
    "web": ("observe", "tap", "finish"),
    "ios": ("observe", "tap", "swipe", "type_text", "back", "relaunch", "finish"),
    "android": ("observe", "tap", "swipe", "type_text", "back", "relaunch", "finish"),
}
