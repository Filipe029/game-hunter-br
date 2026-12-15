/** Linhas devolvidas pelas funções do banco (supabase/migrations/…_etapa3_consulta.sql). */

export type ItemVitrine = {
  jogo_id: number;
  titulo: string;
  tipo: "jogo" | "dlc";
  imagem_capa: string | null;
  avaliacoes_qtd: number | null;
  avaliacoes_pct: number | null;
  plataformas: string[] | null;
  steam_deck: string | null;
  menor_preco_brl: number | null;
  menor_preco_em: string | null;
  oferta_id: number;
  loja: string;
  moeda: string;
  preco_atual: number;
  preco_original: number | null;
  preco_brl: number | null;
  desconto_pct: number;
  url: string;
  expira_em: string | null;
  lojas_qtd: number;
  eh_menor_historico: boolean;
  eh_nova: boolean;
  chave: number;
};

export type OpcoesFiltro = {
  lojas: { id: number; nome: string; qtd: number }[];
  generos: { nome: string; qtd: number }[];
  tags: { nome: string; qtd: number }[];
  total_jogos: number;
  atualizado_em: string | null;
};

export type Jogo = {
  id: number;
  steam_app_id: number | null;
  titulo: string;
  tipo: "jogo" | "dlc";
  descricao: string | null;
  generos: string[] | null;
  tags: string[] | null;
  plataformas: string[] | null;
  steam_deck: string | null;
  imagem_capa: string | null;
  imagens: string[] | null;
  video: string | null;
  requisitos_minimos: string | null;
  avaliacoes_qtd: number | null;
  avaliacoes_pct: number | null;
  avaliacoes_rotulo: string | null;
  menor_preco_brl: number | null;
  menor_preco_em: string | null;
};

export type OfertaDoJogo = {
  oferta_id: number;
  loja: string;
  moeda: string;
  preco_atual: number;
  preco_original: number | null;
  preco_brl: number | null;
  desconto_pct: number;
  url: string;
  expira_em: string | null;
  atualizado_em: string;
  fonte: string;
};

export type PontoHistorico = {
  registrado_em: string;
  loja: string;
  preco_brl: number | null;
  preco: number;
  moeda: string;
  desconto_pct: number;
};

export type JogoGratis = {
  jogo_id: number;
  titulo: string;
  imagem_capa: string | null;
  tipo: string;
  oferta_id: number;
  loja: string;
  url: string;
  expira_em: string | null;
  preco_original: number | null;
  moeda: string;
  fonte: string;
};
