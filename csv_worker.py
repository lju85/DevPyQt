import os
import csv
from PySide6.QtCore import QThread, Signal


class CsvReaderWorker(QThread):
    progress = Signal(int, int)          # текущее значение
    row_batch_loaded = Signal(list)      # лист
    finished = Signal(int)               # всего строк
    cancelled = Signal()
    error = Signal(str)

    def __init__(self, file_path, batch_size=100):
        super().__init__()
        self.file_path = file_path
        self.batch_size = batch_size
        self._cancel_requested = False

    def request_cancel(self):
        self._cancel_requested = True

    def run(self):
        try:
            if not os.path.exists(self.file_path):
                self.error.emit("Файл не найден.")
                return

            # Подсчёт общего числа строк (для прогресса)
            with open(self.file_path, 'r', encoding='utf-8', newline='') as f:
                total_lines = sum(1 for _ in f) - 1  # исключая заголовки

            if total_lines < 0:
                total_lines = 0

            with open(self.file_path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.reader(f)
                headers = next(reader, None)
                if headers is None:
                    self.error.emit("Файл пуст.")
                    return

                self.row_batch_loaded.emit([headers])  # заголовки

                batch = []
                current = 0

                for row in reader:
                    if self._cancel_requested:
                        self.cancelled.emit()
                        return

                    batch.append(row)
                    current += 1

                    if len(batch) >= self.batch_size:
                        self.row_batch_loaded.emit(batch)
                        batch = []
                        self.progress.emit(current, total_lines)

                if batch and not self._cancel_requested:
                    self.row_batch_loaded.emit(batch)
                    self.progress.emit(current, total_lines)

                if not self._cancel_requested:
                    self.finished.emit(current)

        except UnicodeDecodeError:
            self.error.emit("Ошибка кодировки: файл не в кодировке UTF-8.")
        except Exception as e:
            self.error.emit(f"Ошибка чтения CSV: {str(e)}")
