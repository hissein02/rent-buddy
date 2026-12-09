import io
import os

from django.core.files.uploadedfile import SimpleUploadedFile

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener()

CONVERTED = {"heic", "heif"}


def convert_to_jpeg(file) -> SimpleUploadedFile:
    """An iPhone photo as a JPEG, which every browser can show.

    Raises ValueError when the file is not a readable image.
    """
    try:
        image = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError) as error:
        raise ValueError("This image could not be read.") from error
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    name = os.path.splitext(os.path.basename(file.name))[0] + ".jpg"
    return SimpleUploadedFile(name, out.getvalue(), content_type="image/jpeg")
