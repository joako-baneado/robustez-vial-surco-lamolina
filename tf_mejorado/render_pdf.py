"""Revisión visual del artículo. Requiere pypdfium2 y Pillow en el intérprete usado."""
from pathlib import Path
import json
import pypdfium2 as pdfium
from PIL import Image,ImageDraw

root=Path(__file__).resolve().parent
qa=root/'tmp'/'pdfs'
qa.mkdir(parents=True,exist_ok=True)
pdf=pdfium.PdfDocument(str(root/'paper'/'main.pdf'))
thumbs=[]
for i,page in enumerate(pdf):
    img=page.render(scale=1.2).to_pil().convert('RGB')
    img.save(qa/f'page_{i+1:02}.png')
    canvas=Image.new('RGB',(410,600),'#d5dae0')
    img.thumbnail((394,570))
    canvas.paste(img,((410-img.width)//2,20))
    ImageDraw.Draw(canvas).text((10,580),str(i+1),fill='black')
    thumbs.append(canvas)
sheet=Image.new('RGB',(1640,((len(thumbs)+3)//4)*600),'white')
for i,img in enumerate(thumbs):sheet.paste(img,((i%4)*410,(i//4)*600))
sheet.save(qa/'contact_sheet.png')
print(json.dumps({'pages':len(pdf),'rendered':len(thumbs),'contact_sheet':str(qa/'contact_sheet.png')}))
