# xAppSec-skill: skill do Claude Code para xApps e componentes da Near-RT RIC O-RAN

Skill para o [Claude Code](https://docs.claude.com/en/docs/claude-code) que projeta, implementa, revisa e
audita **xApps** e **Componentes Funcionais da Near-RT RIC** (Conflict Mitigation, Subscription Management,
E2/A1/O1/Y1 Termination, SDL, API Enablement, Messaging, Management, AI/ML, Security, xApp Repository)
seguindo as especificações O-RAN:

- **Requisitos obrigatórios são cumpridos sem exceção**: `shall` das Technical Specifications (TS), passos
  `(M)` dos procedimentos, requisitos e controles de segurança da WG11.
- **Pontos em aberto recebem melhorias rastreáveis**: passos opcionais, recomendações, silêncio da spec e
  soluções dos Technical Reports (TR). Toda melhoria é rotulada, justificada e nunca contradiz um requisito
  obrigatório.
- **Conformidade verificável**: o código é marcado com o ID de cada requisito, e um verificador aponta
  requisitos obrigatórios sem implementação ou sem teste, além de citações inexistentes.

> *English summary:* a Claude Code skill that builds O-RAN Near-RT RIC xApps and platform functional
> components that strictly follow the mandatory requirements of the O-RAN WG3/WG11 specifications. It
> labels optional improvements, keeps code↔requirement traceability, and maps requirements to the WG11
> security test cases. The skill text is in Portuguese.

## Especificações cobertas

| Documento | Tipo | Papel na skill |
|---|---|---|
| O-RAN.WG3.TS.RICARCH (R005 v09.00) | TS, normativa | arquitetura, REQ-*, serviços, procedimentos M/O |
| O-RAN.WG11.TS.SRCS (R005 v16.00) | TS, normativa | requisitos e controles de segurança (REQ-SEC-*, SEC-CTL-*) |
| O-RAN.WG11.TS.SecProtSpec (R005 v16.00) | TS, normativa | perfis TLS, IPsec, OAuth 2.0, CMPv2 e criptografia |
| O-RAN.WG11.TS.STS (R005 v14.00) | TS, normativa | casos de teste `TC_*` associados aos requisitos |
| O-RAN.WG3.TR.ConMit (R004 v01.00) | TR, informativo | soluções de detecção, resolução e prevenção de conflitos (melhorias) |
| O-RAN.WG11.TR Security Near-RT RIC/xApps, Threat Modeling, SCM | TR, informativos | ameaças e itens de segurança complementares |

Outras versões provavelmente funcionam: os scripts extraem os requisitos do texto. Revise o catálogo
gerado ao trocar de versão.

## ⚠️ Especificações O-RAN não incluídas

As especificações são **© O-RAN ALLIANCE e.V.**, e sua nota de copyright proíbe copiá-las ou incorporá-las
a outra obra sem permissão escrita. Por isso este repositório **não contém** o texto das especificações nem
o catálogo de requisitos derivado dele (texto literal). Cada usuário baixa os `.docx` em
<https://specifications.o-ran.org> (aceitando a licença), e o `install.py` gera localmente:

- `references/specs/*.md`: texto integral convertido, com a numeração de cláusulas reconstruída;
- `references/requirements.json` e `references/requirements-catalog.md`: catálogo com ID, nível (M/S/O/TR),
  ator, componente, feature condicional e testes STS de cada requisito;
- `references/sts-test-index.md`: índice dos casos de teste relevantes.

Esses arquivos estão no `.gitignore`. **Não os publique.**

## Instalação

Requisitos: Python 3.8+ (sem dependências externas) e Claude Code.

```bash
git clone <url-deste-repositorio> xAppSec-skill
cd xAppSec-skill

# Skill pessoal (todos os projetos): ~/.claude/skills/xappsec-skill
python install.py --specs "/caminho/para/pasta/com/os/docx"

# ou skill de um projeto específico
python install.py --specs "/caminho/docx" --dest /meu/projeto/.claude/skills/xappsec-skill
```

O instalador avisa se faltar alguma especificação. RICARCH, SRCS e SecProtSpec são obrigatórias; as
demais são recomendadas. Depois, abra uma nova sessão do Claude Code.

## Uso

A skill é acionada automaticamente quando a tarefa envolve xApps ou a Near-RT RIC, ou explicitamente com
`/xappsec-skill`. Exemplos:

```
Crie um xApp em Python de traffic steering que consome E2SM-KPM e recebe A1 policies.
Implemente o componente de Conflict Mitigation com detecção de conflitos diretos e resolução por Nash Social Welfare.
Audite a conformidade deste xApp com as especificações O-RAN.
```

Fluxo que a skill segue: (1) enquadrar o artefato, os procedimentos e as features; (2) levantar os
requisitos aplicáveis; (3) projetar; (4) implementar com IDs no código; (5) rodar o verificador e os testes;
(6) entregar o relatório `compliance/COMPLIANCE.md`.

### Classificação de requisitos

| Classe | Conteúdo | Tratamento |
|---|---|---|
| A: Obrigatório | `shall`/(M) de TS (RICARCH, SRCS, SPS) | implementado, marcado e testado, sem exceção |
| B: TR adotado | itens de TR WG11 não cobertos pela SRCS | implementado por padrão, rotulado como não normativo |
| C: Opcional normativo | (O), `may`, `should` de TS | decisão de projeto registrada |
| D: Melhoria | soluções de TR, questões em aberto, propostas | atrás de configuração, com fonte e encaixe normativo |

### Marcação no código

```python
# RICARCH-9.3.2.4-S2 (M): envia E2 Control request
# SEC-CTL-NEAR-RT-14 (M): xApp ID no SAN como urn:uuid
# IMPROVEMENT(ConMit TR 6.2.1.2.2): resolução por Nash Social Welfare
# ORAN-NA: RICARCH-9.3.3.1-S4 RICARCH-9.3.3.1-S5 (ramo via helper xApp escolhido)
```

### Verificador de rastreabilidade

```bash
python ~/.claude/skills/xappsec-skill/scripts/trace_check.py \
    --src <projeto> --profile xapp|helper-xapp|platform|component:<nome> \
    [--features aiml,ipsec,netconf,...] [--with-optional] [--with-baseline] \
    --report <projeto>/compliance/trace-report.md
```

O verificador sai com código 1 quando há requisito obrigatório aplicável sem implementação ou ID citado que
não existe no catálogo, o que permite usá-lo em CI. Ele mede a **presença** da marcação, não a correção do
código: a revisão continua necessária.

Perfis de componente: `database-sdl`, `subscription-management`, `conflict-mitigation`,
`messaging-infrastructure`, `security`, `management`, `e2-termination`, `a1-termination`, `o1-termination`,
`y1-termination`, `api-enablement`, `aiml-support`, `xapp-repository`, `api`.

## Estrutura

```
SKILL.md                         instruções da skill (fluxo, classificação, regras)
install.py                       instala e gera as referências a partir dos .docx
references/
  spec-map.md                    status normativo, verbos modais, esquemas de ID, specs externas ausentes
  functional-components.md       responsabilidades e requisitos por componente e do xApp
  conflict-mitigation.md         ConMit: obrigatório x catálogo de melhorias do TR
  security-requirements.md       SRCS + SPS + STS resumidos por tema
  (gerados localmente: specs/, requirements.json, requirements-catalog.md, sts-test-index.md)
scripts/
  extract_specs.py               .docx → Markdown, com numeração de cláusulas reconstruída
  build_requirements.py          gera o catálogo de requisitos e o índice de testes
  trace_check.py                 verificação de rastreabilidade código ↔ requisito
templates/
  compliance-report.md           modelo do relatório de conformidade
```

## Limitações conhecidas

- **Especificações referenciadas e não cobertas**: E2AP/E2SM, A1AP/A1TD, O1 e Y1AP. A skill não inventa
  codificação ASN.1 nem campos dessas especificações; isola a dependência atrás de interfaces e a declara no
  relatório.
- **Numeração de cláusulas** da SRCS, SPS e STS: o Word gera esses números automaticamente, e eles são
  reconstruídos por heurística. Validação na versão R005: 239 de 250 citações cruzadas da STS conferem. Os
  requisitos são sempre citados pelo ID, que é estável.
- Ator, componente e feature de cada requisito da SRCS vêm de regras em `scripts/build_requirements.py`
  (`SRCS_RULES`). Revise essas regras ao atualizar a versão da SRCS.
- Este projeto não é afiliado à O-RAN ALLIANCE nem endossado por ela.

## Atualizar para novas versões das specs

```bash
python install.py --specs "<pasta com as novas versões>"
```
Depois, revise `references/requirements-catalog.md` (novos IDs, VOIDs, atores) e as regras `SRCS_RULES`/`SPS_TOPICS`.
