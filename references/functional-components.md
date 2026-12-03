# Componentes funcionais da Near-RT RIC e o xApp (RICARCH v09.00 + WG11 SRCS v16)

Para cada artefato: responsabilidades (cl. 6.x), requisitos obrigatórios, serviços (cl. 6A),
procedimentos (cl. 9) e obrigações de segurança da SRCS/SPS (detalhes em `security-requirements.md`). IDs exatos e texto literal: `requirements-catalog.md`. Perfil do
`trace_check.py` entre parênteses.

Regra de ouro: o RICARCH define **o quê** (funções, mensagens, IEs, sequência, passos M/O).
**Como** (linguagem, transporte, encoding, banco, broker) é decisão de implementação. Registre cada
decisão no relatório de conformidade como "Decisão de implementação (spec silente)".

---

## xApp (`--profile xapp`)

**Definição (6.3):** aplicação hospedada que colabora com a plataforma em casos de uso específicos; pode
usar zero, um ou mais E2SMs; pode colaborar na mitigação de conflitos E2. O LCM do xApp é feito pelo SMO e
pela O-Cloud, não pela Near-RT RIC.

**Obrigatórios sempre aplicáveis:**
- REQ-xApp-API-001: comunicar com a plataforma **somente** via Near-RT RIC APIs. Nada de acesso direto a
  banco, SCTP ou E2 Node.
- REQ-xApp-API-002: registrar as APIs que **produz** (9.6.3.1 API Registration).
- REQ-xApp-API-003: descobrir as APIs que **consome** (9.6.1 API Discovery). Não fixar endpoints no código
  além do endpoint de Enablement pré-configurado.
- REQ-xApp-E2Related-002: usar os IEs de E2SM via Near-RT RIC APIs.
- REQ-xApp-Generic-002: fornecer logging, tracing e métricas à Near-RT RIC.
- REQ-xApp-Management-001: ser configurável por configuração recebida via O1 (através da plataforma,
  9.4.4/9.4.5 → responder Configuration Response).
- REQ-xApp-Management-002: se suportar vários tipos de A1 policy, expor opções de configuração para ativar
  o tratamento de cada tipo individualmente.
- RICARCH-6.3-SHALL1: no registro, informar OAM e informação de controle (9.4.1: nome, vendor, versão,
  YANG schemas, faults, métricas, portas, comandos suportados como health check e aliveness probe).
- RICARCH-9.4.11-SHALL1: manter a lista de faults ativos (responder a Fault Supervision Control).
- RICARCH-9.3.3.6.2-SHALL1: se participar de Conflict Avoidance Negotiation, responder sucesso/falha
  com os acordos após acordo ou após M tentativas.

**Segurança obrigatória do xApp (SRCS/SPS):**
- Registro seguro (SRCS 5.1.3.2.5): consumir o provisionamento (endereço da plataforma, Root CA,
  credencial inicial), abrir TLS validando o servidor, **gerar o par de chaves e o CSR**, enviar
  credencial + CSR, guardar o xApp ID (UUID v4) e o certificado com `urn:uuid:<xApp ID>` no SAN
  (SEC-CTL-NEAR-RT-12/14). A chave privada nunca sai do xApp.
- APIs: **mTLS** (SEC-CTL-NEAR-RT-1, REQ-SEC-NEAR-RT-3), **OAuth 2.0 client** com Client Credentials e
  token Bearer (SEC-CTL-NEAR-RT-3, SEC-CTL-API-04, SPS 4.7), **TLS** 1.2/1.3 (SEC-CTL-NEAR-RT-6, SPS 4.2); APIs
  E2-related sobre SCTP: IPsec (SEC-CTL-NEAR-RT-2/7, feature `ipsec`) quando o transporte for esse.
- Menor privilégio: só as permissões necessárias (SEC-CTL-NEAR-RT-3B).
- As APIs que o xApp **produz** (A1 Policy, CM Support, Shared Data, Training, Configuration) seguem
  REQ-SEC-API-1..15 e SEC-CTL-API-01/02/05: resource server OAuth, default-deny, validação por schema,
  limites, log de falhas, contadores por API (REQ-SEC-CSM-COUNTER-API-ATT-1/2).
- Logs de segurança dos próprios eventos (REQ-SEC-SLM-1/FMT/FLD/APP-EVT/DAT-EVT/AAI-EVT/GSE).
- Pacote: assinado por artefato, SBOM assinado, descriptor com security groups, Change Log
  (REQ-SEC-ALM-PKG-*, REQ-SBOM-*, REQ-SEC-LCM-SD-1/2); certificados renovados antes de expirar (REQ-SEC-CMF-ANYNF-*).
- Se usar AI/ML: REQ-SEC-AIML-* (feature `aiml`), incluindo modelo assinado (AIML-30) e dados só de fontes
  verificadas e sanitizados (AIML-4/13).

**Procedimentos (passos M do ator xApp quando o xApp usa o procedimento):**

| Necessidade | Procedimento | Passos do xApp |
|---|---|---|
| Registro / desregistro | 9.4.1 / 9.4.2 | S1 (request com info de gestão); tratar resposta de falha com causa |
| Descobrir/registrar APIs | 9.6.1 / 9.6.3.x / 9.6.2.x | request com identidade do xApp |
| Receber A1 policy | 9.2.2.1–9.2.2.4 | responder SETUP/UPDATE/DELETE/QUERY RESULT |
| Reportar status de A1 policy | 9.2.2.5 | A1 POLICY STATUS UPDATE |
| Consumir A1-EI | 9.2.3.x | QUERY/SUBSCRIPTION SETUP/UPDATE/DELETE request; tratar falhas com motivo |
| Dados E2 (REPORT/INSERT/POLICY) | 9.3.2.1, 9.3.2.2, 9.3.2.7, 9.3.2.5 | request por E2 Node; tratar Reject/Failure with Cause |
| Receber indicações E2 | 9.3.2.3 | consumir E2 Indication; (O) reportar erro |
| Exclusão iniciada pelo E2 Node | 9.3.2.2A | (O) aceitar/recusar Delete Query; tratar Delete Notification |
| Controle E2 | 9.3.2.4 | (O) E2 Guidance antes; Control request; tratar Reject/Failure/timeout |
| Consulta E2 | 9.3.2.6 | Query request |
| Conflict Mitigation | 9.3.3.1, 9.3.3.5, 9.3.3.6.x | Guidance request; aceitar Guidance modification; responder CM Information; negociação |
| Gestão O1 via plataforma | 9.4.4–9.4.14 | Configuration Response, fault notification, lista de faults, file ready, streaming PM, PM response |
| SDL | 9.5.3–9.5.7 | Fetch/Subscribe/Store/Modify/Subscribe-Push requests |
| Compartilhar dados (produtor) | 9.5.7A, 9.5.7B | gerar dados; **verificar autorização do consumidor**; guardar registro de assinatura; push; delete |
| AI/ML na plataforma | 9.7.1–9.7.4 | requests de job/pipeline/inferência/modelo |
| Treinar modelo (produtor) | 9.7.5 | responder Training Job Setup/Delete/Query/Request |

**Estados de E2 Node (9.5.9, Tabela 9.5.9.1-2), comportamento esperado do xApp:**
- Connected → descobrir E2 Node no E2NodeList, obter E2NodeInfo e só então iniciar E2 Related APIs.
- Reset → apagar registros internos de procedimentos E2 em andamento e monitorar o estado.
- Disconnected → apagar registros de procedimentos E2 em andamento **e** do E2 Node ID.

**Workflow de referência (Anexo B, informativo):** registro → configuração → descoberta/registro de APIs →
E2NodeList/E2NodeInfo via SDL → atribuição de A1 policy → coleta de dados → AI/ML → mitigação de conflitos e
controle → compartilhamento de dados → PM/FM.

**Arquitetura sugerida (melhoria, não normativa):**
```
xapp/
  registration/      # 9.4.1/9.4.2: cliente de registro, guarda xApp ID (UUID v4) e certificado
  enablement/        # 9.6.x: discovery, API registration, event subscription
  e2/                # 9.3.2.x: subscription manager local, indication handler, control, query
  conflict/          # 9.3.3.x: guidance client, CM information responder, negotiation agent
  a1/                # 9.2.x: policy handler por tipo (ativável via config), status update, EI
  sdl/               # 9.5.x: E2NodeList/E2NodeInfo, store/fetch, shared data producer
  mgmt/              # 9.4.4-9.4.14: config apply, faults ativos, PM, file ready, streaming
  observability/     # REQ-xApp-Generic-002: logs (formato comum), traces, métricas
  security/          # registro seguro (CSR, xApp ID), mTLS, OAuth2 client/resource server,
                     # validação de entrada, rate limit, log de segurança, contadores de API
  logic/             # lógica de negócio, isolada das APIs (testável sem RIC)
  transport/         # adaptador da Near-RT RIC API (Network API ou SDK do vendor)
```
A lógica de negócio depende de **interfaces** (ports) e não do transporte, porque o encoding da API não
está fixado pelo RICARCH (cl. 7.1).

---

## Database e SDL (`component:database-sdl`), cl. 6.2.1
- **UE-NIB:** lista de UEs e dados associados; correlação das identidades de UE dos E2 Nodes conectados.
- **R-NIB:** configurações e informação near-real-time dos E2 Nodes conectados e seus mapeamentos.
- **SDL:** serviços para xApps (assinar notificações; ler, gravar, modificar). Acesso só por xApps **autorizados**.
- Obrigatórios: REQ-Platform-Generic-001 (expor RAN info atual, histórico e configs de E2 Nodes, Cells,
  Bearers, Flows, UEs e mapeamentos); REQ-API-Generic-003 (APIs desacopladas da implementação; SDL como
  overlay do banco).
- Serviço: SDL Information service (Fetch, Subscription, Update Notify, Push, Store, Modify), 9.5.3–9.5.7.
- Estruturas: E2NodeList (E2 Node ID, State ∈ {Connected, Reset, Disconnected}) e E2NodeInfo (E2 Node ID,
  component configuration list, RAN Function list). Atualizar conforme Tabela 9.5.9.1-1 (E2 Setup,
  Reset, RIC Service Update, E2 Node Configuration Update, E2 Removal, link failure).
- RICARCH-9.5.9.3-SHALL1: apagar E2NodeInfo após o estado "Disconnected" e tempo suficiente para a limpeza dos xApps.
- Casos de uso 9.5.8: Subscribe/Update-Notify e Subscribe/Push para E2NodeInfo/E2NodeList; exposição de RAI (Y1).
- Segurança (SRCS): REQ-SEC-NEAR-RT-1/2/2A/12 (authN/authZ e menor privilégio no acesso a dados;
  BD com confidencialidade e integridade; dados protegidos em repouso, uso e trânsito); SEC-CTL-NEAR-RT-3C (SDL só
  após registro e autorização); SEC-CTL-NEAR-RT-19/20 (capacidades da O-Cloud); logs de acesso a dados
  (REQ-SEC-SLM-DAT-EVT-5/7/8).

## xApp Subscription Management (`component:subscription-management`), cl. 6.2.2
- Gerenciar assinaturas de xApps para E2 Nodes; **aplicar autorização** de políticas de acesso;
  **fundir assinaturas idênticas** (REQ-Platform-Generic-008); auditar assinaturas e corrigir.
- REQ-API-Generic-009: assinatura conforme políticas do operador; o xApp pode ficar restrito a um
  subconjunto de E2 Nodes, e a plataforma roteia só para esse subconjunto.
- Procedimentos: 9.3.2.1, 9.3.2.2, 9.3.2.2A, 9.3.2.5, 9.3.2.7. Ponto central: registros de assinatura
  com **lista de distribuição** por (E2 Node ID, RIC Request ID, Action ID); xApp removido da lista em vez
  de enviar Delete ao E2 Node quando há outros xApps associados.
- Integração obrigatória com Conflict Mitigation no passo "after (optional) conflict mitigation
  processing, accepts or rejects" (9.3.2.1-S3, 9.3.2.7-S3).
- Tratar os três desfechos do E2AP: sucesso, falha com causa, **expiração do timer E2AP**.
- Segurança (SRCS): **SEC-CTL-NEAR-RT-3C** (autorizar E2 Subscription conforme a política do operador e
  o subconjunto de E2 Nodes; lista de xApps permitidos) e **SEC-CTL-NEAR-RT-18** (validar valores e taxa dos
  dados recebidos do xApp; logar falhas).

## Conflict Mitigation (`component:conflict-mitigation`), cl. 6.2.3
Ver `conflict-mitigation.md` (referência dedicada).

## Messaging Infrastructure (`component:messaging-infrastructure`), cl. 6.2.4
- REQ-Platform-Generic-003. Entrega de baixa latência entre endpoints internos.
- Endpoints: registro, descoberta, remoção. Modos: ponto a ponto e publish/subscribe (ex.: E2
  Termination → vários xApps). Roteamento por informação de rota. **Robustez:** não perder dados em
  queda/reinício do broker; liberar mensagens desatualizadas.
- REQ-API-Generic-002: suportar laços de controle de **10 ms a 1 s**, o que exige orçamento de latência medido em teste.
- Segurança: o transporte interno também é "Near-RT RIC API", portanto mTLS (gRPC/REST) ou IPsec (SCTP)
  (SEC-CTL-NEAR-RT-1/2/6/7). Meça o custo de TLS no orçamento de latência.

## Security (`component:security`), cl. 6.2.5
- Objetivo: impedir que xApps maliciosos abusem de informação da rede (ex.: exportar para sistemas externos)
  ou de capacidades de controle da RAN.
- REQ-Platform-Generic-005: cumprir a WG11 **SRCS [22]**, agora disponível e incorporada ao catálogo
  (REQ-SEC-*, SEC-CTL-*), mais os perfis da SPS. Ver `security-requirements.md`.
- Funções típicas: RA da PKI do operador (POP, xApp ID no SAN, CMPv2 se aplicável), Authorization Server
  OAuth 2.0 (ou integração com o do operador; SPS 4.7.2.3.1), enforcement de autorização nas APIs (3A/3C),
  infraestrutura de logs por xApp (REQ-SEC-SLM-TESS-4…), contadores por API, revogação de credenciais no
  desligamento do xApp (REQ-SEC-ALM-DECOM-3).

## Management (`component:management`), cl. 6.2.6
- FM (Fault Supervision MnS via O1), CM (Provisioning MnS via O1), Logging (formato comum; logs de
  auditoria, métricas, erro e debug), Tracing (por transação/workflow), Metrics (por xApp, publicados a
  consumidores autorizados).
- REQ-Platform-Management-001..012 e REQ-API-Management-001..011: alarmes ativos, PM por xApp,
  Administrative State por xApp, ler config, notificar mudança de config e criação/remoção/modificação de
  MOI, file ready, assinaturas de PM streaming, configurar PM do xApp, transferência de arquivo.
- Registro de xApp (9.4.1, lado plataforma): autenticar; validar capacidade; **atribuir xApp ID como
  string UUID v4 (RICARCH-9.4.1-SHALL1/2, SEC-CTL-NEAR-RT-13, REQ-SEC-XAPP-4)**; validar a credencial inicial,
  provar a posse da chave (POP) e obter da CA o certificado com `urn:uuid:<xApp ID>` no SAN
  (SRCS 5.1.3.2.5, SRCS-5.1.3.2.5-SHALL1, SEC-CTL-NEAR-RT-12/14, REQ-SEC-XAPP-3). No RICARCH o papel de RA é
  "may"; na SRCS, embutir o xApp ID no certificado é **shall**. Criar o MOI; a resposta inclui xApp ID,
  mecanismos de authN/authZ e certificado (SRCS-5.1.3.2.5-SHALL2); (O) Notify MOI Creation ao SMO.
- Procedimentos 9.4.4–9.4.14.

## Interface Termination, cl. 6.2.7
- **E2 Termination** (`component:e2-termination`): terminar SCTP de cada E2 Node; rotear mensagens dos
  xApps; decodificar ASN.1 **apenas o suficiente** para identificar o tipo de mensagem; tratar mensagens de
  conectividade; responder E2 Setup; notificar xApps das RAN functions (E2 Setup/RIC Service Update);
  notificar o E2 Node das funções aceitas. REQ-API-E2Related-001/002. Procedimentos 9.3.2.3/4/6. Depende de
  E2AP [3] (ausente). Segurança: **IPsec** no E2 (REQ-SEC-E2-1, SEC-CTL-E2-1, SPS 4.5); detectar ataques de
  conteúdo (REQ-SEC-NEAR-RT-9); **validar valores e taxa, e logar falhas** (SEC-CTL-NEAR-RT-17); E2 Control só de
  xApps autorizados no escopo (SEC-CTL-NEAR-RT-3C).
- **A1 Termination** (`component:a1-termination`): API genérica para A1 [8][9]; enviar policy ao(s)
  xApp(s) adequados com base na lista de candidatos do xApp Repository. REQ-Platform-Generic-010/011.
  Procedimentos 9.2.x. Atenção à NOTE de 9.2.2.1/9.2.2.2: create e update usam o **mesmo HTTP PUT**; a
  plataforma deve verificar se a policy já existe para decidir entre Setup e Update. Segurança: mTLS e TLS
  (SEC-CTL-NEAR-RT-2A/8A, SEC-CTL-A1-1/2), **OAuth resource server para A1-P e client para A1-EI**
  (SEC-CTL-NEAR-RT-4/5), **validar a policy contra o schema, valores e taxa, e logar falhas**
  (SEC-CTL-NEAR-RT-8), resistir a DDoS (REQ-SEC-NEAR-RT-6/7).
- **O1 Termination** (`component:o1-termination`): RICARCH-6.2.7.3-SHALL1 (comunicar com SMO via O1);
  expor Provisioning, FM, PM (bulk e real-time), File management e communication surveillance MnS; traduzir
  O1 para APIs internas. Depende de [4][5]. Segurança: TLS e mTLS (SEC-CTL-O1-1/2), NACM com
  default-deny e grupos pré-definidos (REQ-NAC-FUN-*, feature `netconf`), **FTPES** (SEC-CTL-O1-7).
- **Y1 Termination** (`component:y1-termination`): expor RAN analytics information (RAI) a consumidores
  Y1 (9.5.8.3). Segurança: REQ-SEC-Y1-1..6, SEC-CTL-Y1-1..3, SEC-CTL-NEAR-RT-9/10/11/15/16 (mTLS, OAuth resource
  server, TLS com anti-replay, ocultar topologia, validação de valores e taxa, log de cada falha).

## API Enablement (`component:api-enablement`), cl. 6.2.8
- Repositório/registry de APIs; descoberta; **autenticação de xApps** para uso das APIs; assinatura e
  notificação de eventos de API; evitar incompatibilidades entre xApps e serviços.
- NOTE: diferentes níveis de confiança por xApp (3rd party vs RIC-owned).
- REQ-Platform-API-001/002, REQ-API-Generic-004/005/**006 (restringir descoberta por política)**.
- 9.6.1: verificar identidade, buscar, **aplicar política de descoberta e filtrar**, responder só com
  APIs autorizadas. 9.6.3.1: verificar identidade **e** autorização para atuar como Service Producer.
- Segurança: REQ-SEC-NEAR-RT-3/4, SEC-CTL-NEAR-RT-1/3/3A/3C (mTLS, OAuth 2.0, direitos por serviço, filtro de
  descoberta). Integra-se ao Authorization Server (escopos = serviços registrados).

## AI/ML Support (`component:aiml-support`), cl. 6.2.9
- REQ-Platform-Generic-002: data pipelining, model management (armazenar, recuperar, **versionar**),
  training, inference. Espaço por xApp (ex.: área dedicada no banco).
- Procedimentos 9.7.1–9.7.4 (plataforma) e 9.7.5 (xApp como produtor de treinamento).
- Segurança: REQ-SEC-AIML-1..41 (feature `aiml`): authN/authZ e menor privilégio para modelos e dados,
  proteção em repouso e trânsito, fontes verificadas, sanitização, treino adversarial, retreino, assinatura e
  verificação de modelos, isolamento entre workloads. Informativo: SEC-BL-10; ameaças T-AIML-*.

## xApp Repository Function (`component:xapp-repository`), cl. 6.2.10
- Manter lista de xApps candidatos para A1 Termination por tipo de policy e políticas do operador.
- Manter os tipos de policy suportados (união dos tipos dos xApps registrados, filtrada por políticas do operador).
- Controle de acesso de xApps a tipos A1-EI (REQ-Platform-Generic-011).

## Restrições globais da plataforma
- RICARCH-4-SHALL1: arquitetura e interfaces internas abertas a xApps de terceiros.
- RICARCH-5.2-SHALL1: conectada a **apenas uma** Non-RT RIC.
- REQ-API-Generic-008: APIs utilizáveis por xApps em várias linguagens (ex.: C, C++, Python, Go). Prefira
  contratos neutros (Protobuf/gRPC, OpenAPI/JSON, ASN.1) a bindings de uma linguagem só.
