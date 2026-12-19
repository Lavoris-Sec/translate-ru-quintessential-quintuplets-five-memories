"""Captions for screenshots, controller diagrams and point-of-view cards."""
from PIL import Image,ImageDraw,ImageFont
from pack import chunks

def apply(src,dest,key):
    raw=bytearray(src.read_bytes())
    buf=chunks(raw)[-1]
    if len(buf)!=2048*1024*4: raise ValueError(key)
    im=Image.frombytes('RGBA',(2048,1024),bytes(buf),'raw','BGRA')
    d=ImageDraw.Draw(im)
    def box(x,y,w,h,t,color='#35233d',bg='#fffafd',size=23):
        if key.startswith('tuto'): x+=915;y+=225
        if key.startswith('operation'): x*=4;y*=4;w*=4;h*=4;size*=4
        for s in range(size,7,-1):
            font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',s)
            l,a,r,b=d.multiline_textbbox((0,0),t,font,spacing=2,align='center')
            if r-l<=w-6 and b-a<=h-3:break
        else: raise ValueError(t)
        d.rounded_rectangle((x,y,x+w-1,y+h-1),min(h//4,18),fill=bg)
        d.multiline_text((x+(w-r+l)//2-l,y+(h-b+a)//2-a),t,color,font,spacing=2,align='center')
    if key.startswith('ebg'):
        name=dict(zip('abcdefh',['Футаро','Итика','Нино','Мику','Ёцуба','Ицуки','Другая история']))[key[5]]
        box(1025,613,810,119,name,'#54314c','white',88)
    elif key.startswith('operation'):
        ps=key=='operation_ps4_en'
        box(8,3,155,32,'Управление',size=19)
        if ps: box(144,33,197,17,'Контроллер DUALSHOCK®4',size=10)
        left=['R1','Квадрат','OPTIONS','Крестовина','Левый стик'] if ps else ['R','+','Y','Левый стик','Крестовина']
        actions=['Пропуск','Меню игры','Авто','Движение курсора','Движение курсора']
        if not ps:actions[1:3]=actions[2:0:-1]
        for j,(k,t) in enumerate(zip(left,actions)):
            y=59+j*30.6 if ps else 47+j*33.5
            box(8,int(y),130 if ps else 113,29 if ps else 32,k+'\n'+t,size=10)
        for y,h,t in ([(58,54,'Треугольник\nИстория реплик\nили ↑ на левом стике'),(113,30,'Круг\nОкно текста'),(144,30,'Крестик\nДалее'),(175,68,'Правый стик\n↑ Быстро сохранить\n↓ Загрузить автосохранение\nМеняется в настройках')] if ps else [(46,57,'X\nИстория реплик\nили ↑ на левом стике'),(105,33,'A\nДалее'),(139,33,'B\nОкно текста'),(173,78,'Правый стик\n↑ Быстро сохранить\n↓ Загрузить автосохранение\nМеняется в настройках')]):
            box(327 if ps else 343,y,144 if ps else 125,h,t,size=9)
        box(13,211,240,45,'Во время видео и на маршрутах героинь\nнедоступны запись и публикация видео,\nснимки экрана и трансляции.' if ps else 'Во время видео и на маршрутах героинь\nнельзя делать снимки экрана.',size=9)
    elif key=='tuto_01_en':
        box(73,24,297,38,'Кому признаться?','#c34b16')
        box(373,297,144,22,'Твой выбор','white','#832737',17)
    elif key=='tuto_04_en':
        box(151,300,116,29,'Райха')
        box(134,343,119,30,'Ого...')
        for y,s in [(316,'Пропуск'),(350,'Авто'),(410,'Далее')]:box(770,y,74,21,s,size=16)
        box(71,436,67,22,'Меню',size=15)
    else:
        pause=key=='tuto_02_en'
        box(75,24,308,38,'Меню игры' if pause else 'Главное меню','#c34b16')
        buttons=('СОХР.|ЗАГР.|БЫСТРАЯ ЗАГРУЗКА|КАРТА|НАСТРОЙКИ|РУКОВОДСТВО|В МЕНЮ' if pause else 'СТАРТ|ПРОДОЛЖИТЬ|БЫСТРАЯ ЗАГРУЗКА|НАСТРОЙКИ|ИЛЛЮСТРАЦИИ|СЦЕНЫ|ВИДЕО|МУЗЫКА|РУКОВОДСТВО')
        for i,s in enumerate(buttons.split('|')):
            box(126,round((104 if pause else 80)+37.5*i),226,26,s,'white','#b33468' if not i else '#31577b',19)
        if pause:
            for y,s in [(95,'Выпускная поездка'),(167,'Маршрут'),(238,'Очки Футаро')]:box(473,y,200,28,s,size=19)
            box(480,124,251,26,'День 1',size=19)
            box(480,194,251,16,'Маршрут Итики',size=14)
            box(409,337,266,48,'[СОХРАНИТЬ]\nЗаписать игру.',size=19)
        else:
            for x,y,t in [(519,89,'Итика'),(718,113,'Нино'),(526,162,'Мику'),(698,186,'Ёцуба'),(521,231,'Ицуки'),(729,262,'Все')]:
                box(x,y,104 if t=='Ёцуба' else 74,27,t,'#a82554',size=19)
            box(449,277,59,27,'Обычная\nконцовка',size=11)
            box(537,277,56,27,'Хорошая\nконцовка',size=11)
            box(409,346,333,44,'[СТАРТ]\nНачать игру с самого начала.',size=19)
    buf[:]=im.tobytes('raw','BGRA')
    with dest.open('xb') as f:f.write(raw)
