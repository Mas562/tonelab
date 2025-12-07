import customtkinter as ctk
import numpy as np
from synth_engine import SynthEngine, Note
from styles import AppStyles
import os
import json


class ToneLabApp:
    def __init__(self):
        # Инициализация движка синтеза
        self.synth = SynthEngine()

        # Настройка CustomTkinter
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Создание главного окна
        self.root = ctk.CTk()
        self.root.title("ToneLab - Музыкальный конструктор")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)

        # Цветовая тема
        self.theme = AppStyles.get_theme()

        # Данные сетки (8x16 по умолчанию)
        self.grid_rows = 8
        self.grid_cols = 16
        self.grid_data = np.zeros((self.grid_rows, self.grid_cols), dtype=int)

        # Выбранный инструмент
        self.current_instrument = 0

        # Инициализация интерфейса
        self.setup_ui()

        # Загрузка сохранений
        self.load_default_patterns()

    def setup_ui(self):
        """Создание интерфейса"""
        # Основной layout
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # Основной фрейм
        main_frame = ctk.CTkFrame(self.root, fg_color=self.theme["bg"])
        main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)

        # Верхняя панель
        self.create_top_panel(main_frame)

        # Центральная область (сетка + панель нот)
        center_frame = ctk.CTkFrame(main_frame, fg_color=self.theme["bg"])
        center_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=(0, 5))
        center_frame.grid_columnconfigure(0, weight=3)
        center_frame.grid_columnconfigure(1, weight=1)
        center_frame.grid_rowconfigure(0, weight=1)

        # Сетка
        self.create_grid_panel(center_frame)

        # Панель нот и инструментов
        self.create_side_panel(center_frame)

        # Нижняя панель управления
        self.create_bottom_panel(main_frame)

    def create_top_panel(self, parent):
        """Создание верхней панели"""
        top_frame = ctk.CTkFrame(parent, height=60, fg_color=self.theme["fg"])
        top_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        top_frame.grid_columnconfigure(0, weight=1)

        # Заголовок
        title = ctk.CTkLabel(
            top_frame,
            text="🎵 ToneLab",
            font=("Arial", 24, "bold"),
            text_color=self.theme["text"]
        )
        title.grid(row=0, column=0, padx=20, pady=10, sticky="w")

        # Индикатор BPM
        bpm_frame = ctk.CTkFrame(top_frame, fg_color="transparent")
        bpm_frame.grid(row=0, column=1, padx=20, pady=10, sticky="e")

        ctk.CTkLabel(
            bpm_frame,
            text="BPM:",
            font=("Arial", 12),
            text_color=self.theme["text"]
        ).pack(side="left", padx=(0, 5))

        self.bpm_slider = ctk.CTkSlider(
            bpm_frame,
            from_=60,
            to=180,
            number_of_steps=120,
            width=150,
            command=self.update_bpm
        )
        self.bpm_slider.pack(side="left")
        self.bpm_slider.set(self.synth.bpm)

        self.bpm_label = ctk.CTkLabel(
            bpm_frame,
            text=str(self.synth.bpm),
            font=("Arial", 12, "bold"),
            text_color=self.theme["highlight"],
            width=30
        )
        self.bpm_label.pack(side="left", padx=(10, 0))

    def create_grid_panel(self, parent):
        """Создание сетки"""
        grid_frame = ctk.CTkFrame(parent, fg_color=self.theme["fg"])
        grid_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=5)

        # Создаем сетку кнопок
        self.grid_buttons = []

        for row in range(self.grid_rows):
            button_row = []
            for col in range(self.grid_cols):
                btn = ctk.CTkButton(
                    grid_frame,
                    text="",
                    width=40,
                    height=40,
                    corner_radius=2,
                    fg_color=self.theme["grid_off"],
                    hover_color=self.theme["grid_off"],
                    border_width=1,
                    border_color=self.theme["accent"],
                    command=lambda r=row, c=col: self.toggle_grid_cell(r, c)
                )
                btn.grid(row=row, column=col, padx=1, pady=1, sticky="nsew")
                button_row.append(btn)

                # Привязка перетаскивания
                btn.bind("<B1-Motion>", lambda e, r=row, c=col: self.toggle_grid_cell(r, c))
                btn.bind("<Enter>", lambda e, r=row, c=col: self.on_grid_hover(r, c))

            self.grid_buttons.append(button_row)

            # Настройка веса строк
            grid_frame.grid_rowconfigure(row, weight=1)

        # Настройка веса колонок
        for col in range(self.grid_cols):
            grid_frame.grid_columnconfigure(col, weight=1)

        # Подписи столбцов (тайминг)
        for col in range(self.grid_cols):
            label = ctk.CTkLabel(
                grid_frame,
                text=str(col + 1),
                font=("Arial", 10),
                text_color=self.theme["text"],
                height=20
            )
            label.grid(row=self.grid_rows, column=col, pady=(2, 0))

    def create_side_panel(self, parent):
        """Создание боковой панели"""
        side_frame = ctk.CTkFrame(parent, fg_color=self.theme["fg"], width=200)
        side_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0), pady=5)
        side_frame.grid_propagate(False)

        # Панель инструментов
        instruments_frame = ctk.CTkFrame(side_frame, fg_color=self.theme["accent"])
        instruments_frame.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkLabel(
            instruments_frame,
            text="🎹 Инструменты",
            font=("Arial", 14, "bold"),
            text_color=self.theme["text"]
        ).pack(pady=(10, 5))

        # Кнопки инструментов
        self.instrument_buttons = []
        for i, preset in enumerate(self.synth.presets):
            btn = ctk.CTkButton(
                instruments_frame,
                text=preset.name,
                font=("Arial", 11),
                fg_color=self.theme["button"],
                hover_color=self.theme["button_hover"],
                height=35,
                command=lambda idx=i: self.select_instrument(idx)
            )
            btn.pack(fill="x", padx=10, pady=2)
            self.instrument_buttons.append(btn)

        # Обновляем выделение текущего инструмента
        self.select_instrument(self.current_instrument)

        # Панель нот
        notes_frame = ctk.CTkFrame(side_frame, fg_color=self.theme["accent"])
        notes_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            notes_frame,
            text="🎶 Ноты",
            font=("Arial", 14, "bold"),
            text_color=self.theme["text"]
        ).pack(pady=(10, 5))

        # Кнопки для проигрывания отдельных нот
        self.note_buttons = []
        note_names = ["C4", "D4", "E4", "F4", "G4", "A4", "B4", "C5"]

        for i, note_name in enumerate(note_names):
            btn = ctk.CTkButton(
                notes_frame,
                text=note_name,
                font=("Arial", 11),
                fg_color=self.theme["grid_off"],
                hover_color=self.theme["button_hover"],
                height=30,
                command=lambda idx=i: self.play_single_note(idx)
            )
            btn.pack(fill="x", padx=10, pady=1)
            self.note_buttons.append(btn)

        # Панель паттернов
        patterns_frame = ctk.CTkFrame(side_frame, fg_color=self.theme["accent"])
        patterns_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            patterns_frame,
            text="📁 Паттерны",
            font=("Arial", 14, "bold"),
            text_color=self.theme["text"]
        ).pack(pady=(10, 5))

        # Предустановленные паттерны
        pattern_buttons_frame = ctk.CTkFrame(patterns_frame, fg_color="transparent")
        pattern_buttons_frame.pack(fill="x", padx=5, pady=5)

        patterns = [
            ("Бас-линия", self.load_bass_pattern),
            ("Арпеджио", self.load_arpeggio_pattern),
            ("Барабаны", self.load_drum_pattern),
            ("Мелодия", self.load_melody_pattern)
        ]

        for pattern_name, pattern_func in patterns:
            btn = ctk.CTkButton(
                pattern_buttons_frame,
                text=pattern_name,
                font=("Arial", 10),
                fg_color=self.theme["button"],
                hover_color=self.theme["button_hover"],
                height=25,
                command=pattern_func
            )
            btn.pack(fill="x", padx=5, pady=2)

    def create_bottom_panel(self, parent):
        """Создание нижней панели управления"""
        bottom_frame = ctk.CTkFrame(parent, height=80, fg_color=self.theme["fg"])
        bottom_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=(0, 5))

        # Кнопки управления
        control_frame = ctk.CTkFrame(bottom_frame, fg_color="transparent")
        control_frame.pack(expand=True, fill="both", padx=20, pady=10)

        # Создаем кнопки в строку
        buttons = [
            ("▶️ Воспроизвести", self.play_sequence, self.theme["highlight"]),
            ("⏸ Пауза", self.pause_playback, "#ffa726"),
            ("⏹ Стоп", self.stop_playback, "#ef5350"),
            ("🔄 Повтор", self.toggle_loop, "#26a69a"),
            ("🧹 Очистить", self.clear_grid, "#78909c"),
            ("💾 Сохранить", self.save_pattern, "#42a5f5"),
            ("📤 Экспорт WAV", self.export_wav, "#7e57c2"),
            ("🎲 Рандом", self.random_pattern, "#5c6bc0")
        ]

        for i, (text, command, color) in enumerate(buttons):
            btn = ctk.CTkButton(
                control_frame,
                text=text,
                font=("Arial", 12),
                fg_color=color,
                hover_color=self.adjust_color(color, -20),
                height=40,
                width=120,
                command=command
            )
            btn.grid(row=0, column=i, padx=5)
            control_frame.grid_columnconfigure(i, weight=1)

    def toggle_grid_cell(self, row, col):
        """Переключение ячейки сетки"""
        self.grid_data[row][col] = 1 - self.grid_data[row][col]

        # Обновление цвета кнопки
        if self.grid_data[row][col] == 1:
            self.grid_buttons[row][col].configure(
                fg_color=self.theme["grid_on"],
                hover_color=self.adjust_color(self.theme["grid_on"], -20)
            )
        else:
            self.grid_buttons[row][col].configure(
                fg_color=self.theme["grid_off"],
                hover_color=self.theme["grid_off"]
            )

        # Воспроизведение ноты при активации
        if self.grid_data[row][col] == 1:
            self.synth.play_note(row, self.current_instrument)

    def on_grid_hover(self, row, col):
        """При наведении на сетку (для перетаскивания)"""
        if self.root._get_button_state("left"):  # Если зажата левая кнопка мыши
            self.toggle_grid_cell(row, col)

    def play_single_note(self, note_idx):
        """Воспроизведение отдельной ноты"""
        self.synth.play_note(note_idx, self.current_instrument)

    def select_instrument(self, instrument_idx):
        """Выбор инструмента"""
        self.current_instrument = instrument_idx
        self.synth.current_preset = instrument_idx

        # Обновление выделения кнопок
        for i, btn in enumerate(self.instrument_buttons):
            if i == instrument_idx:
                btn.configure(fg_color=self.theme["highlight"])
            else:
                btn.configure(fg_color=self.theme["button"])

    def update_bpm(self, value):
        """Обновление BPM"""
        self.synth.bpm = int(value)
        self.bpm_label.configure(text=str(int(value)))

    def play_sequence(self):
        """Воспроизведение последовательности"""
        self.synth.play_sequence(self.grid_data, loop=False)

    def pause_playback(self):
        """Пауза воспроизведения"""
        # В этой реализации пауза = стоп
        self.stop_playback()

    def stop_playback(self):
        """Остановка воспроизведения"""
        self.synth.stop_playback()

    def toggle_loop(self):
        """Переключение режима повтора"""
        # В этой базовой реализации просто запускаем с повтором
        self.synth.play_sequence(self.grid_data, loop=True)

    def clear_grid(self):
        """Очистка сетки"""
        self.grid_data = np.zeros((self.grid_rows, self.grid_cols), dtype=int)

        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                self.grid_buttons[row][col].configure(
                    fg_color=self.theme["grid_off"],
                    hover_color=self.theme["grid_off"]
                )

    def random_pattern(self):
        """Создание случайного паттерна"""
        self.clear_grid()

        # Случайно заполняем 30% ячеек
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                if np.random.random() < 0.3:
                    self.toggle_grid_cell(row, col)

    def save_pattern(self):
        """Сохранение паттерна в файл"""
        import tkinter.filedialog as fd
        import tkinter.messagebox as mb

        filename = fd.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )

        if filename:
            pattern_data = {
                "grid": self.grid_data.tolist(),
                "bpm": self.synth.bpm,
                "instrument": self.current_instrument
            }

            with open(filename, 'w') as f:
                json.dump(pattern_data, f)

            mb.showinfo("Сохранено", f"Паттерн сохранен в {filename}")

    def load_pattern(self, filename):
        """Загрузка паттерна из файла"""
        try:
            with open(filename, 'r') as f:
                pattern_data = json.load(f)

            self.grid_data = np.array(pattern_data["grid"])
            self.synth.bpm = pattern_data.get("bpm", 120)
            self.bpm_slider.set(self.synth.bpm)
            self.bpm_label.configure(text=str(self.synth.bpm))

            # Обновление сетки
            for row in range(self.grid_rows):
                for col in range(self.grid_cols):
                    if row < len(self.grid_data) and col < len(self.grid_data[0]):
                        value = self.grid_data[row][col]
                        if value == 1:
                            self.grid_buttons[row][col].configure(
                                fg_color=self.theme["grid_on"],
                                hover_color=self.adjust_color(self.theme["grid_on"], -20)
                            )
                        else:
                            self.grid_buttons[row][col].configure(
                                fg_color=self.theme["grid_off"],
                                hover_color=self.theme["grid_off"]
                            )

            return True
        except Exception as e:
            print(f"Ошибка загрузки: {e}")
            return False

    def export_wav(self):
        """Экспорт в WAV файл"""
        import tkinter.filedialog as fd
        import tkinter.messagebox as mb

        filename = fd.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )

        if filename:
            success = self.synth.export_to_wav(self.grid_data, filename)
            if success:
                mb.showinfo("Успех", f"Аудио экспортировано в {filename}")
            else:
                mb.showerror("Ошибка", "Не удалось экспортировать аудио")

    def load_default_patterns(self):
        """Загрузка предустановленных паттернов"""
        # Эти паттерны создаются программно

        # Бас-линия (нижние ноты)
        self.bass_pattern = np.zeros((self.grid_rows, self.grid_cols))
        for col in [0, 4, 8, 12]:
            self.bass_pattern[0, col] = 1
            self.bass_pattern[0, col + 1] = 1

        # Арпеджио (восходящая последовательность)
        self.arpeggio_pattern = np.zeros((self.grid_rows, self.grid_cols))
        for i in range(8):
            self.arpeggio_pattern[i, i * 2] = 1

        # Барабанный паттерн (акценты)
        self.drum_pattern = np.zeros((self.grid_rows, self.grid_cols))
        for col in range(0, self.grid_cols, 2):
            self.drum_pattern[7, col] = 1

        # Мелодия (простая)
        self.melody_pattern = np.zeros((self.grid_rows, self.grid_cols))
        melody_notes = [3, 5, 3, 2, 0, 2, 3, 5, 5, 5, 3, 2, 0, 2, 3, 0]
        for col, note in enumerate(melody_notes):
            if col < self.grid_cols:
                self.melody_pattern[note, col] = 1

    def load_bass_pattern(self):
        """Загрузка бас-паттерна"""
        self.grid_data = self.bass_pattern.copy()
        self.update_grid_from_data()

    def load_arpeggio_pattern(self):
        """Загрузка арпеджио"""
        self.grid_data = self.arpeggio_pattern.copy()
        self.update_grid_from_data()

    def load_drum_pattern(self):
        """Загрузка барабанного паттерна"""
        self.grid_data = self.drum_pattern.copy()
        self.update_grid_from_data()

    def load_melody_pattern(self):
        """Загрузка мелодии"""
        self.grid_data = self.melody_pattern.copy()
        self.update_grid_from_data()

    def update_grid_from_data(self):
        """Обновление сетки на основе данных"""
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                if row < len(self.grid_data) and col < len(self.grid_data[0]):
                    value = self.grid_data[row][col]
                    if value == 1:
                        self.grid_buttons[row][col].configure(
                            fg_color=self.theme["grid_on"],
                            hover_color=self.adjust_color(self.theme["grid_on"], -20)
                        )
                    else:
                        self.grid_buttons[row][col].configure(
                            fg_color=self.theme["grid_off"],
                            hover_color=self.theme["grid_off"]
                        )

    def adjust_color(self, color, amount):
        """Изменение яркости цвета"""
        # Простая реализация для hex цветов
        if isinstance(color, str) and color.startswith("#"):
            rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
            new_rgb = tuple(max(0, min(255, x + amount)) for x in rgb)
            return f"#{new_rgb[0]:02x}{new_rgb[1]:02x}{new_rgb[2]:02x}"
        return color

    def run(self):
        """Запуск приложения"""
        self.root.mainloop()


if __name__ == "__main__":
    app = ToneLabApp()
    app.run()