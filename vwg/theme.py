"""SOL (light) and LUNA (dark) interface themes: one token set drives every widget."""

THEMES = {
    "luna": {
        "name": "LUNA",
        "bg": "#090C12", "panel": "#101520", "card": "#171E2E", "card_hover": "#202A40",
        "card_active": "#26334D", "border": "#28334A", "fg": "#F4F7FB", "muted": "#8E9EB8",
        "faint": "#4E5D78", "accent": "#F0B43C", "accent_fg": "#090C12", "accent_hover": "#F6C358",
        "sci": "#38BDF8", "art": "#F472B6", "d3": "#34D399", "pro": "#FB923C", "set": "#A78BFA",
        "ok": "#34D399", "ok_hover": "#4ADE80", "err": "#F87171", "stage": "#06080D",
        "disabled": "#5D6B82", "track": "#0B0F17", "tip_bg": "#1E2738", "tip_fg": "#F3F6FA",
        "tip_border": "#3B4963", "shadow": "#05070B",
    },
    "sol": {
        "name": "SOL",
        "bg": "#ECE8E0", "panel": "#F8F6F1", "card": "#EFEBE3", "card_hover": "#E5DFD3",
        "card_active": "#DCD4C4", "border": "#D6CEBE", "fg": "#1D2028", "muted": "#6A6F7C",
        "faint": "#A39C8E", "accent": "#C8741C", "accent_fg": "#FFFFFF", "accent_hover": "#DB8429",
        "sci": "#0277B6", "art": "#C2246E", "d3": "#05875F", "pro": "#D2560C", "set": "#6D3BD8",
        "ok": "#05875F", "ok_hover": "#0AA273", "err": "#C9372C", "stage": "#E2DDD2",
        "disabled": "#B3AB9C", "track": "#DED7CA", "tip_bg": "#FFFFFF", "tip_fg": "#1D2028",
        "tip_border": "#D6CEBE", "shadow": "#CFC7B8",
    },
}

DEFAULT_THEME = "luna"

# the live token set; widgets read from here so tooltips/toasts follow the active theme
CURRENT = dict(THEMES[DEFAULT_THEME])


def set_current(name: str) -> dict:
    CURRENT.clear()
    CURRENT.update(THEMES.get(name, THEMES[DEFAULT_THEME]))
    return CURRENT
