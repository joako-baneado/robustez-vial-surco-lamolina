"""Renderiza las láminas para revisión visual y preparación de la exposición."""
from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
out=ROOT/'presentation'/'media';out.mkdir(exist_ok=True)
qa=ROOT/'tmp'/'slides';qa.mkdir(parents=True,exist_ok=True)
pdf=pdfium.PdfDocument(str(ROOT/'presentation'/'slides.pdf'))
font_path=Path('C:/Windows/Fonts/arial.ttf')
font=ImageFont.truetype(str(font_path),17) if font_path.exists() else ImageFont.load_default(size=17)
thumbnails=[]
for i,page in enumerate(pdf):
    image=page.render(scale=1280/page.get_width()).to_pil().convert('RGB').resize((1280,720))
    image.save(qa/f'slide_{i+1:02}.png')
    thumb=image.resize((480,270));thumbnails.append(thumb)
    image= image.copy();draw=ImageDraw.Draw(image)
    draw.rectangle((0,692,1280,720),fill='white')
    draw.text((18,697),f'Preparación del equipo · Diapositiva {i+1}/12 · Grabar con la voz de los integrantes.',font=font,fill='#245b85')
    image.save(out/f'slide_{i+1:02}.png')
sheet=Image.new('RGB',(1440,270*((len(thumbnails)+2)//3)),'white')
for i,image in enumerate(thumbnails):sheet.paste(image,((i%3)*480,(i//3)*270))
sheet.save(qa/'contact_sheet.png')
assert len(pdf)==12
print('Doce láminas renderizadas para revisión visual.')
