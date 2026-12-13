"""Регрессионные проверки, границы, замеры времени и качества."""
from statistics import median
from time import perf_counter
from app import analyze, interpolate, prolog
from model import BETA,metrics


def main():
    stations=prolog({})
    cases=[]
    expected=[]
    for p in stations:
        for i,s in enumerate(p['subs']):
            for ratio,level in [(0,'normal'),(.79,'normal'),(.81,'watch'),
                                (1,'watch'),(1.01,'excess'),(2,'urgent')]:
                a=s['limit']*ratio
                cases.append(dict(id=p['id'],code=s['id'],value=a,second=0,prev=a,forecast=a))
                expected.append(level)
    for changes,level in [({'forecast':.21},'watch'),({'second':.45},'watch'),
                          ({'value':.22,'second':.51},'urgent')]:
        d=dict(id='a1',code='no2',value=.14,prev=.14,second=0,forecast=.14)
        cases.append(d|changes)
        expected.append(level)
    timings=[]
    for _ in range(11):
        t=perf_counter()
        answers=prolog({'batch':cases})
        timings.append((perf_counter()-t)*1000)
    assert [a['level'] for a in answers]==expected
    assert all(set(a['proof'])<=set(a['rules']) for a in answers)
    print('Сценарии',len(answers),'медиана пакета, мс',round(median(timings),2),
          'min/max',round(min(timings),2),round(max(timings),2))
    # Точные границы 0,8 и 1,5 проверяем отдельно от замера времени.
    edge = dict(id='a1',code='no2',value=.16,prev=.16,second=0,forecast=.16)
    a,b=prolog({'batch':[edge, edge | dict(value=.14,second=.4)]})
    assert a['proof']==['r4'] and b['proof']==['r6']
    pts=[(0,0,1),(2,0,3)]
    assert interpolate(pts,0,0)==1 and interpolate(pts,1,0)==2
    data=dict(id='a2',index=0,prev=.04,value=.15,second=.16,x=3,y=3,speed=0,angle=0)
    r=analyze(data,stations)
    assert r['upstream']==r['idw'] and r['proof']==['r5']
    for bad in [dict(value=-1),dict(second=float('nan')),dict(x=8),dict(index=2),dict(id='z')]:
        try:
            analyze(data|bad,stations)
        except ValueError:
            continue
        raise AssertionError(bad)
    print('Коэффициент',BETA)
    metrics()


if __name__=='__main__':
    main()

