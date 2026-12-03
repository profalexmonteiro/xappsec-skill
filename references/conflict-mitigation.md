# Conflict Mitigation (ConMit) na Near-RT RIC

Três camadas, nesta ordem de autoridade:
1. **Normativo (RICARCH TS + WG11 SRCS):** cl. 6.2.3, REQ-Platform-Generic-006, REQ-API-Generic-010,
   procedimentos 9.3.3.x e pontos de integração em 9.3.2.1/9.3.2.4/9.3.2.7; segurança da SRCS:
   SEC-CTL-NEAR-RT-3C e -18, REQ-SEC-NEAR-RT-3, REQ-SEC-API-*. **Obrigatório.**
2. **Informativo (RICARCH Anexo A):** tipos de conflito e abordagens.
3. **Não normativo (TR ConMit R004 v01.00; Security TR KI#3/Sol#11):** soluções #1–#7 de detecção, #1 de
   resolução e #1 de prevenção. **Catálogo de melhorias.** O próprio TR (cl. 8) diz que o RICARCH e as APIs
   "only partially support" essas soluções.

Escopo atual (TR cl. 4.3): apenas conflitos de ações de xApps sobre **E2**. A1/O1 estão fora de escopo.
Estender a A1/O1 é melhoria e deve ser rotulado como tal.

---

## 1. Obrigatório (normativo)

**Plataforma**
- REQ-Platform-Generic-006: suportar a mitigação de conflitos E2 entre xApps.
- REQ-API-Generic-010: as Near-RT RIC APIs devem suportar a mitigação de conflitos E2 entre xApps.
- 6.2.3: detectar e resolver requisições sobrepostas ou conflitantes de múltiplos xApps.
- Serviço **produzido pela plataforma:** E2 Guidance service: E2 Guidance (Req/Resp, 9.3.3.1) e E2 Guidance
  Modification (Notify, 9.3.3.5).
- Serviço **produzido por xApps** e consumido pela plataforma: E2 Conflict Mitigation Support service:
  CM Processing (Req/Resp), CM Information (Req/Resp), Conflict Avoidance Negotiation (Req/Resp),
  Negotiation Indication (Notify) (9.3.3.6.x).

**9.3.3.1 E2 Guidance (iniciado pelo xApp)**. Pré-condições: o xApp está autorizado a pedir guidance e tem xApp ID.
- S1 (M, xApp): E2 Guidance Request.
- S2 (M, plat.): processa e coleta informação.
- [ALT] S3 (M): suporte de helper/xApps conflitantes → 9.3.3.6.1
- [ELSE] S4 (M): prevenção por negociação iterativa → 9.3.3.6.2
- [ELSE] S5 (M): toda a mitigação feita internamente pela plataforma
- S6 (O): guidance para processos internos. S7 (O): guidance a outros xApps conflitantes (via 9.3.3.5)
- S8 (M, plat.): E2 Guidance response ao xApp solicitante.
  → Uma implementação escolhe **pelo menos um** ramo S3/S4/S5 e marca os outros com `ORAN-NA:`.

**9.3.3.5 E2 Guidance modification (iniciado pela plataforma, sem pedido do xApp).** Gatilhos: mensagem de
xApp (ex.: Subscription/Control), interface externa ou processo interno (ex.: Subscription Management).
- S1 (M): processa o evento e decide se há necessidade de mitigação. [ALT] S2/S3/S4 como acima.
- S5 (O): E2 Guidance modification ao xApp afetado. S6 (O): uso interno.

**9.3.3.6.1 CM Processing and Information**
- S1 (M): detecta potencial conflito. S2 (M): identifica xApps potencialmente conflitantes e dispara
  detecção, prevenção ou resolução.
- S3–S5 (O): CM Information request/response com os xApps conflitantes.
- [ALT] helper xApp: S6 (M) Processing request ao helper; S7A (O) helper coleta dados extras (dependências
  parâmetro↔KPI na plataforma, KPIs do E2 Node); S7B (M) processa; S8 (M) Processing response.
- [ELSE] S9 (M): a plataforma faz o processamento E2SM.
- S10 (M): a plataforma gera o resultado (detecção, prevenção ou resolução).

**9.3.3.6.2 Conflict Avoidance Negotiation**. Pré-condição: a plataforma define o máximo de ofertas **#M**.
- S1 (M): preparar. S2A-2B (M): request aos xApps identificados (pode conter as sobreposições E2SM e a lista
  de xApps com os endereços para comunicação).
- Loop enquanto não há acordo **E** ofertas < #M:
  - Opção 1, direta (xApp↔xApp): S3A–S3D (M).
  - Opção 2, indireta (via plataforma): S3E–S3J (M); a plataforma **encaminha** as ofertas (S3F, S3I).
- S4A-B (M, xApps): response com o resultado. **RICARCH-9.3.3.6.2-SHALL1:** responder sucesso/falha com
  os acordos.
- S5A (M): a plataforma compila o acordo (ex.: subconjunto **mutuamente exclusivo** dos serviços de RAN
  Function do E2 Node para cada xApp). S5B (O): registrar o acordo (ex.: "negotiation key").

**Integração com procedimentos E2**
- 9.3.2.1 E2 Subscription e 9.3.2.7 Modification: S1 (O) xApp pode pedir Guidance; S3 (M) a plataforma
  aceita ou rejeita **após processamento de conflitos opcional**.
- 9.3.2.4 E2 Control: S1 (O) Guidance; S3 (M) aceita ou rejeita **após conflict mitigation**. A rejeição
  usa `E2 Control response (Reject with Cause)`.
- Assunção comum: a plataforma tem informação suficiente para detectar conflito potencial e decidir a
  mitigação ótima. Isso exige **registro histórico** das requisições Subscription/Control/Guidance por
  (E2 Node ID, RAN Function ID, RIC Action Type, xApp ID).

**Segurança obrigatória (SRCS):**
- **SEC-CTL-NEAR-RT-3C**: a plataforma garante que **só xApps autorizados obtêm guidance** da Conflict
  Mitigation; E2 Subscription só de xApps autorizados a assinar **e a pedir guidance**; E2 Control só de
  xApps autorizados no escopo (lista de E2 Nodes, RAN Function). Implemente como escopos OAuth (ex.:
  `e2-guidance`, `e2-control:<ranFunction>`) verificados antes de 9.3.3.1-S2 e 9.3.2.4-S3.
- **SEC-CTL-NEAR-RT-18**: validar valores e taxa de tudo que o xApp envia por E2 related APIs
  (Subscription, Control, **Guidance**), com log de segurança em cada falha, **antes** da detecção de
  conflitos. Um xApp malicioso não pode envenenar o registro de intenções.
- **REQ-SEC-NEAR-RT-3 / SEC-CTL-NEAR-RT-1/3/6**: mTLS + OAuth nas APIs de ConMit (inclusive CM Support e
  negociação, porque são Near-RT RIC APIs produzidas por xApps); REQ-SEC-API-* nos endpoints que o xApp
  expõe (CM Information/Processing, Negotiation).
- Logs: rejeições e guidance negados por autorização entram como eventos de segurança
  (REQ-SEC-SLM-AAI-EVT-5, REQ-SEC-API-15).

**Do lado do xApp (obrigatório se usar ConMit):** tratar `Reject with Cause` vindo de mitigação; aceitar
Guidance modification assíncrona; se anunciar suporte a CM Information/Processing/Negotiation, responder
conforme 9.3.3.6.x.

---

## 2. Tipos de conflito (TR 4.2.1 / RICARCH Anexo A)

| Tipo | Observável? | Exemplo | Abordagem típica (Anexo A) |
|---|---|---|---|
| **Direto** | sim | 2 xApps definem valores diferentes do mesmo parâmetro; nova ação contradiz a configuração vigente; soma de recursos excede a capacidade | coordenação **pré-ação** (decidir se aplica e em que ordem) |
| **Indireto** | não diretamente, mas há dependência observável | parâmetros diferentes com o mesmo efeito (ex.: tilt de antena vs. offsets de medição sobre fronteiras de handover) | verificação **pós-ação** (observar métricas e corrigir, ex.: rollback) |
| **Implícito** | não, e a dependência não é óbvia | proteger throughput GBR degrada non-GBR ou a cell throughput | difícil; separar parâmetros por projeto ou adotar abordagem genérica (ML/RL, utilidades) |

Framework: **Detecção** (potencial e real; direta, indireta e implícita) → **Resolução** (além de
habilitar ou desabilitar xApps) → **Prevenção** (guidance para evitar conflitos futuros).

---

## 3. Catálogo de melhorias (TR ConMit, não normativo)

Cada uma se encaixa nos ramos normativos acima, sem alterá-los.

| ID TR | Solução | Pré/Pós | Nível | Encaixe normativo |
|---|---|---|---|---|
| Det #1 (5.2.1) | Detecção de conflito **potencial** comparando {E2 Node ID, RAN Function ID, RIC Action Type}; conflito quando a mesma Action Type (sobretudo POLICY, ou CONTROL) atinge a mesma RAN Function do mesmo E2 Node já usada por outro xApp | pré | E2AP | 9.3.2.1-S3 / 9.3.2.4-S3 / 9.3.3.1-S5 |
| Det #2 (5.2.2) | #1 + a plataforma inspeciona o E2SM (ex.: E2SM-RC POLICY com mesmo Style e Action ID) | pré | E2SM pela plataforma | 9.3.3.6.1-S9 |
| Det #3 (5.2.3) | #1 + a plataforma pede aos xApps a análise E2SM (protege a lógica de negócio) | pré | E2SM pelo xApp | 9.3.3.6.1-S3..S5 |
| Det #4 (5.2.4) | Pós-ação: xApps informam KPIs a monitorar (+ valores mínimos aceitáveis e parâmetros, opcionais); "conflict context" (E2 Node, RAN Function, KPIs); a plataforma ou um helper assina o E2 Node e analisa (ex.: ML) as oscilações e degradações | pós | E2SM | 9.3.3.6.1 (helper S6–S8) + 9.3.3.5 |
| Det #5 (5.2.5) | **Informação de dependência de parâmetros** (tabela ou grafo parâmetro→impacto no sistema), configurada via O1; parâmetros distintos com impacto comum → conflito **indireto** | pré | E2SM | 9.3.3.6.1 |
| Det #6 (5.2.6) | Igual ao #5, mapeando parâmetro→KPIs; KPIs em comum → conflito **implícito potencial** | pré | E2SM | 9.3.3.6.1 |
| Det #7 (5.2.7) | #6 + modelo preditivo (AI/ML ou digital twin) do impacto em KPIs; declara conflito real quando as direções de impacto se opõem | pré | E2SM + ML | 9.3.3.6.1 + AI/ML 9.7 |
| Res #1 (6.2.1) | Conflito direto de parâmetro: xApps enviam preferência e a plataforma ou um helper calcula um **valor comum**. Método 1: média `(p1+p2)/2` (simples, não ótimo). Método 2: xApps enviam **funções de utilidade** em [0,1] e escolhe-se o valor que **maximiza o produto** (Nash Social Welfare); utilidades revelam interesses, não a lógica de negócio | pré/pós | E2SM | 9.3.3.6.1 (CM Information = preferências) |
| Prev #1 (7.2.1) | Negociação entre xApps de uma **partição mutuamente exclusiva** dos serviços E2SM do E2 Node; "Negotiation Key" reutilizada em Guidance/Subscription/Control futuros; a plataforma pode pedir a um xApp que valide se outro cumpre o acordo | pré | E2SM | 9.3.3.6.2 |
| Sec Sol#11 | Tornar E2 Guidance (hoje opcional) **padrão na primeira E2 Subscription após o registro** do xApp | pré | E2AP | 9.3.2.1-S1 (O→adotado) |

Sequência recomendada (TR 8.3.2 NOTE): detecção → prevenção (negociação) → em caso de falha, resolução pela
plataforma (valor comum).

**Questões em aberto apontadas pelo TR (7.1.1.1), boas para melhorias e para pesquisa:**
- conteúdo das mensagens de E2 Guidance (estender a API?);
- evitar uso excessivo ou desnecessário de Guidance (rate limit, cache de acordos e chaves);
- tratar falhas de resolução;
- segurança e privacidade do xApp durante o Guidance (não expor a lógica de negócio);
- manter e fazer cumprir acordos anteriores;
- eventos internos ou externos que disparam Guidance.

---

## 4. Diretrizes de implementação

1. **Registro de intenções**: armazene toda requisição Subscription/Control/Guidance com {xApp ID, E2 Node
   ID, RAN Function ID, RIC Action Type, (opcional) E2SM style/action/parâmetros, timestamp, alvo (célula,
   UE...), duração de validade}. É a base de Det #1–#3 e do histórico citado em 5.1.1.3 ("xApps tendem a
   repetir comportamento").
2. **Pipeline plugável**: `Detector` (E2AP → E2SM → dependência → preditivo), `Resolver` (média, Nash,
   prioridade), `AvoidanceNegotiator`. Cada estratégia declara o ramo normativo que realiza.
3. **Decisão explicável**: toda rejeição ou guidance carrega `Cause` e evidência (quais xApps e recursos
   conflitam), sem expor a lógica de negócio de outro xApp.
4. **Orçamento de latência**: a mitigação está no caminho de Control (9.3.2.4-S3). Respeite o laço de
   10 ms–1 s (REQ-API-Generic-002); estratégias caras (ML ou digital twin) ficam assíncronas, com timeout e
   fallback determinístico.
5. **Limite #M e timeouts** na negociação; guarde os acordos com chave e expiração.
6. **Segurança** (normativo, ver §1): autorização de Guidance, Subscription e Control (SEC-CTL-NEAR-RT-3C), validação
   de entrada vinda de xApps (SEC-CTL-NEAR-RT-18), mTLS + OAuth em toda API de ConMit, inclusive
   xApp↔xApp na negociação direta (SEC-CTL-API-01/02/04). Melhoria: prefira a negociação **indireta** (via
   plataforma) quando a confiança entre vendors for baixa, porque a plataforma aplica autorização e validação
   em um único ponto e evita expor endereços de xApps (RICARCH 9.3.3.6.2-S2 permite enviar a lista de
   endereços). Justifique a escolha.
7. **Testes obrigatórios**: cada ramo ALT implementado; rejeição com causa; expiração do timer E2AP;
   negociação que esgota #M; xApp que não responde; conflito direto entre 2 e entre N xApps; **Guidance
   negado a xApp sem escopo**; **payload inválido ou acima da taxa rejeitado e logado**
   (TC_E2API_INPUT_VALIDATION_ERR_HANDL_NEAR_RT_RIC_XAPP, STS 7.6.4).
