"""Gera o catalogo de requisitos rastreaveis a partir das specs em Markdown.

Uso:
    python -I build_requirements.py <pasta_specs_md> <pasta_saida>

Saidas:
    requirements.json          -> fonte unica para trace_check.py
    requirements-catalog.md    -> versao legivel (gerada, nao editar a mao)

Niveis (campo "level"):
    M        -> obrigatorio normativo (TS: "shall", REQ-* nao-void, passo "(M)")
    S        -> recomendacao normativa (TS: "should")
    O        -> opcional normativo (TS: passo "(O)")
    TR-shall -> "shall" em Technical Report (NAO normativo; baseline adotado pela skill)
    TR-should-> recomendacao em TR
    TR-info  -> requisito preliminar/solucao em TR (candidato a melhoria)
    VOID     -> requisito removido da especificacao (nao implementar como obrigatorio)
"""
import glob
import json
import os
import re
import sys

# --------------------------------------------------------------------------
# Mapeamento secao/REQ -> componente funcional (RICARCH clause 6.2 / 6.3)
# --------------------------------------------------------------------------
SECTION_COMPONENTS = [
    (r'^9\.2\.2', ['a1-termination', 'xapp-repository', 'xapp']),
    (r'^9\.2\.3', ['a1-termination', 'xapp-repository', 'xapp']),
    (r'^9\.3\.2\.(1|2|2A|5|7)$', ['subscription-management', 'e2-termination', 'xapp']),
    (r'^9\.3\.2\.(3|4|6)$', ['e2-termination', 'xapp']),
    (r'^9\.3\.3', ['conflict-mitigation', 'xapp', 'helper-xapp']),
    (r'^9\.4', ['management', 'o1-termination', 'xapp']),
    (r'^9\.5', ['database-sdl', 'xapp']),
    (r'^9\.6', ['api-enablement', 'xapp']),
    (r'^9\.7', ['aiml-support', 'xapp']),
    (r'^6\.2\.1', ['database-sdl']),
    (r'^6\.2\.2', ['subscription-management']),
    (r'^6\.2\.3', ['conflict-mitigation']),
    (r'^6\.2\.4', ['messaging-infrastructure']),
    (r'^6\.2\.5', ['security']),
    (r'^6\.2\.6', ['management']),
    (r'^6\.2\.7\.1', ['e2-termination']),
    (r'^6\.2\.7\.2', ['a1-termination']),
    (r'^6\.2\.7\.3', ['o1-termination', 'management']),
    (r'^6\.2\.7\.4', ['y1-termination']),
    (r'^6\.2\.8', ['api-enablement']),
    (r'^6\.2\.9', ['aiml-support']),
    (r'^6\.2\.10', ['xapp-repository']),
    (r'^6\.3', ['xapp']),
    (r'^5\.2', ['platform']),
    (r'^4$', ['platform', 'xapp']),
]

REQ_COMPONENTS = {
    'REQ-Platform-Generic-001': ['database-sdl'],
    'REQ-Platform-Generic-002': ['aiml-support'],
    'REQ-Platform-Generic-003': ['messaging-infrastructure'],
    'REQ-Platform-Generic-004': ['o1-termination', 'management'],
    'REQ-Platform-Generic-005': ['security', 'platform'],
    'REQ-Platform-Generic-006': ['conflict-mitigation'],
    'REQ-Platform-Generic-008': ['subscription-management'],
    'REQ-Platform-Generic-010': ['a1-termination', 'xapp-repository'],
    'REQ-Platform-Generic-011': ['a1-termination', 'xapp-repository'],
    'REQ-Platform-API-001': ['api-enablement', 'platform'],
    'REQ-Platform-API-002': ['api-enablement'],
    'REQ-API-Generic-002': ['messaging-infrastructure', 'api', 'platform'],
    'REQ-API-Generic-003': ['database-sdl', 'api'],
    'REQ-API-Generic-004': ['api-enablement', 'api'],
    'REQ-API-Generic-005': ['api-enablement', 'api'],
    'REQ-API-Generic-006': ['api-enablement', 'api'],
    'REQ-API-Generic-007': ['api'],
    'REQ-API-Generic-008': ['api'],
    'REQ-API-Generic-009': ['subscription-management', 'api'],
    'REQ-API-Generic-010': ['conflict-mitigation', 'api'],
    'REQ-API-E2Related-001': ['e2-termination', 'api'],
    'REQ-API-E2Related-002': ['e2-termination', 'api'],
}


SHALL_ACTOR_OVERRIDE = {
    '9.4.1': 'platform',      # xApp ID e' atribuido pela plataforma
    '9.5.9.3': 'platform',    # limpeza de E2NodeInfo
    '6.3': 'xapp',
    '9.4.11': 'xapp',
}


def components_for_req(rid):
    if rid in REQ_COMPONENTS:
        return REQ_COMPONENTS[rid]
    if rid.startswith('REQ-xApp'):
        return ['xapp']
    if rid.startswith('REQ-Platform-Management'):
        return ['management', 'o1-termination']
    if rid.startswith('REQ-API-Management'):
        return ['management', 'api']
    if rid.startswith('REQ-Platform'):
        return ['platform']
    return ['api']


def components_for_section(sec):
    for pat, comps in SECTION_COMPONENTS:
        if re.match(pat, sec):
            return comps
    return ['platform']


ACTOR_PATTERNS = [
    (r'(the )?helper xapp', 'helper-xapp'),
    (r'(the )?(data producer xapp|rai producer xapp)', 'xapp'),
    (r'(the )?data consumer', 'xapp-or-platform'),
    (r'y1 consumer', 'y1-consumer'),
    (r'failure is responded to the originating xapp', 'platform'),
    (r'failure is responded to the originating near-rt ric platform', 'xapp'),
    (r'(the )?(near-rt[ -]ric platform|near-rt[ -]ric\b|xapp subscription management|api enablement)', 'platform'),
    (r'e2 related api: e2 (control|query) response', 'platform'),
    (r'(<<o1>>|subscription control moi|configure xapp to)', 'platform'),
    (r'(pm collection response|same as step|after applying the configuration data to the xapp)', 'xapp'),
    (r'(the )?(xapps?\b|xapp \d|service producer xapp|originating xapp)', 'xapp'),
    (r'(the )?non-rt ric', 'non-rt-ric'),
    (r'(the )?e2 node', 'e2-node'),
    (r'smo', 'smo'),
    (r'procedure defined in clause', 'platform'),
]


def actor_of(text):
    t = text.strip().lower()
    t = re.sub(r'^\(api\)\s*', '', t)
    # remove oracao subordinada inicial ("If ..., ", "For each ..., ", "From ..., ")
    t = re.sub(r'^(if|for each|from|after an|upon|when|depending)\b[^,]*,\s*', '', t)
    t = re.sub(r'^then\s+', '', t)
    t = re.sub(r'^(an?|each)\s+', '', t)
    for pat, actor in ACTOR_PATTERNS:
        if re.match(pat, t):
            return actor
    return 'unspecified'


def read_lines(path):
    with open(path, encoding='utf-8') as f:
        return f.read().split('\n')


def heading_info(line):
    m = re.match(r'^(#{1,6})\s+(.*)$', line)
    if not m:
        return None
    title = m.group(2).strip()
    num = re.match(r'^([0-9]+[A-Z]?(?:\.[0-9A-Z]+)*)\s', title + ' ')
    return len(m.group(1)), (num.group(1) if num else None), title


def parse_ricarch(path):
    reqs = []
    lines = read_lines(path)
    sec, sec_title = '', ''
    branch = ''
    shall_count = {}
    table_no = 0
    in_toc = True
    prev_is_table = False
    counted_table = False
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        is_table = line.startswith('|')
        if is_table and not prev_is_table:
            counted_table = False  # inicio de nova tabela
        prev_is_table = is_table
        h = heading_info(line)
        if h:
            lvl, num, title = h
            if num:
                sec, sec_title = num, title
                in_toc = False
                table_no = 0
            branch = ''
            continue
        if in_toc or not line:
            continue
        if re.match(r'^\|\s*Step\s', line) and not counted_table:
            table_no += 1  # conta so tabelas que contem passos
            counted_table = True
        # 1) REQ-* (texto literal)
        m = re.match(r'^-?\s*\[(REQ-[A-Za-z0-9-]+)\]\s*(.*)$', line)
        if m:
            rid, txt = m.group(1), m.group(2).strip().rstrip(';').strip()
            level = 'VOID' if re.match(r'^void\.?$', txt, re.I) else 'M'
            reqs.append(dict(id=rid, level=level, text=txt, source='RICARCH',
                             clause=sec, clause_title=sec_title, line=i,
                             actor='xapp' if rid.startswith('REQ-xApp') else 'platform',
                             components=components_for_req(rid)))
            continue
        # 2) Passos de procedimento "(M)" / "(O)"
        m = re.match(r'^\|\s*Step\s+([0-9A-Za-z\- ]+?)\s*\((M|O)\)\s*\|\s*(.*?)\s*\|', line)
        if m and sec.startswith('9'):
            step = re.sub(r'\s+', '', m.group(1))
            txt = m.group(3)
            tsuffix = '-T%d' % table_no if table_no > 1 else ''
            altn = re.match(r'\[ALT (\d+)\]', branch)
            if altn:
                tsuffix += '-ALT%s' % altn.group(1)
            reqs.append(dict(id='RICARCH-%s%s-S%s' % (sec, tsuffix, step), level=m.group(2),
                             text=txt, source='RICARCH', clause=sec,
                             clause_title=sec_title, line=i, branch=branch,
                             actor=actor_of(txt),
                             components=components_for_section(sec)))
            continue
        m = re.match(r'^\|\s*\|\s*(\[(?:ALT|ELSE|Else|LOOP|Loop|OPT|ALL CASES)[^\]]*\].*?)\s*\|', line)
        if m and sec.startswith('9'):
            branch = m.group(1)
            continue
        # 3) Outros "shall" normativos do TS
        if re.search(r'\bshall\b', line) and not line.startswith('|'):
            for sent in re.split(r'(?<=[.;])\s+', line):
                if re.search(r'\bshall\b', sent):
                    k = shall_count.get(sec, 0) + 1
                    shall_count[sec] = k
                    s = sent.lstrip('- ').strip()
                    actor = SHALL_ACTOR_OVERRIDE.get(sec) or actor_of(s)
                    if actor == 'unspecified' and 'near-rt ric' in s.lower():
                        actor = 'platform'
                    if s.endswith(':'):
                        s += ' (ver lista na clause %s da spec)' % sec
                    reqs.append(dict(id='RICARCH-%s-SHALL%d' % (sec, k), level='M',
                                     text=s, source='RICARCH', clause=sec,
                                     clause_title=sec_title, line=i, actor=actor,
                                     components=components_for_section(sec)))
    return reqs


def modal_level(s, tr=True):
    """Nivel pelo primeiro verbo modal. tr=True -> rotulos de TR (nao normativos)."""
    m = re.search(r'\b(shall|must|should|may)\b', s, re.I)
    v = m.group(1).lower() if m else ''
    if tr:
        return {'shall': 'TR-shall', 'must': 'TR-shall', 'should': 'TR-should'}.get(v, 'TR-info')
    return {'shall': 'M', 'must': 'M', 'should': 'S', 'may': 'O'}.get(v, 'INFO')


def parse_sec_tr(path):
    reqs = []
    lines = read_lines(path)
    ki, in_req, sol, k = None, False, None, 0
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        h = heading_info(line)
        if h:
            _, _, title = h
            m = re.search(r'Key Issue #(\d+):\s*(.*)', title, re.I)
            if m:
                ki, kt, sol, k = int(m.group(1)), m.group(2), None, 0
            m2 = re.search(r'Solution #(\d+):\s*(.*)', title, re.I)
            if m2:
                sol, st, ki, k = int(m2.group(1)), m2.group(2), None, 0
            in_req = bool(re.search(r'Potential security requirements', title, re.I)) and ki
            continue
        if not line:
            continue
        if in_req:
            txt = re.sub(r'^(-\s*|Requirement:\s*|Recommendation:\s*)', '', line).strip()
            if txt.lower().startswith(('the following security requirements', 'following security requirements')) \
                    or txt.rstrip().endswith('such as'):
                continue
            k += 1
            reqs.append(dict(id='SECTR-KI%02d-%d' % (ki, k), level=modal_level(line),
                             text=txt, source='WG11.TR.Security-Near-RT-RIC-xApps',
                             clause='Key Issue #%d (%s)' % (ki, kt), line=i,
                             actor='platform' if 'near-rt ric' in txt.lower() and 'xapp' not in txt.lower()[:6] else 'xapp/platform',
                             components=['security']))
        elif sol == 15 and line.startswith('- '):
            txt = line[2:].strip()
            if (re.match(r'^[^:]{1,40}:', txt) and not re.search(r'\bshall\b', txt)) \
                    or 'could be implemented' in txt:
                continue
            k += 1
            reqs.append(dict(id='SECTR-SOL15-%d' % k, level=modal_level(txt), text=txt,
                             source='WG11.TR.Security-Near-RT-RIC-xApps',
                             clause='Solution #15 (Y1)', line=i, actor='platform',
                             components=['y1-termination', 'security']))
    return reqs


def parse_conmit_tr(path):
    reqs = []
    lines = read_lines(path)
    sec, k = '', 0
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        h = heading_info(line)
        if h:
            _, num, title = h
            if num:
                sec, k = num, 0
            continue
        if sec in ('8.1.2', '8.2.2', '8.3.2') and line.startswith('- '):
            k += 1
            reqs.append(dict(id='CMTR-%s-%d' % (sec, k), level='TR-info',
                             text=line[2:].strip(), source='WG3.TR.ConMit',
                             clause=sec, line=i, actor='platform/helper-xapp',
                             components=['conflict-mitigation', 'helper-xapp']))
    return reqs


# --------------------------------------------------------------------------
# WG11 TS SRCS (Security Requirements and Controls Specification) - NORMATIVA
# Regras de escopo: (regex do ID, ator, componentes, feature). Primeira que casar vence.
# ator None -> fora do escopo Near-RT RIC/xApp (nao entra no catalogo).
# 'all' em componentes -> aplica-se a qualquer componente funcional.
# feature -> requisito condicional (so aplicavel se o artefato tiver a capacidade).
# --------------------------------------------------------------------------
SEC = 'security'
SRCS_RULES = [
    (r'^REQ-SEC-XAPP-', 'platform', ['management', SEC], None),
    (r'^REQ-SEC-NEAR-RT-(1|2|2A|12)$', 'platform', ['database-sdl', SEC], None),
    (r'^REQ-SEC-NEAR-RT-3$', 'xapp/platform', ['api-enablement', 'api', SEC, 'all'], None),
    (r'^REQ-SEC-NEAR-RT-4$', 'platform', ['api-enablement', 'api', SEC], None),
    (r'^REQ-SEC-NEAR-RT-(5|6|7|10|11)$', 'platform', ['a1-termination', SEC], None),
    (r'^REQ-SEC-NEAR-RT-8$', 'platform', ['y1-termination', SEC], None),
    (r'^REQ-SEC-NEAR-RT-9$', 'platform', ['e2-termination', SEC], None),
    (r'^SEC-CTL-NEAR-RT-(1|3|6)$', 'xapp/platform', ['api', 'api-enablement', SEC, 'all'], None),
    (r'^SEC-CTL-NEAR-RT-(2|7)$', 'xapp/platform', ['api', 'e2-termination', 'subscription-management', SEC], 'ipsec'),
    (r'^SEC-CTL-NEAR-RT-3A$', 'platform', ['api-enablement', SEC, 'all'], None),
    (r'^SEC-CTL-NEAR-RT-3B$', 'xapp/platform', ['api-enablement', SEC], None),
    (r'^SEC-CTL-NEAR-RT-3C$', 'platform', ['api-enablement', 'subscription-management', 'e2-termination',
                                          'conflict-mitigation', 'database-sdl', SEC], None),
    (r'^SEC-CTL-NEAR-RT-(2A|4|5|8|8A)$', 'platform', ['a1-termination', SEC], None),
    (r'^SEC-CTL-NEAR-RT-(9|10|11|15|16)$', 'platform', ['y1-termination', SEC], None),
    (r'^SEC-CTL-NEAR-RT-(12|14)$', 'xapp/platform', ['management', SEC], None),
    (r'^SEC-CTL-NEAR-RT-13$', 'platform', ['management', SEC], None),
    (r'^SEC-CTL-NEAR-RT-17$', 'platform', ['e2-termination', SEC], None),
    (r'^SEC-CTL-NEAR-RT-18$', 'platform', ['e2-termination', 'subscription-management', 'conflict-mitigation', SEC], None),
    (r'^SEC-CTL-NEAR-RT-(19|20)$', 'platform', ['database-sdl', SEC], None),
    (r'^(REQ-SEC|SEC-CTL)-A1-', 'platform', ['a1-termination', SEC], None),
    (r'^(REQ-SEC|SEC-CTL)-E2-', 'platform', ['e2-termination', SEC], 'ipsec'),
    (r'^(REQ-SEC|SEC-CTL)-Y1-', 'platform', ['y1-termination', SEC], None),
    (r'^SEC-CTL-O1-(4|5)$', None, [], None),  # Shared O-RU
    (r'^(REQ-SEC|SEC-CTL)-O1-', 'platform', ['o1-termination', 'management', SEC], None),
    (r'^REQ-NAC-FUN-', 'platform', ['o1-termination', SEC], 'netconf'),
    (r'^REQ-SEC-ALM-PKG-(1|2|2A|3|4|7B|15)$', 'xapp', ['packaging', SEC], None),
    (r'^SEC-CTL-ALM-PKG-(1A|2|2A|3|4)$', 'xapp', ['packaging', SEC], None),
    (r'^REQ-SEC-ALM-PKG-(9|13)$', 'xapp/platform', ['packaging', SEC, 'all'], None),
    (r'^SEC-CTL-ALM-PKG-5$', 'platform', ['packaging', SEC], None),
    (r'^(REQ-SEC|SEC-CTL)-ALM-PKG-', 'smo', ['packaging'], None),
    (r'^REQ-SEC-ALM-SU-(1|2)$', 'xapp', ['packaging', SEC], None),
    (r'^REQ-SEC-ALM-SU-', 'platform', ['packaging', 'management', SEC], None),
    (r'^REQ-SEC-LCM-SD-(1|2)$', 'xapp', ['packaging', SEC], None),
    (r'^REQ-SEC-LCM-SD-', 'smo', ['packaging'], None),
    (r'^REQ-SEC-ALM-DECOM-', 'platform', ['management', SEC], None),
    (r'^(REQ-SEC-(NET|TRAN|DOS|SYS)|SEC-CTL-DOS)-', 'xapp/platform', [SEC, 'all'], None),
    (r'^(REQ-SEC|SEC-CTL)-PASS-', 'xapp/platform', [SEC, 'all'], 'password-auth'),
    # Logs de seguranca: o xApp GERA eventos no formato/campos exigidos; a infraestrutura
    # (armazenamento, rotacao, transferencia, tempo autenticado) e' da plataforma/O-Cloud.
    (r'^REQ-SEC-SLM-(\d|FMT|FLD|APP-EVT|DAT-EVT|AAI-EVT|GSE)', 'xapp/platform', [SEC, 'observability', 'all'], None),
    (r'^SEC-CTL-SLM-FLD', 'xapp/platform', [SEC, 'observability', 'all'], None),
    (r'^REQ-SEC-SLM-(TESS|TESM|SST|STR|ATS)', 'platform', [SEC, 'observability', 'management'], None),
    (r'^SEC-CTL-SLM-(SST|STR|ATS|CTS)', 'platform', [SEC, 'observability', 'management'], None),
    (r'^REQ-SEC-LCSS-', 'platform', [SEC, 'observability', 'management'], None),
    (r'^(REQ-SEC|SEC-CTL)-CMF-ANYNF-', 'xapp/platform', [SEC, 'all'], None),
    (r'^(REQ-SEC|SEC-CTL)-CMF-VNF_CNF-2$', 'xapp/platform', [SEC, 'all'], 'cmpv2'),
    (r'^(REQ-SEC|SEC-CTL)-API-', 'xapp/platform', ['api', SEC, 'all'], None),
    (r'^(REQ-SEC|SEC-CTL)-AIML-', 'xapp/platform', ['aiml-support', SEC], 'aiml'),
    (r'^REQ-SEC-CSM-', 'xapp/platform', [SEC, 'observability', 'all'], None),
    (r'^REQ-SEC-AUTHZ-', 'xapp/platform', ['api', SEC, 'all'], None),
    (r'^(REQ-SBOM|SEC-CTL-SBOM)-', 'xapp/platform', ['packaging', SEC, 'all'], None),
]
ID_LINE = re.compile(r'^((?:REQ|SEC-CTL)-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*)\s*:\s*\.?\s*(.*)$')
STOP_LINE = re.compile(r'^(NOTE|EXAMPLE|Figure|Table|@startuml|\||#)', re.I)


def srcs_rule(rid):
    for pat, actor, comps, feat in SRCS_RULES:
        if re.match(pat, rid):
            return actor, comps, feat
    return None, [], None


def parse_srcs(path):
    reqs, seen = [], set()
    lines = read_lines(path)
    sec, title, shall_k = '', '', {}
    i, n = 0, len(lines)
    while i < n:
        line = lines[i].strip()
        if line.startswith('# Annex'):
            break
        h = heading_info(line)
        if h:
            _, num, t = h
            if num:
                sec, title = num, t
            i += 1
            continue
        m = ID_LINE.match(line)
        if m:
            rid, txt = m.group(1), m.group(2).strip()
            j = i + 1
            extra = []
            while j < n and len(extra) < 14:
                nxt = lines[j].strip()
                if not nxt:
                    j += 1
                    continue
                if re.match(r'^(NOTE|EXAMPLE)', nxt, re.I):
                    j += 1  # notas/exemplos sao informativos: pula sem encerrar o requisito
                    continue
                if ID_LINE.match(nxt) or STOP_LINE.match(nxt) or heading_info(nxt) \
                        or re.match(r'^\d+\.\s', nxt):
                    break
                extra.append(nxt)
                j += 1
            actor, comps, feat = srcs_rule(rid)
            if actor and rid not in seen:
                seen.add(rid)
                full = txt + (' ' + ' / '.join(extra) if extra else '')
                level = 'VOID' if re.match(r'^void\.?$', txt, re.I) else modal_level(txt, tr=False)
                if level == 'INFO':
                    level = modal_level(full, tr=False)
                r = dict(id=rid, level=level, text=full, source='WG11.TS.SRCS', clause=sec,
                         clause_title=title, line=i + 1, actor=actor, components=comps)
                if feat:
                    r['feature'] = feat
                reqs.append(r)
            i = j
            continue
        # "shall" sem ID dentro da clausula Near-RT RIC (ex.: passos do registro seguro 5.1.3.2.5)
        if sec.startswith('5.1.3') and re.search(r'\bshall\b', line) and not line.startswith('|'):
            k = shall_k.get(sec, 0) + 1
            shall_k[sec] = k
            reqs.append(dict(id='SRCS-%s-SHALL%d' % (sec, k), level='M', text=line,
                             source='WG11.TS.SRCS', clause=sec, clause_title=title, line=i + 1,
                             actor='platform', components=['management', SEC]))
        i += 1
    return reqs


# --------------------------------------------------------------------------
# WG11 TS Security Protocols Specification - NORMATIVA (sem IDs no documento)
# --------------------------------------------------------------------------
SPS_TOPICS = [  # (regex no titulo da clausula de nivel 2/1, feature, componentes extras)
    (r'^SSH', 'ssh', ['o1-termination']),
    (r'^TLS', None, []),
    (r'NETCONF', 'netconf', ['o1-termination']),
    (r'^DTLS', 'dtls', []),
    (r'^IPsec', 'ipsec', ['e2-termination']),
    (r'^CMPv2', 'cmpv2', ['management']),
    (r'^OAuth', None, ['api-enablement']),
    (r'^LDAP', 'ldap', ['o1-termination']),
    (r'^(MACsec|IEEE 1588)', 'SKIP', []),
    (r'^HTTPS', None, []),
    (r'^Cryptographic operations', None, []),
    (r'^Secure File Transfer', 'file-transfer', ['o1-termination']),
    (r'^(SFTP|FTPES)', 'file-transfer', ['o1-termination']),
]


def parse_sps(path):
    reqs, k = [], {}
    lines = read_lines(path)
    sec, title, topic = '', '', ('SKIP', [])
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        if line.startswith('# Annex'):
            break
        h = heading_info(line)
        if h:
            lvl, num, t = h
            if num:
                sec, title = num, t
                t = re.sub(r'^[0-9A-Z]+(?:\.[0-9A-Z]+)*\s+', '', t)
                if num.count('.') <= 1:
                    topic = ('SKIP', [])
                    for pat, feat, comps in SPS_TOPICS:
                        if re.search(pat, t):
                            topic = (feat, comps)
                            break
                    if num.count('.') == 0 and not re.search(r'Cryptographic|File Transfer', t):
                        topic = ('SKIP', []) if not num.startswith('4') else topic
            continue
        if not sec or topic[0] == 'SKIP' or not re.search(r'\bshall\b', line, re.I):
            continue
        text = line
        if line.startswith('|'):
            cells = [c.strip() for c in line.strip('|').split('|')]
            text = ' | '.join(c for c in cells if c)
        if text.endswith(':'):
            text += ' (ver lista na clausula %s da SPS)' % sec
        kk = k.get(sec, 0) + 1
        k[sec] = kk
        # Servidor de autorizacao OAuth (4.7.2.3.1 server requirements; 4.7.3.1 token API) e'
        # funcao de seguranca da plataforma/rede, nao do xApp.
        actor = 'platform' if sec.startswith(('4.7.2.3.1', '4.7.3.1')) else 'xapp/platform'
        r = dict(id='SPS-%s-SHALL%d' % (sec, kk), level='M', text=text,
                 source='WG11.TS.SecProtSpec', clause=sec, clause_title=title, line=i,
                 actor=actor, components=[SEC, 'all'] + topic[1])
        if topic[0]:
            r['feature'] = topic[0]
        reqs.append(r)
    return reqs


# --------------------------------------------------------------------------
# WG11 TS STS (Security Test Specifications) - casos de teste -> requisitos
# --------------------------------------------------------------------------
def parse_sts(path):
    tests = []
    lines = read_lines(path)
    sec, title, refs, duts, rname = '', '', [], '', ''
    for i, raw in enumerate(lines, 1):
        line = raw.strip()
        h = heading_info(line)
        if h:
            _, num, t = h
            sec, title = (num or sec), t
            refs, duts, rname = [], '', ''
            continue
        if line.startswith('Requirement Name:'):
            rname = line.split(':', 1)[1].strip()
        elif line.startswith('Requirement Reference'):
            refs = sorted(set(re.findall(r'\b((?:REQ|SEC-CTL)-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*)', line)))
        elif line.startswith('DUT'):
            duts = line.split(':', 1)[1].strip() if ':' in line else ''
        elif line.startswith('Test Name:'):
            tc = line.split(':', 1)[1].strip()
            tests.append(dict(tc=tc, clause=sec, title=title, refs=refs, duts=duts,
                              requirement=rname, line=i))
    return tests


def sts_relevant(t, ids):
    d = t['duts'].lower()
    return ('xapp' in d or 'near-rt' in d or 'near rt' in d or 'o-ran component' in d
            or 'architecture element' in d or 'any' in d or any(r in ids for r in t['refs']))


# --------------------------------------------------------------------------
# Itens nao normativos que permanecem uteis (nao cobertos pela SRCS)
# --------------------------------------------------------------------------
CURATED = [
    ('SEC-BL-05', 'TR-shall', 'Isolamento por perfil de ameaca: grupos de seguranca de xApps, quotas de recursos e quarentena de xApp que excede recursos. (A SRCS cobre parte via REQ-SEC-LCM-SD-1/5/6: regras de security group e quotas no descriptor.)', 'Security TR KI#4', ['security', 'platform']),
    ('SEC-BL-09', 'TR-should', 'Monitoracao de integridade de xApps apos instalacao e em runtime.', 'Security TR KI#5, KI#6', ['security', 'platform']),
    ('SEC-BL-10', 'TR-should', 'Pipelines de dados de ML: detectar E2 Nodes/UEs comprometidos e excluir suas entradas (complementa REQ-SEC-AIML-4/13).', 'Security TR KI#5', ['security', 'aiml-support', 'xapp']),
    ('SEC-BL-11', 'TR-should', 'Usar E2 Guidance (opcional no RICARCH) antes da primeira E2 Subscription apos o registro, para mitigar conflitos de xApps recem-implantados.', 'Security TR KI#3, Sol#11', ['conflict-mitigation', 'xapp']),
]


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    find = lambda pat: (glob.glob(os.path.join(src, pat)) or [None])[0]
    reqs = []
    for pat, fn in (('*RICARCH*.md', parse_ricarch), ('*TS.SRCS*.md', parse_srcs),
                    ('*TS.SecProtSpec*.md', parse_sps), ('*Security-Near-RT-RIC*.md', parse_sec_tr),
                    ('*ConMit*.md', parse_conmit_tr)):
        p = find(pat)
        if p:
            reqs += fn(p)
        else:
            print('AVISO: nao encontrado', pat)
    for rid, lvl, txt, clause, comps in CURATED:
        reqs.append(dict(id=rid, level=lvl, text=txt, source='curated (WG11 TRs)',
                         clause=clause, actor='xapp/platform', components=comps))
    seen = set()
    for r in reqs:
        if r['id'] in seen:
            r['id'] += '-dup'
        seen.add(r['id'])

    tests = []
    p = find('*TS.STS*.md')
    if p:
        tests = parse_sts(p)
        by_id = {r['id']: r for r in reqs}
        for t in tests:
            for rid in t['refs']:
                if rid in by_id:
                    by_id[rid].setdefault('tests', []).append(t['tc'])
        ids = set(by_id)
        tests = [t for t in tests if sts_relevant(t, ids)]
        write_sts_index(tests, os.path.join(dst, 'sts-test-index.md'))

    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, 'requirements.json'), 'w', encoding='utf-8') as f:
        json.dump(reqs, f, ensure_ascii=False, indent=1)
    write_md(reqs, os.path.join(dst, 'requirements-catalog.md'))
    counts = {}
    for r in reqs:
        key = (r['source'].split('.')[0] if r['source'] != 'RICARCH' else 'RICARCH', r['level'])
        counts[key] = counts.get(key, 0) + 1
    for k in sorted(counts):
        print('%-32s %-10s %d' % (k[0], k[1], counts[k]))
    print('total', len(reqs), '| testes STS relevantes:', len(tests))


def write_sts_index(tests, path):
    out = ['# Indice de casos de teste da STS relevantes (GERADO - nao editar)', '',
           'Fonte: O-RAN.WG11.TS.STS. Filtro: DUT inclui xApp/Near-RT RIC/elemento generico, ou o teste',
           'referencia um requisito do catalogo. Procedimento completo: `references/specs/*STS*.md`,',
           'clausula indicada (muitos testes dizem "Follow the test case in clause 6.x").', '',
           '| Test Name | Clausula STS | Titulo | DUT | Requisitos |', '|---|---|---|---|---|']
    seen = set()
    for t in tests:
        if (t['tc'], t['clause']) in seen:
            continue
        seen.add((t['tc'], t['clause']))
        out.append('| %s | %s | %s | %s | %s |' % (t['tc'], t['clause'], t['title'].replace('|', '/'),
                                                  t['duts'].replace('|', '/')[:60], ', '.join(t['refs'])))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


def write_md(reqs, path):
    out = ['# Catalogo de requisitos (GERADO por scripts/build_requirements.py - nao editar)', '',
           'Niveis: **M** obrigatorio (TS: shall / passo M) | **S** recomendacao normativa (TS: should) | '
           '**O** opcional normativo (TS: may / passo O) | **TR-shall / TR-should / TR-info** Technical Report '
           '(NAO normativo) | **VOID** removido da spec.', '',
           'Ator: quem executa (xapp, platform, xapp/platform = ambos, helper-xapp, smo = contexto, fora do artefato). '
           'Passos dentro de [ALT]/[ELSE] sao obrigatorios quando o ramo ocorre. '
           'Feature: requisito condicional, aplicavel so se o artefato tem a capacidade '
           '(aiml, ipsec, netconf, password-auth, cmpv2, ssh, dtls, ldap, file-transfer). '
           'Testes: casos da STS que verificam o requisito.', '']
    groups = [
        ('RICARCH - REQ-* (clause 4/5)', lambda r: r['source'] == 'RICARCH' and r['id'].startswith('REQ-')),
        ('RICARCH - outros "shall"', lambda r: r['source'] == 'RICARCH' and '-SHALL' in r['id']),
        ('RICARCH - passos de procedimento (clause 9)', lambda r: r['source'] == 'RICARCH' and re.search(r'-S[0-9]', r['id'])),
        ('WG11 TS SRCS - Near-RT RIC e xApps (clause 5.1.3)', lambda r: r['source'] == 'WG11.TS.SRCS' and r.get('clause', '').startswith('5.1.3')),
        ('WG11 TS SRCS - interfaces A1/O1/E2/Y1 (clause 5.2)', lambda r: r['source'] == 'WG11.TS.SRCS' and r.get('clause', '').startswith('5.2')),
        ('WG11 TS SRCS - requisitos transversais (clause 5.3 / 6)', lambda r: r['source'] == 'WG11.TS.SRCS' and not r.get('clause', '').startswith(('5.1.3', '5.2'))),
        ('WG11 TS Security Protocols Specification', lambda r: r['source'] == 'WG11.TS.SecProtSpec'),
        ('WG11 Security TR - requisitos potenciais (NAO normativos)', lambda r: r['id'].startswith('SECTR')),
        ('Itens curados de TR nao cobertos pela SRCS (NAO normativos)', lambda r: r['id'].startswith('SEC-BL')),
        ('WG3 ConMit TR - requisitos preliminares de solucao (NAO normativos)', lambda r: r['id'].startswith('CMTR'))]
    for title, pred in groups:
        out += ['', '## ' + title, '',
                '| ID | Nivel | Ator | Feature | Componentes | Clause | Texto | Testes STS |',
                '|---|---|---|---|---|---|---|---|']
        last = None
        for r in reqs:
            if not pred(r):
                continue
            txt = r['text'].replace('|', '/')
            if r.get('branch'):
                txt = '_%s_ %s' % (r['branch'].replace('|', '/'), txt)
            clause = r.get('clause', '')
            if r.get('clause_title') and clause != last:
                clause = '%s %s' % (r.get('clause', ''), r['clause_title'].split('\t')[-1]) \
                    if not r['clause_title'].startswith(r.get('clause', '') or '\0') else r['clause_title']
            last = r.get('clause')
            out.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
                r['id'], r['level'], r.get('actor', ''), r.get('feature', ''),
                ', '.join(r.get('components', [])), clause.replace('\t', ' '), txt,
                ', '.join(sorted(set(r.get('tests', []))))))
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
