"""Экспорт схемы и экземпляров базы знаний в OWL 2 (RDF/XML)."""
from xml.etree import ElementTree as ET
from app import prolog,ROOT

base='https://example.org/ecopost#'
ns=dict(rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#',
        rdfs='http://www.w3.org/2000/01/rdf-schema#',
        owl='http://www.w3.org/2002/07/owl#',eco=base)
for key,url in ns.items():
    ET.register_namespace(key,url)


def q(s):
    k,t=s.split(':')
    return '{'+ns[k]+'}'+t


def export(posts):
    root=ET.Element(q('rdf:RDF'))

    def make(kind,name):
        return ET.SubElement(root,q('owl:'+kind),{q('rdf:about'):base+name})

    def edge(node,rel,target):
        ET.SubElement(node,q(rel),{q('rdf:resource'):base+target})

    def item(name,kind,label):
        node=make('NamedIndividual',name)
        edge(node,'rdf:type',kind)
        ET.SubElement(node,q('rdfs:label')).text=label
        return node

    make('Ontology','')
    for kind in ['Station','Sample','Pollutant','Source','Measure','air','soil','water']:
        node=make('Class',kind)
        if kind in ('air','soil','water'):
            edge(node,'rdfs:subClassOf','Sample')
    for key,a,b in [('takenAt','Sample','Station'),('contains','Sample','Pollutant'),
                    ('possibleSource','Pollutant','Source'),('suggests','Pollutant','Measure')]:
        prop=make('ObjectProperty',key)
        edge(prop,'rdfs:domain',a)
        edge(prop,'rdfs:range',b)
    for key in ('limit','unit','kind','value','x','y','zone'):
        make('DatatypeProperty',key)
    seen=set()
    for p in posts:
        station=item(p['id'],'Station',p['name'])
        for key in ('x','y','zone'):
            ET.SubElement(station,q('eco:'+key)).text=str(p[key])
        for sub,v in zip(p['subs'],p['values']):
            c=sub['id']
            if c not in seen:
                seen.add(c)
                t=item(c,'Pollutant',sub['name'])
                for key in ('limit','kind','unit'):
                    ET.SubElement(t,q('eco:'+key)).text=str(sub.get(key,p['unit']))
                item(c+'_src','Source',sub['source'])
                item(c+'_act','Measure',sub['action'])
                edge(t,'eco:possibleSource',c+'_src')
                edge(t,'eco:suggests',c+'_act')
            s=item(p['id']+'_'+c,p['medium'],str(v)+' '+p['unit'])
            edge(s,'eco:takenAt',p['id'])
            edge(s,'eco:contains',c)
            ET.SubElement(s,q('eco:value')).text=str(v)
    ET.indent(root)
    ET.ElementTree(root).write(ROOT/'docs/eco.owl',encoding='utf-8',xml_declaration=True)


if __name__=='__main__':
    export(prolog({}))
