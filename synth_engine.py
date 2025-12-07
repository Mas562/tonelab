import numpy as np
import sounddevice as sd
import threading
import time
from dataclasses import dataclass
from enum import Enum


class Note(Enum):
    C4 = 261.63
    D4 = 293.66
    E4 = 329.63
    F4 = 349.23
    G4 = 392.00
    A4 = 440.00
    B4 = 493.88
    C5 = 523.25


@dataclass
class SoundPreset:
    name: str
    attack: float
    decay: float
    sustain: float
    release: float
    waveform: str  # 'sine', 'square', 'sawtooth', 'triangle'


class SynthEngine:
    """Движок для синтеза звука"""

    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.bpm = 120
        self.current_preset = 0
        self.is_playing = False
        self.play_thread = None

        # Пресеты звуков (ADSR + waveform)
        self.presets = [
            SoundPreset("Пианино", 0.01, 0.1, 0.7, 0.2, 'sine'),
            SoundPreset("Гитара", 0.02, 0.3, 0.5, 0.4, 'square'),
            SoundPreset("Синт", 0.005, 0.2, 0.8, 0.3, 'sawtooth'),
            SoundPreset("8-bit", 0.001, 0.05, 0.9, 0.1, 'triangle'),
            SoundPreset("Эмбиент", 0.5, 0.3, 0.6, 1.0, 'sine')
        ]

        # Ноты в порядке сетки (от низких к высоким)
        self.grid_notes = [
            Note.C4, Note.D4, Note.E4, Note.F4,
            Note.G4, Note.A4, Note.B4, Note.C5
        ]

    def generate_tone(self, frequency, duration=0.5, preset_idx=0):
        """Генерация тона с заданными параметрами"""
        preset = self.presets[preset_idx]

        # Время в сэмплах
        attack_samples = int(preset.attack * self.sample_rate)
        decay_samples = int(preset.decay * self.sample_rate)
        sustain_samples = int(preset.sustain * self.sample_rate)
        duration_samples = int(duration * self.sample_rate)
        release_samples = int(preset.release * self.sample_rate)

        total_samples = min(duration_samples,
                            attack_samples + decay_samples + sustain_samples) + release_samples

        t = np.linspace(0, total_samples / self.sample_rate, total_samples, endpoint=False)

        # Генерация базовой волны
        if preset.waveform == 'sine':
            wave = np.sin(2 * np.pi * frequency * t)
        elif preset.waveform == 'square':
            wave = np.sign(np.sin(2 * np.pi * frequency * t))
        elif preset.waveform == 'sawtooth':
            wave = 2 * (t * frequency - np.floor(0.5 + t * frequency))
        elif preset.waveform == 'triangle':
            wave = 2 * np.abs(2 * (t * frequency - np.floor(t * frequency + 0.5))) - 1
        else:
            wave = np.sin(2 * np.pi * frequency * t)

        # Применение ADSR-огибающей
        envelope = np.zeros(total_samples)

        # Attack
        if attack_samples > 0:
            attack_env = np.linspace(0, 1, attack_samples)
            envelope[:attack_samples] = attack_env

        # Decay
        if decay_samples > 0:
            decay_env = np.linspace(1, 0.7, decay_samples)
            envelope[attack_samples:attack_samples + decay_samples] = decay_env

        # Sustain
        sustain_start = attack_samples + decay_samples
        sustain_end = sustain_start + sustain_samples
        if sustain_samples > 0:
            envelope[sustain_start:sustain_end] = 0.7

        # Release
        if release_samples > 0:
            release_start = min(sustain_end, total_samples - release_samples)
            release_env = np.linspace(envelope[release_start - 1], 0, release_samples)
            envelope[release_start:release_start + release_samples] = release_env

        # Обрезаем, если нужно
        envelope = envelope[:total_samples]

        # Применяем огибающую
        audio = wave[:total_samples] * envelope

        # Стерео
        stereo_audio = np.column_stack((audio, audio))

        return stereo_audio

    def play_note(self, note_idx, preset_idx=None):
        """Воспроизведение одной ноты"""
        if note_idx < 0 or note_idx >= len(self.grid_notes):
            return

        if preset_idx is None:
            preset_idx = self.current_preset

        frequency = self.grid_notes[note_idx].value
        audio = self.generate_tone(frequency, duration=0.5, preset_idx=preset_idx)

        try:
            sd.play(audio, self.sample_rate)
        except Exception as e:
            print(f"Ошибка воспроизведения: {e}")

    def play_sequence(self, grid_data, loop=False):
        """Воспроизведение всей последовательности"""
        if self.is_playing:
            self.stop_playback()

        self.is_playing = True

        def play_thread_func():
            rows, cols = len(grid_data), len(grid_data[0])

            while self.is_playing:
                for col in range(cols):
                    if not self.is_playing:
                        break

                    # Воспроизводим все активные ноты в этом столбце
                    for row in range(rows):
                        if grid_data[row][col] == 1:
                            self.play_note(row)

                    # Пауза между столбцами (зависит от BPM)
                    beat_duration = 60.0 / self.bpm
                    column_duration = beat_duration / 2  # восьмые ноты
                    time.sleep(column_duration)

                if not loop:
                    break

            self.is_playing = False

        self.play_thread = threading.Thread(target=play_thread_func, daemon=True)
        self.play_thread.start()

    def stop_playback(self):
        """Остановка воспроизведения"""
        self.is_playing = False
        if self.play_thread:
            self.play_thread.join(timeout=0.1)
        sd.stop()

    def export_to_wav(self, grid_data, filename="output.wav"):
        """Экспорт последовательности в WAV файл"""
        try:
            from scipy.io import wavfile
        except ImportError:
            print("Для экспорта установите scipy: pip install scipy")
            return False

        rows, cols = len(grid_data), len(grid_data[0])
        beat_duration = 60.0 / self.bpm
        note_duration = beat_duration / 2

        # Создаем пустой аудио буфер
        total_duration = cols * note_duration
        total_samples = int(total_duration * self.sample_rate)
        audio_buffer = np.zeros((total_samples, 2), dtype=np.float32)

        # Добавляем каждую ноту
        for col in range(cols):
            start_sample = int(col * note_duration * self.sample_rate)

            for row in range(rows):
                if grid_data[row][col] == 1:
                    frequency = self.grid_notes[row].value
                    note_audio = self.generate_tone(
                        frequency,
                        duration=note_duration,
                        preset_idx=self.current_preset
                    )

                    # Добавляем ноту в буфер
                    end_sample = min(start_sample + len(note_audio), total_samples)
                    audio_length = end_sample - start_sample

                    if audio_length > 0:
                        audio_buffer[start_sample:end_sample] += note_audio[:audio_length]

        # Нормализация
        max_val = np.max(np.abs(audio_buffer))
        if max_val > 0:
            audio_buffer = audio_buffer / max_val * 0.8

        # Сохранение
        wavfile.write(filename, self.sample_rate, (audio_buffer * 32767).astype(np.int16))
        return True