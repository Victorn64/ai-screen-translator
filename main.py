import sys
import io
import json
import os
import asyncio
import keyboard
import threading
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QTextEdit, QSizeGrip, QFrame, QTabWidget)
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal, QObject, QTimer, QBuffer, QByteArray, QIODevice
from PyQt6.QtGui import QPainter, QColor, QPen, QGuiApplication, QPixmap, QKeyEvent
from PIL import Image as PILImage
import pystray

from engine import TranslatorEngine

CONFIG_FILE = "config.json"

TARGET_LANGUAGES = {
    'ru': 'Russian',
    'en': 'English',
    'zh-cn': 'Chinese',
    'ja': 'Japanese',
    'de': 'German',
    'fr': 'French',
    'es': 'Spanish'
}

OCR_LANGUAGES = {
    'auto': 'Auto (System Default)',
    'ru': 'Russian (Cyrillic)',
    'en-US': 'English (Latin)',
    'zh-Hans-CN': 'Chinese (Simplified)',
    'ja-JP': 'Japanese',
    'de-DE': 'German',
    'fr-FR': 'French',
    'es-ES': 'Spanish'
}

TRANSLATION_DIRECTIONS = {
    'general': 'Общее',
    'it': 'IT / Tech',
    'business': 'Бизнес',
    'legal': 'Юридическое',
    'medical': 'Медицинское',
    'gaming': 'Игры'
}

def load_config():
    default = {
        "window_width": 400, 
        "window_height": 250, 
        "target_lang": "ru", 
        "source_ocr_lang": "auto",
        "translation_enabled": True,
        "translation_direction": "general"
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                default.update(data)
                return default
        except:
            pass
    return default

def save_config(config):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(config, f)
    except:
        pass

class WorkerSignals(QObject):
    show_selection = pyqtSignal()
    # text (перевод) может быть None, если перевод выключен
    show_result = pyqtSignal(object, str, str, str, int, int)

class SelectionWindow(QWidget):
    def __init__(self, engine, signals, get_target_lang_callback, get_source_ocr_callback, get_translation_enabled_callback, get_translation_direction_callback):
        super().__init__()
        self.engine = engine
        self.signals = signals
        self.get_target_lang = get_target_lang_callback
        self.get_source_ocr = get_source_ocr_callback
        self.get_translation_enabled = get_translation_enabled_callback
        self.get_translation_direction = get_translation_direction_callback
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.pixmap = None
        self.begin = QPoint()
        self.end = QPoint()
        self.is_selecting = False

    def start(self):
        screen = QGuiApplication.primaryScreen()
        self.pixmap = screen.grabWindow(0)
        self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.raise_()
        self.activateWindow()
        try:
            self.grabMouse()
        except:
            pass

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Escape:
            self.cancel_selection()

    def cancel_selection(self):
        self.is_selecting = False
        try:
            self.releaseMouse()
        except:
            pass
        self.setWindowState(Qt.WindowState.WindowNoState)
        self.hide()
        self.pixmap = None

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.pixmap:
            painter.drawPixmap(self.rect(), self.pixmap)
            painter.fillRect(self.rect(), QColor(0, 0, 0, 140))
        if self.is_selecting:
            rect = QRect(self.begin, self.end).normalized()
            if self.pixmap:
                painter.drawPixmap(rect, self.pixmap, rect)
            painter.setPen(QPen(QColor(255, 255, 255), 2))
            painter.drawRect(rect)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.begin = event.pos()
            self.end = self.begin
            self.is_selecting = True
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.cancel_selection()

    def mouseMoveEvent(self, event):
        if self.is_selecting:
            self.end = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.is_selecting:
            self.is_selecting = False
            try:
                self.releaseMouse()
            except:
                pass
            
            self.setWindowState(Qt.WindowState.WindowNoState)
            self.hide()
            QApplication.processEvents()
            
            rect = QRect(self.begin, self.end).normalized()
            if rect.width() < 5 or rect.height() < 5: 
                self.pixmap = None
                return
            
            crop = self.pixmap.copy(rect)
            self.pixmap = None
            
            ba = QByteArray()
            buffer = QBuffer(ba)
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            crop.save(buffer, "PNG")
            
            img = PILImage.open(io.BytesIO(ba.data()))
            
            target_lang = self.get_target_lang()
            source_ocr_lang = self.get_source_ocr()
            translation_enabled = self.get_translation_enabled()
            translation_direction = self.get_translation_direction()
            
            threading.Thread(target=self.process_area, args=(img, source_ocr_lang, target_lang, translation_enabled, translation_direction, rect.x(), rect.y(), rect.height()), daemon=True).start()

    def process_area(self, img, source_ocr_lang, target_lang, translation_enabled, translation_direction, x, y, h):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # 1. OCR (всегда)
            ocr_text = loop.run_until_complete(self.engine.run_ocr(img, source_ocr_lang))
            
            if ocr_text and ocr_text.strip():
                if translation_enabled:
                    # 2. Перевод (если включен)
                    translated, source_lang_name = self.engine.translate(ocr_text, target_lang, translation_direction)
                    self.signals.show_result.emit(translated, ocr_text, source_lang_name, target_lang, x, y + h + 5)
                else:
                    # Режим только OCR
                    self.signals.show_result.emit(None, ocr_text, OCR_LANGUAGES.get(source_ocr_lang, source_ocr_lang), target_lang, x, y + h + 5)
        except Exception as e:
            print(f"Process Error: {e}")

class ResultPopup(QWidget):
    def __init__(self, text, ocr_text, source_lang, target_lang_code, x, y):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        
        self.config = load_config()
        self.resize(self.config.get("window_width", 400), self.config.get("window_height", 250))
        
        self.setStyleSheet("""
            QWidget { background-color: #2b2b2b; color: #ffffff; border-radius: 8px; }
            QFrame#MainFrame { border: 1px solid #444; }
            QTextEdit { background-color: transparent; border: none; font-family: 'Segoe UI', sans-serif; font-size: 16px; padding: 5px; }
            QPushButton { background-color: transparent; border: none; color: #aaa; font-weight: bold; font-size: 14px; }
            QPushButton:hover { color: #fff; background-color: #d32f2f; border-radius: 4px; }
            QLabel#title { color: #aaa; font-size: 12px; font-weight: bold; border: none; background: transparent; }
            QTabWidget::pane { border: 0; }
            QTabBar::tab { background: #333; color: #888; padding: 5px 10px; border-top-left-radius: 4px; border-top-right-radius: 4px; margin-right: 2px; }
            QTabBar::tab:selected { background: #444; color: #fff; font-weight: bold; }
            QSizeGrip { background: transparent; }
        """)

        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_frame = QFrame()
        self.main_frame.setObjectName("MainFrame")
        frame_layout = QVBoxLayout(self.main_frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)
        
        # Заголовок
        self.header = QFrame()
        self.header.setStyleSheet("background-color: #333; border-bottom: 1px solid #444; border-top-left-radius: 8px; border-top-right-radius: 8px;")
        self.header.setFixedHeight(30)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(10, 0, 5, 0)
        
        # Логика заголовка
        if text is None:
            # Режим OCR
            self.title = QLabel(f"OCR: {source_lang}")
        else:
            # Режим перевода
            target_name = TARGET_LANGUAGES.get(target_lang_code, target_lang_code)
            src_name = source_lang if source_lang else "Detected"
            self.title = QLabel(f"{src_name} ➝ {target_name}")
            
        self.title.setObjectName("title")
        header_layout.addWidget(self.title)
        header_layout.addStretch()
        
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(24, 24)
        self.btn_close.clicked.connect(self.close)
        header_layout.addWidget(self.btn_close)
        
        self.header.setLayout(header_layout)
        frame_layout.addWidget(self.header)

        # Контент
        if text is None:
            # Просто текст (без вкладок)
            self.text_ocr = QTextEdit()
            self.text_ocr.setReadOnly(True)
            self.text_ocr.setText(ocr_text)
            frame_layout.addWidget(self.text_ocr)
        else:
            # Вкладки
            self.tabs = QTabWidget()
            
            self.tab_trans = QWidget()
            trans_layout = QVBoxLayout(self.tab_trans)
            trans_layout.setContentsMargins(0, 0, 0, 0)
            self.text_trans = QTextEdit()
            self.text_trans.setReadOnly(True)
            self.text_trans.setText(text)
            trans_layout.addWidget(self.text_trans)
            
            self.tab_ocr = QWidget()
            ocr_layout = QVBoxLayout(self.tab_ocr)
            ocr_layout.setContentsMargins(0, 0, 0, 0)
            self.text_ocr = QTextEdit()
            self.text_ocr.setReadOnly(True)
            self.text_ocr.setText(ocr_text)
            self.text_ocr.setStyleSheet("color: #bbb;")
            ocr_layout.addWidget(self.text_ocr)
            
            self.tabs.addTab(self.tab_trans, "Перевод")
            self.tabs.addTab(self.tab_ocr, "Оригинал")
            frame_layout.addWidget(self.tabs)

        # Уголок
        grip_layout = QHBoxLayout()
        grip_layout.setContentsMargins(0, 0, 0, 0)
        grip_layout.addStretch()
        self.grip = QSizeGrip(self)
        self.grip.setFixedSize(16, 16)
        grip_layout.addWidget(self.grip)
        frame_layout.addLayout(grip_layout)

        self.main_layout.addWidget(self.main_frame)
        self.setLayout(self.main_layout)
        
        screen_geo = QGuiApplication.primaryScreen().geometry()
        if x + self.width() > screen_geo.width(): x = screen_geo.width() - self.width() - 20
        if y + self.height() > screen_geo.height(): y = screen_geo.height() - self.height() - 50
        self.move(x, y)
        self.drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.header.geometry().contains(event.pos()):
                self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            else:
                self.drag_pos = None
    
    def mouseMoveEvent(self, event):
        if self.drag_pos:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def closeEvent(self, event):
        self.config["window_width"] = self.width()
        self.config["window_height"] = self.height()
        save_config(self.config)
        event.accept()

class AppManager:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.engine = TranslatorEngine()
        self.signals = WorkerSignals()
        self.config = load_config()
        self.current_target_lang = self.config.get("target_lang", "ru")
        self.current_ocr_lang = self.config.get("source_ocr_lang", "auto")
        self.translation_enabled = self.config.get("translation_enabled", True)
        self.translation_direction = self.config.get("translation_direction", "general")
        
        self.selection_win = SelectionWindow(
            self.engine,
            self.signals,
            self.get_target_lang,
            self.get_source_ocr,
            self.get_translation_enabled,
            self.get_translation_direction
        )
        self.signals.show_selection.connect(self.selection_win.start)
        self.signals.show_result.connect(self.display_result)
        self.tray = None
        self.popups = []

    def get_target_lang(self): return self.current_target_lang
    def get_source_ocr(self): return self.current_ocr_lang
    def get_translation_enabled(self): return self.translation_enabled
    def get_translation_direction(self): return self.translation_direction

    def set_target_lang(self, code):
        self.current_target_lang = code
        self.config["target_lang"] = code
        save_config(self.config)

    def set_ocr_lang(self, code):
        self.current_ocr_lang = code
        self.config["source_ocr_lang"] = code
        save_config(self.config)
    
    def toggle_translation(self):
        self.translation_enabled = not self.translation_enabled
        self.config["translation_enabled"] = self.translation_enabled
        save_config(self.config)

    def set_translation_direction(self, code):
        self.translation_direction = code
        self.config["translation_direction"] = code
        save_config(self.config)

    def display_result(self, text, ocr_text, source, target, x, y):
        self.popups = [p for p in self.popups if p.isVisible()]
        popup = ResultPopup(text, ocr_text, source, target, x, y)
        popup.show()
        popup.raise_()
        popup.activateWindow()
        self.popups.append(popup)

    def setup_hotkeys(self):
        keyboard.add_hotkey('ctrl+q', lambda: self.signals.show_selection.emit())

    def run_tray(self):
        image = PILImage.new('RGB', (64, 64), color=(0, 120, 215))
        
        def on_quit(icon, item):
            self.tray.stop()
            self.app.quit()
        
        def on_activate(icon, item):
            self.signals.show_selection.emit()

        def make_target_action(code): return lambda icon, item: self.set_target_lang(code)
        def make_target_checked(code): return lambda item: self.current_target_lang == code

        def make_ocr_action(code): return lambda icon, item: self.set_ocr_lang(code)
        def make_ocr_checked(code): return lambda item: self.current_ocr_lang == code

        def make_direction_action(code): return lambda icon, item: self.set_translation_direction(code)
        def make_direction_checked(code): return lambda item: self.translation_direction == code
        
        def on_toggle_translation(icon, item): self.toggle_translation()
        def is_translation_checked(item): return self.translation_enabled

        target_items = []
        for code, name in TARGET_LANGUAGES.items():
            target_items.append(pystray.MenuItem(name, make_target_action(code), checked=make_target_checked(code), radio=True))

        ocr_items = []
        for code, name in OCR_LANGUAGES.items():
            ocr_items.append(pystray.MenuItem(name, make_ocr_action(code), checked=make_ocr_checked(code), radio=True))

        direction_items = []
        for code, name in TRANSLATION_DIRECTIONS.items():
            direction_items.append(pystray.MenuItem(name, make_direction_action(code), checked=make_direction_checked(code), radio=True))

        menu = pystray.Menu(
            pystray.MenuItem("Выделить область (Ctrl+Q)", on_activate),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Включить перевод", on_toggle_translation, checked=is_translation_checked),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Исходный язык (OCR)", pystray.Menu(*ocr_items)),
            pystray.MenuItem("Целевой язык (Target)", pystray.Menu(*target_items)),
            pystray.MenuItem("Направление перевода", pystray.Menu(*direction_items)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выход", on_quit)
        )
        self.tray = pystray.Icon("Translator", image, "Screen Translator", menu)
        self.tray.run()

    def run(self):
        self.setup_hotkeys()
        threading.Thread(target=self.run_tray, daemon=True).start()
        print(f"Ready.")
        return self.app.exec()

if __name__ == "__main__":
    manager = AppManager()
    sys.exit(manager.run())
