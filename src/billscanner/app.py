import toga
from toga.style.pack import COLUMN
from pathlib import Path
from .database import Database
from datetime import date
import time
import re
import pytesseract
from PIL import Image


TEMPLATE_IMG_PATH = Path(__file__).parent / ".." / ".." / "data" / "bill_template.jpg"

class BillScanner(toga.App):
    def startup(self):
        self.db = Database()
        self.current_photo_path = ""
        
        main_box = toga.Box(style=toga.style.Pack(direction=COLUMN))

        self.amount_input = toga.TextInput(placeholder="Wpisz kwotę")
        self.name_input = toga.TextInput(placeholder="Nazwa wydatku")
        main_box.add(self.amount_input)
        main_box.add(self.name_input)

        self.category_select = toga.Selection(
            items=["Jedzenie", "Transport", "Opłaty", "Edukacja", "Inne"]
        )
        main_box.add(self.category_select)

        save_button = toga.Button("Zapisz wydatek", on_press=self.save_expense)
        main_box.add(save_button)
        
        self.photo = toga.ImageView(height=300, margin=5)

        camera_button = toga.Button("Take photo / Skanuj", on_press=self.take_photo, margin=5)

        main_box.add(self.photo)
        main_box.add(camera_button)

        self.expenses_table = toga.Table(
            headings=["Kwota", "Data", "Kategoria", "Nazwa"],
            data=self.db.get_all_expenses(),
            style=toga.style.Pack(flex=1, padding=5)
        )
        main_box.add(self.expenses_table)

        self.main_window = toga.MainWindow(title=self.formal_name)
        self.main_window.content = main_box
        self.main_window.show()

    def extract_amount_from_text(self, text):
        """Sito Regex: szuka wzorców kwot w tekście z OCR"""
        # Szukamy słów typu PLN, SUMA, RAZEM, a po nich cyfr z kropką/przecinkiem/spacją i 2 cyframi groszy
        pattern = r'(?:SUMA|PLN|RAZEM)\s*[:\-]?\s*(\d+)[\., ]+(\d{2})'
        matches = re.findall(pattern, text, re.IGNORECASE)
        
        if matches:
            # Zwracamy ostatnie dopasowanie (najczęściej podsumowanie na dole paragonu)
            return f"{matches[-1][0]}.{matches[-1][1]}"
        
        # szukamy jakiejkolwiek liczby z dwiema cyframi po separatorze
        fallback_pattern = r'(\d+)[\., ]+(\d{2})'
        all_numbers = re.findall(fallback_pattern, text)
        if all_numbers:
            return f"{all_numbers[-1][0]}.{all_numbers[-1][1]}"
            
        return ""

    async def process_ocr(self, image_path):
        """Silnik do obsługi Tesseracta w tle"""
        try:
            img_to_ocr = Image.open(image_path)
            extracted_text = pytesseract.image_to_string(img_to_ocr, lang="pol")
            
            # Wypisujemy w terminalu
            print("=== WYNIK OCR ===")
            print(extracted_text)
            print("=================")
            
            kwota = self.extract_amount_from_text(extracted_text)
            
            if kwota:
                self.amount_input.value = kwota
                await self.main_window.dialog(
                    toga.InfoDialog("Sukces", f"Znaleziono kwotę: {kwota}. Zweryfikuj i zapisz.")
                )
            else:
                await self.main_window.dialog(
                    toga.InfoDialog("Błąd odczytu", "Nie znaleziono kwoty na zdjęciu. Wpisz ręcznie.")
                )
        except Exception as e:
            print(f"Błąd krytyczny OCR: {e}")
            await self.main_window.dialog(
                toga.InfoDialog("Błąd", "Wystąpił problem z silnikiem Tesseract.")
            )

    async def take_photo(self, widget, **kwargs):
        data_dir = Path(__file__).parent / ".." / ".." / "data"
        unique_filename = f"bill_{int(time.time())}.png"
        path = data_dir / unique_filename

        try:
            if not self.camera.has_permission:
                await self.camera.request_permission()

            image = await self.camera.take_photo()
            
            if image:
                self.photo.image = image
                self.photo.image.save(path)
                self.current_photo_path = str(path)
                
                # Uruchamiamy przetwarzanie OCR
                await self.process_ocr(self.current_photo_path)
                
        except NotImplementedError:
            await self.main_window.dialog(
                toga.InfoDialog("Tryb PC", "Symulacja aparatu. Przetwarzanie testowego paragonu.")
            )
            self.photo.image = toga.Image(TEMPLATE_IMG_PATH)
            self.current_photo_path = str(TEMPLATE_IMG_PATH)
            
            # Uruchamiamy OCR na pliku testowym
            await self.process_ocr(self.current_photo_path)
            
        except PermissionError:
            await self.main_window.dialog(
                toga.InfoDialog("Błąd", "Brak uprawnień do aparatu.")
            )

    async def save_expense(self, widget):
        kwota_str = self.amount_input.value
        nazwa = self.name_input.value
        kategoria = self.category_select.value

        if not kwota_str or not nazwa:
            await self.main_window.dialog(
                toga.InfoDialog("Błąd", "Wypełnij kwotę i nazwę.")
            )
            return

        try:
            kwota = float(kwota_str.replace(',', '.'))
        except ValueError:
            await self.main_window.dialog(
                toga.InfoDialog("Błąd", "Kwota musi być liczbą.")
            )
            return

        dzisiejsza_data = date.today().strftime("%Y-%m-%d")

        self.db.add_expense(
            amount=kwota, 
            date=dzisiejsza_data, 
            category=kategoria, 
            name=nazwa, 
            image_path=self.current_photo_path
        )
        
        self.amount_input.value = ""
        self.name_input.value = ""
        self.current_photo_path = ""  
        self.photo.image = None
        
        self.expenses_table.data = self.db.get_all_expenses()

def main():
    return BillScanner()