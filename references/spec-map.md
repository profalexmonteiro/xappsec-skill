# Mapa das especificações

## Documentos disponíveis (texto integral em `references/specs/`)

| Arquivo | Tipo | Status | Uso na skill |
|---|---|---|---|
| `O-RAN.WG3.TS.RICARCH-R005-v09.00.md` | **TS** | **NORMATIVO** | Arquitetura: REQ-* (cl. 5.1), funcionalidades (6), serviços (6A), APIs (7), procedimentos M/O (9) |
| `O-RAN.WG11.TS.SRCS.0-R005-v16.00.md` | **TS** | **NORMATIVO** | Requisitos e controles de segurança. É a **[22]** do RICARCH (REQ-Platform-Generic-005). Near-RT RIC/xApps = cl. **5.1.3**; interfaces = 5.2; transversais = 5.3; SBOM = 6 |
| `O-RAN.WG11.TS.SecProtSpec.0-R005-v16.00.md` | **TS** | **NORMATIVO** | Perfis de protocolo citados pela SRCS: SSH 4.1, **TLS 4.2**, NETCONF 4.3, DTLS 4.4, **IPsec 4.5**, CMPv2 4.6, **OAuth 2.0 4.7**, LDAP 4.8, **criptografia 5**, transferência de arquivos 6, OpenAPI OAuth (Anexo A, normativo) |
| `O-RAN.WG11.TS.STS-R005-v14.00.md` | **TS** | **NORMATIVO** (testes) | Casos `TC_*` por requisito: protocolos/APIs (6), rede (7), sistema/logs (8), software/SBOM (9), interfaces (11), **Near-RT RIC (13)**, **xApps (14)** |
| `O-RAN.WG11.TS.SCAS-O-DU…`, `…SCAS-O-RU…` | TS | Normativo, **fora de escopo** | Garantia de segurança de O-DU/O-RU. Só para consulta (ex.: simuladores de E2 Node) |
| `O-RAN.WG3.TR.ConMit-R004-v01.00.md` | TR | Informativo | Soluções de Conflict Mitigation → **melhorias** |
| `O-RAN.WG11.TR.Security-Near-RT-RIC-xApps…` | TR | Informativo | Key Issues e soluções; boa parte já virou normativa na SRCS → citar o ID da SRCS |
| `O-RAN.WG11.TR.Threat-Modeling…` | TR | Informativo | IDs de ameaças (T-*) e princípios SP-* |
| `O-RAN.WG11.TR.SCM…` | TR (em elaboração) | Informativo | Gestão de configuração de segurança via YANG/NETCONF |

"shall" de TR é requisito *potencial*, não obrigação normativa.

## Verbos modais (O-RAN Drafting Rules, cl. 3.2)

| Termo | Significado | Nível no catálogo |
|---|---|---|
| shall / shall not (TS) | requisito | **M** |
| should / should not (TS) | recomendação | **S** |
| may / need not (TS) | permissão | **O** |
| (M) / (O) em passo de procedimento do RICARCH | "required to be supported" / "may be supported or not" | M / O |
| can / cannot | possibilidade | informativo |
| "must" | proibido em entregáveis O-RAN, exceto em citações | (citação) |
| shall / should em TR | requisito potencial | TR-shall / TR-should |

Passos (M) dentro de ramos `[ALT]`/`[ELSE]` são obrigatórios **quando o ramo é executado**. Ramos não
implementados são declarados com `ORAN-NA:`.

## Esquemas de ID no catálogo

| Prefixo | Origem |
|---|---|
| `REQ-Platform-*`, `REQ-xApp-*`, `REQ-API-*` | RICARCH, literal |
| `RICARCH-<cl>-S<n>` / `-T<k>-` / `-ALT<k>-` | passo de procedimento do RICARCH (tabela k / ramo ALT k) |
| `RICARCH-<cl>-SHALL<n>` | "shall" do RICARCH sem ID |
| `REQ-SEC-*`, `SEC-CTL-*`, `REQ-SBOM-*`, `SEC-CTL-SBOM-*`, `REQ-NAC-FUN-*` | SRCS, literal |
| `SRCS-<cl>-SHALL<n>` | "shall" da SRCS sem ID (cl. 5.1.3, ex.: passos do registro seguro) |
| `SPS-<cl>-SHALL<n>` | "shall" da Security Protocols Spec |
| `SECTR-*`, `SEC-BL-*`, `CMTR-*` | TRs (não normativos) |

## Números de cláusula reconstruídos
Os documentos Word usam numeração automática, que não aparece no texto. `extract_specs.py` reconstrói a
numeração a partir das listas do Word. Validação: **239/250** citações "Requirement Reference …, clause X"
da STS conferem com a cláusula onde o ID está na SRCS. As 11 divergências são inconsistências da própria
STS (ex.: SBOM citado como 6.3, mas a SRCS só tem 6.1/6.2). O RICARCH e o ConMit trazem os números no
texto. **Para a SRCS, cite pelo ID**; o número de cláusula é auxiliar.

## Localizar uma cláusula
```bash
S=~/.claude/skills/xappsec-skill/references/specs
grep -n "^#.*9\.3\.2\.4" $S/O-RAN.WG3.TS.RICARCH-*.md         # título da cláusula
grep -n "SEC-CTL-NEAR-RT-12" $S/O-RAN.WG11.TS.SRCS*.md         # requisito por ID
grep -n "TC_mTLS_APIs" $S/O-RAN.WG11.TS.STS*.md                # caso de teste
sed -n '<ini>,<fim>p' <arquivo>
```

Mapa do RICARCH:

| Cláusula | Conteúdo |
|---|---|
| 4 | arquitetura e interfaces internas abertas a xApps de terceiros |
| 5.1.1 / 5.1.2 / 5.1.3 | REQ-Platform-* / REQ-xApp-* / REQ-API-* |
| 5.2 | a Near-RT RIC conecta-se a **uma** Non-RT RIC |
| 6.2.1–6.2.10 / 6.3 | componentes funcionais / xApps |
| 6A.2 / 6A.3 | serviços da plataforma / dos xApps |
| 7.1 | Network API vs SDK |
| 9.2 | A1 Policy (9.2.2) e A1-EI (9.2.3) |
| 9.3.2 / 9.3.3 | procedimentos E2 / Conflict Mitigation (Guidance 9.3.3.1, Modification 9.3.3.5, CM Support 9.3.3.6.x) |
| 9.4 | registro (9.4.1), MOI, FM, PM |
| 9.5 | SDL, xApp Shared Data, E2NodeList/E2NodeInfo (9.5.9) |
| 9.6 | API Enablement |
| 9.7 | AI/ML |
| Anexos A / B | tipos de conflito / workflow do xApp (informativos) |

## Especificações NORMATIVAS referenciadas que ainda NÃO estão na pasta
Não invente o conteúdo. Isole atrás de interfaces, declare a dependência e peça o documento se for
indispensável.

| Documento | Necessário para |
|---|---|
| O-RAN.WG3.TS.E2GAP / **E2AP** [2][3] | codificação ASN.1 e procedimentos E2AP (E2 Termination, Subscription Mgmt) |
| **E2SM-*** (KPM, RC, CCC…) | IEs de E2SM usados por xApps (REQ-xApp-E2Related-002) e por ConMit no nível E2SM |
| O-RAN.WG2.TS.A1GAP / **A1AP** (+ A1TD) [8][9] | A1 Termination, PolicyObject/PolicyTypeObject (schema para SEC-CTL-NEAR-RT-8), EI |
| O-RAN.WG10.TS.OAM-Architecture / **O1-Interface** [4][5] | O1 Termination, MnS, YANG |
| O-RAN.WG3.TS.Y1GAP / Y1AP [23][24] | Y1 Termination (protocol structure solution 1) |
| O-RAN.WG6.TS.ORCH-USE-CASES [20] | LCM de xApp (SMO + O-Cloud) |
| Especificações de Near-RT RIC APIs da WG3 (se existirem na release) | encoding/transporte concretos das mensagens |
| 3GPP TS 33.210 / 33.310, RFCs (6749, 6750, 7515, 7519, 8725, 4301, 7296, 9562…) | detalhes dos perfis citados pela SPS (ex.: listas de cipher suites) |

## Regenerar após nova versão das specs
```bash
K=~/.claude/skills/xappsec-skill
python -I $K/scripts/extract_specs.py "<pasta com .docx>" $K/references/specs
python -I $K/scripts/build_requirements.py $K/references/specs $K/references
```
Revise o resultado: novos IDs, VOIDs, atores, as regras `SRCS_RULES` (escopo e ator dos novos prefixos da SRCS)
e a numeração (compare citações da STS com a SRCS). Atualize as versões citadas nesta página e no `SKILL.md`.
