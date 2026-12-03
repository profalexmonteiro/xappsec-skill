---
name: xappsec-skill
description: Projeta, implementa, revisa e audita xApps e Componentes Funcionais da Near-RT RIC O-RAN (Conflict Mitigation, Subscription Management, E2/A1/O1/Y1 Termination, SDL, API Enablement, Messaging, Management, AI/ML, Security, xApp Repository, helper xApps de ConMit) com conformidade rigorosa aos requisitos obrigatórios das TS O-RAN (WG3 RICARCH: REQ-*, "shall", passos (M); WG11 SRCS, Security Protocols e STS: REQ-SEC-*, SEC-CTL-*, perfis TLS/IPsec/OAuth, casos de teste TC_*) e melhorias rastreáveis vindas dos TRs WG3 ConMit e WG11. Use sempre que a tarefa envolver xApp, Near-RT RIC, RIC platform, E2 Guidance, mitigação de conflitos entre xApps, E2 Subscription/Control, A1 policy em xApp, segurança de xApp (mTLS, OAuth, xApp ID, SBOM, assinatura de pacote) ou verificação de conformidade O-RAN de código.
---

# O-RAN Near-RT RIC: xApps e Componentes Funcionais

Esta skill gera código e designs **conformes** à especificação O-RAN da Near-RT RIC. O que for obrigatório
é implementado sem exceção. O que for aberto (opcional, recomendação, ou silêncio da spec) pode receber
melhorias, desde que sejam **rotuladas, justificadas e nunca contradigam** um requisito obrigatório.

Diretório da skill: `~/.claude/skills/xappsec-skill/` (abaixo, `$K`).

**Pré-requisito:** `references/specs/` e `references/requirements-catalog.md` são gerados localmente a
partir das especificações O-RAN (protegidas por copyright, não distribuídas com a skill). Se não
existirem, pare e peça ao usuário para rodar `python install.py --specs "<pasta com os .docx>"` no
repositório da skill. Não tente reconstruir requisitos de memória.

## Arquivos

| Arquivo | Quando ler |
|---|---|
| `references/spec-map.md` | **Sempre primeiro.** Status normativo de cada documento, verbos modais, mapa de cláusulas, specs externas ausentes |
| `references/requirements-catalog.md` | Lista completa e literal de requisitos: RICARCH (REQ-*, "shall", passos M/O com ator e ramo), SRCS (REQ-SEC-*, SEC-CTL-*), SPS (SPS-*), TRs; com feature condicional e testes STS. Gerado; use `grep` |
| `references/functional-components.md` | Responsabilidades, requisitos e procedimentos de cada componente e do xApp |
| `references/conflict-mitigation.md` | Qualquer tarefa que toque conflitos entre xApps, E2 Guidance, helper xApp |
| `references/security-requirements.md` | Qualquer código de rede, identidade, registro, autorização, dados, logs, pacote ou AI/ML (SRCS + SPS + STS, **normativos**) |
| `references/sts-test-index.md` | Casos de teste `TC_*` da STS relevantes e os requisitos que verificam |
| `references/specs/*.md` | Texto integral das specs (RICARCH, SRCS, SPS, STS, SCAS, TRs). **Consulte a cláusula original** antes de implementar |
| `templates/compliance-report.md` | Relatório de conformidade, entregue com todo artefato |
| `scripts/trace_check.py` | Verificação de rastreabilidade código↔requisito (obrigatória antes de concluir) |
| `scripts/extract_specs.py`, `scripts/build_requirements.py` | Regenerar referências quando houver nova versão das specs |

## Classificação de requisitos (aplique a cada item)

| Classe | O que é | Fonte | Tratamento |
|---|---|---|---|
| **A: Obrigatório** | nível **M** do catálogo: REQ-* do RICARCH não-VOID; passo **(M)** do seu ator num procedimento usado (num ramo [ALT], se o ramo for implementado); "shall" de TS; **REQ-SEC-*/SEC-CTL-*/REQ-SBOM-* da SRCS**; **"shall" da Security Protocols Spec** (SPS-*); requisitos condicionais (feature) quando o artefato tem a capacidade | RICARCH, SRCS, SPS (TS) | Implementar **integralmente**, marcar com o ID no código e testar (reproduzindo o `TC_*` da STS quando existir). Sem exceção, sem "simplificação". |
| **B: Baseline de TR** | "shall" de TR da WG11 não coberto pela SRCS (SEC-BL-05/09/10/11) | WG11 TRs | Implementar por padrão. Rotular como "TR WG11 (não normativo)". Omitir só com justificativa |
| **C: Opcional / recomendado normativo** | nível **O** (passo (O), "may") e **S** ("should") de TS | TS | Decisão de design: implementar quando agrega valor e registrar a escolha. "should" da SRCS: implementar salvo justificativa |
| **D: Melhoria** | soluções dos TRs (CMTR-*, Det/Res/Prev do ConMit), questões em aberto, propostas próprias | TRs / engenharia | Propor e, se fizer sentido, implementar atrás de configuração; documentar fonte e encaixe normativo |
| **VOID** | requisito removido (ex.: REQ-xApp-Generic-001) | RICARCH | Não citar como obrigatório |

Regras de precedência:
1. A vence tudo. Se uma melhoria (B/C/D) conflitar com A, a melhoria é descartada ou redesenhada.
2. Uma melhoria **nunca** pode: pular um passo (M), mudar a ordem de passos (M), omitir um desfecho
   obrigatório (Reject/Failure with Cause, timeout E2AP), mudar um formato obrigatório (xApp ID UUID v4 string)
   ou contornar as Near-RT RIC APIs (REQ-xApp-API-001).
3. Melhoria = **acréscimo** no espaço que a spec deixa aberto: ramo [ALT] escolhido, passo (O), conteúdo
   de "processa e decide", decisão de implementação, ou comportamento adicional desativável.
4. "shall" em TR **não** é obrigatório normativo. Nunca o apresente como "a spec exige". Se a SRCS já
   cobre o tema, cite o ID da SRCS (normativo) e não o TR.
5. A Security Protocols Spec é a fonte dos detalhes que a SRCS referencia ("as specified in [3], clause
   4.2/4.5/4.7/5"): versões TLS, IKEv2/DH, grant OAuth, formato do token, algoritmos. Não escolha parâmetros
   criptográficos fora dela.

## Fluxo de trabalho

### 1. Enquadrar
- Identifique o artefato: **xApp**, **helper xApp de ConMit**, ou **componente funcional** (nome do
  perfil em `functional-components.md`).
- Identifique os procedimentos da cl. 9 que ele usa ou atende e os serviços da cl. 6A que produz ou consome.
- Declare as **features** condicionais do artefato: `aiml`, `ipsec` (APIs E2 sobre SCTP / E2 Termination),
  `netconf`, `file-transfer` (O1), `password-auth`, `cmpv2`, `ssh`, `dtls`, `ldap`. Elas ligam ou desligam
  grupos de requisitos da SRCS e da SPS.
- Se a tarefa depender de spec ausente (E2AP/E2SM, A1AP/A1TD, O1, Y1AP...), diga isso logo no início
  e isole a dependência atrás de uma interface. **Nunca invente** IEs, códigos ASN.1, campos de mensagem ou
  números de cláusula. Peça o documento se for indispensável.
- Pergunte ao usuário só o que muda o design e não pode ser inferido (ex.: linguagem, Network API vs SDK do
  vendor, qual ramo [ALT] de ConMit). Para o resto, adote um padrão sensato e registre-o.

### 2. Levantar requisitos (antes de escrever código)
```bash
K=~/.claude/skills/xappsec-skill
grep -E "^\| (REQ-xApp|RICARCH-6.3|RICARCH-9\.3\.2\.4-)" $K/references/requirements-catalog.md   # exemplo
```
- Liste todos os itens de classe A aplicáveis: REQ-* do perfil + passos (M) do seu ator nos procedimentos
  usados + "shall" avulsos (ex.: RICARCH-9.4.1-SHALL1/2, RICARCH-9.4.11-SHALL1) + segurança da SRCS/SPS
  do seu ator e componente (filtre pelas colunas Ator, Feature e Componentes; "all" vale para todo componente).
  Atalho: rode o `trace_check.py` (passo 5) num projeto vazio; a matriz gerada já é a lista aplicável.
- Para cada procedimento, **leia a cláusula integral** em `references/specs/` (pré-condições, assunções,
  NOTEs, figura), não só a tabela de passos. Exemplo crítico: NOTE de 9.2.2.1/9.2.2.2 (create e update A1
  usam o mesmo HTTP PUT).
- Monte a matriz de rastreabilidade (requisito → módulo → teste) e mostre-a ao usuário em tarefas grandes.

### 3. Projetar
- Separe a lógica de negócio do transporte da Near-RT RIC API (o RICARCH não fixa encoding nem transporte,
  cl. 7.1). Use ports/adapters para que o mesmo código rode sobre Network API ou SDK.
- Modele explicitamente todos os desfechos de cada procedimento: sucesso, rejeição pela plataforma com
  causa, falha do E2 Node com causa e **expiração do timer E2AP**.
- Para ConMit, siga `conflict-mitigation.md` §4 (registro de intenções, pipeline plugável, orçamento de
  latência de 10 ms a 1 s, limite #M).
- Aplique `security-requirements.md`: registro seguro com CSR e xApp ID no SAN, mTLS + OAuth 2.0 em toda
  Near-RT RIC API (consumida e produzida), validação de entrada com limite de taxa e log de segurança, logs
  de segurança no formato exigido, contadores por API, pacote assinado e SBOM. Em componentes da plataforma,
  os controles específicos (3C autorização, 8/17/18 validação A1/E2/xApp, IPsec E2, NACM/FTPES O1).

### 4. Implementar com rastreabilidade
- Marque no código o ID exato do catálogo, em comentário ou docstring junto da implementação:
  `# RICARCH-9.3.2.4-S2 (M): envia E2 Control request (RAN Function ID, Call process ID, Control Header, Control message)`
  `// REQ-xApp-API-003: descoberta das APIs consumidas`
  `# SEC-CTL-NEAR-RT-14 (M): xApp ID no SAN como urn:uuid` · `# SPS-4.7.2.4-SHALL2 (M): verifica assinatura/expiração/claims do token`
- Marque melhorias como `IMPROVEMENT(<fonte>):`, por exemplo `IMPROVEMENT(ConMit TR 6.2.1.2.2): Nash Social Welfare`.
- Ramo [ALT] não implementado: `ORAN-NA: RICARCH-9.3.3.1-S4 RICARCH-9.3.3.1-S5 (ramo via helper xApp escolhido)`.
- Use só IDs que existem no catálogo. O verificador acusa IDs desconhecidos.
- Nos testes, referencie os mesmos IDs na docstring ou comentário (arquivos com "test" no caminho contam como
  evidência de teste). Quando o requisito tem caso na STS (coluna "Testes STS" do catálogo), reproduza o
  `TC_*` e cite-o: `"""SEC-CTL-NEAR-RT-1 / STS TC_mTLS_APIs: rejeita cliente sem certificado"""`.

### 5. Verificar (obrigatório antes de declarar concluído)
```bash
python -I $K/scripts/trace_check.py --src <projeto> --profile <xapp|helper-xapp|platform|component:<nome>> \
       [--features aiml,ipsec,...] --with-baseline --report <projeto>/compliance/trace-report.md
```
- Código de saída 1 = há requisito (M) aplicável sem implementação ou ID inexistente. **Não conclua**:
  implemente, ou justifique com `ORAN-NA:` quando for de fato não aplicável: ramo [ALT] não escolhido, ou
  requisito "xapp/platform" atendido por outro elemento (ex.: `ORAN-NA: REQ-SEC-SLM-TESS-1 armazenamento de
  logs feito pela plataforma`). Nunca use `ORAN-NA` para fugir de um requisito que cabe ao artefato.
- Rode os testes do projeto. Os ramos de falha precisam ter testes.
- O verificador mede **presença de marcação**, não correção. Revise você mesmo se cada trecho marcado faz
  de fato o que o passo exige.

### 6. Entregar
- Preencha `templates/compliance-report.md` em `<projeto>/compliance/COMPLIANCE.md`.
- No resumo ao usuário, separe claramente: (a) o que é obrigatório e foi cumprido; (b) o baseline adotado;
  (c) as melhorias propostas e implementadas, com fonte; (d) as dependências não verificáveis; (e) as pendências.
  Relate falhas de teste ou do verificador com fidelidade.

## Fatos normativos fáceis de errar
- xApp ID: string **UUID v4** que identifica a **instância** do xApp, atribuída pela plataforma no registro
  (9.4.1).
- Uma Near-RT RIC conecta-se a **uma única** Non-RT RIC (5.2).
- O xApp fala com a plataforma **só via Near-RT RIC APIs** e precisa **descobrir** as APIs que consome e
  **registrar** as que produz.
- Merge de assinaturas idênticas é obrigatório (REQ-Platform-Generic-008). No Delete com vários xApps
  associados, remova o xApp da lista de distribuição sem enviar RIC Subscription Delete ao E2 Node.
- E2 Guidance é **opcional** para o xApp (passo O), mas a plataforma que o oferece deve cumprir 9.3.3.1
  integralmente. A conflict mitigation antes de aceitar um E2 Control é passo (M) da plataforma (9.3.2.4-S3).
- E2 Termination decodifica ASN.1 **apenas o suficiente** para determinar o tipo de mensagem.
- APIs devem suportar laços de controle de 10 ms a 1 s (REQ-API-Generic-002) e várias linguagens
  (REQ-API-Generic-008).
- Faults: cada xApp mantém a lista de faults ativos (9.4.11).
- E2NodeInfo é apagado após "Disconnected" + tempo de limpeza (9.5.9.3). O xApp reage aos estados
  Connected/Reset/Disconnected (Tabela 9.5.9.1-2).
- Segurança é **normativa** (SRCS + SPS), não opcional: mTLS + OAuth 2.0 Client Credentials (JWT assinado,
  escopos, `expires_in`; 401/403) em REST/gRPC; IPsec/IKEv2 para APIs críticas em tempo sobre SCTP e para E2;
  TLS 1.2/1.3 apenas; xApp ID UUID v4 no SAN como `urn:uuid:`; autorização de Guidance, Subscription e Control
  (SEC-CTL-NEAR-RT-3C); validação e limite de taxa de A1, E2, Y1 e dados de xApps, com log (8/15/17/18).
- O RICARCH diz que a plataforma **pode** ser RA (9.4.1); a SRCS **exige** o xApp ID no certificado emitido
  pela PKI do operador (SEC-CTL-NEAR-RT-12). Vale o mais restritivo.
- O xApp, como Solution Provider, assina o pacote e cada artefato, entrega SBOM assinado (SPDX, CycloneDX ou
  SWID) e descriptor com security groups.

## Manutenção
Nova versão das specs: rode `extract_specs.py` e `build_requirements.py` (comandos em `spec-map.md`), revise
o catálogo gerado (novos REQ-*, VOIDs, atores) e atualize os nomes de versão neste arquivo e em `spec-map.md`.
