"""
Android app for Computer Vision powered bill scanner.
"""
import toga
from toga.style.pack import COLUMN, ROW
from pathlib import Path


TEMPLATE_IMG_PATH = Path(__file__).parent / ".." / ".." / "data" / "bill_template.jpg"

class BillScanner(toga.App):
   def startup(self):
       main_box = toga.Box()

       self.photo = toga.ImageView(height=300, margin=5)
       self.photo.image = toga.Image(TEMPLATE_IMG_PATH)

       camera_button = toga.Button(
           "Take photo",
           on_press=self.take_photo,
           margin=5,
       )


       main_box.add(self.photo)
       main_box.add(camera_button)

       self.main_window = toga.MainWindow(title=self.formal_name)
       self.main_window.content = main_box
       self.main_window.show()

   async def take_photo(self, widget, **kwargs):
       try:
           if not self.camera.has_permission:
               await self.camera.request_permission()

           image = await self.camera.take_photo()
           if image:
               self.photo.image = image

               data_dir = Path(__file__).parent / ".." / ".." / "data"
               path = data_dir / "bill_photo.png"
               self.photo.image.save(path)
       except NotImplementedError:
           await self.main_window.dialog(
               toga.InfoDialog(
                   "Oh no!",
                   "The Camera API is not implemented on this platform",
               )
           )
           self.photo.image = toga.Image(TEMPLATE_IMG_PATH)

           if image:
               data_dir = Path(__file__).parent / ".." / ".." / "data"
               path = data_dir / "bill_photo.png"
               self.photo.image.save(path)
       except PermissionError:
           await self.main_window.dialog(
               toga.InfoDialog(
                   "Oh no!",
                   "You have not granted permission to take photos",
               )
           )


def main():
    return BillScanner()
