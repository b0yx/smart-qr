from io import BytesIO

import qrcode
from qrcode.constants import ERROR_CORRECT_H


class QrGenerator:
    """Generate production-ready black-and-white QR codes in memory."""

    def generate_png(self, content: str) -> bytes:
        qr_code = qrcode.QRCode(
            version=None,
            error_correction=ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr_code.add_data(content)
        qr_code.make(fit=True)

        image = qr_code.make_image(fill_color="black", back_color="white")
        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()
