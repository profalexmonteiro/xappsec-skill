"""Converte as especificacoes O-RAN (.docx) em Markdown pesquisavel.

Uso:
    python -I extract_specs.py <pasta_com_docx> <pasta_saida>

Preserva titulos (#..######), listas e tabelas (linhas "| a | b |").
Reconstroi a numeracao das clausulas, que no Word e' automatica e nao aparece no texto:
  1) modo Word: conta os titulos que usam a mesma lista de numeracao (abstractNum) do titulo
     "Scope" (clausula 1), respeitando o nivel (ilvl) da lista;
  2) modo texto (fallback): numeros explicitos no titulo sincronizam os contadores.
Anexos "Annex X" viram X, X.1, X.1.1...
Nao depende de bibliotecas externas (zipfile + ElementTree).
"""
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
EXPLICIT_NUM = re.compile(r'^((?:\d+[A-Z]?|[A-Z])(?:\.[0-9A-Z]+)*)(?:\s|$)')


def para_text(p):
    out = []
    for node in p.iter():
        if node.tag == W + 't' and node.text:
            out.append(node.text)
        elif node.tag == W + 'tab':
            out.append('\t')
        elif node.tag == W + 'br':
            out.append(' ')
    return ''.join(out).strip()


def para_style(p):
    ppr = p.find(W + 'pPr')
    if ppr is not None:
        ps = ppr.find(W + 'pStyle')
        if ps is not None:
            return ps.get(W + 'val') or ''
    return ''


def heading_level(style):
    m = re.match(r'(?i)^(?:heading\s*|titre|ttulo)?(\d)$', style) or \
        re.match(r'(?i)^heading\s*(\d)', style)
    return int(m.group(1)) if m else None


def clean_list_text(t):
    # Remove marcadores manuais "-\t", "- ", "•\t" vindos do Word
    return re.sub(r'^(?:[-•–]\s*)+', '', t).strip()


def num_pr(elem):
    """(numId, ilvl) de um pPr, ou (None, None)."""
    if elem is None:
        return None, None
    np_ = elem.find(W + 'numPr')
    if np_ is None:
        return None, None
    n, l = np_.find(W + 'numId'), np_.find(W + 'ilvl')
    return (n.get(W + 'val') if n is not None else None,
            int(l.get(W + 'val')) if l is not None else None)


def load_numbering(z):
    """Retorna (styles, numinfo).

    styles:  estilo -> (numId, ilvl, basedOn)
    numinfo: {'nums': numId -> (abstractId, {ilvl: startOverride}),
              'abs':  abstractId -> {ilvl: (start, numFmt, lvlText)}}
    """
    styles, nums, absd = {}, {}, {}
    try:
        st = ET.fromstring(z.read('word/styles.xml'))
        for s in st.iter(W + 'style'):
            nid, lvl = num_pr(s.find(W + 'pPr'))
            b = s.find(W + 'basedOn')
            styles[s.get(W + 'styleId')] = (nid, lvl, b.get(W + 'val') if b is not None else None)
    except KeyError:
        pass
    try:
        nb = ET.fromstring(z.read('word/numbering.xml'))
        for a in nb.iter(W + 'abstractNum'):
            lv = {}
            for l in a.findall(W + 'lvl'):
                g = lambda tag, d: (l.find(W + tag).get(W + 'val') if l.find(W + tag) is not None else d)
                lv[int(l.get(W + 'ilvl'))] = (int(g('start', '1')), g('numFmt', 'decimal'), g('lvlText', ''))
            absd[a.get(W + 'abstractNumId')] = lv
        for n in nb.iter(W + 'num'):
            a = n.find(W + 'abstractNumId')
            starts = {}
            for o in n.findall(W + 'lvlOverride'):
                so = o.find(W + 'startOverride')
                if so is not None:
                    starts[int(o.get(W + 'ilvl'))] = int(so.get(W + 'val'))
            nums[n.get(W + 'numId')] = (a.get(W + 'val') if a is not None else None, starts)
    except KeyError:
        pass
    return styles, {'nums': nums, 'abs': absd}


def fmt_value(v, fmt):
    if fmt == 'upperLetter':
        return chr(64 + v) if 0 < v < 27 else str(v)
    if fmt == 'lowerLetter':
        return chr(96 + v) if 0 < v < 27 else str(v)
    return str(v)


class WordNumbering:
    """Emula a numeracao de listas do Word para titulos.

    numIds sem startOverride compartilham o contador do abstractNum; numIds com startOverride
    sao instancias proprias, que reiniciam nos valores indicados.
    """

    def __init__(self, info):
        self.nums, self.absd, self.state, self.used = info['nums'], info['abs'], {}, set()

    def label(self, nid, ilvl, text=''):
        """Heuristica validada contra as citacoes de clausula da STS (ver SKILL/spec-map):
        - todas as instancias do mesmo abstractNum compartilham contadores;
        - instancia com startOverride no PROPRIO nivel, na 1a utilizacao e com prefixo coerente
          com o estado atual, fixa o contador desse nivel (ex.: "Software Bill of Materials" 5.3.1);
        - instancia com override mas sem start no proprio nivel (tipico de "Introduction")
          nao recebe numero e nao avanca a contagem;
        - prefixo incoerente (ex.: override 1.1.1.1 no meio da clausula 5) e' ignorado.
        """
        if nid in (None, '0') or nid not in self.nums:
            return None
        absid, starts = self.nums[nid]
        lv = self.absd.get(absid, {})
        if ilvl not in lv:
            return None
        base_start = lambda k: lv.get(k, (1,))[0]
        s = self.state.setdefault(absid, {k: base_start(k) - 1 for k in range(9)})
        first_use = nid not in self.used
        self.used.add(nid)
        if starts and ilvl not in starts:
            return None  # "Introduction" em instancia propria: sem numero, nao conta
        if starts and first_use and ilvl in starts:
            coherent = all(starts.get(k) in (None, s[k]) for k in range(ilvl))
            if coherent:
                s[ilvl] = starts[ilvl] - 1
        s[ilvl] += 1
        for k in range(ilvl + 1, 9):
            s[k] = base_start(k) - 1
        text = lv[ilvl][2]
        if not text:
            return None

        def rep(m):
            k = int(m.group(1)) - 1
            val = s[k] if s[k] >= base_start(k) else base_start(k)
            return fmt_value(val, lv.get(k, (1, 'decimal'))[1])
        out = re.sub(r'%(\d)', rep, text).strip().rstrip('.')
        return out or None


def effective_num(p, styles, level):
    nid, lvl = num_pr(p.find(W + 'pPr'))
    st = para_style(p)
    seen = 0
    while (nid is None or lvl is None) and st in styles and seen < 10:
        snid, slvl, based = styles[st]
        nid = nid if nid is not None else snid
        lvl = lvl if lvl is not None else slvl
        st, seen = based, seen + 1
    if lvl is None:
        lvl = level - 1
    return nid, lvl


def number_headings(lines, meta, numinfo):
    """meta: {indice_linha: (nivel_md, numId, ilvl)} para cada titulo."""
    idx = sorted(meta)
    start = None
    for i in idx:
        if meta[i][0] == 1 and re.match(r'^(?:\d+\s+)?Scope\b', heading_text(lines[i]), re.I):
            start = i
            break
    if start is None:
        return lines
    wn = WordNumbering(numinfo)
    word_mode = any(meta[i][1] not in (None, '0') for i in idx if i >= start)
    counters = [0] * 9
    disabled = False
    out = list(lines)
    for i in idx:
        if i < start:
            continue
        lvl_md, nid, ilvl = meta[i]
        text = heading_text(lines[i])
        if lvl_md == 1 and text.lower().startswith('annex'):
            am = re.match(r'(?i)annex\s+([A-Z])\b', text)
            counters = [am.group(1) if am else None] + [0] * 8
            disabled = not am
            continue
        em = EXPLICIT_NUM.match(text)
        if em:
            if not word_mode:
                parts = em.group(1).split('.')
                counters = (parts + [0] * 9)[:9]
            continue  # numero ja escrito no titulo: mantem
        if word_mode and not (counters[0] and str(counters[0]).isalpha()):
            lab = wn.label(nid, ilvl, text)
            if lab:
                out[i] = '\n%s %s\t%s' % ('#' * lvl_md, lab, text)
            continue
        if disabled:
            continue
        lvl = lvl_md
        try:
            counters[lvl - 1] = int(counters[lvl - 1]) + 1
        except (TypeError, ValueError):
            continue
        for k in range(lvl, 9):
            counters[k] = 0
        num = '.'.join(str(c) for c in counters[:lvl])
        out[i] = '\n%s %s\t%s' % ('#' * lvl_md, num, text)
    return out


def heading_text(line):
    return re.sub(r'^\n?#{1,6}\s+', '', line).strip()


def convert(path, out):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('word/document.xml'))
    styles, numinfo = load_numbering(z)
    body = root.find(W + 'body')
    lines, meta = [], {}
    for el in body:
        if el.tag == W + 'p':
            t = para_text(el)
            if not t:
                continue
            st = para_style(el)
            lvl = heading_level(st)
            if lvl:
                nid, ilvl = effective_num(el, styles, lvl)
                meta[len(lines)] = (min(lvl, 6), nid, ilvl)
                lines.append('\n' + '#' * min(lvl, 6) + ' ' + t)
            elif st and st.lower().startswith(('b1', 'b2', 'b3', 'list', 'bullet')):
                lines.append('- ' + clean_list_text(t))
            else:
                lines.append(t)
        elif el.tag == W + 'tbl':
            lines.append('')
            for tr in el.iter(W + 'tr'):
                cells = []
                for tc in tr.findall(W + 'tc'):
                    txt = ' '.join(para_text(p) for p in tc.iter(W + 'p') if para_text(p))
                    cells.append(txt.replace('|', '/'))
                lines.append('| ' + ' | '.join(cells) + ' |')
            lines.append('')
    lines = number_headings(lines, meta, numinfo)
    with open(out, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    for name in sorted(os.listdir(src)):
        if not name.lower().endswith('.docx') or name.startswith('~$'):
            continue
        base = re.sub(r'\s*\.docx$', '', name, flags=re.I).strip()
        out = os.path.join(dst, base + '.md')
        convert(os.path.join(src, name), out)
        print('ok', out)


if __name__ == '__main__':
    main()
