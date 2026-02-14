import io
import requests
import asyncio
import winrt.windows.media.ocr as ocr
import winrt.windows.graphics.imaging as imaging
import winrt.windows.storage.streams as streams
import winrt.windows.foundation.collections
from winrt.windows.globalization import Language

try:
    from langdetect import detect
except ImportError:
    detect = None

class TranslatorEngine:
    def __init__(self, model_name="translategemma:4b"):
        self.model = model_name
        self.ollama_url = "http://127.0.0.1:11434/api/generate"
        
        self.LANG_MAP = {
            'ru': 'Russian',
            'en': 'English',
            'zh-cn': 'Chinese (Simplified)',
            'zh': 'Chinese (Simplified)',
            'ja': 'Japanese',
            'ko': 'Korean',
            'de': 'German',
            'fr': 'French',
            'es': 'Spanish',
            'it': 'Italian',
            'pt': 'Portuguese'
        }

        self.DIRECTION_HINTS = {
            'general': "Use neutral, natural style suitable for a wide audience.",
            'it': "Use precise IT/software terminology and keep technical terms consistent.",
            'business': "Use concise business language and preserve formal tone.",
            'legal': "Use legal terminology and keep wording exact, without simplification.",
            'medical': "Use standard medical terminology and keep drug/procedure names unchanged.",
            'gaming': "Use gaming terminology common to players and preserve in-game names."
        }

    async def run_ocr(self, pil_image, lang_tag='auto'):
        """Распознает текст через Windows OCR с указанным языком."""
        try:
            byte_io = io.BytesIO()
            pil_image.save(byte_io, format='PNG')
            
            stream = streams.InMemoryRandomAccessStream()
            output_stream = stream.get_output_stream_at(0)
            writer = streams.DataWriter(output_stream)
            writer.write_bytes(byte_io.getvalue())
            await writer.store_async()
            await writer.flush_async()
            stream.seek(0)
            
            decoder = await imaging.BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            
            # Выбор движка OCR
            engine = None
            if lang_tag == 'auto':
                # Системный авто-выбор (обычно берет первый язык в списке Windows)
                engine = ocr.OcrEngine.try_create_from_user_profile_languages()
            else:
                # Пытаемся создать движок для конкретного языка
                try:
                    lang = Language(lang_tag)
                    # Проверяем, поддерживается ли язык
                    if ocr.OcrEngine.is_language_supported(lang):
                        engine = ocr.OcrEngine.try_create_from_language(lang)
                    else:
                        print(f"[OCR WARNING] Язык {lang_tag} не поддерживается OCR. Использую Auto.")
                        engine = ocr.OcrEngine.try_create_from_user_profile_languages()
                except Exception as e:
                    print(f"[OCR ERROR] Не удалось создать язык {lang_tag}: {e}")
                    engine = ocr.OcrEngine.try_create_from_user_profile_languages()

            if not engine:
                return "Ошибка: Не удалось создать OCR движок. Установите языки в Windows."
                
            result = await engine.recognize_async(bitmap)
            
            full_text = " ".join([line.text for line in result.lines])
            print(f"[OCR DEBUG] ({lang_tag}) Текст: {full_text}")
            return full_text
        except Exception as e:
            print(f"[OCR ERROR] {e}")
            return f"Ошибка OCR: {str(e)}"

    def detect_language(self, text):
        if not detect:
            return 'en', 'English'
        try:
            code = detect(text)
            if code.startswith('zh'): code = 'zh-cn'
            name = self.LANG_MAP.get(code, code.capitalize())
            return code, name
        except:
            return 'en', 'English'

    def translate(self, text, target_lang_code="ru", translation_direction="general"):
        if not text.strip():
            return "Текст не обнаружен.", "Пусто"
            
        source_code, source_name = self.detect_language(text)
        target_name = self.LANG_MAP.get(target_lang_code, target_lang_code)
        direction_hint = self.DIRECTION_HINTS.get(
            translation_direction,
            self.DIRECTION_HINTS['general']
        )
        
        print(f"[LLM DEBUG] {source_name} ({source_code}) -> {target_name} ({target_lang_code}), direction={translation_direction}")
        
        if source_code == target_lang_code:
            return f"{text}", source_name

        prompt = (
            f"You are a professional {source_name} ({source_code}) to {target_name} ({target_lang_code}) translator. "
            f"Your goal is to accurately convey the meaning and nuances of the original {source_name} text "
            f"while adhering to {target_name} grammar, vocabulary, and cultural sensitivities. "
            f"Translation direction/style requirement: {direction_hint} "
            f"Produce only the {target_name} translation, without any additional explanations or commentary. "
            f"Please translate the following {source_name} text into {target_name}:\n\n"
            f"{text}"
        )
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "top_p": 0.9,
                "num_ctx": 4096
            }
        }
        
        try:
            response = requests.post(self.ollama_url, json=payload, timeout=45)
            data = response.json()
            ans = data.get('response', '').strip()
            
            if not ans:
                return "Ошибка: Пустой ответ.", source_name
            return ans, source_name
        except Exception as e:
            print(f"[LLM ERROR] {e}")
            return f"Ошибка Ollama: {str(e)}", source_name
