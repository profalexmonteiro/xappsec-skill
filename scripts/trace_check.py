"""Verifica a rastreabilidade codigo <-> requisitos O-RAN Near-RT RIC.

Uso:
    python -I trace_check.py --src <pasta_projeto> --profile <perfil> [opcoes]

Perfis:
    xapp                 requisitos cujo ator e' o xApp
    helper-xapp          xApp + papel de helper de Conflict Mitigation
    platform             todos os requisitos da plataforma
    component:<nome>[,<nome>...]
                         componente(s) funcional(is) da plataforma, ex.:
                         component:conflict-mitigation,subscription-management
                         Nomes: database-sdl subscription-management conflict-mitigation
                         messaging-infrastructure security management e2-termination
                         a1-termination o1-termination y1-termination api-enablement
                         aiml-support xapp-repository api

Opcoes:
    --procedures 9.3.2.1,9.3.3.1   (perfis xapp/helper-xapp) forca procedimentos (cl. 9.x)
                                   considerados em uso. Sem isso, um procedimento e' "em uso"
                                   quando qualquer ID dele aparece no codigo; 9.4.1 e 9.6.1
                                   sao sempre incluidos. Perfis platform/component verificam
                                   TODOS os procedimentos do componente (a plataforma tem de
                                   atender qualquer xApp).
    --with-optional                inclui passos (O) e recomendacoes normativas (S)
    --features aiml,ipsec,...      capacidades condicionais do artefato (aiml, ipsec, netconf,
                                   password-auth, cmpv2, ssh, dtls, ldap, file-transfer). Tambem
                                   ativadas automaticamente quando um ID da feature aparece no codigo.
                                   Padrao platform: aiml, ipsec, netconf, cmpv2, file-transfer.
    --with-baseline                inclui baseline de seguranca (TR-shall, SEC-BL-*)
    --report <arquivo.md>          grava o relatorio em Markdown
    --catalog <requirements.json>  catalogo alternativo

Convencao de marcacao no codigo (comentarios, docstrings, nomes de teste):
    REQ-xApp-API-001, RICARCH-9.3.2.4-S2, RICARCH-9.4.1-SHALL2, SEC-CTL-NEAR-RT-1,
    REQ-SEC-API-5, SPS-4.7.2.4-SHALL2, SRCS-5.1.3.2.5-SHALL1, SEC-BL-11 ...
Arquivos cujo caminho contem "test" contam como evidencia de teste.

Sai com codigo 1 se houver requisito obrigatorio (M) aplicavel sem implementacao.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CATALOG = os.path.join(HERE, '..', 'references', 'requirements.json')
SKIP_DIRS = {'.git', 'node_modules', 'venv', '.venv', '__pycache__', 'build', 'dist',
             'target', '.idea', '.vscode', 'vendor', '.tox', '.mypy_cache'}
TEXT_EXT = {'.py', '.go', '.c', '.cc', '.cpp', '.h', '.hpp', '.java', '.kt', '.rs', '.js',
            '.ts', '.tsx', '.proto', '.yaml', '.yml', '.json', '.md', '.txt', '.toml',
            '.cfg', '.ini', '.sh', '.yang', '.asn', '.asn1', '.cs', '.scala', '.rb'}
ID_RE = re.compile(r'(?<![\w.-])((?:(?:REQ|SEC-CTL)-[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*-\d+[A-Za-z]?)|'
                   r'(?:RICARCH-[0-9A-Z.]+(?:-T\d+)?(?:-ALT\d+)?-(?:S[0-9A-Za-z-]+|SHALL\d+))|'
                   r'(?:(?:SRCS|SPS)-[0-9A-Z.]+-SHALL\d+)|'
                   r'(?:SECTR-[A-Z0-9-]+)|(?:SEC-BL-\d+)|(?:CMTR-[0-9.]+-\d+))(?![\w.])')

REPORT_HEADER = '# Relatorio de rastreabilidade O-RAN'
COMPLIANCE_HEADER = '# Relatorio de Conformidade O-RAN'

ACTORS = {
    'xapp': {'xapp', 'xapp-or-platform', 'xapp/platform'},
    'helper-xapp': {'xapp', 'helper-xapp', 'xapp-or-platform', 'xapp/platform', 'platform/helper-xapp'},
    'platform': {'platform', 'xapp-or-platform', 'xapp/platform', 'platform/helper-xapp'},
}

# Features condicionais (requisito so se aplica se o artefato tem a capacidade).
ALL_FEATURES = {'aiml', 'ipsec', 'netconf', 'password-auth', 'cmpv2', 'ssh', 'dtls', 'ldap', 'file-transfer'}
DEFAULT_FEATURES = {
    'xapp': set(),
    'helper-xapp': set(),
    # Plataforma: E2 com IPsec (SEC-CTL-E2-1), AI/ML (REQ-Platform-Generic-002), O1 com NETCONF e
    # transferencia de arquivos (SEC-CTL-O1-7), RA/CA para certificados de xApp (CMPv2).
    'platform': {'aiml', 'ipsec', 'netconf', 'cmpv2', 'file-transfer'},
}
COMPONENT_FEATURES = {
    'e2-termination': {'ipsec'}, 'subscription-management': {'ipsec'},
    'o1-termination': {'netconf', 'file-transfer'}, 'management': {'cmpv2'},
    'aiml-support': {'aiml'},
}


def scan(src):
    """Retorna (found, na). IDs em linhas com 'ORAN-NA' vao para na (nao aplicavel justificado)."""
    found, na = {}, {}
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if os.path.splitext(name)[1].lower() not in TEXT_EXT:
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, src)
            try:
                with open(path, encoding='utf-8', errors='ignore') as f:
                    first = f.readline()
                    if first.startswith(REPORT_HEADER) or first.startswith(COMPLIANCE_HEADER):
                        continue  # relatorios gerados nao sao evidencia
                    f.seek(0)
                    for n, line in enumerate(f, 1):
                        target = na if 'ORAN-NA' in line else found
                        for m in ID_RE.finditer(line):
                            target.setdefault(m.group(1), []).append((rel, n))
            except OSError:
                pass
    return found, na


def proc_of(rid):
    m = re.match(r'RICARCH-(9\.[0-9A-Z.]+?)(?:-T\d+)?(?:-ALT\d+)?-S', rid)
    return m.group(1) if m else None


def select(catalog, profile, levels, features):
    if profile.startswith('component:'):
        comps = set(profile.split(':', 1)[1].split(','))
        actors = ACTORS['platform']
        pick = lambda r: r['actor'] in actors and (comps | {'all'}) & set(r.get('components', []))
    else:
        actors = ACTORS[profile]
        pick = lambda r: r['actor'] in actors
    return [r for r in catalog if r['level'] in levels and pick(r)
            and (not r.get('feature') or r['feature'] in features)]


def default_features(profile):
    if profile.startswith('component:'):
        f = set()
        for c in profile.split(':', 1)[1].split(','):
            f |= COMPONENT_FEATURES.get(c, set())
        return f
    return set(DEFAULT_FEATURES.get(profile, set()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--profile', required=True)
    ap.add_argument('--procedures', default='')
    ap.add_argument('--with-optional', action='store_true')
    ap.add_argument('--with-baseline', action='store_true')
    ap.add_argument('--features', default='')
    ap.add_argument('--report')
    ap.add_argument('--catalog', default=DEFAULT_CATALOG)
    a = ap.parse_args()

    with open(a.catalog, encoding='utf-8') as f:
        catalog = json.load(f)
    by_id = {r['id']: r for r in catalog}
    levels = {'M'}
    if a.with_optional:
        levels |= {'O', 'S'}
    if a.with_baseline:
        levels |= {'TR-shall'}
    found, na = scan(a.src)

    features = default_features(a.profile) | {f for f in a.features.split(',') if f}
    unknown_feat = features - ALL_FEATURES
    if unknown_feat:
        print('Features desconhecidas: %s (validas: %s)' % (', '.join(sorted(unknown_feat)),
                                                           ', '.join(sorted(ALL_FEATURES))))
        sys.exit(2)
    for rid in list(found) + list(na):
        if rid in by_id and by_id[rid].get('feature'):
            features.add(by_id[rid]['feature'])  # deteccao automatica pela marcacao

    used_procs = {p for p in a.procedures.split(',') if p}
    platform_side = a.profile == 'platform' or a.profile.startswith('component:')
    if a.profile in ('xapp', 'helper-xapp'):
        # Sempre aplicaveis a xApps: registro (6.3 / 9.4.1) e descoberta (REQ-xApp-API-003 / 9.6.1)
        used_procs |= {'9.4.1', '9.6.1'}
    if a.profile == 'helper-xapp':
        used_procs |= {'9.3.3.6.1'}
    for rid in found:
        p = proc_of(rid)
        if p:
            used_procs.add(p)

    reqs = select(catalog, a.profile, levels, features)
    if a.with_baseline:
        reqs += [r for r in catalog if r['id'].startswith('SEC-BL') and r not in reqs]
    applicable = []
    for r in reqs:
        p = proc_of(r['id'])
        if p and not platform_side and p not in used_procs:
            continue  # procedimento nao utilizado por este xApp
        applicable.append(r)

    rows, missing_impl, missing_test = [], [], []
    for r in applicable:
        locs = found.get(r['id'], [])
        impl = [l for l in locs if 'test' not in l[0].lower()]
        test = [l for l in locs if 'test' in l[0].lower()]
        if r['id'] in na and not impl:
            status, impl = 'N/A justificado', na[r['id']]
        else:
            status = 'OK' if impl and test else ('SEM TESTE' if impl else ('SO TESTE' if test else 'FALTANDO'))
            if not impl and r['level'] == 'M':
                missing_impl.append(r)
            elif impl and not test and r['level'] == 'M':
                missing_test.append(r)
        where = ', '.join('%s:%d' % l for l in impl[:3])
        txt = r['text'][:110]
        if r.get('branch'):
            txt = '_%s_ %s' % (r['branch'][:60], txt)
        tcs = ', '.join(sorted(set(r.get('tests', []))))
        rows.append('| %s | %s | %s | %s | %s | %s | %s |' % (r['id'], r['level'], r.get('source', ''), status,
                                                            where, txt.replace('|', '/'), tcs))

    unknown = sorted(i for i in set(found) | set(na) if i not in by_id)
    for i in unknown:
        found.setdefault(i, na.get(i, []))
    void_used = sorted(i for i in found if i in by_id and by_id[i]['level'] == 'VOID')

    out = ['# Relatorio de rastreabilidade O-RAN Near-RT RIC', '',
           '- Perfil: `%s`' % a.profile,
           '- Niveis verificados: %s' % ', '.join(sorted(levels)),
           '- Procedimentos em uso (cl. 9): %s' % (', '.join(sorted(used_procs)) or 'nenhum'),
           '- Features ativas: %s' % (', '.join(sorted(features)) or 'nenhuma'),
           '- Requisitos aplicaveis: %d | obrigatorios sem implementacao: %d | obrigatorios sem teste: %d'
           % (len(applicable), len(missing_impl), len(missing_test)), '']
    if unknown:
        out += ['## ATENCAO: IDs citados no codigo que NAO existem no catalogo', '',
                'Possivel citacao incorreta/inventada. Corrija ou remova:', '']
        out += ['- `%s` em %s' % (i, ', '.join('%s:%d' % l for l in found[i][:3])) for i in unknown]
        out.append('')
    if void_used:
        out += ['## ATENCAO: requisitos VOID referenciados (removidos da spec)', '']
        out += ['- `%s`' % i for i in void_used]
        out.append('')
    out += ['## Matriz', '', '| ID | Nivel | Fonte | Status | Implementacao | Texto | Testes STS |',
            '|---|---|---|---|---|---|---|'] + rows
    text = '\n'.join(out) + '\n'
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, 'w', encoding='utf-8') as f:
            f.write(text)
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(text if len(text) < 20000 else '\n'.join(out[:12]) + '\n(relatorio completo em --report)')
    sys.exit(1 if missing_impl or unknown else 0)


if __name__ == '__main__':
    main()
