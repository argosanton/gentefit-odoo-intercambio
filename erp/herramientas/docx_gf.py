"""Generador de documentos Word con la estética de las entregas de GenteFit (la del Producto 4).

No necesita librerías externas: escribe el XML de Word a mano y reutiliza los estilos,
el tema y las fuentes del documento del Producto 4 (carpeta BASE).

Marcado dentro de los textos:  **negrita**   `código` (en granate)   [texto](https://enlace)
"""
import re
import struct
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

GRANATE, NAVY, GRIS, TEXTO, PIE_FIG = "c93a14", "0f172a", "64748b", "1e293b", "475569"
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
ANCHO_UTIL = 9638  # A4 menos 2 cm por lado, en twips


def _rpr(b=False, color=None, sz=None, mono=False, i=False, link=False):
    x = ""
    if mono:
        x += '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
    if link:
        x += '<w:rStyle w:val="Hyperlink"/>'
    if b:
        x += '<w:b w:val="1"/><w:bCs w:val="1"/>'
    if i:
        x += '<w:i w:val="1"/>'
    if color:
        x += f'<w:color w:val="{color}"/>'
    if link:
        x += '<w:u w:val="single"/>'
    if sz:
        x += f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
    return f"<w:rPr>{x}</w:rPr>"


def _run(t, **k):
    return f'<w:r>{_rpr(**k)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


def _png_tamano(ruta):
    with open(ruta, "rb") as f:
        cab = f.read(24)
    return struct.unpack(">II", cab[16:24])


class Documento:
    def __init__(self, base, cabecera, pie="FP.452 · UOC 2026-1", titulo_meta="", autor="Argos Anton Panchón"):
        self.base = Path(base)
        self.cuerpo, self.rels, self.media = [], [], []
        self.cabecera, self.pie, self.titulo_meta, self.autor = cabecera, pie, titulo_meta, autor
        self.figuras = 0
        self.tablas_n = 0

    # ---------- piezas internas ----------
    def _rid(self, tipo, destino, externo=False):
        rid = f"rIdG{len(self.rels) + 1}"
        self.rels.append((rid, tipo, destino, externo))
        return rid

    def _inline(self, texto, sz=None, color=None, base_b=False):
        """Convierte el marcado simple en ejecuciones de Word."""
        out = []
        for trozo in re.split(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))", texto):
            if not trozo:
                continue
            if trozo.startswith("**"):
                out.append(_run(trozo[2:-2], b=True, sz=sz, color=color))
            elif trozo.startswith("`"):
                out.append(_run(trozo[1:-1], color=GRANATE, sz=sz))
            elif trozo.startswith("["):
                t, url = re.match(r"\[([^\]]+)\]\(([^)]+)\)", trozo).groups()
                rid = self._rid("hyperlink", url, externo=True)
                out.append(f'<w:hyperlink r:id="{rid}">{_run(t, link=True, sz=sz)}</w:hyperlink>')
            else:
                out.append(_run(trozo, sz=sz, color=color, b=base_b))
        return "".join(out)

    def _p(self, contenido, after=90, before=0, jc=None, keep=False, ind=None, line=259, extra=""):
        ppr = ""
        if keep:
            ppr += '<w:keepNext w:val="1"/>'
        ppr += f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
        if ind:
            ppr += ind
        if jc:
            ppr += f'<w:jc w:val="{jc}"/>'
        self.cuerpo.append(f"<w:p><w:pPr>{extra}{ppr}</w:pPr>{contenido}</w:p>")

    # ---------- API ----------
    def portada(self, producto, titulo, subtitulo, datos, grupo="ArgosDev"):
        self._p(_run("Universitat Oberta de Catalunya", color=GRIS, sz=22), after=0, before=1200)
        self._p(_run("FP.452 (P) Técnicas de persistencia de datos con .NET y apps ERP", color=GRIS, sz=22), after=0)
        self._p("", after=600)
        self._p(_run(producto, b=True, color=GRANATE, sz=32), after=60)
        self._p(_run(titulo, b=True, color=NAVY, sz=56), after=160, line=240)
        self._p(_run(subtitulo, color=GRIS, sz=26), after=900)
        if grupo:
            self._p(_run(grupo, b=True, color=NAVY, sz=28), after=40)
        self._p(_run("Autor", color=GRIS, sz=20), after=40)
        self._p(_run(self.autor, color=TEXTO, sz=24), after=20)
        self._p("", after=600)
        for etiqueta, valor in datos:
            self._p(_run(etiqueta + ": ", b=True, color=GRIS, sz=19) + self._inline(valor, sz=20, color=TEXTO), after=110)
        # Salto de sección: la portada no lleva cabecera ni pie; la numeración empieza en 1.
        self.cuerpo.append('<w:p><w:pPr><w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                           '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708"/>'
                           '<w:pgNumType w:start="1"/><w:titlePg w:val="0"/></w:sectPr></w:pPr></w:p>')

    def encabezado_simple(self, producto, titulo, lineas):
        """Cabecera de una sola página (documentos de vídeo y de enlaces), como en el P4."""
        self._p(_run("Universitat Oberta de Catalunya", color=GRIS, sz=18), after=0, before=200)
        self._p(_run("FP.452 (P) Técnicas de persistencia de datos con .NET y apps ERP", color=GRIS, sz=18), after=360)
        self._p(_run(producto, b=True, color=GRANATE, sz=24), after=60)
        self._p(_run(titulo, b=True, color=NAVY, sz=36), after=120, line=240)
        for l in lineas:
            self._p(self._inline(l, sz=19, color=GRIS), after=40)
        self._p("", after=160)

    def h1(self, texto):
        self._p(_run(texto, b=True, color=NAVY, sz=30), after=100, before=240, keep=True)

    def h2(self, texto):
        self._p(_run(texto, b=True, color=NAVY, sz=23), after=60, before=160, keep=True)

    def h3(self, texto):
        self._p(_run(texto, b=True, color=GRANATE, sz=21), after=40, before=120, keep=True)

    def p(self, texto, jc="both", after=90, sz=None, color=None):
        self._p(self._inline(texto, sz=sz, color=color), after=after, jc=jc)

    def vineta(self, texto, nivel=0):
        izq = 340 + 340 * nivel
        self._p(_run("•  ", b=True, color=GRANATE) + self._inline(texto), after=50, jc="both",
                ind=f'<w:ind w:left="{izq}" w:hanging="200"/>')

    def numerada(self, n, texto):
        self._p(_run(f"{n}.  ", b=True, color=GRANATE) + self._inline(texto), after=50, jc="both",
                ind='<w:ind w:left="400" w:hanging="260"/>')

    def nota(self, texto):
        """Recuadro suave para avisos y decisiones."""
        borde = f'<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="{GRANATE}"/></w:pBdr>'
        sombra = '<w:shd w:val="clear" w:color="auto" w:fill="f8fafc"/>'
        self._p(self._inline(texto, sz=20), after=120, before=60, jc="both",
                ind='<w:ind w:left="200" w:right="200"/>', extra=borde + sombra)

    def salto(self):
        self.cuerpo.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def tabla(self, cabeceras, filas, anchos=None, pie=None, sz=16):
        n = len(cabeceras)
        anchos = anchos or [ANCHO_UTIL // n] * n
        total = sum(anchos)

        def celda(txt, ancho, cab=False, par=False):
            borde = "".join(f'<w:{l} w:val="single" w:sz="4" w:space="0" w:color="d7dce5"/>' for l in ("top", "left", "bottom", "right"))
            fondo = NAVY if cab else ("f8fafc" if par else "ffffff")
            cont = _run(txt, b=True, color="ffffff", sz=sz - 1) if cab else self._inline(txt, sz=sz)
            return (f'<w:tc><w:tcPr><w:tcW w:w="{ancho}" w:type="dxa"/><w:tcBorders>{borde}</w:tcBorders>'
                    f'<w:shd w:val="clear" w:color="auto" w:fill="{fondo}"/>'
                    '<w:tcMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tcMar>'
                    f'<w:vAlign w:val="center"/></w:tcPr><w:p><w:pPr><w:spacing w:after="0" w:line="235" w:lineRule="auto"/></w:pPr>{cont}</w:p></w:tc>')
        x = (f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
             '<w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{a}"/>' for a in anchos) + "</w:tblGrid>")
        x += '<w:tr><w:trPr><w:cantSplit w:val="1"/><w:tblHeader w:val="1"/></w:trPr>' + "".join(celda(c, a, cab=True) for c, a in zip(cabeceras, anchos)) + "</w:tr>"
        for i, f in enumerate(filas):
            x += '<w:tr><w:trPr><w:cantSplit w:val="1"/></w:trPr>' + "".join(celda(str(c), a, par=i % 2) for c, a in zip(f, anchos)) + "</w:tr>"
        self.cuerpo.append(x + "</w:tbl>")
        if pie:
            self.tablas_n += 1
            self._pie("Tabla", self.tablas_n, pie)
        else:
            self._p("", after=60)

    def _pie(self, tipo, n, texto):
        self._p(_run(f"{tipo} {n}. ", b=True, color=PIE_FIG, sz=16) + self._inline(texto, sz=16, color=PIE_FIG), after=140, before=40, jc="center")

    def imagen(self, ruta, pie=None, ancho_cm=16.0, recorte_alto=None):
        ruta = Path(ruta)
        w, h = _png_tamano(ruta)
        if recorte_alto:
            h = recorte_alto
        cx = int(ancho_cm * 360000)
        cy = int(cx * h / w)
        if cy > 21 * 360000:  # que no se salga de la página
            cy = int(21 * 360000)
            cx = int(cy * w / h)
        nombre = f"img{len(self.media) + 1}{ruta.suffix.lower()}"
        self.media.append((nombre, ruta))
        rid = self._rid("image", "media/" + nombre)
        n = len(self.media)
        dib = (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
               f'<wp:docPr id="{n}" name="{nombre}"/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
               f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="{nombre}"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
               f'<a:ln w="6350"><a:solidFill><a:srgbClr val="d7dce5"/></a:solidFill></a:ln></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
        self._p(dib, after=40, before=80, jc="center", keep=bool(pie), line=240)
        if pie:
            self.figuras += 1
            self._pie("Figura", self.figuras, pie)

    def codigo(self, texto, pie=None):
        """Bloque de código con fondo oscuro, como las capturas de código del P4."""
        lineas = texto.rstrip("\n").split("\n")
        parrafos = "".join(
            f'<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>{_run(l or " ", mono=True, color="e2e8f0", sz=16)}</w:p>'
            for l in lineas)
        self.cuerpo.append(
            f'<w:tbl><w:tblPr><w:tblW w:w="{ANCHO_UTIL - 400}" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
            '<w:tblLook w:val="0000"/></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{ANCHO_UTIL - 400}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit w:val="1"/></w:trPr>'
            f'<w:tc><w:tcPr><w:tcW w:w="{ANCHO_UTIL - 400}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="1e1e2e"/>'
            '<w:tcMar><w:top w:w="120" w:type="dxa"/><w:left w:w="160" w:type="dxa"/><w:bottom w:w="120" w:type="dxa"/><w:right w:w="160" w:type="dxa"/></w:tcMar></w:tcPr>'
            f'{parrafos}</w:tc></w:tr></w:tbl>')
        if pie:
            self.figuras += 1
            self._pie("Figura", self.figuras, pie)
        else:
            self._p("", after=80)

    # ---------- empaquetado ----------
    def guardar(self, salida):
        salida = Path(salida)
        rid_cab = self._rid("header", "header1.xml")
        rid_pie = self._rid("footer", "footer1.xml")
        sect = (f'<w:sectPr><w:headerReference w:type="default" r:id="{rid_cab}"/><w:footerReference w:type="default" r:id="{rid_pie}"/>'
                '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708"/></w:sectPr>')
        doc = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{"".join(self.cuerpo)}{sect}</w:body></w:document>'
        cab = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:hdr {NS}><w:p><w:pPr><w:jc w:val="right"/></w:pPr>'
               f'{_run(self.cabecera, color=GRIS, sz=16)}</w:p></w:hdr>')
        pie = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {NS}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
               f'{_run(self.pie + "    Página ", color=GRIS, sz=16)}'
               f'<w:r>{_rpr(color=NAVY, sz=18)}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{_rpr(color=NAVY, sz=18)}<w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
               f'<w:r>{_rpr(color=NAVY, sz=18)}<w:fldChar w:fldCharType="separate"/></w:r><w:r>{_rpr(color=NAVY, sz=18)}<w:t>1</w:t></w:r>'
               f'<w:r>{_rpr(color=NAVY, sz=18)}<w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')
        base_rels = [("rIdB1", "styles", "styles.xml", False), ("rIdB2", "settings", "settings.xml", False),
                     ("rIdB3", "fontTable", "fontTable.xml", False), ("rIdB4", "theme", "theme/theme1.xml", False)]
        tipos = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
        rels = "".join(f'<Relationship Id="{i}" Type="{tipos}{t}" Target="{escape(d)}"' + (' TargetMode="External"' if e else "") + "/>"
                       for i, t, d, e in base_rels + self.rels)
        ahora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                f'<dc:title>{escape(self.titulo_meta)}</dc:title><dc:creator>{escape(self.autor)}</dc:creator><cp:lastModifiedBy>{escape(self.autor)}</cp:lastModifiedBy>'
                f'<dcterms:created xsi:type="dcterms:W3CDTF">{ahora}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{ahora}</dcterms:modified></cp:coreProperties>')
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
              '<Default Extension="png" ContentType="image/png"/><Default Extension="jpg" ContentType="image/jpeg"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
              '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>'
              '<Override PartName="/word/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
              '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
              '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
              '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
        raiz = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
        with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ct)
            z.writestr("_rels/.rels", raiz)
            z.writestr("docProps/core.xml", core)
            z.writestr("word/document.xml", doc)
            z.writestr("word/header1.xml", cab)
            z.writestr("word/footer1.xml", pie)
            z.writestr("word/_rels/document.xml.rels",
                       f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
            for parte in ("styles.xml", "fontTable.xml", "theme/theme1.xml"):
                z.write(self.base / "word" / parte, "word/" + parte)
            # settings sin referencias a plantillas ni a partes que no existen
            ajustes = (self.base / "word" / "settings.xml").read_text(encoding="utf8")
            ajustes = re.sub(r"<w:attachedTemplate[^>]*/>|<w:rsids>.*?</w:rsids>", "", ajustes, flags=re.S)
            z.writestr("word/settings.xml", ajustes)
            for nombre, ruta in self.media:
                z.write(ruta, "word/media/" + nombre)
        return salida
