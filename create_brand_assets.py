"""Create original vector branding locally; render using the existing Qt runtime."""
import os
import struct
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QRectF, QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont, QFontDatabase
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'app' / 'assets'


def panda(background=None, accent='#d4b4ca', outline='#4c4c4c'):
    tile = f'<rect width="256" height="256" rx="56" fill="{background}"/>' if background else ''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<title>IncidentAI panda — original local vector mark</title>
{tile}
<circle cx="67" cy="68" r="34" fill="#202020" stroke="{outline}" stroke-width="4"/>
<circle cx="189" cy="68" r="34" fill="#202020" stroke="{outline}" stroke-width="4"/>
<ellipse cx="128" cy="139" rx="90" ry="79" fill="#f1eee7"/>
<ellipse cx="89" cy="130" rx="24" ry="30" transform="rotate(24 89 130)" fill="#202020"/>
<ellipse cx="167" cy="130" rx="24" ry="30" transform="rotate(-24 167 130)" fill="#202020"/>
<ellipse cx="96" cy="128" rx="7" ry="9" fill="#f1eee7"/>
<ellipse cx="160" cy="128" rx="7" ry="9" fill="#f1eee7"/>
<circle cx="98" cy="130" r="3" fill="#202020"/>
<circle cx="158" cy="130" r="3" fill="#202020"/>
<path d="M116 158 Q128 152 140 158 Q139 170 128 173 Q117 170 116 158Z" fill="#202020"/>
<path d="M128 172 V181 M111 180 Q119 188 128 181 Q137 188 145 180" fill="none" stroke="#202020" stroke-width="5" stroke-linecap="round"/>
<rect x="116" y="202" width="24" height="5" rx="2.5" fill="{accent}"/>
</svg>'''


def render(svg, size):
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer = QSvgRenderer(svg.encode())
    assert renderer.isValid()
    renderer.render(painter)
    painter.end()
    return image


def main():
    app = QGuiApplication.instance() or QGuiApplication([])
    for font in ('segoeui.ttf', 'segoeuib.ttf'):
        QFontDatabase.addApplicationFont(str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / font))
    ASSETS.mkdir(parents=True, exist_ok=True)
    variants = {'panda-dark': panda('#202020'), 'panda-light': panda('#f5f2ec', '#8b5379', '#202020'),
                'panda-mint': panda('#202020', '#9bd6be'), 'panda-mark': panda()}
    for name, svg in variants.items():
        (ASSETS / f'{name}.svg').write_text(svg, encoding='utf-8')
        assert render(svg, 1024).save(str(ASSETS / f'{name}-1024.png'))
    primary = variants['panda-dark']
    chunks = []
    for size in (16, 24, 32, 48, 64, 128, 256):
        img = render(primary, size)
        assert img.save(str(ASSETS / f'panda-{size}.png'))
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        assert img.save(buffer, 'PNG')
        chunks.append((size, bytes(data)))
    offset = 6 + 16 * len(chunks)
    directory = bytearray(struct.pack('<HHH', 0, 1, len(chunks)))
    for size, blob in chunks:
        directory += struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    (ASSETS / 'incidentai-panda.ico').write_bytes(directory + b''.join(blob for _, blob in chunks))
    sheet = QImage(1440, 600, QImage.Format.Format_ARGB32_Premultiplied)
    sheet.fill(QColor('#181818'))
    paint = QPainter(sheet)
    paint.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint.setPen(QColor('#eeeeee'))
    paint.setFont(QFont('Segoe UI', 24, QFont.Weight.DemiBold))
    paint.drawText(48, 64, 'IncidentAI / Panda identity')
    paint.setFont(QFont('Segoe UI', 12))
    paint.setPen(QColor('#aaaaaa'))
    paint.drawText(48, 97, 'Original vector marks · Dark / light / mint / transparent · Local assets, no external generation')
    for index, (name, svg) in enumerate(variants.items()):
        x = 48 + index * 348
        paint.setPen(QColor('#383838'))
        paint.setBrush(QColor('#232323'))
        paint.drawRoundedRect(QRectF(x, 140, 312, 365), 18, 18)
        paint.drawImage(QRectF(x + 40, 163, 232, 232), render(svg, 1024))
        paint.setPen(QColor('#eeeeee'))
        paint.setFont(QFont('Segoe UI', 14, QFont.Weight.DemiBold))
        paint.drawText(x + 28, 445, name.replace('panda-', '').title())
        paint.setFont(QFont('Segoe UI', 11))
        paint.setPen(QColor('#aaaaaa'))
        paint.drawText(x + 28, 476, 'Primary app icon' if index == 0 else 'Companion asset')
    paint.end()
    assert sheet.save(str(ASSETS / 'panda-logo-set.png'))
    print('Created four SVG variants, 1024px PNGs, multi-size app PNGs and Windows ICO locally.')


if __name__ == '__main__':
    main()
