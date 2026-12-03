"""Instala a xAppSec-skill no Claude Code e gera as referências a partir das specs.

As especificações O-RAN são protegidas por copyright da O-RAN ALLIANCE e NÃO acompanham este
repositório. Baixe os .docx em https://specifications.o-ran.org (aceitando a licença) e aponte
--specs para a pasta onde estão.

Uso:
    python install.py --specs "<pasta com os .docx>"            # instala em ~/.claude/skills/xappsec-skill
    python install.py --specs "<pasta>" --dest .claude/skills/xappsec-skill   # skill do projeto
    python install.py --specs "<pasta>" --in-place              # só gera as referências neste repositório

O script:
  1. copia SKILL.md, references/*.md, scripts/ e templates/ para o destino (exceto com --in-place);
  2. converte os .docx em Markdown (references/specs/) com a numeração de cláusulas reconstruída;
  3. gera references/requirements.json, requirements-catalog.md e sts-test-index.md;
  4. avisa quais especificações esperadas não foram encontradas.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_FILES = ['SKILL.md']
SKILL_DIRS = ['references', 'scripts', 'templates']
GENERATED = ['specs', 'requirements.json', 'requirements-catalog.md', 'sts-test-index.md']
IGNORED_FILES = {'desktop.ini', 'thumbs.db', '.ds_store'}

EXPECTED = [
    ('*WG3.TS.RICARCH*', 'O-RAN.WG3.TS.RICARCH (Near-RT RIC Architecture)', True),
    ('*WG11.TS.SRCS*', 'O-RAN.WG11.TS.SRCS (Security Requirements and Controls)', True),
    ('*WG11.TS.SecProtSpec*', 'O-RAN.WG11.TS.SecProtSpec (Security Protocols)', True),
    ('*WG11.TS.STS*', 'O-RAN.WG11.TS.STS (Security Test Specifications)', False),
    ('*WG3.TR.ConMit*', 'O-RAN.WG3.TR.ConMit (Conflict Mitigation TR)', False),
    ('*WG11.TR.Security-Near-RT-RIC*', 'O-RAN.WG11.TR.Security-Near-RT-RIC-xApps', False),
    ('*WG11.TR.Threat-Modeling*', 'O-RAN.WG11.TR.Threat-Modeling', False),
]


def copy_skill(dest):
    os.makedirs(dest, exist_ok=True)
    for f in SKILL_FILES:
        shutil.copy2(os.path.join(HERE, f), os.path.join(dest, f))
    for d in SKILL_DIRS:
        src = os.path.join(HERE, d)
        for root, dirs, files in os.walk(src):
            dirs[:] = [x for x in dirs if x not in ('__pycache__', 'specs')]
            rel = os.path.relpath(root, src)
            out = os.path.join(dest, d, rel)
            os.makedirs(out, exist_ok=True)
            for name in files:
                if (d == 'references' and name in GENERATED) or name.lower() in IGNORED_FILES \
                        or name.startswith('.'):
                    continue
                shutil.copy2(os.path.join(root, name), os.path.join(out, name))


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--specs', required=True, help='pasta com os .docx das especificações O-RAN')
    ap.add_argument('--dest', default=os.path.join(os.path.expanduser('~'), '.claude', 'skills', 'xappsec-skill'))
    ap.add_argument('--in-place', action='store_true', help='gera as referências neste repositório, sem copiar')
    a = ap.parse_args()

    if not os.path.isdir(a.specs):
        sys.exit('Pasta de specs não encontrada: %s' % a.specs)
    docx = glob.glob(os.path.join(a.specs, '*.docx'))
    if not docx:
        sys.exit('Nenhum .docx em %s' % a.specs)
    missing_required = False
    for pat, name, required in EXPECTED:
        if not glob.glob(os.path.join(a.specs, pat + '.docx')):
            print('%s: %s não encontrada' % ('ERRO' if required else 'aviso', name))
            missing_required |= required
    if missing_required:
        sys.exit('Faltam especificações obrigatórias para a skill (ver acima).')

    dest = HERE if a.in_place else os.path.abspath(a.dest)
    if not a.in_place:
        copy_skill(dest)
        print('skill copiada para', dest)
    refs = os.path.join(dest, 'references')
    py = [sys.executable, '-I']
    subprocess.run(py + [os.path.join(dest, 'scripts', 'extract_specs.py'), a.specs,
                         os.path.join(refs, 'specs')], check=True)
    subprocess.run(py + [os.path.join(dest, 'scripts', 'build_requirements.py'),
                         os.path.join(refs, 'specs'), refs], check=True)
    print('\nPronto. Reinicie o Claude Code (ou abra nova sessão) e use /xappsec-skill.')


if __name__ == '__main__':
    main()
