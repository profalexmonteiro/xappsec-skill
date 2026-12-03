# Segurança: requisitos normativos (WG11 TS) para xApps e Near-RT RIC

**Fontes normativas** (texto integral em `specs/`):
- **SRCS**, O-RAN.WG11.TS.SRCS.0-R005-v16.00: é a referência [22] do RICARCH. Torna obrigatória a
  conformidade da plataforma (REQ-Platform-Generic-005). IDs: `REQ-SEC-*`, `SEC-CTL-*`, `REQ-SBOM-*`, `REQ-NAC-FUN-*`.
- **SPS**, O-RAN.WG11.TS.SecProtSpec.0-R005-v16.00 (Security Protocols): perfis obrigatórios que a SRCS
  referencia ("as specified in [3], clause 4.2/4.5/4.7/5"). Não tem IDs; o catálogo usa `SPS-<cláusula>-SHALL<n>`.
- **STS**, O-RAN.WG11.TS.STS-R005-v14.00 (Security Test Specifications): casos de teste `TC_*` que verificam
  os requisitos. Índice em `sts-test-index.md`; o catálogo traz a coluna "Testes STS".

Fora de escopo: **SCAS O-DU / O-RU** (garantia de segurança de O-DU/O-RU). Ficam em `specs/` apenas para
consulta (ex.: ao escrever simuladores de E2 Node).

Os TRs da WG11 (Security Near-RT RIC/xApps, Threat Modeling, SCM) continuam **informativos**. O que eles
dizem e a SRCS já tornou normativo deve ser citado pelo ID da SRCS. Sobram como melhorias apenas
`SEC-BL-05/09/10/11` (abaixo).

> Números de cláusula da SRCS, SPS e STS foram reconstruídos da numeração automática do Word e
> validados (96% das 250 citações cruzadas da STS conferem). **Cite sempre pelo ID** (`SEC-CTL-NEAR-RT-12`),
> que é estável; o número de cláusula é auxiliar.

---

## 1. Near-RT RIC e xApps (SRCS 5.1.3), tudo obrigatório

| Tema | IDs | Quem | Conteúdo |
|---|---|---|---|
| Pacote do xApp | SRCS-5.1.3.1-SHALL1 → 5.3.2.1 | xApp (Solution Provider) | o pacote segue os requisitos de Package Protection (ver §3) |
| Identidade | REQ-SEC-XAPP-3/4, SEC-CTL-NEAR-RT-12/13/14 | plataforma (+ xApp usa) | xApp ID associado às credenciais; único; **UUID v4 (RFC 9562)**; embutido no certificado X.509 emitido pela PKI do operador (RA/CA); `subjectAltName` **URI-ID `urn:uuid:<xApp ID>`** |
| Registro seguro | SRCS 5.1.3.2.5, passos 1–9; SRCS-5.1.3.2.5-SHALL1/2 | ambos | (1) NFO/SMO provisiona endereço da plataforma, Root CA e credencial inicial (ex.: token OAuth); (2) TLS com autenticação do servidor; (3) o xApp gera o par de chaves e o **CSR**; (4) request com credencial + CSR; (5) a plataforma **valida a credencial, gera o xApp ID e, como RA, prova a posse da chave privada (POP)** e põe o xApp ID no SAN; (6–7) a CA emite; (8) MOI; (9) **a resposta inclui xApp ID, mecanismos de authN/authZ e certificado** |
| Autenticação de API | REQ-SEC-NEAR-RT-3, SEC-CTL-NEAR-RT-1, -2 | xApp e plataforma | APIs transacionais (REST/gRPC): **mTLS X.509v3** (SPS 4.2). APIs críticas em tempo sem TLS (ex.: E2-related sobre SCTP): **IPsec + IKEv2 com certificados** (feature `ipsec`) |
| Autorização de API | REQ-SEC-NEAR-RT-4, SEC-CTL-NEAR-RT-3, -3A, -3B, **-3C** | plataforma (3B: xApp) | **OAuth 2.0 Client Credentials** + mTLS (SPS 4.7): plataforma = resource server, xApp = client; direitos por serviço; menor privilégio. **3C**: autorização obrigatória em Discovery (filtro por política), E2 Subscription (política do operador, subconjunto de E2 Nodes, lista de xApps permitidos), **E2 Control** (escopo), **E2 Guidance** (só xApps autorizados) e SDL (só após registro e autorização) |
| Confidencialidade/integridade de API | SEC-CTL-NEAR-RT-6, -7 | ambos | TLS (SPS 4.2) para REST/gRPC; IPsec (SPS 4.5) para as críticas em tempo. Tabela 51: gRPC/REST = mTLS + OAuth2; SCTP = IKEv2 + IPsec |
| Dados e BD | REQ-SEC-NEAR-RT-1, -2, -2A, -12; SEC-CTL-NEAR-RT-19/20 | plataforma | authN/authZ no acesso a dados, menor privilégio, BD com confidencialidade e integridade, dados protegidos em repouso, em uso e em trânsito; usar as capacidades da O-Cloud |
| A1 | REQ-SEC-NEAR-RT-5, -6, -7, -10, -11; SEC-CTL-NEAR-RT-2A, -4, -5, **-8**, -8A; REQ/SEC-CTL-A1-* | plataforma (A1 Termination) | mTLS e TLS; OAuth: **resource server para A1-P** e **client para A1-EI**; recuperar-se de DDoS volumétrico; detectar ataques de conteúdo; **validar policies: schema, valores, taxa ≤ limite, e logar falhas** |
| E2 | REQ-SEC-NEAR-RT-9, **SEC-CTL-NEAR-RT-17**, REQ-SEC-E2-1, SEC-CTL-E2-1 | plataforma (E2 Termination) | IPsec (SPS 4.5); detectar ataques de conteúdo; **validar valores e taxa, e logar falhas** |
| Dados vindos de xApps | **SEC-CTL-NEAR-RT-18** | plataforma | validar valores e taxa dos dados recebidos de xApps pelas **E2 related APIs**, e logar falhas (afeta Subscription Mgmt e Conflict Mitigation) |
| Y1 | REQ-SEC-NEAR-RT-8; SEC-CTL-NEAR-RT-9/10/11/15/16; REQ/SEC-CTL-Y1-* | plataforma (Y1 Termination) | mTLS, OAuth (resource server), TLS com anti-replay, ocultar topologia, validar valores e taxa, logar cada falha |

## 2. Interfaces (SRCS 5.2)
- **A1** (5.2.1): REQ-SEC-A1-1..3, SEC-CTL-A1-1..3 (TLS, mTLS, OAuth 2.0).
- **O1** (5.2.2): REQ-SEC-O1-1..4, SEC-CTL-O1-1/2/3/7 (TLS, mTLS, NACM, **FTPES obrigatório**; SSH, SFTP e HTTPS opcionais) e
  REQ-NAC-FUN-1..11 (feature `netconf`): NACM com default deny (read, write e exec), grupos pré-definidos
  `O1_nacm_management`, `O1_user_management`, `O1_network_management`, `O1_network_monitoring`,
  `O1_software_management`, e LDAP com StartTLS.
- **E2** (5.2.4): REQ-SEC-E2-1 (confidencialidade, integridade, anti-replay e autenticação de origem), SEC-CTL-E2-1 (IPsec).
- **Y1** (5.2.7): REQ-SEC-Y1-1..6, SEC-CTL-Y1-1..3.

## 3. Requisitos transversais (SRCS 5.3 e 6) que caem sobre xApps e a plataforma
| Tema | IDs principais | Para o xApp (desenvolvedor = Solution Provider) |
|---|---|---|
| Pacote e LCM | REQ-SEC-ALM-PKG-1/2/2A/3/4/7B/9/13/15, SEC-CTL-ALM-PKG-1A/2/2A/4, REQ-SEC-ALM-SU-1/2, REQ-SEC-LCM-SD-1/2 | avaliação de vulnerabilidades antes de assinar; pacote e **cada artefato** assinados (algoritmos da SPS cl. 5); certificado de assinatura no pacote; artefatos sensíveis cifrados; Change Log; processo de gestão de vulnerabilidades; descriptor com **regras de security group** por interface e requisitos de SAL; atualização segue as mesmas regras |
| SBOM | REQ-SBOM-001/002/004/007/011, SEC-CTL-SBOM-001 | SBOM a cada release (**SPDX, CycloneDX ou SWID**), campos mínimos, dependências top-level, **assinado**; sem campo de vulnerabilidades (REQ-SBOM-003) |
| APIs | REQ-SEC-API-1..15, SEC-CTL-API-01..05 | certificados; **rejeitar JWT não assinado**; validar requisições antes de dados sensíveis; validação por schema; limites de tamanho, quantidade e registros retornados; **default-deny**; só verbos HTTP válidos; sanitização; **logar falhas de autenticação, acessos negados e erros de validação** |
| Autorização | REQ-SEC-AUTHZ-1/2 | menor privilégio configurável; expiração das decisões de autorização |
| Monitoramento | REQ-SEC-CSM-COUNTER-API-ATT-1/2 (M), demais CSM (O) | **contadores por API provida**: invocações e invocações por consumidor não autorizado |
| Logs de segurança | REQ-SEC-SLM-1, -FMT-1, -FLD-1..3, -APP-EVT, -DAT-EVT, -AAI-EVT, -GSE, SEC-CTL-SLM-FLD | gerar e transmitir logs de segurança; formato padrão legível por máquina; data e hora (ISO 8601), local (IP de origem e destino) e entidade causadora; logar erros/exceções, bibliotecas carregadas, acessos a dados, autenticação/autorização, sessões, privilégios, mudanças de configuração de segurança, operações com certificados e criptografia, acesso malsucedido a chaves |
| Infra de logs (plataforma) | REQ-SEC-SLM-TESS/TESM/SST/STR/ATS, REQ-SEC-LCSS | armazenamento persistente **por xApp** (TESS-4), rotação, transferência com autenticação mútua, tempo autenticado (NTPv4/NTS), exportação centralizada |
| Certificados | REQ-SEC-CMF-ANYNF-*, REQ/SEC-CTL-CMF-VNF_CNF-2 (feature `cmpv2`) | alarmes antes da expiração; renovação antes de expirar; manter o certificado anterior se a renovação falhar; checagem de CRL |
| Robustez | REQ-SEC-NET-1/2, REQ-SEC-TRAN-1 (S), REQ-SEC-DOS-1, REQ-SEC-SYS-1 | documentar protocolos e serviços e desabilitar o resto; ativação configurável; aguentar DDoS volumétrico sem crash; identificar vulnerabilidades conhecidas |
| Senha | REQ-SEC-PASS-*, SEC-CTL-PASS-* (feature `password-auth`) | só se houver autenticação por senha: política, lock-out, hash com salt (Argon2id/scrypt/PBKDF2) |
| AI/ML | REQ-SEC-AIML-1..41 (feature `aiml`) | M: authN/authZ e menor privilégio para modelos e dados; integridade e confidencialidade; dados só de **fontes verificadas**; **sanitização** de dados de treino; treino adversarial (produtor de treino); retreino; **modelo assinado pelo Solution Provider**, assinatura após treino e verificação; isolamento entre workloads. S/O: privacidade diferencial, monitoramento de drift e energia, watermark etc. |

## 4. Perfis de protocolo obrigatórios (SPS)
- **TLS (4.2)**: negociar **TLS 1.2 e 1.3**; nunca SSL nem TLS < 1.2 (TLS 1.2 pode ser desabilitado); perfis da
  3GPP TS 33.210 (1.2: §6.2.3; 1.3: §6.2.2); cipher suite **configurável**; suites do RFC 9113 Apêndice A
  desabilitadas; perfil de certificado da 3GPP TS 33.310 (§6.1.1 e §6.1.3a). Cuidado com 0-RTT (sem anti-replay).
- **IPsec (4.5)** (feature `ipsec`): ESP em modo túnel; IKEv2 (**IKEv1 proibido**); autenticação por certificado
  X.509v3 (PSK desaconselhado); DH group 19 e PRF_HMAC_SHA2_256 obrigatórios; rekey periódico; DPD; parar o SA quando o
  número de sequência esgota; copiar o DSCP; NAT traversal; traffic selector narrowing.
- **CMPv2 (4.6)** (feature `cmpv2`): perfil 3GPP TS 33.310 §9.5; tipo de certificado e tamanho de chave configuráveis.
- **OAuth 2.0 (4.7)**: **Client Credentials Grant** com mTLS (client_id/secret com TLS de via única é
  opcional); tokens **JWT** (RFC 7519/8725/7797) **assinados (JWS)**; `scope` por tipo de produtor;
  `expires_in`; cliente "confidential", registrado no Authorization Server; o produtor verifica **assinatura,
  validade e claims**; token no header `Authorization: Bearer` (RFC 6750 §2.1); **401** para token inválido
  ou expirado, **403** para escopo insuficiente; endpoint `{apiRoot}/oauth2/v1/token` (POST
  `application/x-www-form-urlencoded`, `grant_type=client_credentials`); erros 400 `AccessTokenErr`.
  OpenAPI normativo no Anexo A da SPS.
- **Criptografia (5)**: assinatura RSASSA-PSS (PKCS#1 v1.5 só por compatibilidade) com ≥2048 bits, ou ECDSA
  P-256/384/521; AES-128/192/256; RSAES-OAEP; SHA-2/SHA-3; DRBG (SP 800-90A); senhas com Argon2id, scrypt ou
  PBKDF2 (salt ≥128 bits); assinaturas com PKI X.509; HSM recomendado; preferir ECDSA e PSS e as maiores chaves.
- **Transferência de arquivos (6)** (feature `file-transfer`): FTPES (obrigatório no O1), SFTP e HTTPS.

## 5. Testes de conformidade (STS)
Para cada requisito com teste na STS, crie um teste automatizado que reproduza o caso `TC_*` (mesmas
pré-condições e resultado esperado) e cite **o ID do requisito e o TC** na docstring. Casos-chave:

| TC | Verifica | DUT |
|---|---|---|
| TC_TLS_APIs, TC_mTLS_APIs, TC_OAuth2.0_API | SEC-CTL-NEAR-RT-6/1/3 | xApp, Near-RT RIC |
| TC_NearRTRIC_OAuth2.0_Server / _Client | SEC-CTL-NEAR-RT-4/5 (A1-P / A1-EI) | Near-RT RIC |
| TC_xApp_ID_validation, TC_xApp_ID_check_in_xApp_instance_certificate | SEC-CTL-NEAR-RT-13/14 | Near-RT RIC |
| TC_INPUT_VALIDATION_ERR_HANDL_NEAR_RT_RIC | REQ-SEC-NEAR-RT-7/8/9 | Near-RT RIC |
| TC_E2API_INPUT_VALIDATION_ERR_HANDL_NEAR_RT_RIC_XAPP | SEC-CTL-NEAR-RT-18 | Near-RT RIC |
| TC_REST_API_AUTHENTICATION / _AUTHORIZATION_ACCESS_CONTROL / _INPUT_VALIDATION_SANITIZATION / _SECURITY_LOGGING_MONITORING | REQ-SEC-API-* | xApps e Near-RT RIC |
| TC_TLS_Protocol / _Version / _DeprecatedVersions, TC_X509_CERT_* | SPS 4.2 | todos |
| TC_Robustness_DDoS, TC_System_Handling_Of_Overload_Situations | REQ-SEC-DOS-1, REQ-SEC-NEAR-RT-6/7 | todos |
| TC_Logs_* | REQ-SEC-SLM-* | todos |
| TC_SBOM_* | REQ-SBOM-* | todos |

Lista completa: `sts-test-index.md`. Procedimento detalhado: `grep -n "TC_<nome>" specs/*STS*.md`.

## 6. Itens informativos remanescentes (TR, classe B)
| ID | Item |
|---|---|
| SEC-BL-05 | Isolamento por perfil de ameaça, quotas e **quarentena** de xApp (a SRCS cobre parte via LCM-SD-1/5/6) |
| SEC-BL-09 | Monitoração de integridade do xApp em runtime |
| SEC-BL-10 | Excluir dados de E2 Nodes/UEs comprometidos dos pipelines de ML |
| SEC-BL-11 | E2 Guidance na primeira E2 Subscription após o registro (Security TR Sol#11) |

Ameaças (Threat Model TR) para o relatório: T-xApp-01/01A/01B/01C/02/03, T-NEAR-RT-01..05, T-E2-01..03,
T-A1-01..04, T-Y1-01..03, T-AIML-*, T-OPENSRC-01/02, T-OAuth-G-*. A STS informa as "Threat References" de
cada teste.

## 7. Regras práticas de código
- Nunca desabilitar a verificação de certificado (`verify=False`, `InsecureSkipVerify`), nem em exemplos; para
  teste, use uma CA de teste.
- TLS mínimo 1.2, cipher suites vindas de configuração, sem 0-RTT em operações não idempotentes.
- Aceitar só JWT assinado com algoritmo permitido (nunca `alg=none`); checar `exp`, escopo e emissor; casar o
  xApp ID do token com o SAN do certificado mTLS.
- Segredos e chaves fora do código e da imagem; chaves protegidas (HSM ou secret store); rotação suportada.
- Toda entrada externa (E2, A1, Y1, dados de xApps, payloads de API) validada contra schema e faixa de valores,
  com **limite de taxa e de tamanho**, e **log de segurança** em cada falha.
- Logs de segurança estruturados (ex.: JSON) com timestamp ISO 8601 com fuso horário, IPs de origem e
  destino e entidade; sem PII de UE em claro.
