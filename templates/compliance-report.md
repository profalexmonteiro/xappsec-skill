# Relatorio de Conformidade O-RAN: <nome do artefato>

> Gerado com a skill `xappsec-skill`. Base normativa: O-RAN.WG3.TS.RICARCH-R005-v09.00,
> O-RAN.WG11.TS.SRCS.0-R005-v16.00, O-RAN.WG11.TS.SecProtSpec.0-R005-v16.00, O-RAN.WG11.TS.STS-R005-v14.00.
> Informativos: TRs WG3 ConMit R004 v01.00, WG11 Security Near-RT RIC/xApps R005 v07.00, Threat Modeling
> R005 v10.00, SCM R005 v03.00.

## 1. Identificação
- Tipo: xApp | helper xApp (ConMit) | componente funcional `<nome>` (RICARCH cl. 6.2.x)
- Perfil do verificador: `--profile ...`
- Procedimentos RICARCH utilizados (cl. 9): 9.x.x, ...
- Serviços produzidos (cl. 6A): ...  | consumidos: ...
- Abordagem de API (cl. 7.1): Network API (<protocolo/encoding>) | SDK (<vendor>), com justificativa
- Features condicionais declaradas: aiml | ipsec | netconf | file-transfer | password-auth | cmpv2 | ...

## 2. Requisitos obrigatórios (classe A)
Resumo do `trace_check.py` (anexe o relatório completo em `compliance/trace-report.md`):

| Fonte | Total aplicável | Implementados e testados | Sem teste | Faltando | N/A justificado |
|---|---|---|---|---|---|
| RICARCH | | | | | |
| SRCS | | | | | |
| SPS | | | | | |

Casos de teste da STS reproduzidos (TC_* → arquivo de teste → resultado):

| TC | Requisito(s) | Teste | Resultado |
|---|---|---|---|

Ramos [ALT] escolhidos:

| Procedimento | Ramo implementado | Ramos N/A | Justificativa |
|---|---|---|---|

**Desvios de requisitos obrigatórios: NENHUM.** Se houver algum, liste-o aqui com o motivo. Um desvio
torna o artefato **não conforme** e o rótulo deve dizer isso.

## 3. Dependências normativas externas não verificáveis
| Spec | Por que é necessária | Tratamento no código |
|---|---|---|
| E2AP / E2SM-<x> | ... | adaptador `<arquivo>`; codec fornecido por <lib/vendor> |
| A1AP / A1TD (PolicyTypeObject) | schema para validar policies (SEC-CTL-NEAR-RT-8) | ... |
| 3GPP TS 33.210 / 33.310 | perfis TLS/IPsec/certificado da SPS | biblioteca e configuração usadas |

## 4. Segurança
Controles normativos (SRCS/SPS) estão na seção 2. Aqui, apenas os itens informativos de TR (classe B):

| ID | Aplicado? | Onde | Observação |
|---|---|---|---|
| SEC-BL-05 / 09 / 10 / 11 | sim/não (motivo) | | |

Requisitos "xapp/platform" atendidos por outro elemento (ORAN-NA), com justificativa:

| ID | Atendido por | Justificativa |
|---|---|---|

Ameaças mitigadas (Threat Model TR): T-xApp-.., T-NEAR-RT-.., ...

## 5. Decisões de implementação (spec silente)
| Tema | Decisão | Alternativas | Motivo |
|---|---|---|---|
| Transporte/encoding da API | | | |
| Persistência / SDL backend | | | |

## 6. Melhorias propostas/implementadas (classe C/D, não normativas)
| # | Melhoria | Fonte (TR/cláusula ou "proposta própria") | Encaixe normativo (ramo/passo) | Status | Pode ser desativada? |
|---|---|---|---|---|---|

Confirmação: nenhuma melhoria altera ou contradiz um requisito obrigatório.

## 7. Testes
- Comando: `...`
- Cobertura de ramos de falha (Reject/Failure with Cause, expiração do timer E2AP, autorização negada): ...

## 8. Pendências e riscos
- ...
