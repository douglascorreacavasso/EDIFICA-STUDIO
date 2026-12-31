'''Portable visual-only JSON+SVG+OBJ bundle. ZIP never extracted.'''
import hashlib, io, json, os, stat, zipfile
from pathlib import Path
import edifica_core as M
MAX_FILE=32*1024*1024
NAMES={'planta.json','planta.svg','cena.obj','recibo.json'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')
def entries(plan,level):
    p=M.validate(plan)
    values={'planta.json':M.dumps(p).encode('utf8'),'planta.svg':M.svg_text(p,level).encode('utf8'),'cena.obj':M.obj_text(p).encode('utf8')}
    rec={'schema':'edifica.visual-bundle/1','scope':'visual_only','source':'embedded_parametric_plan_unverified_origin','units':'mm','plan_axes':'X,Y horizontal; Z elevation','obj_axes':'X,Z,-Y','svg_axes':'X,Y; selected level','level':level,'revision':p['revision'],'parametric_source':'planta.json','files':{n:{'sha256':sha(b),'bytes':len(b)} for n,b in values.items()},'geometry_derivation':'EDIFICA R1 deterministic visual cells; not structural; no IFC','physical':False}
    values['recibo.json']=canonical(rec)
    M.require(sum(map(len,values.values()))<=MAX_FILE,'Pacote excede limite visual')
    return values,rec
def dump_bundle(plan,level):
    vals,_=entries(plan,level);out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(vals.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    return out.getvalue()
def load_bundle(raw):
    M.require(type(raw) is bytes and len(raw)<=MAX_FILE,'Pacote invalido')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            info=z.infolist()
            M.require(len(info)==4 and {x.filename for x in info}==NAMES,'Entradas inesperadas ou duplicadas')
            M.require(all(not x.is_dir() and not x.flag_bits&1 and x.file_size>=0 and x.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) for x in info),'Entrada de arquivo invalida')
            M.require(sum(x.file_size for x in info)<=MAX_FILE,'Pacote excede limite descompactado')
            vals={}
            for x in info:
                with z.open(x) as f:vals[x.filename]=f.read(x.file_size+1)
                M.require(len(vals[x.filename])==x.file_size,'Comprimento divergente')
    except (zipfile.BadZipFile,RuntimeError,UnicodeError,NotImplementedError) as ex:raise ValueError('Pacote invalido') from ex
    p=M.loads(vals['planta.json'].decode('utf8'))
    rec=json.loads(vals['recibo.json'].decode('utf8'),object_pairs_hook=M._unique_pairs)
    M.require(isinstance(rec,dict) and isinstance(rec.get('level'),str),'Recibo invalido')
    expected,proof=entries(p,rec['level'])
    M.require(vals==expected,'Hash, origem, nivel ou geometria divergente; regeneracao nao confere')
    return p,proof
def read_regular(path,limit):
    path=Path(path)
    M.require(not (path.drive and not path.is_absolute()) and '..' not in path.parts and not str(path).startswith(('\\','//')),'Caminho remoto ou ambiguo')
    M.require(not any(':' in s or s.endswith(('.', ' ')) or Path(s).is_reserved() for s in path.parts if s!=path.anchor),'Nome reservado ou fluxo alternativo')
    path=path.absolute()
    def stable(x):
        st=x.lstat();M.require(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400),'Link/reparse recusado');return st
    for parent in reversed(path.parents):M.require(stat.S_ISDIR(stable(parent).st_mode),'Diretorio invalido')
    before=stable(path);M.require(stat.S_ISREG(before.st_mode) and before.st_size<=limit,'Arquivo regular dentro do limite exigido')
    ident=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOFOLLOW',0))
    try:
        opened=os.fstat(fd);M.require(stat.S_ISREG(opened.st_mode) and ident(opened)==ident(before),'Arquivo alterado')
        with os.fdopen(fd,'rb',closefd=False) as f:data=f.read(limit+1)
        M.require(len(data)==opened.st_size and len(data)<=limit and ident(os.fstat(fd))==ident(opened)==ident(stable(path)),'Arquivo mudou durante leitura')
        for parent in reversed(path.parents):stable(parent)
        return data
    finally:os.close(fd)
def load_path(path):
    path=Path(path)
    if path.suffix.lower()=='.zip':return load_bundle(read_regular(path,MAX_FILE))
    M.require(path.suffix.lower()=='.json','Apenas JSON paramétrico ou ZIP EDIFICA; OBJ/SVG nao reconstroem planta')
    raw=read_regular(path,2_000_000);return M.loads(raw.decode('utf8')),{'schema':'edifica.import-receipt/1','source':'user_selected_unverified_json','sha256':sha(raw),'bytes':len(raw),'units':'mm','physical':False}
