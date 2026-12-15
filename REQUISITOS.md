# Documento de Requisitos — Game Hunter BR

Sistema web para coletar, consultar e acompanhar promoções de jogos de PC, com histórico de preços e alertas da lista de desejos.

> **Este documento é a constituição do projeto.** Ele define o que o sistema deve fazer e com que qualidade.
> Todo código, migração e decisão de projeto deve seguir o que está aqui. Para mudar um requisito, uma regra
> ou uma decisão, altere este arquivo primeiro (atualizando a versão e a data) e só depois o código.
> Convertido do original `Requisitos Game Hunter BR.docx`.

| Item | Informação |
|---|---|
| Versão | 1.3 |
| Data | 15/12/2026 |
| Autor | Filipe Farias Brasil de Oliveira |
| Situação | Decisões P1 a P6 e P8 a P10 tomadas; pendência P7 aberta (seção 11) |
| Nome do sistema | Game Hunter BR |

## Sumário

1. [Introdução](#1-introdução)
2. [Visão geral da solução](#2-visão-geral-da-solução)
3. [Requisitos funcionais](#3-requisitos-funcionais)
4. [Regras de negócio](#4-regras-de-negócio)
5. [Requisitos não funcionais](#5-requisitos-não-funcionais)
6. [Modelo de dados (visão inicial)](#6-modelo-de-dados-visão-inicial)
7. [Fontes de dados](#7-fontes-de-dados)
8. [Restrições dos planos gratuitos](#8-restrições-dos-planos-gratuitos)
9. [Fora do escopo (versão 1)](#9-fora-do-escopo-versão-1)
10. [Etapas de entrega](#10-etapas-de-entrega)
11. [Decisões tomadas](#11-decisões-tomadas)
12. [Referências](#12-referências)

## 1. Introdução

### 1.1 Objetivo

Este documento descreve o que o Game Hunter BR deve fazer e com que qualidade. Ele substitui a automação atual em Google Apps Script (`promocoes_jogos.gs`), que envia por e-mail um resumo limitado a 100 promoções por dia. O novo sistema guarda todas as promoções, sem limite, num banco de dados, e permite consultá-las num site com busca, filtros e histórico de preços. Os alertas deixam de ser por e-mail: passam a ser notificações no celular e no navegador, apenas sobre os jogos que cada usuário marcar.

### 1.2 Escopo

- **Coleta automática** das promoções da Steam (em R$), das lojas cobertas pelo CheapShark (Epic, GOG, Humble, Fanatical e outras lojas de chaves, em US$) e dos jogos grátis (Epic e GamerPower).
- **Histórico de preços** guardado para sempre, com gráfico e indicação de menor preço histórico.
- **Site responsivo** para celular e computador, com consulta aberta a visitantes, lista de desejos, coleções e alertas por notificação no celular e no navegador.

### 1.3 Público

Qualquer pessoa que compre jogos de PC e queira acompanhar promoções. O autor do projeto também é o administrador do sistema.

### 1.4 Fases

| Fase | Quem usa | Objetivo |
|---|---|---|
| Fase pessoal (primeiro) | Só o administrador. Cadastro fechado. | Colocar o sistema para funcionar de ponta a ponta e validar coleta, consulta e alertas no uso real. |
| Fase pública (depois) | Visitantes e usuários cadastrados. Cadastro aberto. | Abrir o cadastro, revisar limites e decidir se entram alertas por e-mail. |

### 1.5 Definições

| Termo | Significado |
|---|---|
| Oferta | Um jogo à venda numa loja específica, com preço atual, preço original e desconto. |
| Promoção | Oferta com desconto maior que 0%. |
| AppID | Número que identifica um jogo na Steam. É usado para ligar o mesmo jogo em lojas diferentes. |
| CheapShark | Serviço gratuito que reúne ofertas de várias lojas de PC, com preços em dólar. |
| Menor preço histórico | O menor preço que o sistema já registrou para o jogo, em R$, considerando todas as lojas. |
| Lista de desejos | Jogos marcados pelo usuário para receber alertas, com preço ou desconto alvo opcional. |
| Coleta | Execução automática que busca as ofertas nas fontes e atualiza o banco. |
| PWA | Site que pode ser instalado como app no celular e enviar notificações. |
| RLS | Row Level Security: regra do PostgreSQL que impede um usuário de ler dados de outro. |

## 2. Visão geral da solução

### 2.1 Arquitetura

O sistema tem quatro partes. Um coletor em Python roda no GitHub Actions duas vezes por dia e grava no PostgreSQL do Supabase. O site em Next.js lê o banco e usa o login do Supabase. Depois de cada coleta, um verificador compara as ofertas com as listas de desejos e envia os alertas.

| Componente | Tecnologia | Responsabilidade |
|---|---|---|
| Coletor | Python 3.12 + httpx, no GitHub Actions | Buscar ofertas nas fontes, gravar ofertas e histórico, enriquecer dados dos jogos |
| Banco de dados | PostgreSQL no Supabase (plano grátis) | Guardar jogos, ofertas, histórico, usuários e listas; regras de acesso (RLS) |
| Autenticação | Supabase Auth | Cadastro com Google ou e-mail e senha, confirmação de e-mail, recuperação de senha |
| Site | Next.js + TypeScript + Tailwind, na Vercel | Telas de consulta, página do jogo, conta, lista de desejos e painel do administrador |
| Gráficos | Recharts | Histórico de preço por jogo |
| Alertas | Web Push (PWA) | Enviar o resumo de alertas após cada coleta, no celular e no navegador |

### 2.2 Atores

| Ator | O que faz |
|---|---|
| Visitante | Consulta as ofertas e a página dos jogos sem conta (fase pública). Para lista de desejos e alertas, precisa de conta. |
| Usuário cadastrado | Consulta ofertas, monta a lista de desejos e as coleções, marca jogos e recebe alertas. |
| Administrador | Tudo o que o usuário faz, mais o painel de saúde da coleta e o painel de uso. |
| Coletor (sistema) | Processo automático que atualiza as ofertas e dispara os alertas. |

## 3. Requisitos funcionais

> **Como ler as tabelas de requisitos**
>
> **Prioridade:** Essencial (sem isso o sistema não cumpre o objetivo), Importante (deve entrar na primeira versão completa) e Desejável (entra se houver tempo).
>
> **Etapa:** número da etapa de entrega em que o requisito é feito (seção 10).

### 3.1 Coleta de dados

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF01 | Coletar todas as promoções da Steam (jogos e DLCs) pela busca de promoções da loja, com preço original, preço atual e desconto em R$, além do número e do percentual de avaliações. | Essencial | 1 |
| RF02 | Coletar as ofertas do CheapShark de todas as lojas, exceto a Steam (que já é coletada direto): Epic Games Store, GOG, Humble, Fanatical e demais lojas de chaves. | Essencial | 2 |
| RF03 | Coletar os jogos grátis por tempo limitado: Epic (API de jogos grátis), GamerPower, Steam com 100% de desconto e CheapShark a US$ 0,00. | Essencial | 2 |
| RF04 | Executar a coleta automaticamente duas vezes por dia: logo depois da virada das promoções da Steam (por volta das 14h30 em Porto Velho) e à noite. | Essencial | 1 |
| RF05 | Permitir que o administrador dispare uma coleta manual. | Importante | 1 |
| RF06 | Gravar no histórico uma nova linha apenas quando o preço ou o desconto de uma oferta mudar. | Essencial | 1 |
| RF07 | Marcar como encerrada a oferta que deixar de aparecer em duas coletas seguidas, sem apagá-la. | Essencial | 1 |
| RF08 | Completar os dados de cada jogo pela Steam de forma gradual (descrição em português, gêneros e tags, plataformas, compatibilidade com Steam Deck, imagens, vídeo e requisitos mínimos), respeitando o limite de requisições. Atualizar esses dados periodicamente. | Importante | 2 |
| RF09 | Buscar a cotação do dólar uma vez por dia e converter para R$ os preços em US$, guardando a cotação usada. | Importante | 2 |
| RF10 | Descartar pacotes, coleções, trilhas sonoras e extras. Guardar apenas jogos completos e DLCs. | Essencial | 1 |
| RF11 | Registrar cada execução da coleta: início, fim, quantidade de itens por fonte e erros. | Essencial | 1 |

### 3.2 Consulta de ofertas

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF12 | Listar todas as ofertas ativas, sem limite de quantidade, com rolagem infinita. | Essencial | 3 |
| RF13 | Buscar pelo nome do jogo, ignorando acentos, maiúsculas e pequenos erros de digitação. | Essencial | 3 |
| RF14 | Filtrar por loja, desconto mínimo, preço máximo em R$, tipo (jogo ou DLC), percentual de avaliações positivas, número mínimo de avaliações, gênero ou tag, plataforma (Windows, Mac, Linux, Steam Deck), "só menor preço histórico" e "só ofertas novas" (vistas pela primeira vez nas últimas 24 horas). | Essencial | 3 |
| RF15 | Ordenar por popularidade, maior desconto, menor preço, mais recentes e "termina primeiro". | Essencial | 3 |
| RF16 | Mostrar as ofertas em cards com capa e permitir alternar para uma lista compacta, lembrando a escolha do usuário. | Importante | 3 |
| RF17 | Refletir busca, filtros e ordenação no endereço da página, para que uma consulta possa ser salva nos favoritos ou compartilhada. | Importante | 3 |
| RF18 | Ter uma tela "Grátis agora" com todos os jogos grátis por tempo limitado e o prazo de cada um. | Essencial | 3 |
| RF19 | Esconder das listagens os jogos que o usuário marcou como "já tenho" ou "ocultar", com opção de mostrá-los de novo. | Importante | 4 |

### 3.3 Página do jogo

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF20 | Mostrar capa, galeria de imagens, vídeo, descrição, gêneros, plataformas, requisitos mínimos de PC e avaliações da Steam. | Importante | 3 |
| RF21 | Mostrar o preço atual em todas as lojas lado a lado, em R$ (com o valor em US$ quando a fonte for em dólar), com o link de cada oferta. | Essencial | 3 |
| RF22 | Mostrar um gráfico do histórico de preço por loja, destacando o menor preço histórico e a data em que ocorreu. | Essencial | 3 |
| RF23 | Oferecer as ações: adicionar à lista de desejos (com alvo), marcar "já tenho", ocultar e adicionar a uma coleção. | Essencial | 4 |

### 3.4 Conta do usuário

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF24 | Permitir cadastro e login com conta Google ou com e-mail e senha, com confirmação do e-mail. | Essencial | 4 |
| RF25 | Permitir recuperar a senha por e-mail. | Essencial | 4 |
| RF26 | Exigir o aceite dos termos de uso e da política de privacidade no cadastro. | Essencial | 4 |
| RF27 | Ter tela de configurações: nome, idioma (português ou inglês), tema (claro, escuro ou do sistema) e canais de alerta. | Importante | 4 |
| RF28 | Permitir excluir a conta com todos os dados e baixar uma cópia dos próprios dados. | Essencial | 4 |

### 3.5 Lista de desejos e coleções

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF29 | Adicionar e remover jogos da lista de desejos, com preço alvo em R$ e/ou desconto alvo em %, ambos opcionais. | Essencial | 4 |
| RF30 | Importar a lista de desejos da Steam a partir do perfil público do usuário, e permitir reimportar quando ele quiser. | Importante | 4 |
| RF31 | Marcar jogos como "já tenho" e como "ocultar". | Importante | 4 |
| RF32 | Criar, renomear e excluir coleções próprias e adicionar ou remover jogos delas. | Desejável | 4 |
| RF33 | Mostrar a tela "Minha lista" com o preço atual de cada jogo, o alvo definido e a distância até o alvo. | Essencial | 4 |

### 3.6 Alertas

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF34 | Depois de cada coleta, verificar a lista de desejos de cada usuário e gerar alerta quando um jogo: (a) atingir o preço ou o desconto alvo; (b) chegar ao menor preço histórico; (c) tiver promoção terminando em menos de 24 horas. | Essencial | 5 |
| RF35 | Juntar todos os alertas de um usuário num único resumo por coleta (no máximo dois por dia). | Essencial | 5 |
| RF36 | Enviar o resumo também por e-mail (só na fase pública, se decidido). | Desejável | 7 |
| RF37 | Enviar o resumo por notificação no celular e no navegador do computador (Web Push, com o site instalado como app no celular). | Essencial | 5 |
| RF38 | Não repetir o mesmo alerta para a mesma oferta e o mesmo motivo. | Essencial | 5 |
| RF39 | Permitir ativar e desativar as notificações em cada aparelho. | Essencial | 5 |

### 3.7 Administração

| ID | Requisito | Prioridade | Etapa |
|---|---|---|---|
| RF40 | Painel de saúde da coleta: última execução, duração, itens por fonte, erros e comparação com a média dos últimos dias. | Essencial | 5 |
| RF41 | Avisar o administrador quando uma fonte falhar ou trouxer menos da metade dos itens da média: falha do GitHub Actions (aviso automático do GitHub) e, a partir da etapa 5, por notificação. | Essencial | 1 |
| RF42 | Painel de uso: número de usuários, alertas enviados no dia e consumo das cotas gratuitas (tamanho do banco). | Importante | 5 |

## 4. Regras de negócio

| ID | Regra |
|---|---|
| RN01 | O sistema guarda toda oferta com desconto maior que 0%. Na tela, o filtro de desconto mínimo começa em 21% (acima de 20%), e o usuário pode mudá-lo. |
| RN02 | O mesmo jogo em lojas diferentes é ligado pelo AppID da Steam. Sem AppID, usa-se o título normalizado (sem acentos, símbolos e diferença de maiúsculas). |
| RN03 | O histórico só ganha uma linha quando o preço ou o desconto mudam. |
| RN04 | O menor preço histórico é calculado por jogo, em R$, considerando todas as lojas. Preços em US$ são convertidos pela cotação do dia em que foram registrados. |
| RN05 | Uma oferta é considerada encerrada quando não aparece em duas coletas seguidas. |
| RN06 | Popularidade é o número de avaliações do jogo na Steam. Jogos sem esse dado ficam no fim da ordenação por popularidade. |
| RN07 | Oferta nova é a que foi vista pela primeira vez nas últimas 24 horas. |
| RN08 | O alerta "termina em menos de 24 horas" só é gerado quando a loja informa a data de término, e uma única vez por oferta. |
| RN09 | Cada combinação de usuário, oferta e motivo gera no máximo um alerta. Um novo alerta só sai se o preço cair de novo. |
| RN10 | Jogos grátis não geram alerta, a não ser que estejam na lista de desejos do usuário. |
| RN11 | Os preços aparecem em R$. Quando a fonte é em dólar, o formato é "≈ R$ 52,30 (US$ 9.99)". |
| RN12 | Cada usuário pode ter no máximo 1.000 jogos na lista de desejos e 20 coleções (proteção contra abuso; valores ajustáveis). |
| RN13 | Na fase pessoal, o cadastro fica fechado e só existe a conta do administrador. Na fase pública, o cadastro é aberto e visitantes podem consultar as ofertas sem conta. |
| RN14 | Quando uma oferta é encerrada, o histórico ganha uma linha com o preço voltando ao valor original, para o gráfico mostrar o fim da promoção. |

## 5. Requisitos não funcionais

| ID | Categoria | Requisito |
|---|---|---|
| RNF01 | Custo | Funcionar apenas com planos gratuitos: Supabase, Vercel e GitHub Actions (limites na seção 8). |
| RNF02 | Usabilidade | Layout responsivo, pensado primeiro para o celular e confortável no computador. Instalável como app (PWA). |
| RNF03 | Desempenho | Primeira página de ofertas carregando em até 2 segundos numa conexão 4G. Consultas com índices e paginação por cursor. |
| RNF04 | Acessibilidade | Seguir a WCAG 2.1 nível AA: contraste adequado, navegação por teclado, texto alternativo nas imagens e informação que não dependa só de cor. |
| RNF05 | Aparência | Tema claro e escuro, seguindo o sistema por padrão. |
| RNF06 | Idiomas | Interface em português (padrão) e inglês. |
| RNF07 | Segurança | RLS em todas as tabelas de usuário; chaves apenas em variáveis secretas do GitHub e da Vercel; HTTPS; limite de requisições nas rotas da API; senhas gerenciadas pelo Supabase Auth. |
| RNF08 | Privacidade (LGPD) | Coletar apenas e-mail e nome. Ter política de privacidade, aceite no cadastro, exclusão da conta e exportação dos dados. |
| RNF09 | Confiabilidade | Coletor idempotente (pode rodar de novo sem duplicar dados), com nova tentativa em caso de falha, pausa entre requisições e tempo limite. A falha de uma fonte não interrompe as outras. |
| RNF10 | Qualidade | Testes automatizados dos leitores de cada fonte, usando páginas salvas como exemplo, rodando a cada envio de código (CI). |
| RNF11 | Observabilidade | Log de cada coleta gravado no banco e exibido no painel do administrador. |
| RNF12 | Backup | Cópia semanal do banco (`pg_dump`) feita pelo GitHub Actions, já que o plano grátis do Supabase não faz backup automático. |
| RNF13 | Capacidade | Suportar pelo menos 20 mil ofertas ativas. Monitorar o tamanho do banco e avisar ao atingir 80% do limite gratuito. |
| RNF14 | Boa convivência | Identificar o coletor com um User-Agent próprio, respeitar os limites das fontes e evitar requisições repetidas. |
| RNF15 | Manutenção | Python com tipagem, Next.js com TypeScript, migrações do banco versionadas (Supabase CLI) e README com instruções de instalação. |

## 6. Modelo de dados (visão inicial)

Tabelas principais. Campos de controle (`criado_em`, `atualizado_em`) existem em todas e foram omitidos.

| Tabela | Campos principais | Observação |
|---|---|---|
| `jogos` | id, titulo, titulo_normalizado, steam_app_id, tipo (jogo/dlc), descricao, generos, tags, plataformas, steam_deck, imagens, video, requisitos_minimos, avaliacoes_qtd, avaliacoes_pct, detalhes_atualizados_em | Um registro por jogo, independente da loja |
| `lojas` | id, nome, moeda, id_cheapshark | Steam, Epic, GOG, Humble... |
| `ofertas` | id, jogo_id, loja_id, id_externo, fonte, url, moeda, preco_original, preco_atual, desconto_pct, expira_em, ativa, primeira_vez_em, ultima_vez_em | Única por loja + id_externo. `fonte` (steam, cheapshark, epic, gamerpower): ausência e encerramento contam por fonte (RN05) |
| `historico_precos` | id, oferta_id, preco, desconto_pct, preco_brl, registrado_em | Só grava quando o preço muda (RN03) |
| `cotacoes` | data, usd_brl | Uma por dia |
| `perfis` | usuario_id, nome, idioma, tema, alerta_email, alerta_push, steam_id | Ligada ao usuário do Supabase Auth |
| `lista_desejos` | usuario_id, jogo_id, preco_alvo, desconto_alvo | RLS: cada um vê só a sua |
| `marcacoes` | usuario_id, jogo_id, tipo (ja_tenho/ocultar) | RLS |
| `colecoes` / `colecao_jogos` | id, usuario_id, nome / colecao_id, jogo_id | RLS |
| `alertas_enviados` | usuario_id, oferta_id, motivo, preco, enviado_em | Evita repetição (RN09) |
| `assinaturas_push` | usuario_id, endpoint, chaves | Para notificações no celular |
| `execucoes_coleta` | id, inicio, fim, fonte, itens, erros, status | Alimenta o painel de saúde |

## 7. Fontes de dados

| Fonte | O que fornece | Moeda | Cuidados |
|---|---|---|---|
| Steam: busca de promoções | Todas as promoções, avaliações e popularidade | R$ | Não é API oficial: o formato pode mudar. Exige pausa entre páginas. |
| Steam: página e detalhes do jogo | Descrição, gêneros, categorias, plataformas, Steam Deck, imagens, vídeo e requisitos | R$ | Limite de requisições: por isso o enriquecimento é gradual (RF08). O prazo da promoção não vem pela API (pendência P7). |
| CheapShark | Ofertas de Epic, GOG, Fanatical e outras lojas | US$ | Paginação de 60 itens e no máximo 50 páginas por consulta: a busca é feita loja por loja. Às vezes demora a responder. Não informa o prazo das promoções. A Humble Store consta como inativa (dez/2026). |
| Epic: jogos grátis | Jogos grátis da semana, com prazo | R$ | API pública usada pelo site da Epic. |
| GamerPower | Jogos grátis em várias plataformas, com prazo | US$ (estimado) | Fuso do prazo não documentado. |
| Cotação do dólar | USD → BRL do dia | — | Banco Central (SGS, série 1: dólar comercial, venda), grátis e sem chave. Só há cotação em dias úteis: vale a do último dia útil. |

## 8. Restrições dos planos gratuitos

Limites verificados em 15/12/2026. Eles decidem até onde o sistema cresce sem custo.

| Serviço | Limite | Impacto no projeto |
|---|---|---|
| Supabase (banco) | 500 MB de banco por projeto; acima disso o projeto entra em modo somente leitura. | Histórico "para sempre" pode chegar ao limite em alguns anos: monitorar (RNF13) e, se preciso, resumir o histórico antigo. |
| Supabase (pausa) | Projetos gratuitos com pouca atividade no banco por uma semana são pausados. | As coletas diárias mantêm o banco ativo. |
| Supabase (backup) | Backups automáticos não fazem parte do plano gratuito. | Backup semanal próprio (RNF12). |
| Supabase (login) | 50 mil usuários ativos por mês. | Folga grande para o cadastro aberto. |
| E-mail (fase pública) | Resend: 100 por dia e exige domínio verificado. Gmail com senha de app: até 500 destinatários por dia. | Fora da fase pessoal. Se entrar, usar o domínio grátis do GitHub Student Developer Pack (1 ano) e o Resend. |
| GitHub Actions | Grátis em repositório público com executores padrão. | Repositório público (decisão P3): sem limite de minutos para as coletas. |

## 9. Fora do escopo (versão 1)

- Lojas de console (PlayStation, Xbox, Nintendo).
- Catálogos de assinatura (Game Pass, Prime Gaming).
- Nuuvem: depende da liberação da API pela loja.
- Lojas de revenda de chaves (G2A, Kinguin e semelhantes).
- Alertas por Telegram ou Discord.
- Alertas por e-mail na fase pessoal (reavaliar na fase pública).
- Avisos gerais (resumo de promoções ou de jogos grátis por e-mail): os alertas são só da lista de desejos.
- Compra dentro do site e aplicativo nativo para lojas de apps.

## 10. Etapas de entrega

| Etapa | Entrega | Resultado visível |
|---|---|---|
| 1. Fundação | Repositório, projeto no Supabase, migrações, coletor da Steam com histórico, agendamento 2x por dia, testes dos leitores | Banco se enchendo de promoções e histórico |
| 2. Demais fontes | CheapShark, jogos grátis, cotação do dólar, enriquecimento gradual, aviso de falha ao administrador | Todas as lojas no banco |
| 3. Consulta | Listagem, busca, filtros, ordenação, página do jogo com gráfico, "Grátis agora", tema e layout responsivo | Site navegável no celular e no computador |
| 4. Contas | Login, LGPD, lista de desejos, importação da Steam, "já tenho", ocultar e coleções | Usuários cadastrados com suas listas |
| 5. Alertas e administração | Notificações no celular e no navegador, painéis do administrador. Desligar o Apps Script. | Sistema completo no lugar da automação atual |
| 6. Acabamento | Inglês, revisão de acessibilidade, backup e ajustes de desempenho | Versão 1.0 da fase pessoal |
| 7. Fase pública | Abrir cadastro, LGPD revisada, decidir e-mail com domínio próprio, divulgação | Site aberto a outras pessoas |

## 11. Decisões tomadas

| ID | Questão | Decisão (15/12/2026) |
|---|---|---|
| P1 | Visitante sem conta pode consultar as ofertas? | Sim, na fase pública. Conta só para lista de desejos, coleções e alertas. |
| P2 | Nome do sistema. | Game Hunter BR. Identidade visual própria, sem referências visuais a obras de terceiros. |
| P3 | Repositório público ou privado? | Público. Chaves e senhas ficam nos secrets do GitHub e da Vercel, nunca no código. |
| P4 | Remetente dos e-mails. | Adiado. Alertas só por notificação. Para a fase pública, opção grátis: domínio do GitHub Student Developer Pack + Resend. |
| P5 | Limites por usuário (RN12). | Mantidos: 1.000 jogos na lista e 20 coleções, revisados com o uso real. |
| P6 | De onde vêm as tags dos jogos (RF08, RF14)? | Das categorias da API da Steam (Um jogador, Cooperativo, Suporte a controle...). As tags da comunidade (Roguelike, Mundo aberto...) só existem na página HTML de cada jogo e ficam para depois. |
| P8 | Na listagem, o mesmo jogo em várias lojas aparece quantas vezes? | Uma vez: um card por jogo, com o menor preço em R$ entre as lojas e "+N lojas". A comparação completa fica na página do jogo (RF21). |
| P9 | Identidade visual (complementa P2). | Direção "caçador/radar": verde-lima sobre grafite, logo com mira, "G" e direcional (`.superdesign/brand/`). O selo de desconto muda de cor em 4 faixas pelo %: Leve (até 29%), Boa (30–59%), Ótima (60–79%) e Imperdível (80% ou mais). Detalhes em `.superdesign/design-system.md`. |
| P10 | Brinde grátis por tempo limitado conta como menor preço histórico (RN04)? | Não. Preços R$ 0 de brindes ficam fora do cálculo; senão todo jogo já dado de graça teria "menor preço" R$ 0 para sempre. O jogo grátis aparece com o selo "Grátis" e na tela "Grátis agora". |

**Pendências**

| ID | Questão | Situação |
|---|---|---|
| P7 | Prazo das promoções da Steam (`expira_em`). | A API de detalhes não informa o prazo; ele só aparece na página do jogo. Necessário para o alerta "termina em menos de 24 horas" (RF34c, RN08). Decidir até a etapa 5. |

## 12. Referências

- [Supabase: preços e limites do plano gratuito](https://supabase.com/pricing)
- [Supabase: pausa de projetos gratuitos](https://supabase.com/docs/guides/platform/project-pausing)
- [Supabase: tamanho do banco e modo somente leitura](https://supabase.com/docs/guides/platform/database-usage)
- [Resend: cotas e limites da conta](https://resend.com/docs/knowledge-base/account-quotas-and-limits)
- [GitHub Actions: cobrança e minutos gratuitos](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [CheapShark API](https://apidocs.cheapshark.com/)
- [GamerPower API](https://www.gamerpower.com/api-read)
