#!/usr/bin/env python3
"""CIM EAP CSV -> Oracle DDL. No modifica Oracle ni los CSV."""
import csv, re, hashlib, collections
from pathlib import Path
BASE=Path(__file__).resolve().parent
SRC=BASE/'csv'
OUT=BASE/'cim_v3_output'
OUT.mkdir(exist_ok=True)
def read(name):
    with (SRC/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
objects=read('t_object'); attrs=read('t_attribute'); connectors=read('t_connector')
normal={o['Object_ID']:o for o in objects if o['Object_Type']=='Class' and not o['Stereotype']}
enums={o['Object_ID']:o for o in objects if o['Object_Type']=='Class' and o['Stereotype']=='enumeration'}
complexes=collections.defaultdict(list)
for o in objects:
    if o['Object_Type']=='Class' and o['Stereotype'] in ('Compound','CIMDatatype'):complexes[o['Name']].append(o)
enum_names={o['Name'] for o in enums.values()}
byattr=collections.defaultdict(list)
for a in attrs:byattr[a['Object_ID']].append(a)
issues=[]; mapping=[]; reserved={'ACCESS','ADD','ALL','ALTER','AND','ANY','AS','ASC','AUDIT','BETWEEN','BY','CHAR','CHECK','CLUSTER','COLUMN','COMMENT','COMPRESS','CONNECT','CREATE','CURRENT','DATE','DECIMAL','DEFAULT','DELETE','DESC','DISTINCT','DROP','ELSE','EXCLUSIVE','EXISTS','FILE','FLOAT','FOR','FROM','GRANT','GROUP','HAVING','IDENTIFIED','IMMEDIATE','IN','INCREMENT','INDEX','INITIAL','INSERT','INTEGER','INTERSECT','INTO','IS','LEVEL','LIKE','LOCK','LONG','MAXEXTENTS','MINUS','MLSLABEL','MODE','MODIFY','NOAUDIT','NOCOMPRESS','NOT','NOWAIT','NULL','NUMBER','OF','OFFLINE','ON','ONLINE','OPTION','OR','ORDER','PCTFREE','PRIOR','PUBLIC','RAW','RENAME','RESOURCE','REVOKE','ROW','ROWID','ROWNUM','ROWS','SELECT','SESSION','SET','SHARE','SIZE','SMALLINT','START','SUCCESSFUL','SYNONYM','SYSDATE','TABLE','THEN','TO','TRIGGER','UID','UNION','UNIQUE','UPDATE','USER','VALIDATE','VALUES','VARCHAR','VARCHAR2','VIEW','WHENEVER','WHERE','WITH','ANALYTIC','TIMESTAMP','END','TYPE'}
def safe(s):
    s=re.sub('[^A-Z0-9_]','_',s.upper()) or 'X'
    if not s[0].isalpha():s='X_'+s
    if s in reserved:s+='_CIM'
    return s

def allocate(raw,used,identity):
    base=safe(raw); candidate=base[:30]
    if candidate in used:
        suffix='_'+hashlib.sha1(str(identity).encode()).hexdigest()[:8].upper()
        candidate=base[:30-len(suffix)]+suffix
        n=1
        while candidate in used:
            suffix='_'+hashlib.sha1((str(identity)+str(n)).encode()).hexdigest()[:8].upper()
            candidate=base[:30-len(suffix)]+suffix;n+=1
    used.add(candidate)
    return candidate
used=set(); names={}
for i,o in list(normal.items())+list(enums.items()):names[i]=allocate(o['Name'],used,i)
primitive={'String':'VARCHAR2(255 CHAR)','Boolean':'NUMBER(1)','YesNo':'NUMBER(1)','Integer':'NUMBER(10)','Float':'BINARY_DOUBLE','Decimal':'NUMBER','Date':'DATE','DateTime':'TIMESTAMP','Time':'TIMESTAMP','MonthDay':'VARCHAR2(5 CHAR)','Duration':'VARCHAR2(255 CHAR)'}
def expand(a,prefix='',stack=()):
    t=a['Type'];name=prefix+a['Name']
    if t in complexes:
        if t in stack:
            issues.append(('TIPO_RECURSIVO',a['Object_ID'],name,t));return [(name,'VARCHAR2(255 CHAR)')]
        if len(complexes[t])!=1:issues.append(('TIPO_AMBIGUO',a['Object_ID'],name,t))
        target=complexes[t][0];res=[]
        for child in byattr[target['Object_ID']]:res.extend(expand(child,name+'_',stack+(t,)))
        return res
    if t in enum_names:return [(name,'VARCHAR2(255 CHAR)')]
    if t not in primitive:issues.append(('TIPO_DESCONOCIDO',a['Object_ID'],name,t))
    return [(name,primitive.get(t,'VARCHAR2(255 CHAR)'))]
def constraint(raw):return allocate(raw,used,raw)
create=[];alter=[];inserts=[]
for i,o in enums.items():
    t=names[i];create.append(f'CREATE TABLE {t} (CODE VARCHAR2(255 CHAR) NOT NULL, CONSTRAINT {constraint("PK_"+i)} PRIMARY KEY (CODE));')
    for a in byattr[i]:
        if a['Stereotype']=='enum':inserts.append(f"INSERT INTO {t} (CODE) VALUES ('{a['Name'].replace(chr(39),chr(39)*2)}');")
for i,o in normal.items():
    t=names[i];cols=['ID NUMBER(19) NOT NULL'];local={'ID'}
    for a in byattr[i]:
        if a['Stereotype']=='enum':continue
        for raw,typ in expand(a):
            col=allocate(raw,local,(i,a['ID'],raw))
            cols.append(col+' '+typ)
            mapping.append((i,o['Name'],t,a['Name'],a['Type'],raw,col,typ))
    cols.append(f'CONSTRAINT {constraint("PK_"+i)} PRIMARY KEY (ID)')
    create.append('CREATE TABLE '+t+' (\n  '+',\n  '.join(cols)+'\n);')
for c in connectors:
    if c['Connector_Type']=='Generalization':
        a,b=c['Start_Object_ID'],c['End_Object_ID']
        if a in normal and b in normal:
            alter.append(f'ALTER TABLE "{names[a]}" ADD CONSTRAINT {constraint("FI_"+c["Connector_ID"])} FOREIGN KEY (ID) REFERENCES "{names[b]}"(ID);')
        else:issues.append(('HERENCIA_NO_REPRESENTADA',c['Connector_ID'],a,b))
def bounds(s):
    s=s.strip().replace('n','*')
    try:
        x=s.split('..');return int(x[0]),float('inf') if x[-1]=='*' else int(x[-1])
    except (ValueError,IndexError):return None,None
for c in connectors:
    if c['Connector_Type'] not in ('Association','Aggregation'):continue
    a,b=c['Start_Object_ID'],c['End_Object_ID'];cid=c['Connector_ID']
    if a not in normal or b not in normal:continue
    amin,amax=bounds(c['SourceCard']);bmin,bmax=bounds(c['DestCard'])
    if amax==1 and bmax is not None and bmax>1:child,parent,required=b,a,amin==1
    elif bmax==1 and amax is not None and amax>1:child,parent,required=a,b,bmin==1
    else:child=parent=None
    if child:
        col='REF_'+cid+'_ID'
        alter.append(f'ALTER TABLE "{names[child]}" ADD ({col} NUMBER(19){" NOT NULL" if required else ""});')
        alter.append(f'ALTER TABLE "{names[child]}" ADD CONSTRAINT {constraint("FA_"+cid)} FOREIGN KEY ({col}) REFERENCES "{names[parent]}"(ID);')
        mmin=bmin if child==b else amin;mmax=bmax if child==b else amax
        if mmin and mmin>0:issues.append(('MINIMO_HIJOS',cid,c['SourceCard'],c['DestCard']))
        if mmax!=float('inf') and child!=parent:issues.append(('MAXIMO_HIJOS',cid,c['SourceCard'],c['DestCard']))
    else:
        t=allocate('REL_'+cid,used,cid)
        create.append(f'CREATE TABLE {t} (SOURCE_ID NUMBER(19) NOT NULL, DEST_ID NUMBER(19) NOT NULL, CONSTRAINT {constraint("PR_"+cid)} PRIMARY KEY (SOURCE_ID, DEST_ID));')
        alter.append(f'ALTER TABLE "{t}" ADD CONSTRAINT {constraint("FS_"+cid)} FOREIGN KEY (SOURCE_ID) REFERENCES "{names[a]}"(ID);')
        alter.append(f'ALTER TABLE "{t}" ADD CONSTRAINT {constraint("FD_"+cid)} FOREIGN KEY (DEST_ID) REFERENCES "{names[b]}"(ID);')
        if amax==1:alter.append(f'ALTER TABLE "{t}" ADD CONSTRAINT {constraint("US_"+cid)} UNIQUE (SOURCE_ID);')
        if bmax==1:alter.append(f'ALTER TABLE "{t}" ADD CONSTRAINT {constraint("UD_"+cid)} UNIQUE (DEST_ID);')
        if amin is None or bmin is None:issues.append(('CARDINALIDAD_INCOMPLETA',cid,c['SourceCard'],c['DestCard']))
        if (amin and amin>0) or (bmin and bmin>0):issues.append(('PARTICIPACION_MINIMA',cid,c['SourceCard'],c['DestCard']))
        if (amax not in (1,float('inf'))) or (bmax not in (1,float('inf'))):issues.append(('MAXIMO_ESPECIAL',cid,c['SourceCard'],c['DestCard']))
(OUT/'01_tablas.sql').write_text('\n\n'.join(create)+'\n',encoding='utf-8')
(OUT/'02_relaciones.sql').write_text('\n'.join(alter)+'\n',encoding='utf-8')
(OUT/'03_enumeraciones.sql').write_text('\n'.join(inserts)+'\nCOMMIT;\n',encoding='utf-8')
with (OUT/'avisos.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['categoria','conector_o_clase','detalle_1','detalle_2']);w.writerows(issues)
with (OUT/'atributos_mapeo.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['Object_ID','clase_uml','tabla_oracle','atributo_uml','tipo_uml','ruta_aplanada','columna_oracle','tipo_oracle']);w.writerows(mapping)
with (OUT/'objetos_mapeo.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f);w.writerow(['Object_ID','nombre_uml','tabla_oracle','estereotipo']);w.writerows((i,o['Name'],names[i],o['Stereotype']) for i,o in list(normal.items())+list(enums.items()))
print('Tablas:',len(create),'ALTER:',len(alter),'INSERT:',len(inserts),'Avisos:',len(issues))
print('Salida:',OUT)
