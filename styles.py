# Стили для CustomTkinter
class AppStyles:
    # Цветовая тема
    COLORS = {
        "dark": {
            "bg": "#1a1a2e",
            "fg": "#16213e",
            "accent": "#0f3460",
            "highlight": "#e94560",
            "text": "#ffffff",
            "grid_on": "#e94560",
            "grid_off": "#2d3047",
            "button": "#0f3460",
            "button_hover": "#1a508b"
        },
        "light": {
            "bg": "#f5f5f5",
            "fg": "#e8e8e8",
            "accent": "#bbbbbb",
            "highlight": "#ff6b6b",
            "text": "#333333",
            "grid_on": "#ff6b6b",
            "grid_off": "#d9d9d9",
            "button": "#4a90e2",
            "button_hover": "#357abd"
        }
    }

    @staticmethod
    def get_theme():
        return AppStyles.COLORS["dark"]  # Можно переключать на "light"