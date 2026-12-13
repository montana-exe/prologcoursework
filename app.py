"""Локальный интерфейс. Для запуска достаточно Python и SWI-Prolog."""
import json
import math
import os
import shutil
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from model import predict

ROOT = Path(__file__).resolve().parent


def prolog(data):
    env = os.environ.copy()
    exe = shutil.which('swipl')
    for folder in ('swi','../swi','C:/Program Files/swipl'):
        if not exe and (ROOT/folder/'bin/swipl.exe').exists():
            exe = str(ROOT/folder/'bin/swipl.exe')
            env['SWI_HOME_DIR'] = folder
    if not exe:
        raise RuntimeError('Установите SWI-Prolog и добавьте bin в PATH')
    p = subprocess.run([exe,'-q','prolog/eco.pl'],input=json.dumps(data),
                       cwd=ROOT,env=env,capture_output=True,encoding='utf8',
                       timeout=20,check=True)
    return json.loads(p.stdout)


def number(x, maximum=100000):
    if type(x) not in (int,float) or not 0 <= x <= maximum:
        raise ValueError('Недопустимое число')
    return x


def interpolate(points,x,y):
    # IDW с показателем 2. Совпадение с узлом обрабатывается отдельно.
    weighted = total = 0
    for px,py,value in points:
        d2 = (px-x)**2 + (py-y)**2
        if d2 == 0:
            return value
        weighted += value/d2
        total += 1/d2
    return weighted/total


def analyze(d, stations):
    p = next((p for p in stations if p['id']==d['id']),None)
    j = d['index']
    if not p or type(j)!=int or j not in (0,1):
        raise ValueError('Неизвестный пост или канал')
    a,b,prev,x,y = [number(d[k],7 if k in ('x','y') else 100000)
                    for k in ('value','second','prev','x','y')]
    speed = number(d['speed'],20)
    angle = math.radians(number(d['angle'],360))
    fc = predict(prev,a)
    requests = [dict(id=p['id'],code=p['subs'][i]['id'],value=v,second=w,
                     prev=h,forecast=f) for i,v,w,h,f in
                [(j,a,b,prev,fc),(1-j,b,a,b,b)]]
    r,other = prolog({'batch':requests})
    pts = [(s['x'],s['y'],a if s==p else s['values'][j])
           for s in stations if s['medium']==p['medium']]
    r.update(forecast=fc,other=other,points=pts,idw=interpolate(pts,x,y))
    if p['medium']=='air':
        # Перенос за 10 мин. Азимут указывает, куда дует ветер.
        dx,dy = .6*speed*math.sin(angle),.6*speed*math.cos(angle)
        r.update(end=[p['x']+dx,p['y']+dy],upstream=interpolate(pts,x-dx,y-dy))
    return r


class Handler(BaseHTTPRequestHandler):
    def send(self,data,kind='application/json',status=200):
        if not isinstance(data,bytes):
            data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path=='/':
            self.send((ROOT/'index.html').read_bytes(),'text/html')
        elif self.path=='/stations':
            self.send(self.server.stations)
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if self.path!='/analyze' or not 0<n<4096:
                raise ValueError()
            d=json.loads(self.rfile.read(n))
            self.send(analyze(d,self.server.stations))
        except (ValueError,TypeError,KeyError,OverflowError):
            self.send({'error':'Проверьте значения и диапазоны полей'},status=400)
        except subprocess.SubprocessError:
            self.send({'error':'Ошибка запроса SWI-Prolog'},status=500)


def cli(stations):
    for p in stations:
        print(p['id'],p['name'],*[s['name'] for s in p['subs']],p['unit'])
    pid=input('Пост: ')
    index=int(input('Канал (0 или 1): '))
    d=dict(id=pid,index=index,x=3,y=3,speed=1,angle=90)
    for k,label in [('prev','Предыдущее'),('value','Текущее'),('second','Второй компонент')]:
        d[k]=float(input(label+': ').replace(',','.'))
    print(json.dumps(analyze(d,stations),ensure_ascii=False,indent=2))


if __name__=='__main__':
    stations=prolog({})
    if '--cli' in sys.argv:
        cli(stations)
    else:
        with HTTPServer(('127.0.0.1',0),Handler) as server:
            server.stations=stations
            url=f'http://127.0.0.1:{server.server_port}/'
            print(url,flush=True)
            if '--no-browser' not in sys.argv:
                webbrowser.open(url)
            server.serve_forever()
